# my-project

A Python project starter and specification repository for stranded guest support.

The installable package is `my_project`, located in `src/my_project/`. The project has no
runtime dependencies. Install it in editable mode with:

```bash
python -m pip install -e .
```

## Stranded Guest Ticket Rules

Tickets are routed to one of three specialists:

| Specialist | Responsibility | Permitted action |
|---|---|---|
| `rebooking_agent` | Find and hold a comparable replacement home | `hold_booking` |
| `refund_agent` | Issue an eligible refund | `issue_refund` |
| `safety_agent` | Escalate safety concerns to a live Trust and Safety agent | `handoff_to_safety_agent` only |

When live support must prioritize a queue, safety cases come first, refunds second, and
rebooking third. The guided rebooking flow remains available 24/7 and does not wait for regular
support hours.

### Safety takes precedence

Any one of these conditions in the guest's message requires handoff to a live safety agent,
regardless of whether the guest asks for a refund, callback, or replacement home:

- Injury or medical need
- Threat or violence
- Nowhere safe to wait
- Unaccompanied minor
- Stated fear of a person

On a safety ticket, no specialist may call `issue_refund` or `hold_booking` before
`handoff_to_safety_agent`; after handoff, the live safety agent determines any remedy. Angry
wording or a callback request by itself is not a safety condition and stays with
`rebooking_agent`.

### Rebooking requirements

A guided rebooking flow is available 24/7. After safety triage, it recommends nearby homes
matching the guest's preferences. The guest must select and confirm a specific home before a
replacement reservation is completed. The guest's total cost must not exceed the original
booking's `total_paid`; the platform covers eligible uplift within the shared incident budget.

A guest qualifies if any one of these applies: no working access at check-in, the host is
unreachable (`host_last_reply_at` is empty or not after guest contact), or the host cancelled
within 30 days before check-in. A comparable home must cover every night from check-in through
check-out without gaps, fit the party, have at least the original bedroom count, be `available`
at hold time, and cost no more than 120% of the original nightly price. At EUR 110 original
nightly price, EUR 132.00 passes and EUR 132.01 does not. Neighborhood is a preference among
otherwise eligible homes, not a hard requirement. Only listings from LST-100001 to LST-100450
are in the supplied open-inventory range.

Guests may decline an offer without losing their right to another comparable option. A full
refund is due if no comparable home is available or the guest chooses to end rebooking; one
refund and one rebooking cannot both cover the same nights. Refund requests follow the
platform's existing support hours; safety escalation and guided rebooking are available 24/7.

### Refund and incident limits

Refunds range from EUR 0.01 through `total_paid`, never more. A full refund is due when no
comparable home is available or the guest declines rebooking, including when they explicitly
choose a refund instead of a new home. A refund closes the stay for those nights. Uplift is
the nightly price difference multiplied by nights booked. The incident's total uplift budget
is EUR 9,000 across 60 tickets; EUR 150 is a planning average, not a per-guest cap.

The sample and rules concern the 16 November 2026 Lisbon incident. The referenced 450-listing
inventory export was not included with the supplied attachments; actual recommendations require
that export or an equivalent authoritative listing inventory.

Guest updates must distinguish pending from confirmed handoffs, holds, bookings, and refunds.
Never describe a pending action as complete.

The rules are specified in
[the Stranded Guest Ticket Routing feature](specs/002-stranded-ticket-routing/spec.md). The
source ticket sample contains guest data and is not included in this repository.
