# Research: Rescue Crew Team

**Date**: 2026-12-23
**Scope**: Product and integration decisions that can be made without a target codebase.

## Decisions

### Keep the design platform-agnostic and reuse host capabilities

- **Decision**: Model Rescue Crew as an extension to existing chat, support-case, inventory,
  reservation, and refund capabilities. Do not prescribe a language, framework, database,
  service split, or wire protocol.
- **Rationale**: The user selected a technology-agnostic plan, and the workspace contains no
  application source or manifests. The project constitution favors the smallest adequate change.
- **Alternatives considered**: Propose a greenfield web stack or a separate Rescue Crew service.
  Both would invent project context and add unverified integration boundaries.

### Separate live-agent priority from 24/7 guided rebooking availability

- **Decision**: Keep danger cases at the head of the 24/7 human-agent queue. Make the guided
  rebooking flow available at all hours so a guest can search, select, and confirm a suitable
  property without waiting for regular support hours. Refund review follows existing hours.
- **Rationale**: This preserves the spec's priority order while avoiding a human-agent queue
  blocking a guest-confirmed booking flow.
- **Alternatives considered**: Require a live agent for every rebooking, or move all rebooking
  cases ahead of refund requests in the human-agent queue. Neither is required by the spec.

### Treat guest history as isolated support context

- **Decision**: Authorized agents handling the current case may view the broader history selected
  in the spec, but the history is read-only context and cannot affect safety classification,
  queue order, or refund/rebooking eligibility.
- **Rationale**: This implements the user's clarification and keeps current safety and remedy
  rules independent from unrelated past account activity. Apply the host platform's access,
  retention, and privacy controls before exposing this information.
- **Alternatives considered**: Use complaint counts or account behavior to change priority or
  eligibility. This conflicts with the explicit spec.
- **Reference**: [NIST Privacy Framework](https://www.nist.gov/privacy-framework), a voluntary
  framework for identifying and managing privacy risks. It is guidance, not a jurisdictional
  legal determination.

### Require a confirmed guest choice and an explicit price ceiling

- **Decision**: Present nearby, preference-matched options; do not reserve one until the guest
  selects and confirms it. Compare the total amount payable by the guest for the replacement
  against the original booking amount; any eligible difference is platform-funded.
- **Rationale**: The guest must control the specific reservation, and the no-additional-cost
  promise must be verified before booking. Include mandatory taxes and fees in the guest-facing
  total; exact handling of remaining-night values and policy eligibility must align with the host
  platform's reservation/refund rules.
- **Alternatives considered**: Book a system-selected property without guest confirmation, or
  let the guest pay any amount above the original booking. Both conflict with the spec.

## Policy and Approval Risk

Airbnb's public [Rebooking and refund policy for homes](https://www.airbnb.com/help/article/2868)
(effective February 6, 2025; accessed December 23, 2026) says a guest may receive help finding a
similar place at comparable pricing, depending on availability. It also says Airbnb may, but is
not obligated to, pay or contribute to the cost of new accommodations. The Rescue Crew spec is a
stronger product promise: the platform must cover an eligible replacement's price difference.
Treat this as a deliberate proposed policy change requiring product, finance, and legal approval
before launch; do not silently weaken the requirement during implementation.

## Deferred Integration Decisions

- Identify the target repository, application owners, runtime, test runner, and deployment model.
- Confirm authoritative sources for reservation value, remaining stay dates, taxes/fees, listing
  availability, and booking confirmation.
- Define platform eligibility and funding rules for price differences and refund alternatives.
- Confirm how the existing 24/7 live-agent queue is staffed and how rebooking escalates when
  no suitable property is available.
- Validate access, audit, retention, and regional privacy requirements for the broad history
  view selected in the spec.
- Define a measurable geographic meaning for “nearby” and how guest preferences rank options.

No external API or schema is selected in this phase because the host platform and its interfaces
are not available in the workspace.
