# Solution design standard

**A good solution design says what the application is, why it exists and how it works, and stops where the code can speak for itself.**

It lives in two pages that all other work refers to: `explanation/what-and-why.md` and `explanation/how-it-works.md`.

## The order

```mermaid
flowchart LR
  P[Problem] --> F[Functional capabilities<br/>what it does for someone]
  F --> T[Technical capabilities<br/>what makes that possible]
  T --> B[Containers and boundaries]
  B --> D[Decision records]
```

| Section | Answers | Page |
|---|---|---|
| Application | What is it, and who and what does it talk to? ([C4](https://c4model.com) context diagram) | `what-and-why.md` |
| Problem | What is wrong today, for whom, and what does success look like? | `what-and-why.md` |
| Non-goals | What will it deliberately not do? | `what-and-why.md` |
| Functional capabilities | What can someone do with it? | `how-it-works.md` |
| Technical capabilities | What supports each functional capability? | `how-it-works.md` |
| Containers and boundaries | What runs where, and who owns what? (C4 container diagram) | `how-it-works.md` |
| Decisions | What was chosen, over what, and why? | `explanation/decisions/` |

The split between functional and technical capabilities follows the business and technology layers of [TOGAF](https://www.opengroup.org/togaf). The diagrams follow C4 levels 1 and 2.

## A design is good when

- Every technical capability names the functional capability it supports.
- Every functional capability traces back to the problem.
- Every boundary says what is on each side of it, and who owns it.
- Every boundary that was a choice links to a decision record.
- Each capability has a status: provided, built, or planned.
- It has no class lists, function signatures or other detail the code already states.
