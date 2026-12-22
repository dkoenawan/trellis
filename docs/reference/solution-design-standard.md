# Solution design standard

**A good solution design is one folder with the same nine numbered files in every project.** It says what the application is, why it exists and how it works, and leaves the detail to the code. It lives at `docs/explanation/solution-design/`. Trellis's own [solution design](../explanation/solution-design/) is the worked example.

## The structure

| File | Answers | Holds |
|---|---|---|
| `01-about.md` | What is it? | The vision in one sentence, who it is for, and a diagram of what surrounds it |
| `02-problem-and-goals.md` | Why does it exist? | What is wrong today, goals and how to check each one (G1, G2), and what it will not do |
| `03-constraints.md` | What limits it? | Time, money, platform and rules that the design cannot change |
| `04-functional-capabilities.md` | What can someone do with it? | One block each (F1, F2): what it can do, its user journey, and what supports it |
| `05-architecture.md` | What is it made of? | One diagram of the parts and who owns them, and the patterns used (P1, P2) |
| `06-technical-capabilities.md` | What must each part be able to do? | One table (T1, T2): the part that provides it, what it supports, and its status: live, partly or planned |
| `07-cross-cutting-rules.md` | What applies everywhere? | Privacy, security, cost, and what happens on failure |
| `08-decisions.md` | What was chosen, and why? | One table row each (D1, D2): what was chosen, what was rejected, why, what it costs, and its status with a date |
| `09-raid.md` | What could trip it up? | RAID: risks, assumptions, issues and dependencies. Open questions go under issues or assumptions |

Architecture comes before technical capabilities because a technical capability needs a part to belong to.

## What counts as a functional capability

**It is something a person starts and finishes, with one user journey.**

- "Draft a ticket" is too small. It is a step in a longer journey.
- "Nothing merges by surprise" has no journey. It is a cross-cutting rule, so it goes in `07-cross-cutting-rules.md`.
- "SDLC" names a method. "Deliver a change" names what the person gets, and the SDLC is its journey.

## Rules that keep it good

- Every file keeps its number and name. One that does not apply says so in a line.
- Every functional capability names a goal, and every technical one names what it supports.
- A reversed decision keeps its row, with the status "replaced by D7", so nobody argues it again.
- Decisions stay together in one table, not a file each.
- Architecture starts as one diagram. Add deeper C4 levels when the system needs them, not before.
- It holds nothing the code already states, such as class lists, signatures or schemas.
- The whole folder reads in about ten minutes. Longer means it holds detail that belongs in the code or an issue.

## Sources

- [arc42](https://arc42.org/overview): most of the section list.
- [C4](https://c4model.com/diagrams): the context diagram in `01-about.md` and the container diagram in `05-architecture.md`.
- [TOGAF on capabilities](https://pubs.opengroup.org/togaf-standard/business-architecture/business-capabilities.html): a capability says what, not how.
- [Design docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/): non-goals, rejected alternatives and no copied schemas.
- [Michael Nygard on decision records](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): keep reversed decisions. He recommends a file each. One row each is the lighter choice for one person.
