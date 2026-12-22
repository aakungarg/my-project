<!--
Sync Impact Report
- Version change: none -> 1.0.0
- Modified principles: none
- Added sections: Core Principles; Additional Constraints; Development Workflow; Governance
- Removed sections: none
- Follow-up TODOs: Set RATIFICATION_DATE to the actual original adoption date.
-->
# my-project Constitution

## Core Principles

### I. Keep the Solution Simple

The project MUST prefer the smallest change that fully solves the requirement. Each change
MUST avoid unnecessary abstractions, dependencies, configuration, and speculative features.
The rationale is that simpler implementations are easier to understand, review, test, and
maintain.

### II. Write Tests

Every behavior change MUST include focused automated tests before it is considered complete.
Tests MUST cover the new behavior and relevant failure or boundary cases, use the project's
existing test tooling, and remain maintainable rather than duplicating implementation details.

### III. Verify the Outcome

Implementation work MUST be validated with the smallest test or check that covers the changed
behavior. Failures and unresolved validation gaps MUST be reported explicitly; success MUST
not be inferred from compilation, formatting, or a passing test suite alone.

## Additional Constraints

- Changes MUST remain consistent with existing project conventions and structure.
- Dependencies MUST be added only when they provide a clear, reusable benefit.
- Documentation directly affected by a behavior or interface change MUST be kept accurate.

## Development Workflow

- Work MUST follow a small, reviewable sequence: understand the requirement, implement the
  smallest complete change, add focused tests, and run the relevant validation.
- Pull requests and reviews MUST verify compliance with the principles and report any justified
  exceptions.
- Complexity MUST be justified in the change itself when a simpler alternative is not adequate.

## Governance

This constitution supersedes non-binding project practices. Amendments require a documented
proposal, review and approval, and an update to this document and its version.

Semantic versioning applies to constitution changes: MAJOR for incompatible governance or
principle changes, MINOR for new or materially expanded principles or sections, and PATCH for
clarifications or non-semantic refinements. Compliance is reviewed for every change, and
repeated or unresolved non-compliance MUST be addressed before future work expands scope.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): Set the original adoption date |
**Last Amended**: 2026-12-22
