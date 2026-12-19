---
issue: #111
branch: trellis/111-two-run-modes-auto-scheduled
date: 2026-12-15
anchor: "a controller for scheduling, budget and cadence"
---

# Manual runs are invisible to the controller

**Need:** An issue the operator works by hand isn't claimed or logged, and gets a brief and close only if they remember. [issue]
**Who:** The operator running pstack on an issue in a session while the schedule is installed. The weekly brief's reader. [issue]
**Why now:** The controller can start the same issue in its next slot, and the brief's runs, usage and side vs trellis split leave manual work out. [issue] `pick-task.sh` skips only issues with an open `trellis/<n>-*` PR. [code: skills/controller/scripts/pick-task.sh:11]

```mermaid
flowchart LR
  subgraph Now
    a1[manual run] --> a2[no claim, no log] --> a3[controller can start it again]
  end
  subgraph After
    b1[manual run] --> b2[claim, brief, close, PR, log] --> b3[controller skips it, weekly brief shows it]
  end
```

**Success check:**
- With an issue claimed by a manual run and no PR yet, `run.sh --dry-run` does not pick it.
- A finished manual run is a `runs.jsonl` line with `"mode":"manual"`, the weekly brief marks it manual, and the controller skill says when to use each mode.

**Out of scope:** A second pipeline, or any change to how auto picks and steers its work beyond honouring claims. [issue]

**Assumptions:**
- ⚠ Manual runs start through the trellis entry point. A bare `/pstack:poteto-mode #66` stays unclaimed and unlogged unless a branch check covers it.
- Controller and operator share one machine and checkout, so `runs.jsonl` is one file. A claim visible only locally would miss work done elsewhere.
- Manual runs don't count against `runs_per_day`, but do count in the weekly brief's split and totals. Today any `ran`/`failed` line with a `role` counts toward the limit. [code: skills/controller/scripts/run.sh:81]
- An abandoned manual run must not hold its claim forever: the operator can release it.
