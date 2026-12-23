# 9. RAID

Risks, assumptions, issues and dependencies. Decisions are in [08-decisions.md](08-decisions.md).

## Risks

What could go wrong.

- A borrowed skill changes and its output no longer fits the standard.
- Claude Projects are in beta, so what Trellis relies on can change (C3).

## Assumptions

What the design takes as true, and has not tested.

- Plugin hooks run in a Claude Project's cloud sessions. T6 depends on this if it is built as a hook.
- Borrowed skills work as they come, with their output folded in afterwards.

## Issues

What is wrong or undecided now.

- Nothing enforces the standard until T5 exists, so projects can drift.
- The guards are missing until T6 is carried over, so merges and privacy rely on the rule alone.
- On a private repository without a paid plan, a failed check does not stop a merge (C4).
- How Trellis's skills (T8) and checks reach each project is undecided.
- The "One standard" principle promises one default stack and one way to review. The stack is only proposed, and the way to review is not written down yet.
- Where the weekly page (F2.5) lives is undecided. It covers private projects, so it cannot be public.
- Setting up the environment (F4) and closing a project (F5) are named but not designed.
- Whether Trellis should hold work back when usage runs low is undecided (C2).

## Dependencies

What Trellis needs from others.

- Claude Code, Claude Projects and the Claude models, to do, run and remember the work (T1, T8, T9).
- The maintainers of the borrowed skills (T2).
- GitHub, to hold issues and pull requests (T3).
