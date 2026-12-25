# Solution design standard

**A good solution design is one folder with the same nine numbered files in every project.** It says what the application is, why it exists and how it works, and leaves the detail to the code. It lives at `docs/explanation/solution-design/`. Trellis's own [solution design](../explanation/solution-design/) is the worked example.

## The structure

| File | Answers | Holds |
|---|---|---|
| `01-about.md` | What is it? | The vision in one sentence, who it is for, and a diagram of the project's main parts (its [domains](#what-counts-as-a-domain)), built and planned. People and outside systems can sit at its edges |
| `02-problem-and-goals.md` | Why does it exist, and what limits it? | What is wrong today, goals and how to check each one (G1, G2), what it will not do, and under their own heading the constraints (C1, C2) that the design cannot change: time, money, platform and rules |
| `03-principles-and-patterns.md` | What does every capability follow? | Principles, each with what it rules out, and [patterns](#what-counts-as-a-pattern) (P1, P2) |
| `04-functional-capabilities.md` | What can someone do with it? | Domains, and one block for each capability (F1, F2): what it can do, its user journey, its functional requirements (F1.1, F1.2) with what each needs, and the numbers of the non-functional ones it meets |
| `05-architecture.md` | What is it made of? | The project's [architecture type](#the-architecture-type), then one diagram of the parts and who owns them |
| `06-technical-capabilities.md` | What must each part be able to do? | One table (T1, T2), grouped by part: what provides it, what it supports, and its status: live, partly or planned |
| `07-non-functional-requirements.md` | How well must it work? | One table (N1, N2): privacy, security, speed, cost, what happens on failure, and which capabilities each applies to |
| `08-decisions.md` | What was chosen, and why? | One table row each (D1, D2): what was chosen, what was rejected, why, what it costs, and its status with a date |
| `09-raid.md` | What could trip it up? | RAID: risks, assumptions, issues and dependencies. Open questions go under issues or assumptions |

Principles come before capabilities because the capabilities follow them. Architecture comes before technical capabilities because a technical capability needs a part to belong to.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/design-chain-dark.svg">
  <img alt="Principles and patterns shape a domain. A domain holds functional capabilities. Each must do its functional requirements, which need technical capabilities, and must meet non-functional requirements." src="drawings/design-chain-light.svg">
</picture>

## The architecture type

**Every project is one of the [architecture types](good-code.md#architecture-types), or says it is none of the architecture types.**

- `05-architecture.md` opens with it, linked to the good code page, as in **A [static site](good-code.md#static-site):**. The [docs check](docs-check.md) warns when it is missing.
- The reason, and the type it was closest to, are a row in `08-decisions.md`. A changed type gets a new row, and the old one says "replaced by".
- It goes only in `05`. It is not listed as a pattern in `03`. A pattern inside the type goes in `03` and `04`, and the tool that provides it in `06`: durable execution is the pattern, Temporal the tool.
- **Agent harness, the type,** is a project that shapes how agents work. It is not the harness that runs a model, such as Claude Code, which is a part in `05`.

## What counts as a pattern

**A pattern is an established way to structure software or knowledge, used under its known name, such as CQRS, event-driven or domain-driven design.**

- It has to be true of this project, so say where it shows.
- Someone else can look it up. A rule the project made up is a principle or a requirement.
- Never coin one, not even as `(proposed)`. A known pattern that is suggested and not yet used ends in `(proposed)`.
- With no pattern, say so.

## What counts as a domain

**It looks after one thing and follows it from start to end.** In Trellis, Delivery looks after a change, from idea to deployed.

- The domains are the project's main parts, and `01-about.md` draws them. A piece of the software, such as the API or the database, is not one: it goes in `05-architecture.md`.
- A second domain needs a different thing to look after. A small project can have one.
- Its name, and the names inside it, are the words people use for the work. Docs, issues and code use the same words.

## What counts as a functional capability

**It is something a person starts and finishes, with one user journey.**

- "Draft a ticket" is too small. It is a step in a longer journey.
- "Nothing merges by surprise" has no journey. It is a non-functional requirement, so it goes in `07-non-functional-requirements.md`.
- "SDLC" names a method. "Deliver a change" names what the person gets, and the SDLC is its journey.

## What counts as an epic and a feature

**An epic is one business capability, which is a functional capability of the design. A feature is one complete set of its functional requirements.** Work is planned and reviewed this way. For example, in a library app:

| | What it is | In the example |
|---|---|---|
| **Epic** | One business capability | Borrow a book |
| **Feature** | One complete set of functional requirements | See what I have on loan |
| **Inside the feature** | Everything it needs to work | The page, the API, the database and the what-ifs, such as having no loans |
| **Pull request** | One whole feature, with its docs | The maintainer tries it on a real loan, then merges |

- A feature is never split by layer. A database with nothing that uses it is not a feature.
- A feature too big to review in one sitting is narrowed by what the person can do: see current loans before past ones. Each still works through every layer it needs.
- A feature can be about a non-functional requirement instead.
- An epic does not have to be finished.

## What counts as a requirement

**A functional requirement is something the capability must do. A non-functional one is how well it must do it.**

- "Write the docs to the standard" is functional. It goes under its capability, about five each. Finer detail goes in the issue.
- "Keep its pull request to a 20-minute review" is non-functional. It is written once in file 07, even when one capability uses it.
- "Follow our own skills" is neither. It says what makes the work possible, so it is a technical capability.

## Rules that keep it good

- Every file keeps its number and name. One that does not apply says so in a line.
- Constraints keep their own heading and numbers. A file they shape names them, as in "a 20-minute review (C1)".
- Every principle rules something out. One that never says no is a slogan.
- A goal's check is whatever the maintainer says shows it. Their own judgement, such as "I am happy with it", counts if they say so.
- The word count is of what a reader sees, not of table borders, tags or link addresses.
- Every functional capability names a goal, every functional requirement names the technical capabilities it needs, and every technical one names what it supports.
- A project lists its own principles and links to Trellis's. It does not copy them.
- The parts are the project's own. Trellis has a model, a harness, skills and guardrails. A web application might have a front end, an API and a database.
- A capability that is named but not designed yet says so in place of its journey.
- A number is a name. It is not reused, and it does not set the order.
- A reversed decision keeps its row, with the status "replaced by" and the new number, so nobody argues it again.
- Decisions stay together in one table, not a file each.
- Architecture starts as one diagram. Add deeper C4 levels when the system needs them, not before.
- It holds nothing the code already states, such as class lists, signatures or schemas.
- The whole folder reads in about ten minutes, which is about 2,000 words besides the decisions. Longer means it holds detail that belongs in the code or an issue.
- A row that Claude suggested and the maintainer has not agreed ends in `(proposed)`. A question they left unanswered stays `Not agreed yet`.

## Sources

- [Domain-driven design](https://www.thoughtworks.com/en-au/insights/blog/evolutionary-architecture/domain-driven-design-in-10-minutes-part-one): dividing by domain, and one shared language.
- [arc42](https://arc42.org/overview): most of the section list.
- [C4](https://c4model.com/diagrams): the container diagram in `05-architecture.md`.
- [TOGAF on capabilities](https://pubs.opengroup.org/togaf-standard/business-architecture/business-capabilities.html): a capability says what, not how.
- [Design docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/): non-goals, rejected alternatives and no copied schemas.
- [Michael Nygard on decision records](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): keep reversed decisions. He recommends a file each. One row each is the lighter choice for one person.
