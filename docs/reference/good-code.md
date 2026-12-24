# What good code looks like

**Trellis is opinionated about how a solution is built.** A row marked `Agreed` is the maintainer's choice. A row marked `Proposed` is still to be worked through. A row applies only where a project has that part.

| Part | Trellis's way | Status |
|---|---|---|
| Architecture | One of three types: static site, N-tier app or knowledge vault | Agreed 2026-12-25 |
| Front end | React, designed with Claude Design and built by [atomic design](https://atomicdesign.bradfrost.com/chapter-2/) | Agreed 2026-12-24 |
| Back end | Clean architecture, everywhere | Agreed 2026-12-24 |
| Back end | CQRS. Whether to use it is decided for each project | Agreed 2026-12-25 |
| API | REST, described with OpenAPI and shown with Scalar. No need for GraphQL so far | Agreed 2026-12-24 |
| Database | Prisma, with data models | Agreed 2026-12-24 |
| Data work | Medallion architecture | Agreed 2026-12-24 |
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
