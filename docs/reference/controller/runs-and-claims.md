# Runs and claims

> Origin: #111

## Claims

| Part | Where | Does |
|---|---|---|
| Claim file | `~/.local/state/trellis/claims/<repo-path>-<issue>.json` | Owns the claim. Created exclusively, so two runs on one machine can't both take an issue |
| Label | `trellis:in-progress` on the issue | Shows the claim. `pick-task.sh` skips labelled issues |

- An auto run releases its own claim when it exits. A killed run can leave it behind.
- A manual claim lasts until `manual.sh finish` or `release`. Repeating `start` resumes it.
- Across two machines only the label protects, and simultaneous claims can both succeed.
- Clear a stale claim with `manual.sh release <n>`. Removing only the label leaves the file, and the issue stays unclaimable.

## `manual.sh`

Run inside the target repo. The controller config must exist.

| Command | Does |
|---|---|
| `start <n>` | Claims the issue, switches to its `trellis/<n>-*` branch, prints title, branch and trail path. Refuses a closed or already claimed issue, a checkout held by another claimed issue, or a dirty tree when it needs to switch |
| `finish <n> [--failed]` | Logs the run and releases the claim. Without `--failed` it needs a PR from the branch that isn't closed unmerged |
| `release <n>` | Drops the claim and logs nothing |

## Run log

`~/.local/state/trellis/runs.jsonl`, one JSON object per line.

| Field | Notes |
|---|---|
| `mode` | `auto` or `manual`. A line without it is read as auto |
| `status` | `ran` or `failed` for both modes. The controller also writes `idle`, `skipped` and `brief` |
| `role` | `side` or `compass`. Auto takes it from the week's cadence, manual from the repo |
| `repo`, `issue`, `branch`, `pr` | `pr` is `none` when there isn't one |
| `output_tokens`, `minutes` | Manual: the whole run's tokens, meaning what the claiming and finishing sessions wrote since the claim (including unrelated work in them) plus each `manual.sh build` session's transcript. Minutes are claim to finish, idle time included |

## Weekly brief

Manual runs appear as "(n manual)" in the project table, as their share of the week's tokens and minutes, and in the run log's Mode column.
