# Data Model: Rescue Crew Team

This is a logical model, not a database schema. Prefer references to the host platform's
authoritative records over copying guest, reservation, chat, or listing data.

## Entities

### Support Case

Represents a guest's current stay-related issue.

- **case reference**: Stable identifier in the host support system.
- **guest reference**: Link to the guest account that opened the case.
- **reservation reference**: Active or imminent stay related to the issue.
- **current safety status**: Danger, unclear/awaiting guest confirmation, or not in danger.
- **issue category**: Safety, refund, rebooking, or other stay issue.
- **priority category**: Current safety and remedy-based handling order; must not use account
  history as an input.
- **case state**: Open, safety clarification needed, assigned, awaiting guest, awaiting remedy
  processing, or resolved.
- **timestamps**: Opened, last updated, and resolved times as supported by the host system.

**Relationships**: A guest and reservation may be associated with multiple cases over time.
A case has one or more chat messages and may contain more than one remedy request, while only
the guest-confirmed remedy is allowed to create a replacement booking.

### Guest Remedy Request

Records the guest's current request and the status of its handling.

- **request reference** and **case reference**.
- **remedy type**: Urgent help, refund review, or rebooking.
- **request state**: Submitted, awaiting information, in review, awaiting guest selection,
  confirmed, unavailable, or completed.
- **guest preferences**: Rebooking constraints supplied by the guest, such as location,
  accessibility needs, capacity, and other stated preferences.
- **refund status**: Not assessed, pending review, eligible, ineligible, or completed, according
  to the host platform's refund rules.
- **guest confirmation**: Selected alternative and confirmation time before a reservation is
  changed.

**Validation**: A rebooking request cannot change a reservation until the guest selects and
confirms a current option. A pending refund or booking must never be shown as completed.

### Stay Alternative

Represents an available replacement property presented to the guest.

- **listing reference** and **availability window** for the relevant remaining stay.
- **preference match** and **distance/location** information used to order recommendations.
- **total guest payable** for the same stay period, including mandatory taxes and fees.
- **platform-funded difference**, when an eligible option costs more than the original booking.
- **quote/availability expiry** from the host inventory or booking system.

**Validation**: The guest must pay no more than the original booking amount for an eligible
replacement. If availability or the price changes before confirmation, the option must be
refreshed and presented again; no silent substitution is allowed.

### Reservation Change

Represents a confirmed replacement booking linked to the original stay.

- **original reservation reference** and **replacement reservation reference**.
- **selected alternative reference**.
- **guest confirmation** and booking status.
- **original guest-payable amount**, **replacement guest-payable amount**, and platform-funded
  difference, as recorded by authoritative booking/payment systems.

**Validation**: The replacement guest-payable amount must not exceed the original amount. The
platform funding amount must cover any eligible difference before confirmation succeeds.

### Issue History Context

References broader account and platform activity made available to an authorized agent handling
the current case.

- **guest reference** and source record references.
- **accessing agent/case association** under the host's authorization controls.
- **read-only context**; it is not an input to priority classification or remedy eligibility.

Avoid duplicating or retaining a second copy of this history unless the host platform's approved
data policy requires it.

## Relationships and Flow

```text
Guest ──< Support Case ──< Guest Remedy Request
  │             │                    │
  │             ├── Chat history     ├──< Stay Alternative
  │             │                    │          │
  └── Issue History Context          └── Reservation Change
                                          (after guest confirmation)
```

## Case and Remedy Lifecycle

1. A support case is opened from chat and assessed for current safety.
2. Unclear safety status requests guest confirmation and preserves a path to urgent human help.
3. Danger cases enter the highest-priority live-agent path, available 24/7.
4. Non-danger refund requests enter the host's existing refund review hours.
5. Non-danger rebooking requests enter the guided flow at any time. The guest reviews
   alternatives, selects one, and confirms before the reservation is changed.
6. If no suitable alternative is available, the flow reports the limitation and offers refund
   review or agent escalation; it does not create an unsuitable or higher-cost guest booking.
7. Case and remedy states resolve only when the host platform confirms the relevant outcome.

## Priority Invariants

- Current danger always outranks every other case, regardless of account history or requested
  remedy.
- Non-danger refund requests outrank non-danger stranded rebooking requests in human-agent
  attention.
- The guided rebooking flow is available 24/7 and is not blocked by that human-agent queue.
- Prior account/platform history is visible only to authorized agents handling the case and
  cannot change queue order, safety status, or remedy eligibility.
