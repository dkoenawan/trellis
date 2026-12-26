# 3. Principles and patterns

**Every capability follows these, within the [constraints](02-problem-and-goals.md#constraints).** A constraint is given. A principle is chosen, and it settles a choice, so each one rules something out. A [pattern](../../reference/solution-design-standard.md#what-counts-as-a-pattern) is an established way to structure software or knowledge, under its known name.

## Principles

| Principle | What it means | What it rules out |
|---|---|---|
| **Light harness** | Claude Code and Claude Projects run the work | Our own runner, scheduler, threads or memory |
| **Borrow first** | Skills that others maintain do the work, with credit. Trellis says what the result must look like | Writing a skill when a good one exists |
| **Domains first** | Capabilities are grouped by the maintainer's work, and each thing has one name everywhere | Capabilities named after a tool |
| **Opinionated** | Every project follows the same [documentation](../../reference/documentation-standard.md) and [design](../../reference/solution-design-standard.md) standards, one [way to build](../../reference/good-code.md) for each part it has, and one way to review | A layout or stack chosen afresh for each project |
| **Reviewable in minutes** | A summary comes first, with a picture where something moves, because time is short (C1) | A pull request that needs an evening |
| **Rule plus check** | Claude reads each rule and an automated check tests it, because Claude can miss an instruction, and Claude Projects do not enforce theirs (C3) | Relying on a rule alone when a check is possible |
| **Reuse first** | A design uses what is live, then extends it, and only then adds something new, with the maintainer's yes | A new part where one that runs would do |
| **Critical, not resistant** | Claude challenges an idea once, with evidence and a simpler way, then follows the decision | Agreeing with everything, or arguing a decided point again |
| **Fold in** | A borrowed skill's output is moved into the standard's own places | Output left where the skill puts it |

## Patterns

| | Pattern | Where it shows here |
|---|---|---|
| **P1** | [Human in the loop](https://en.wikipedia.org/wiki/Human-in-the-loop) | Work stops at a pull request until the maintainer merges it. GitHub enforces this only on a public repository or a paid plan (C4) |
| **P4** | [Domain-driven design](https://www.thoughtworks.com/en-au/insights/blog/evolutionary-architecture/domain-driven-design-in-10-minutes-part-one) | [Capabilities](04-functional-capabilities.md) are grouped into domains with one name for each thing. Every project uses this way of dividing and naming the work. Its code patterns, such as entities and aggregates, are for projects with complex business rules, and Trellis has none |
| **P5** | [Diátaxis](https://diataxis.fr) | Every project's docs sit in the four folders of the [documentation standard](../../reference/documentation-standard.md) |

P2 and P3 are now principles: rule plus check, and fold in.
