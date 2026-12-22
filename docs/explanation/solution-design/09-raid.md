# 9. RAID

Risks, assumptions, issues and dependencies. Decisions are in [08-decisions.md](08-decisions.md).

## Risks

What could go wrong.

- A borrowed skill changes and its output no longer fits the standard.
- Claude Projects are in beta, so what Trellis relies on can change.

## Assumptions

What the design takes as true, and has not tested.

- Plugin hooks run in a Claude Project's cloud sessions. T6 may depend on it.
- Borrowed skills work as they come, with their output folded in afterwards.

## Issues

What is wrong or undecided now.

- Nothing enforces the standard until T5 exists, so projects can drift.
- The guards are missing until T6 is carried over, so merges and privacy rely on the rule alone.
- Whether Trellis should hold work back when usage runs low is undecided.

## Dependencies

What Trellis needs from others.

- Claude Projects, to run and remember work (T1).
- The maintainers of the borrowed skills (T2).
- GitHub, to hold issues and pull requests (T3).
