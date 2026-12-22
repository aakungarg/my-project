# Quickstart: Rescue Crew Validation

This guide defines validation scenarios for implementation in the host product. It is not
currently runnable: this workspace contains the specification but no application code,
dependencies, environments, or test commands.

## Prerequisites

After selecting the target repository:

- Follow its setup documentation and existing test conventions.
- Use an authorized non-production environment connected to test support, property inventory,
  reservation, and refund systems.
- Prepare test accounts and stays for danger, unclear safety, refund, and rebooking scenarios.
- Use representative options with known guest-payable totals, including fees and taxes.
- Confirm test agents and the intended access policy for account-history context.

Do not use real guest data or create real bookings while validating these flows.

## Setup and Test Commands

No commands are specified because no target codebase or test runner has been selected. Populate
this section from that repository's README and manifests before implementation validation; do
not infer commands from this documentation-only workspace.

## Validation Scenarios

1. **Danger at any hour**: Submit a case explicitly indicating immediate danger outside regular
   support hours. Verify it reaches the top-priority live-agent path and the guest receives
   appropriate emergency-services guidance.
2. **Unclear safety**: Submit ambiguous chat content. Verify a direct safety question appears,
   urgent human help remains accessible, and the case is not silently downgraded.
3. **Rebooking after hours**: Submit a non-danger stranded case outside regular support hours.
   Verify nearby, preference-matched, price-compatible recommendations appear without waiting
   for agent availability; the guest must choose and confirm a property.
4. **No added guest cost**: Select an eligible option whose total cost exceeds the original
   booking. Verify the platform covers the difference and the guest-facing total does not
   exceed the original guest-payable amount.
5. **Stale or unavailable option**: Make a recommendation unavailable or change its price
   before confirmation. Verify no reservation is silently substituted or booked at a higher
   guest cost, and the guest sees updated choices or a clear fallback.
6. **Refund outside support hours**: Submit a non-danger refund request outside existing
   support hours. Verify the request status and when support resumes are shown; no false
   eligibility or payment confirmation appears.
7. **History isolation**: Open a current case as its authorized handling agent. Verify history
   is visible only as context and changing that history does not change safety classification,
   queue order, or remedy eligibility.
8. **Queue invariants**: Submit danger, refund, rebooking, and ordinary cases together. Verify
   human-agent attention follows the spec's priority order while guided rebooking remains
   available independently.

## Expected Result

All scenarios satisfy the behavioral contracts in [contracts/rescue-crew-flows.md](./contracts/rescue-crew-flows.md)
and the logical entities and invariants in [data-model.md](./data-model.md).
