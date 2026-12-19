---
date: 2026-12-15
type: decision
title: A local claim file owns an issue claim; the GitHub label only shows it
pr: #130
issue: #111
---

# A local claim file owns an issue claim; the GitHub label only shows it

```mermaid
flowchart LR
  r[run] --> f{create claim file}
  f -->|new| l[add label, work] --> x[release both]
  f -->|exists| s[refuse or skip]
```

- Adding a label succeeds twice, so a label alone let an auto run work a manual claim and then remove it.
- Protection holds on one machine. Across machines, two claims made at the same moment can both succeed.
- Running the controller on a second machine needs a shared claim first. Clear stale claims with `manual.sh release <n>`, not by removing the label.

Evidence: skills/controller/scripts/lib.sh:10 · trail rows 2026-12-15T01:10:07Z and 01:10:08Z · PR #130
