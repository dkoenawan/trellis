---
name: controller
description: Runs your projects forward, in two modes. Auto, on a schedule within your subscription's limits, picks the next ready issue (label trellis:ready), works it on a trellis/<n>-* branch with a problem brief alongside a pstack run, then runs close, opens the PR and logs the run. It follows the monthly cadence (weeks 1-3 the side projects, the last 7 days trellis itself). Manual is you leading a session on an issue you name, with the same claim, brief, close, PR and run log. Modes are status, plan, run, manual, install and uninstall. /trellis:controller [mode].
argument-hint: "[status | plan | run | manual <issue> [pstack mode] | install [--env-file F] | uninstall]"
---

# Controller

You set the vision and label what's ready. The controller does one task per slot and leaves a PR for you to review. Only you merge, and the merge guard enforces it.

## Two ways to run work

| | Auto | Manual |
|---|---|---|
| Who starts it | the controller, on schedule | you, in a session |
| What it works | the oldest ready issue | the issue you name |
| Steering | the issue text and the repo's guidance (anchor, ADRs, CLAUDE.md) | you, live |
| Claim, brief, `trellis/<n>-*` branch, close, PR, run log | yes | yes |

Use **auto** when the issue says enough to be worked unattended. Use **manual** when you want to steer: the problem is still open, there are choices only you can make, or you want it now.

Start manual work with `/trellis:controller manual <n>`, not with pstack directly. A run started with pstack alone isn't claimed, so the controller can pick the same issue, and it isn't logged.

A claim is the `trellis:in-progress` label plus a claim file in `~/.local/state/trellis/claims/`. Both modes set them, the controller skips claimed issues, and they're removed when the run ends. The claim file stops two runs on one machine taking the same issue. Across machines only the label protects, and two claims made in the same moment can both succeed.

Scripts run through `${CLAUDE_PLUGIN_ROOT}/skills/controller/scripts/`:

| Script | Does |
|---|---|
| `run.sh [--dry-run] [--force]` | One run: slot and daily-limit check, cadence, pick, claim, brief ∥ pstack, close, log, release |
| `manual.sh start <n> \| build <n> [mode] \| finish <n> [--failed] \| release <n>` | A manual run's claim, branch, pstack build session and log line. Run it inside the repo |
| `cadence.sh [YYYY-MM-DD]` | Prints `side` (weeks 1–3) or `compass` (last 7 days of the month) |
| `pick-task.sh <repo> <label>` | The oldest ready issue that isn't claimed and has no open `trellis/<n>-*` PR |
| `install-schedule.sh [--env-file F]` | One hourly crontab line. `run.sh` acts only in the configured local slots |
| `uninstall-schedule.sh` | Removes that line |

## Config

`~/.config/trellis/controller.json`, from [`templates/controller.json`](templates/controller.json):

| Key | Means |
|---|---|
| `timezone`, `slots` | Local times when a run may start, for example `["02:00"]`, while you sleep |
| `runs_per_day`, `max_minutes` | The usage budget for auto runs: how many a day, and a hard stop for each pstack run |
| `model` | The session model for all three steps (default `sonnet`). pstack's roles come from `pstack-models.md` (`/trellis:setup`) |
| `label` | The issue label that means "ready for Claude" (default `trellis:ready`) |
| `projects` | `[{repo, role: "side"}]`: side projects, rotated by day |
| `compass_repo` | Where the trellis week works: trellis, picking up the month's `trellis` findings once you've turned them into labelled issues |
| `brief_repo`, `brief_day` | Where and on which day (`mon`…`sun`) the weekly brief is published. The first slot that day publishes it, with no model call |

Runs are logged to `~/.local/state/trellis/runs.jsonl`, each with `mode` `auto` or `manual`. Auto runs keep their transcripts under `runs/`. The weekly brief reads this log.

## Modes

- **status** (default): show the config, whether the schedule is installed (`crontab -l | grep trellis:controller`), the last 5 log lines as a table, this week's cadence role, and the claimed issues in each configured repo (`gh issue list --label trellis:in-progress`).
- **plan:** `run.sh --dry-run`. Show what the next run would pick, and change nothing.
- **run:** ask once, then `run.sh --force`, which runs now regardless of the slot. It takes up to `max_minutes`.
- **manual `<n>` [pstack mode]:** you lead the run. See below.
- **install:** if the config is missing, write it with the user (repos, slot, time zone, budget), then `install-schedule.sh`. Suggest `--env-file` when the machine signs in with a stored token.
- **uninstall:** `uninstall-schedule.sh`.

## Manual run

Run these from the repo the issue belongs to. The config must exist.

1. `manual.sh start <n>`. It claims the issue and switches to its branch, and prints the title, branch and trail path. If it refuses, stop and say why.
2. Run `/trellis:problem-statement #<n>` for the brief.
3. `manual.sh build <n> [pstack mode]` (`poteto-mode` unless the operator named another). pstack modes start only from a typed command, so you can't invoke one with the Skill tool; this runs it on the claimed branch as its own claude session, under the same run rule as an auto run (branch only, decision trail at the printed path, stop at verified, push and open the PR). It can take up to `max_minutes`; tell the operator it has started. If the operator wants to steer the build themselves instead, they type the mode in this session, for example `/pstack:poteto-mode #<n>`.
4. When they say the work is done: push the branch and open a PR whose body ends with `Closes #<n>`. Check for one first, because pstack may have opened it. Then run `/trellis:close <branch>`, which adds the drill-down to that PR and pushes.
5. `manual.sh finish <n>`. It logs the run and releases the claim.

If `start` refuses because another claimed issue holds the checkout, finish or release that run, or work in another git worktree.

If the work ends without a PR, run `manual.sh finish <n> --failed`, which logs a failed run. To drop the claim and log nothing, run `manual.sh release <n>`. A session that stops midway keeps the claim, and `manual <n>` resumes it.

`finish` counts the whole run's output tokens: what the claiming and finishing sessions wrote since the claim, plus every `build` session's transcript. Minutes are claim to finish.

## Safety

- Every claude call loads trellis, so the merge guard blocks `gh pr merge` and pushes to the default branch.
- pstack runs under [`reference/run-rule.md`](reference/run-rule.md): branch only, stop at verified, post nothing outside the branch and its PR.
- Tools are `acceptEdits` with Bash allowed, which the build and tests need. Point it only at repositories you trust it to run code in.
- A run that can't start cleanly logs `skipped` and touches nothing: a dirty working tree, a checkout sitting on a claimed issue's branch (a manual run is open there), no ready issue (`idle`), or the daily limit already reached.
- A killed auto run can leave its claim behind. Clear any stale claim with `manual.sh release <n>`, not by removing the label, which would leave the claim file and keep the controller off the issue.
