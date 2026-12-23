from __future__ import annotations

import asyncio
import csv
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from fastmcp import Client

from my_project.server import (
    Listing,
    ReservationRecord,
    RescueCrewService,
    SafetyCondition,
    UnconfiguredAdapter,
    create_server,
    load_inventory,
)

CSV_COLUMNS = [
    "listing_id",
    "host_id",
    "neighborhood",
    "bedrooms",
    "max_guests",
    "title",
    "nightly_price",
    "available_from",
    "available_to",
    "status",
    "instant_book",
    "rating",
]


def write_export(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def listing_row(
    listing_id: str,
    *,
    neighborhood: str = "Belem",
    price: str = "132.00",
    status: str = "available",
    available_from: str = "2026-11-16",
    available_to: str = "2026-11-22",
    bedrooms: str = "1",
    max_guests: str = "2",
    rating: str = "4.5",
) -> dict[str, str]:
    return {
        "listing_id": listing_id,
        "host_id": "HOST-4001",
        "neighborhood": neighborhood,
        "bedrooms": bedrooms,
        "max_guests": max_guests,
        "title": f"Home {listing_id}",
        "nightly_price": price,
        "available_from": available_from,
        "available_to": available_to,
        "status": status,
        "instant_book": "True",
        "rating": rating,
    }


class FakeAdapter(UnconfiguredAdapter):
    def __init__(self, reservation: ReservationRecord) -> None:
        self.reservation = reservation
        self.holds: list[tuple[str, Decimal]] = []
        self.refunds: list[Decimal] = []

    def lookup_reservation(self, reservation_id: str) -> ReservationRecord | None:
        if reservation_id == self.reservation.reservation_id:
            return self.reservation
        return None

    def hold_booking(
        self,
        reservation: ReservationRecord,
        listing: Listing,
        uplift: Decimal,
    ) -> dict[str, object]:
        self.holds.append((listing.listing_id, uplift))
        return {
            "status": "held",
            "reservation_id": reservation.reservation_id,
            "listing_id": listing.listing_id,
        }

    def issue_refund(
        self, reservation: ReservationRecord, amount: Decimal
    ) -> dict[str, object]:
        self.refunds.append(amount)
        return {
            "status": "refunded",
            "reservation_id": reservation.reservation_id,
            "amount": float(amount),
        }


def sample_reservation(
    *,
    safety_conditions: tuple[SafetyCondition, ...] = (),
    active_remedy: Literal["refund", "rebooking"] | None = None,
    refunded_amount: Decimal = Decimal("0"),
) -> ReservationRecord:
    return ReservationRecord(
        reservation_id="RSV-1",
        check_in_date=date(2026, 11, 16),
        check_out_date=date(2026, 11, 20),
        party_size=2,
        bedrooms=1,
        original_nightly_price=Decimal("110.00"),
        total_paid=Decimal("600.00"),
        guest_language="en",
        rebooking_eligible=True,
        refund_eligible=True,
        safety_conditions=safety_conditions,
        active_remedy=active_remedy,
        refunded_amount=refunded_amount,
    )


class InventoryTests(unittest.TestCase):
    def test_search_filters_and_prefers_requested_neighborhood(self) -> None:
        rows = [
            listing_row("LST-100001", neighborhood="Belem"),
            listing_row("LST-100002", neighborhood="Alfama", price="90.00"),
            listing_row("LST-100003", price="132.01"),
            listing_row("LST-100004", status="on_hold"),
            listing_row("LST-100005", available_to="2026-11-19"),
            listing_row("LST-100006", bedrooms="0"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "listings.csv"
            write_export(path, rows)
            inventory = load_inventory(path, expected_count=None)

        service = RescueCrewService(inventory, UnconfiguredAdapter())
        result = service.search_open_listings(
            check_in_date=date(2026, 11, 16),
            check_out_date=date(2026, 11, 20),
            party_size=2,
            original_bedrooms=1,
            original_nightly_price=110.0,
            preferred_neighborhoods=["Belem"],
            limit=5,
        )

        self.assertEqual(result["total_matches"], 2)
        matches = result["listings"]
        self.assertEqual([item["listing_id"] for item in matches], [
            "LST-100001",
            "LST-100002",
        ])

    def test_load_rejects_inventory_outside_specified_count(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "listings.csv"
            write_export(path, [listing_row("LST-100001")])
            with self.assertRaisesRegex(ValueError, "Expected 450 listings"):
                load_inventory(path)

    def test_server_start_fails_clearly_when_export_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.csv"
            with self.assertRaisesRegex(FileNotFoundError, "LISTINGS_EXPORT_PATH"):
                create_server(missing_path)


class ToolPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.listing = Listing(
            listing_id="LST-100001",
            neighborhood="Belem",
            bedrooms=1,
            max_guests=2,
            title="Home",
            nightly_price=Decimal("132.00"),
            available_from=date(2026, 11, 16),
            available_to=date(2026, 11, 22),
            status="available",
            rating=Decimal("4.5"),
        )

    def test_safety_case_cannot_be_held_or_refunded(self) -> None:
        reservation = sample_reservation(
            safety_conditions=("threat_or_violence",)
        )
        adapter = FakeAdapter(reservation)
        service = RescueCrewService({self.listing.listing_id: self.listing}, adapter)

        held = service.hold_booking("RSV-1", "LST-100001", guest_confirmed=True)
        unconfirmed = service.hold_booking(
            "RSV-1", "LST-100001", guest_confirmed=False
        )
        refunded = service.issue_refund("RSV-1", 50.0)

        self.assertEqual(held, {"status": "safety_handoff_required"})
        self.assertEqual(unconfirmed, {"status": "safety_handoff_required"})
        self.assertEqual(refunded, {"status": "safety_handoff_required"})
        self.assertEqual(adapter.holds, [])
        self.assertEqual(adapter.refunds, [])

    def test_hold_checks_guest_confirmation_and_price_ceiling(self) -> None:
        adapter = FakeAdapter(sample_reservation())
        service = RescueCrewService({self.listing.listing_id: self.listing}, adapter)

        unconfirmed = service.hold_booking("RSV-1", "LST-100001", False)
        held = service.hold_booking("RSV-1", "LST-100001", True)

        self.assertEqual(unconfirmed, {"status": "guest_confirmation_required"})
        self.assertEqual(held["status"], "held")
        self.assertEqual(adapter.holds, [("LST-100001", Decimal("88.00"))])

    def test_refund_is_capped_by_authoritative_total_paid(self) -> None:
        adapter = FakeAdapter(
            sample_reservation(refunded_amount=Decimal("590.00"))
        )
        service = RescueCrewService({self.listing.listing_id: self.listing}, adapter)

        result = service.issue_refund("RSV-1", 10.01)

        self.assertEqual(result, {"status": "refund_exceeds_total_paid"})
        self.assertEqual(adapter.refunds, [])

    def test_actions_return_not_configured_without_provider(self) -> None:
        service = RescueCrewService(
            {self.listing.listing_id: self.listing}, UnconfiguredAdapter()
        )

        result = service.lookup_reservation("RSV-1")

        self.assertEqual(
            result, {"status": "not_configured", "tool": "lookup_reservation"}
        )


class McpServerTests(unittest.TestCase):
    def test_server_exposes_six_tools_and_searches_loaded_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "listings.csv"
            write_export(path, [listing_row("LST-100001")])
            server = create_server(
                path, expected_inventory_count=None
            )

        async def exercise_client() -> None:
            async with Client(server) as client:
                tools = await client.list_tools()
                self.assertEqual(
                    {tool.name for tool in tools},
                    {
                        "lookup_reservation",
                        "search_open_listings",
                        "hold_booking",
                        "issue_refund",
                        "message_host",
                        "handoff_to_safety_agent",
                    },
                )
                search_tool = next(
                    tool for tool in tools if tool.name == "search_open_listings"
                )
                properties = search_tool.input_schema["properties"]
                self.assertEqual(properties["check_in_date"]["format"], "date")
                self.assertEqual(properties["party_size"]["type"], "integer")
                result = await client.call_tool(
                    "search_open_listings",
                    {
                        "check_in_date": "2026-11-16",
                        "check_out_date": "2026-11-20",
                        "party_size": 2,
                        "original_bedrooms": 1,
                        "original_nightly_price": 110,
                    },
                )
                self.assertFalse(result.is_error)
                self.assertEqual(result.data["total_matches"], 1)

        asyncio.run(exercise_client())


if __name__ == "__main__":
    unittest.main()
