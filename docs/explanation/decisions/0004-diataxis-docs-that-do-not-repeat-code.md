# 0004. Docs follow Diátaxis and do not repeat the code

Date: 2026-12-22. Status: Accepted.

## Context

Without a fixed layout, docs collect anywhere, and pages that restate code go out of date.

## Decision

Every project uses the four Diátaxis folders. Docs hold purpose, capabilities, architecture, boundaries and decisions. Implementation detail stays in the code.

## Alternatives

- **Let each project choose.** Rejected: nothing could be checked or relied on.

## Consequences

Working records need a home outside `docs/`. A check is needed, or the layout will drift again.
