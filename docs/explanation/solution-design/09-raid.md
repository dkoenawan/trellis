# 9. RAID

Risks, assumptions, issues and dependencies. Decisions are in [08-decisions.md](08-decisions.md).

## Risks

What could go wrong.

- A borrowed skill changes and its output no longer fits the standard.
- A passing check is taken to mean the docs are good. It tests their shape, not their truth (D12).
- Claude Projects are in beta, so what Trellis relies on can change (C3).
- Claude loads the opinions for a type and still does not follow them. A design has a separate review, a build has none yet, and checks are not built.
- A design page made in one thread may not be open to update from another, so its link can change.

## Assumptions

What the design takes as true, and has not tested.

- Plugin hooks run in a Claude Project's cloud sessions. T6 depends on this if it is built as a hook.
- Borrowed skills work as they come, with their output folded in afterwards.
- The opinions for an agent harness, which rest on Trellis alone, suit the next harness.

## Issues

What is wrong or undecided now.

- Only Trellis runs the check (T5) so far, so other projects can drift.
- The guards are missing until T6 is carried over, so merges and privacy rely on the rule alone.
- On a private repository without a paid plan, a failed check does not stop a merge (C4).
- Cloud threads cannot reach the board, so from one a card moves only when the maintainer's machine can be reached (D48).
- Nothing starts Claude when a card moves, so work starts by hand (D19).
- Nothing moves a card past Design until there are build and deploy skills.
- The way to review is not written down yet, and [good code](../../reference/good-code.md) is only part agreed.
- Where the parked weekly page (F2.5) would live is undecided. It cannot be public.
- Nothing builds from a brief yet, so only the design skill reads its approval lines.
- Open for F2: the pull request as gate 2, deploy on merge, real use before review, parallel features, and when a knowledge vault, agent harness or N-tier app is outgrown.
- Setting up the environment (F4) and closing a project (F5) are named but not designed.
- Whether Trellis should hold work back when usage runs low is undecided (C2).

## Dependencies

What Trellis needs from others.

- Claude Code, Claude Projects and the Claude models, to do, run and remember the work (T1, T8, T9).
- The maintainers of the borrowed skills (T2).
- GitHub, to hold issues, pull requests and boards (T3).
- `gh` on the maintainer's machine, signed in with the `project` scope, for board work (T3).
