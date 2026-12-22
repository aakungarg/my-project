# Rescue Crew Flow Contracts

These are platform-neutral behavioral contracts, not HTTP endpoints or wire schemas. Map them
to the target platform's existing interfaces after the implementation repository is identified.

## Support Intake and Safety Triage

**Inputs**: Guest and reservation references, current support conversation, guest's direct
safety confirmation when needed, and requested remedy.

**Required behavior**:

- Assess current safety signals before ordinary support categorization.
- If immediate danger is indicated, create the highest-priority live-agent escalation at any
  hour.
- If safety is unclear, ask the guest directly and keep urgent human help available; do not
  silently downgrade or close the case.
- Do not use prior account history to determine safety status or queue rank.

**Outcome**: Current safety state, case priority, guest-visible next step, and live-agent
assignment state.

## Guided Rebooking Recommendations

**Inputs**: Confirmed non-danger status, original reservation and remaining stay, guest location
and preferences, and the original guest-payable amount.

**Required behavior**:

- Remain available 24/7 without waiting for regular refund-support hours.
- Return nearby available alternatives that satisfy the guest's stated preferences.
- Show a comparable price and the total amount the guest will pay, including mandatory taxes
  and fees.
- Ensure an eligible replacement does not cost the guest more than the original booking; the
  platform covers any applicable difference.
- Make availability and quote expiry clear to the guest.

**Outcome**: A set of options for the guest to review, or a clear unavailable result with refund
review/live-agent fallback information.

## Guest Selection and Reservation Confirmation

**Inputs**: A currently available recommended property and the guest's explicit selection and
confirmation.

**Required behavior**:

- Do not change or create a reservation based only on the rebooking request or recommendations.
- Recheck availability and guest-payable total immediately before booking.
- If either changes, do not silently substitute or charge more; present the updated option for
  guest confirmation or return to recommendations.
- Confirm the replacement only after the host booking system reports success.

**Outcome**: Confirmed replacement reservation and price breakdown, or a clear failure state
with no unconfirmed booking.

## Refund Review

**Inputs**: Guest's explicit refund request, current stay issue, and the host platform's refund
eligibility rules.

**Required behavior**:

- Follow existing support hours and authoritative platform policy.
- Communicate pending, eligible, ineligible, or completed status accurately.
- Never represent a pending decision or payment as complete.
- Keep refund review separate from rebooking; do not book a property when the guest chose only
  a refund.

## Agent History Context

**Inputs**: Current case and an authorized agent handling that case.

**Required behavior**:

- Permit the case-handling agent to view the broader guest account/platform history allowed by
  the spec and host privacy policy.
- Treat the view as context only; it cannot change queue order, safety classification, or
  refund/rebooking eligibility.
- Apply existing authorization, audit, retention, and regional privacy controls.

## Priority Ordering

For human-agent attention: current danger first, non-danger refund requests second,
non-danger stranded rebooking requests third, then other support issues. The 24/7 guided
rebooking flow operates independently of regular agent/refund support hours.
