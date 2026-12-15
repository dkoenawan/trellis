# Controller: two run modes

> Origin: #111

The controller works one labelled issue at a time and leaves a PR for the maintainer. Work runs in one of two modes, which differ only in who starts and steers it.

```mermaid
flowchart LR
  S[schedule] --> A[auto: run.sh] --> C[claim]
  O[operator] --> M[manual: manual.sh] --> C
  C --> W[brief, pstack, close, PR] --> L[runs.jsonl] --> B[weekly brief]
```

| | Auto | Manual |
|---|---|---|
| Started by | the schedule | the operator, `/trellis:controller manual <n>` |
| Issue | the oldest ready one | the one named |
| Steering | issue text and repo guidance | the operator, live |
| Counts toward `runs_per_day` | yes | no |
| Counts in the weekly brief | yes | yes, marked manual |

Use auto when the issue says enough to be worked unattended, and manual when you want to steer. Work started with pstack alone is neither claimed nor logged.

A claim keeps the two modes off the same issue, and off the same checkout: the controller skips a repo whose checkout sits on a claimed issue's branch.

Details: [runs and claims](../../reference/controller/runs-and-claims.md) · [controller skill](../../../skills/controller/SKILL.md)
