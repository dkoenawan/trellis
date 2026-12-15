---
date: 2026-12-15
type: risk
title: Work started with pstack alone is still not claimed or logged
pr: #130
issue: #111
---

# Work started with pstack alone is still not claimed or logged

| How you start work on an issue | Claimed and logged |
|---|---|
| `/trellis:controller manual <n>` | yes |
| `/pstack:poteto-mode #<n>` | no |

- Only the trellis entry point records a manual run.
- The controller can start the same issue, and the weekly brief's side vs trellis split misses the work.
- Nothing yet: the README and controller skill say which to use. A branch check would be needed to enforce it.

Evidence: docs/briefs/2026-12-15-two-run-modes-auto-scheduled.md (⚠ assumption) · skills/controller/SKILL.md · PR #130
