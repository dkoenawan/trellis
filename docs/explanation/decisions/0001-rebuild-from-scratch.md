# 0001. Rebuild Trellis from scratch

Date: 2026-12-22. Status: Accepted.

## Context

The previous version was a Claude Code plugin with its own scheduler and run loop. It was unreliable in use, and it had grown around mechanics that Claude now provides.

## Decision

Start a new repository with a clean history. Agree the documentation first, then the architecture, then build.

## Alternatives

- **Slim the old code.** Rejected: it keeps the old shape.

## Consequences

Nothing carries over unless someone brings it across on purpose. The previous version is kept in a private archive.
