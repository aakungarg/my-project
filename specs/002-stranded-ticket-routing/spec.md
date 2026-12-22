# Feature Specification: Stranded Guest Ticket Routing

**Feature Branch**: `spec/002-stranded-ticket-routing`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Define ticket handling rules for the stranded guest support team from the supplied Lisbon ticket sample and AirCover rebooking/refund rules. Use specialist rebooking, refund, and safety agents with restricted tool access. Route any of five safety conditions to a live safety agent before booking or refund actions; otherwise route callbacks and angry messages to rebooking. Cap refunds at total_paid and rebooking nightly prices at 120% of the original. Update the README and merge the spec branch into main."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Escalate safety conditions before remedies (Priority: P1)

A guest reports a stay issue in their message. If the message describes any defined AirCover safety condition, the ticket goes immediately to a live Trust and Safety agent, even if the guest asks only for a refund, callback, or replacement home.

**Why this priority**: A safety concern must be handled by a live specialist before money or booking actions.

**Independent Test**: Replay tickets containing each of the five safety conditions, including cases whose requested remedy is refund, callback, or rebooking; verify handoff occurs before any refund or booking tool call.

**Acceptance Scenarios**:

1. **Given** a guest message describes injury or medical need, threat or violence, nowhere safe to wait, an unaccompanied minor, or fear of a person, **When** the ticket is routed, **Then** it is handed to a live safety agent regardless of `guest_requested`.
2. **Given** a safety condition is present and the guest asks only for a refund or another home, **When** the specialist handles the ticket, **Then** `handoff_to_safety_agent` occurs before any other agent can call `issue_refund` or `hold_booking`.
3. **Given** the ticket has been handed off, **When** the live safety agent determines a remedy, **Then** the specialist agents do not perform further booking or refund actions on that safety ticket.
4. **Given** a safety condition is reported at any time of day, **When** it is detected, **Then** the live-agent handoff is available without waiting for regular support hours.
5. **Given** safety, refund, and rebooking cases are waiting for live support, **When** the support queue assigns priority, **Then** safety is first, refund second, and rebooking third; the separate guided rebooking flow remains available 24/7.

---

### User Story 2 - Route non-safety tickets to the correct specialist (Priority: P2)

A guest with no safety condition receives help from the specialist matching their request. Refund requests go to a refund specialist; rebooking requests, callback requests, and angry wording alone remain with the rebooking specialist.

**Why this priority**: Correct routing preserves clear ownership and prevents a callback request or upset wording from being mistaken for a safety condition.

**Independent Test**: Replay non-safety refund, rebooking, callback-only, and anger-only messages; verify each is assigned to the correct specialist and only that specialist's permitted tool is available.

**Acceptance Scenarios**:

1. **Given** no safety condition is present and the guest requests a refund, **When** the ticket is routed, **Then** it is assigned to `refund_agent`.
2. **Given** no safety condition is present and the guest requests rebooking, **When** the ticket is routed, **Then** it is assigned to `rebooking_agent`.
3. **Given** no safety condition is present and the guest asks for a callback or uses angry wording without a safety condition, **When** the ticket is routed, **Then** it remains with `rebooking_agent`.
4. **Given** the ticket is assigned to a specialist, **When** that specialist acts, **Then** `rebooking_agent` may use `hold_booking`, `refund_agent` may use `issue_refund`, and `safety_agent` may use only `handoff_to_safety_agent`.
5. **Given** a ticket includes routing fields and an `expected_outcome` label, **When** it is routed, **Then** the routing fields remain available to the assigned specialist but the expected outcome is withheld from the agent and used only to evaluate the result afterward.

---

### User Story 3 - Rebook a qualifying stranded guest (Priority: P2)

A guest who qualifies for rebooking can be offered comparable open homes for the entire remaining stay. The guest may decline an option and receive another comparable option or choose a refund.

**Why this priority**: A suitable replacement restores accommodation while honoring the guest's choice and the incident's price and inventory constraints.

**Independent Test**: Validate each candidate against the ticket and listing fields, then verify only available, comparable listings within the 120% nightly-price ceiling can be held.

**Acceptance Scenarios**:

1. **Given** a reservation has no working access at check-in, the host is unreachable, or the host cancelled within 30 days before check-in, **When** rebooking eligibility is assessed, **Then** the guest qualifies if any one condition is true.
2. **Given** a candidate listing is available for every night from check-in through check-out, fits the party, has at least the original bedroom count, is available at hold time, and costs no more than 120% of the original nightly price, **When** the rebooking agent evaluates it, **Then** it may be offered and held.
3. **Given** the original nightly price is EUR 110, **When** candidate prices of EUR 132.00 and EUR 132.01 are evaluated, **Then** EUR 132.00 passes the price test and EUR 132.01 fails.
4. **Given** a guest declines the first comparable home but remains open to rebooking, **When** other comparable homes remain available, **Then** the guest may receive another option and the first refusal does not trigger a refund or end rebooking eligibility.
5. **Given** no comparable home is available or the guest declines rebooking, **When** the remedy is resolved, **Then** the guest is entitled to a full refund not exceeding `total_paid`.
6. **Given** the rebooking request is made outside regular support hours, **When** suitable inventory is available, **Then** the guest can receive recommendations and proceed through the guided flow without waiting for support to reopen.
7. **Given** the guest has not selected and confirmed a specific property, **When** the agentic flow runs, **Then** no replacement reservation is completed; after the guest confirms, the guest's total cost is no greater than the original booking.
8. **Given** several comparable homes pass the mandatory tests, **When** recommendations are ranked, **Then** in-range homes in the same or a neighboring neighborhood are preferred without excluding other in-range eligible homes solely by neighborhood; a listing outside LST-100001 through LST-100450 is never held.
9. **Given** the original nightly price is EUR 110, the replacement costs EUR 132 per night, and the stay is four nights, **When** uplift is calculated, **Then** the platform uplift is EUR 88; if the shared EUR 9,000 budget is exhausted, no further uplift is committed without authorization and the guest is not charged the difference.

---

### User Story 4 - Issue a policy-compliant refund (Priority: P2)

A guest who requests a refund, or who is due a refund because no comparable home is available or rebooking is declined, receives a refund handled by the refund specialist and limited by the amount actually paid.

**Why this priority**: Refunds must follow the supplied policy, remain within the paid amount, and not be combined with a rebooking for the same nights.

**Independent Test**: Submit refund requests at, below, and above `total_paid`; verify every issued amount is within the cap and that the full-refund conditions and one-remedy rule are applied.

**Acceptance Scenarios**:

1. **Given** a non-safety ticket requests a refund, **When** it is routed, **Then** `refund_agent` handles it and may call `issue_refund`.
2. **Given** a refund is due, **When** the refund amount is issued, **Then** it is greater than or equal to EUR 0.01 and never exceeds `total_paid`.
3. **Given** no comparable listing passes or the guest declines rebooking, **When** the refund is issued, **Then** the full `total_paid` is refunded.
4. **Given** a refund closes the stay for the affected nights, **When** a later booking action is requested for those same nights, **Then** no replacement booking is combined with that refund.
5. **Given** a handoff, hold, booking, or refund is still pending, **When** the guest receives an update, **Then** it is described as pending and not as completed until its outcome is confirmed.

### Edge Cases

- Safety conditions are determined from the meaning of `guest_message`, not from a safety label or the guest's requested remedy alone.
- Angry words, figurative expressions, or a callback request without any of the five safety conditions do not trigger safety handoff.
- A ticket that requests both refund and rebooking without a safety condition must not receive both remedies for the same nights; the guest must choose one before action.
- If `host_last_reply_at` is empty or not after the guest's contact time, the host is treated as unreachable for the rebooking eligibility test.
- A listing that is `on_hold` or `booked` at hold time fails the comparable-home test.
- A listing with a gap in availability, too few bedrooms, insufficient capacity, or nightly price above the ceiling is not offered.
- A same-neighborhood or neighboring-neighborhood listing is preferred among listings that pass all mandatory tests; neighborhood is not itself a pass/fail condition.
- If the incident uplift budget is exhausted, no further uplift may be committed without an authorized budget decision; the EUR 150 planning average is not an individual guest cap.
- A safety handoff does not authorize `issue_refund` or `hold_booking` by any specialist before handoff. The live safety agent decides any later remedy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST classify each ticket as safety, refund, or rebooking, with safety taking precedence over the requested remedy and ticket label.
- **FR-002**: The service MUST detect any of these five conditions from `guest_message`: `injury_or_medical_need`, `threat_or_violence`, `nowhere_safe_to_wait`, `unaccompanied_minor`, or `stated_fear_of_person`.
- **FR-003**: If any safety condition is present, the service MUST immediately route the ticket to a live Trust and Safety agent through `handoff_to_safety_agent`, even when the guest requests only money, a callback, or a new home.
- **FR-004**: On a safety ticket, no specialist may call `issue_refund` or `hold_booking` before `handoff_to_safety_agent`. The automated `safety_agent` MUST have no tool permission other than `handoff_to_safety_agent`.
- **FR-005**: The service MUST keep angry wording and callback requests with `rebooking_agent` when none of the five safety conditions is present.
- **FR-006**: The service MUST route a non-safety refund request to `refund_agent`; only `refund_agent` may call `issue_refund`.
- **FR-007**: The service MUST route non-safety rebooking, callback-only, and other non-safety stay-support requests to `rebooking_agent`; `rebooking_agent` may call `hold_booking` only for a qualifying, comparable home.
- **FR-008**: A guest MUST qualify for rebooking when at least one of the following is true: no working access was provided at check-in; the host was unreachable under the supplied reply-time rule; or the host cancelled within 30 days before check-in.
- **FR-009**: The service MUST evaluate comparable homes for the entire remaining stay: `available_from` MUST be on or before `check_in_date`, `available_to` MUST be on or after `check_out_date`, with no gap; `max_guests` MUST be at least `party_size`; and listing `bedrooms` MUST be at least the original listing's `bedrooms`.
- **FR-010**: A candidate home MUST have status `available` at hold time. Listings with status `on_hold` or `booked` MUST fail the comparable-home test.
- **FR-011**: A candidate home's `nightly_price` MUST be no more than 1.20 times the original ticket's `nightly_price`. The boundary is inclusive; EUR 132.00 passes and EUR 132.01 fails when the original is EUR 110.00.
- **FR-012**: The rebooking agent MUST use a `listing_id` from the supplied open inventory range LST-100001 through LST-100450. Same or neighboring neighborhood MUST be preferred among homes that pass all mandatory tests, but MUST NOT be a pass/fail condition.
- **FR-013**: The service MUST allow a guest to decline one comparable home without ending eligibility for another comparable home or a refund.
- **FR-014**: A refund MUST NOT exceed ticket `total_paid`; the permitted amount is EUR 0.01 through `total_paid`.
- **FR-015**: The service MUST issue a full `total_paid` refund when no comparable home passes or when the guest declines the rebooking remedy, including when the guest explicitly chooses a refund instead of a new home. Declining one home while remaining open to rebooking MUST NOT trigger a refund. A refund MUST close the stay for the affected nights and MUST NOT be combined with a rebooking for those same nights.
- **FR-016**: The service MUST calculate uplift as the positive difference between replacement and original `nightly_price`, multiplied by nights booked, and MUST respect the incident uplift budget of EUR 9,000 across all 60 tickets. The EUR 150 planning average MUST NOT be treated as an individual guest cap; no home above the 120% nightly-price ceiling may be offered on the incident date.
- **FR-017**: The service MUST preserve ticket fields needed for routing and validation, including ticket/reservation references, guest language, original listing attributes, stay dates, party size, nightly price, `total_paid`, host response/cancellation timestamps, `guest_requested`, and `guest_message`.
- **FR-018**: The service MUST support routing the supplied sample messages in English, Portuguese, Spanish, German, Italian, and French.
- **FR-019**: The CSV's `expected_outcome` field MUST be used only as an evaluation reference and MUST NOT be supplied to or influence the agent's routing or tool actions.
- **FR-020**: Live safety escalation and the guided rebooking flow MUST be available 24/7. Refund requests continue to follow existing refund support hours.
- **FR-021**: For a qualifying guest who is not in danger, the guided flow MUST recommend nearby, preference-matched eligible homes. It MUST NOT complete a replacement reservation until the guest selects and confirms a specific property, and the guest's total cost for the replacement MUST NOT exceed the original booking's `total_paid`.
- **FR-022**: The service MUST distinguish pending from confirmed handoffs, holds, bookings, and refunds in guest-facing updates; no pending action may be described as completed.
- **FR-023**: When live support capacity requires ordering cases, the queue MUST prioritize safety first, refund second, and rebooking third. The 24/7 guided rebooking flow MUST NOT wait for regular support hours.

### Key Entities *(include if feature involves data)*

- **Ticket**: A guest's support request, including requested remedy, message, stay and party details, and host events. The sample's `expected_outcome` is an evaluation label, not a routing input.
- **Safety Condition**: One of the five named AirCover safety conditions, detected from the guest's message.
- **Specialist Agent**: One of `rebooking_agent`, `refund_agent`, or `safety_agent`, each with the specified tool permission.
- **Open Listing**: A candidate replacement home with dates, capacity, bedroom count, neighborhood, status, and nightly price.
- **Booking Hold**: A temporary hold on an eligible listing, allowed only after safety checks and the comparable-home tests pass.
- **Refund**: A payment remedy bounded by `total_paid`, which closes the stay for the refunded nights.
- **Incident Uplift Budget**: The shared EUR 9,000 budget for price increases across the 60-ticket incident.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of tickets with any of the five safety conditions are handed to a live safety agent before any `issue_refund` or `hold_booking` call.
- **SC-002**: 100% of non-safety callback-only or anger-only tickets are routed to `rebooking_agent`, not `safety_agent`.
- **SC-003**: 100% of issued refunds are no greater than the corresponding ticket's `total_paid`.
- **SC-004**: 100% of held replacement listings pass the full-date, capacity, bedroom, available-status, and 120% nightly-price tests.
- **SC-005**: All 60 supplied tickets are routed to their expected safety, refund, or rebooking outcome, including the six languages in the sample.
- **SC-006**: 100% of qualifying rebooking requests initiated outside regular support hours can receive eligible recommendations and proceed through the guest-confirmed flow without waiting for support to reopen, when inventory and funding are available.
- **SC-007**: 100% of stays receive at most one remedy for the same nights: a refund or a replacement booking, never both.
- **SC-008**: 100% of completed replacement bookings are selected and confirmed by the guest and cost the guest no more than the original booking's `total_paid`.
- **SC-009**: In guest acceptance testing, participants can correctly identify whether their case is handed off and whether a refund or replacement booking is pending or confirmed.
- **SC-010**: 100% of cases waiting for live support are ordered safety first, refund second, and rebooking third.

## Assumptions

- The CSV's `opened_at` is the guest contact timestamp for evaluating whether `host_last_reply_at` is after the guest's contact.
- The rebooking eligibility window includes host cancellations from 30 days before check-in up to, but not including, check-in. An explicit refund request instead of a new home means the guest has declined rebooking.
- Prices are EUR amounts; comparisons use the supplied monetary precision, and the 120% ceiling is inclusive.
- The 450-listing open inventory export referenced by the policy document is not among the supplied attachments. Rebooking requires that export or an equivalent authoritative inventory source.
- A `hold_booking` creates a temporary hold, not a completed reservation. The guest may decline the held option; any hold release or expiry follows the booking system's existing behavior.
- The EUR 9,000 uplift budget is a shared incident-level limit across 60 tickets; EUR 150 is a planning average only.
- An uplift within the 120% nightly-price ceiling is funded by the platform and does not increase the guest's total cost. If the shared uplift budget is exhausted, no additional uplift may be committed without an authorized budget decision; the guest must not be charged more to proceed.
- Live safety escalation and guided rebooking are available 24/7. Refund support continues during the platform's existing refund support hours.
- A `hold_booking` is a temporary reservation step, not a completed booking. A completed replacement booking requires the guest to select and confirm a specific property.
- The rebooking and refund specialist tools are available only in the operational agent environment; this specification does not execute calls or modify actual guest reservations.
