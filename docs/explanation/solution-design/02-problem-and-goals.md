# 2. Problem, goals and constraints

A person with side projects has about an hour a week for them. Claude can do the work in between, but without a standard each project drifts. Docs end up anywhere, decisions are lost, and reviewing can take longer than the hour.

| | Goal | How to check it |
|---|---|---|
| **G1** | Every project answers what, why and how in the same place | Each onboarded project has the nine files |
| **G2** | A week's work can be reviewed in an hour | Deciding and reviewing together fit in the hour |
| **G3** | A choice made once is not argued again | Each lasting choice is a row in the decisions or a written rule |
| **G4** | Trellis can be put in place, or taken out, in one sitting | Setting up the environment and closing a project each take one sitting |

Trellis will not:

- be a hosted service
- support every stack or taste

What its principles rule out is in [principles and patterns](03-principles-and-patterns.md).

## Constraints

**The design cannot change these, and every capability works within them.** Later files name the constraint where it shapes something.

| | Constraint |
|---|---|
| **C1** | The maintainer has about an hour a week |
| **C2** | Work runs on a Claude subscription, so usage is limited |
| **C3** | Claude Projects are in beta, and their instructions are followed but not enforced |
| **C4** | GitHub's branch rules need a public repository or a paid plan |
