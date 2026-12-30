# What good code looks like

**Trellis is opinionated about how a solution is built.** Every project is one of the architecture types below, or none of them, and its type decides which opinions apply. A row marked `Agreed` is the maintainer's choice. A row marked `Proposed` is still to be worked through. A row applies only where a project has that part. In a [build](../how-to/build-a-feature.md#what-good-code-is), the agreed brief and the project's own rules come before these opinions.

## Architecture types

| Type | What it is | Status |
|---|---|---|
| [Static site](#static-site) | Pages built ahead of time, with no server of its own | Agreed 2026-12-25 |
| [N-tier app](#n-tier-app) | An app that needs its own server while people use it | Agreed 2026-12-25 |
| [Knowledge vault](#knowledge-vault) | Notes that someone keeps, finds and grows | Agreed 2026-12-25 |
| [Agent harness](#agent-harness) | What guides and limits agents while they work | Agreed 2026-12-25 |

To choose one:

- Go by what the project keeps and does, not by what it calls itself.
- If it needs a server while people use it, it is not a static site.
- If two types fit, imagine taking each part away. The part that leaves nothing useful behind decides the type.
- If nothing is built yet, go by the first thing it should do.
- If none fits, say so: the project is none of the architecture types. A new type is added only once there are opinions for it, as a row in the table above and a section of its own.

**A static site becomes an N-tier app** when a feature needs shared data, sign-in, a secret on a server, or work that must run on a server. Making something ahead of time, such as a map built with the pages, is not such work. The move is a feature of its own. It comes before the feature that needs it, and it is done when everything that worked still works. When the other types are outgrown is not worked out.

Patterns sit inside a type. CQRS, or durable execution, which a tool such as Temporal provides, is used only where a feature needs it.

## Static site

| Part | Trellis's way | Status |
|---|---|---|
| Front end | Mock-ups in Claude Design, built by [atomic design](https://atomicdesign.bradfrost.com/chapter-2/) | Agreed 2026-12-24 |

A design of a feature also shows, only where the feature changes it (proposed):

- **High level:** a mock-up, and what is made ahead of time
- **Low level,** what is hard to undo: page addresses, and the shape of content files

## N-tier app

| Part | Trellis's way | Status |
|---|---|---|
| Front end | React, designed with Claude Design and built by [atomic design](https://atomicdesign.bradfrost.com/chapter-2/) | Agreed 2026-12-24 |
| Back end | Clean architecture, everywhere | Agreed 2026-12-24 |
| Back end | CQRS. Whether to use it is decided for each project | Agreed 2026-12-25 |
| API | REST, described with OpenAPI and shown with Scalar. No need for GraphQL so far | Agreed 2026-12-24 |
| Database | Prisma, with data models | Agreed 2026-12-24 |
| Data work | Medallion architecture | Agreed 2026-12-24 |

A design of a feature also shows, only where the feature changes it (proposed):

- **High level:** a mock-up
- **Low level,** what is hard to undo: the data model, the requests, and where each business rule lives

## Knowledge vault

| Part | Trellis's way | Status |
|---|---|---|
| Notes | An information architecture, shaped by the project's own standard for notes | Agreed 2026-12-24 |
| Automation | Clean architecture | Agreed 2026-12-24 |

A design of a feature also shows, only where the feature changes it (proposed):

- **High level:** which notes change, and how they are found
- **Low level,** what is hard to undo: what each note must hold, and folder names

## Agent harness

As a type, a harness is a project that shapes how agents work. It is not the harness that runs a model, such as Claude Code. These rows come from Trellis's own choices.

| Part | Trellis's way | Status |
|---|---|---|
| Running agents | On Claude Code, not a runner of its own | Proposed |
| Skills | Borrowed before written | Proposed |
| Rules | A check wherever one is possible | Proposed |
| Merging | A person merges | Proposed |

A design of a feature also shows, only where the feature changes it (proposed):

- **High level:** who does each step: a person, a skill or a check
- **Low level,** what is hard to undo: the words people say, the settings and file formats that projects rely on, and what a check refuses

## Every type

| Part | Trellis's way | Status |
|---|---|---|
| Small project | One virtual machine running several Docker containers. How to arrange them is open | Agreed 2026-12-24, layout open |
| Larger project | A fuller Azure set-up, such as App Service and Postgres in Azure. AWS stays possible | Direction agreed 2026-12-24, details open |
| Events | Not decided until a project needs them | Open |
| Running it | Starts with one command, in Docker | Proposed |
| Languages and tools | TypeScript, Node and Terraform, and PostgreSQL in a small project | Proposed, from the previous version |
| Tests | Match the acceptance criteria, named in plain words | Proposed |
| Services | One service until a part has to deploy on its own | Proposed, open for discussion |
| Changes | Each change can be reverted on its own | Proposed |

Keeping these choices on this page is proposed. Whether they also apply to code that a project already has is not decided. Proposed: they apply to new work, and nothing is rewritten to match.

How work is cut into pieces is in the [solution design standard](solution-design-standard.md#what-counts-as-an-epic-and-a-feature).
