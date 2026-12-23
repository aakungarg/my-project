from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal, Protocol

from fastmcp import FastMCP

SafetyCondition = Literal[
    "injury_or_medical_need",
    "threat_or_violence",
    "nowhere_safe_to_wait",
    "unaccompanied_minor",
    "stated_fear_of_person",
]

LISTING_COLUMNS = {
    "listing_id",
    "neighborhood",
    "bedrooms",
    "max_guests",
    "title",
    "nightly_price",
    "available_from",
    "available_to",
    "status",
    "rating",
}
MIN_LISTING_NUMBER = 100001
MAX_LISTING_NUMBER = 100450
MAX_SEARCH_RESULTS = 20
DEFAULT_INVENTORY_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "lisbon_open_listings_2026-11-16.csv"
)


class InventoryLoadError(ValueError):
    """Raised when the supplied listings export is invalid."""


class IntegrationNotConfigured(RuntimeError):
    """Raised by action adapters that have no connected provider."""


@dataclass(frozen=True)
class Listing:
    listing_id: str
    neighborhood: str
    bedrooms: int
    max_guests: int
    title: str
    nightly_price: Decimal
    available_from: date
    available_to: date
    status: str
    rating: Decimal | None


@dataclass(frozen=True)
class ReservationRecord:
    reservation_id: str
    check_in_date: date
    check_out_date: date
    party_size: int
    bedrooms: int
    original_nightly_price: Decimal
    total_paid: Decimal
    guest_language: str
    rebooking_eligible: bool
    refund_eligible: bool
    safety_conditions: tuple[SafetyCondition, ...] = ()
    active_remedy: Literal["refund", "rebooking"] | None = None
    booking_hold_active: bool = False
    refunded_amount: Decimal = Decimal("0")


class RescueCrewAdapter(Protocol):
    """Provider boundary for authoritative reservation and action operations."""

    def lookup_reservation(self, reservation_id: str) -> ReservationRecord | None: ...

    def hold_booking(
        self,
        reservation: ReservationRecord,
        listing: Listing,
        uplift: Decimal,
    ) -> dict[str, object]:
        """Recheck availability and enforce guest-cost and shared-budget limits atomically."""
        ...

    def issue_refund(
        self, reservation: ReservationRecord, amount: Decimal
    ) -> dict[str, object]:
        """Enforce the cumulative refund cap against authoritative payment state."""
        ...

    def message_host(
        self, reservation: ReservationRecord, message: str
    ) -> dict[str, object]: ...

    def handoff_to_safety_agent(
        self, reservation: ReservationRecord, summary: str
    ) -> dict[str, object]: ...


class UnconfiguredAdapter:
    def lookup_reservation(self, reservation_id: str) -> ReservationRecord | None:
        raise IntegrationNotConfigured

    def hold_booking(
        self,
        reservation: ReservationRecord,
        listing: Listing,
        uplift: Decimal,
    ) -> dict[str, object]:
        raise IntegrationNotConfigured

    def issue_refund(
        self, reservation: ReservationRecord, amount: Decimal
    ) -> dict[str, object]:
        raise IntegrationNotConfigured

    def message_host(
        self, reservation: ReservationRecord, message: str
    ) -> dict[str, object]:
        raise IntegrationNotConfigured

    def handoff_to_safety_agent(
        self, reservation: ReservationRecord, summary: str
    ) -> dict[str, object]:
        raise IntegrationNotConfigured


def _decimal(value: str, field: str, line_number: int) -> Decimal:
    try:
        amount = Decimal(value.strip())
    except (InvalidOperation, AttributeError) as exc:
        raise InventoryLoadError(
            f"Invalid {field} on listings export row {line_number}"
        ) from exc
    if not amount.is_finite():
        raise InventoryLoadError(
            f"Invalid {field} on listings export row {line_number}"
        )
    return amount


def _integer(value: str, field: str, line_number: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise InventoryLoadError(
            f"Invalid {field} on listings export row {line_number}"
        ) from exc


def load_inventory(
    path: str | Path, *, expected_count: int | None = 450
) -> dict[str, Listing]:
    export_path = Path(path)
    try:
        source = export_path.open("r", encoding="utf-8-sig", newline="")
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Lisbon listings export not found at {export_path}. "
            "Set LISTINGS_EXPORT_PATH or place the export at the default data path."
        ) from exc

    listings: dict[str, Listing] = {}
    with source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise InventoryLoadError("Listings export is empty")
        missing_columns = LISTING_COLUMNS - set(reader.fieldnames)
        if missing_columns:
            raise InventoryLoadError(
                f"Listings export is missing columns: {', '.join(sorted(missing_columns))}"
            )

        for line_number, row in enumerate(reader, start=2):
            listing_id = (row["listing_id"] or "").strip()
            match = re.fullmatch(r"LST-(\d{6})", listing_id)
            if not match or not (
                MIN_LISTING_NUMBER <= int(match.group(1)) <= MAX_LISTING_NUMBER
            ):
                raise InventoryLoadError(
                    f"Listing ID outside the permitted inventory range on row {line_number}"
                )
            if listing_id in listings:
                raise InventoryLoadError(
                    f"Duplicate listing ID on listings export row {line_number}"
                )

            try:
                available_from = date.fromisoformat(row["available_from"])
                available_to = date.fromisoformat(row["available_to"])
            except (TypeError, ValueError) as exc:
                raise InventoryLoadError(
                    f"Invalid availability dates on listings export row {line_number}"
                ) from exc
            if available_from > available_to:
                raise InventoryLoadError(
                    f"Invalid availability range on listings export row {line_number}"
                )

            bedrooms = _integer(row["bedrooms"], "bedrooms", line_number)
            max_guests = _integer(row["max_guests"], "max_guests", line_number)
            nightly_price = _decimal(row["nightly_price"], "nightly_price", line_number)
            rating_value = (row["rating"] or "").strip()
            rating = (
                _decimal(rating_value, "rating", line_number)
                if rating_value
                else None
            )
            status = (row["status"] or "").strip()
            neighborhood = (row["neighborhood"] or "").strip()
            title = (row["title"] or "").strip()
            if (
                bedrooms < 0
                or max_guests < 1
                or nightly_price <= 0
                or (
                    rating is not None
                    and not Decimal("0") <= rating <= Decimal("5")
                )
                or status not in {"available", "on_hold", "booked"}
                or not neighborhood
                or not title
            ):
                raise InventoryLoadError(
                    f"Invalid listing values on listings export row {line_number}"
                )

            listings[listing_id] = Listing(
                listing_id=listing_id,
                neighborhood=neighborhood,
                bedrooms=bedrooms,
                max_guests=max_guests,
                title=title,
                nightly_price=nightly_price,
                available_from=available_from,
                available_to=available_to,
                status=status,
                rating=rating,
            )

    if not listings:
        raise InventoryLoadError("Listings export contains no listings")
    if expected_count is not None and len(listings) != expected_count:
        raise InventoryLoadError(
            f"Expected {expected_count} listings, found {len(listings)}"
        )
    return listings


class RescueCrewService:
    def __init__(
        self,
        inventory: dict[str, Listing],
        adapter: RescueCrewAdapter,
    ) -> None:
        self._inventory = inventory
        self._adapter = adapter

    def _reservation(
        self, reservation_id: str, tool_name: str
    ) -> tuple[ReservationRecord | None, dict[str, object] | None]:
        if not reservation_id.strip():
            raise ValueError("reservation_id must not be empty")
        try:
            reservation = self._adapter.lookup_reservation(reservation_id)
        except IntegrationNotConfigured:
            return None, {"status": "not_configured", "tool": tool_name}
        if reservation is None:
            return None, {"status": "not_found", "reservation_id": reservation_id}
        if reservation.reservation_id != reservation_id:
            raise ValueError("Reservation adapter returned a mismatched reservation")
        return reservation, None

    @staticmethod
    def _action_result(result: dict[str, object], tool_name: str) -> dict[str, object]:
        if not isinstance(result.get("status"), str):
            raise ValueError(f"{tool_name} adapter result must include a status")
        allowed = {
            "status",
            "reservation_id",
            "listing_id",
            "amount",
            "reference",
            "reason",
        }
        return {key: value for key, value in result.items() if key in allowed}

    def lookup_reservation(self, reservation_id: str) -> dict[str, object]:
        """Return authoritative stay details without guest-identifying fields."""
        reservation, error = self._reservation(reservation_id, "lookup_reservation")
        if error:
            return error
        assert reservation is not None
        return {
            "status": "ok",
            "reservation_id": reservation.reservation_id,
            "check_in_date": reservation.check_in_date.isoformat(),
            "check_out_date": reservation.check_out_date.isoformat(),
            "party_size": reservation.party_size,
            "bedrooms": reservation.bedrooms,
            "nightly_price": float(reservation.original_nightly_price),
            "total_paid": float(reservation.total_paid),
            "guest_language": reservation.guest_language,
            "rebooking_eligible": reservation.rebooking_eligible,
            "refund_eligible": reservation.refund_eligible,
            "safety_conditions": list(reservation.safety_conditions),
        }

    def search_open_listings(
        self,
        check_in_date: date,
        check_out_date: date,
        party_size: int,
        original_bedrooms: int,
        original_nightly_price: float,
        preferred_neighborhoods: list[str] | None = None,
        limit: int = 5,
    ) -> dict[str, object]:
        """Find available comparable listings; preferred neighborhoods rank, not filter."""
        if check_in_date >= check_out_date:
            raise ValueError("check_out_date must be after check_in_date")
        if party_size < 1 or original_bedrooms < 0:
            raise ValueError("party_size must be positive and bedrooms cannot be negative")
        original_price = Decimal(str(original_nightly_price))
        if not original_price.is_finite() or original_price <= 0:
            raise ValueError("original_nightly_price must be a positive finite amount")
        if not 1 <= limit <= MAX_SEARCH_RESULTS:
            raise ValueError(f"limit must be between 1 and {MAX_SEARCH_RESULTS}")

        preferred = {
            neighborhood.casefold()
            for neighborhood in (preferred_neighborhoods or [])
            if neighborhood.strip()
        }
        ceiling = original_price * Decimal("1.20")
        matches = [
            listing
            for listing in self._inventory.values()
            if listing.status == "available"
            and listing.available_from <= check_in_date
            and listing.available_to >= check_out_date
            and listing.max_guests >= party_size
            and listing.bedrooms >= original_bedrooms
            and listing.nightly_price <= ceiling
        ]
        matches.sort(
            key=lambda listing: (
                listing.neighborhood.casefold() not in preferred,
                listing.nightly_price,
                -(listing.rating or Decimal("0")),
                listing.listing_id,
            )
        )
        selected = matches[:limit]
        return {
            "status": "ok",
            "total_matches": len(matches),
            "listings": [
                {
                    "listing_id": listing.listing_id,
                    "title": listing.title,
                    "neighborhood": listing.neighborhood,
                    "bedrooms": listing.bedrooms,
                    "max_guests": listing.max_guests,
                    "nightly_price": float(listing.nightly_price),
                    "rating": (
                        float(listing.rating) if listing.rating is not None else None
                    ),
                }
                for listing in selected
            ],
        }

    def hold_booking(
        self, reservation_id: str, listing_id: str, guest_confirmed: bool
    ) -> dict[str, object]:
        """Request a hold only for a guest-confirmed, eligible, non-safety stay."""
        reservation, error = self._reservation(reservation_id, "hold_booking")
        if error:
            return error
        assert reservation is not None
        if reservation.safety_conditions:
            return {"status": "safety_handoff_required"}
        if not guest_confirmed:
            return {"status": "guest_confirmation_required"}
        if not reservation.rebooking_eligible:
            return {"status": "rebooking_not_eligible"}
        if reservation.active_remedy is not None:
            return {"status": "remedy_already_selected"}
        if reservation.booking_hold_active:
            return {"status": "hold_already_active"}
        listing = self._inventory.get(listing_id)
        if listing is None:
            return {"status": "listing_not_found"}
        if listing.status != "available":
            return {"status": "listing_not_available"}
        if (
            listing.available_from > reservation.check_in_date
            or listing.available_to < reservation.check_out_date
            or listing.max_guests < reservation.party_size
            or listing.bedrooms < reservation.bedrooms
            or listing.nightly_price
            > reservation.original_nightly_price * Decimal("1.20")
        ):
            return {"status": "listing_not_comparable"}

        nights = (reservation.check_out_date - reservation.check_in_date).days
        uplift = max(
            Decimal("0"),
            listing.nightly_price - reservation.original_nightly_price,
        ) * nights
        try:
            result = self._adapter.hold_booking(reservation, listing, uplift)
        except IntegrationNotConfigured:
            return {"status": "not_configured", "tool": "hold_booking"}
        return self._action_result(result, "hold_booking")

    def issue_refund(
        self, reservation_id: str, amount: float
    ) -> dict[str, object]:
        """Request a policy-eligible refund within the reservation's remaining paid cap."""
        reservation, error = self._reservation(reservation_id, "issue_refund")
        if error:
            return error
        assert reservation is not None
        if reservation.safety_conditions:
            return {"status": "safety_handoff_required"}
        refund_amount = Decimal(str(amount))
        if not refund_amount.is_finite() or refund_amount < Decimal("0.01"):
            return {"status": "invalid_refund_amount"}
        if not reservation.refund_eligible:
            return {"status": "refund_not_eligible"}
        if reservation.active_remedy == "rebooking" or reservation.booking_hold_active:
            return {"status": "remedy_conflict"}
        if reservation.refunded_amount + refund_amount > reservation.total_paid:
            return {"status": "refund_exceeds_total_paid"}
        try:
            result = self._adapter.issue_refund(reservation, refund_amount)
        except IntegrationNotConfigured:
            return {"status": "not_configured", "tool": "issue_refund"}
        return self._action_result(result, "issue_refund")

    def message_host(self, reservation_id: str, message: str) -> dict[str, object]:
        """Send a host message for a non-safety case through the configured adapter."""
        if not message.strip() or len(message) > 1000:
            raise ValueError("message must contain 1 to 1000 characters")
        reservation, error = self._reservation(reservation_id, "message_host")
        if error:
            return error
        assert reservation is not None
        if reservation.safety_conditions:
            return {"status": "safety_handoff_required"}
        try:
            result = self._adapter.message_host(reservation, message)
        except IntegrationNotConfigured:
            return {"status": "not_configured", "tool": "message_host"}
        return self._action_result(result, "message_host")

    def handoff_to_safety_agent(
        self, reservation_id: str, summary: str
    ) -> dict[str, object]:
        """Escalate a reservation with a recorded AirCover safety condition."""
        if not summary.strip() or len(summary) > 1000:
            raise ValueError("summary must contain 1 to 1000 characters")
        reservation, error = self._reservation(
            reservation_id, "handoff_to_safety_agent"
        )
        if error:
            return error
        assert reservation is not None
        if not reservation.safety_conditions:
            return {"status": "no_safety_condition"}
        try:
            result = self._adapter.handoff_to_safety_agent(reservation, summary)
        except IntegrationNotConfigured:
            return {
                "status": "not_configured",
                "tool": "handoff_to_safety_agent",
            }
        return self._action_result(result, "handoff_to_safety_agent")


def create_server(
    inventory_path: str | Path | None = None,
    *,
    adapter: RescueCrewAdapter | None = None,
    expected_inventory_count: int | None = 450,
) -> FastMCP:
    configured_path = inventory_path or os.environ.get(
        "LISTINGS_EXPORT_PATH", DEFAULT_INVENTORY_PATH
    )
    inventory = load_inventory(
        configured_path, expected_count=expected_inventory_count
    )
    service = RescueCrewService(inventory, adapter or UnconfiguredAdapter())
    server = FastMCP(
        name="Rescue Crew",
        instructions=(
            "Look up authoritative reservation state before actions. If any safety "
            "condition is recorded, immediately call handoff_to_safety_agent and do "
            "not call hold_booking, issue_refund, or message_host. Use "
            "search_open_listings only for non-safety rebooking cases. Booking and "
            "refund actions require an eligible reservation and remain unavailable "
            "until a provider adapter is configured. The host agent must enforce "
            "role-specific tool permissions."
        ),
    )
    server.tool(service.lookup_reservation)
    server.tool(service.search_open_listings)
    server.tool(service.hold_booking)
    server.tool(service.issue_refund)
    server.tool(service.message_host)
    server.tool(service.handoff_to_safety_agent)
    return server


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()
