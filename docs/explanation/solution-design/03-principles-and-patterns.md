# 3. Principles and patterns

**Every capability follows these, within the [constraints](02-problem-and-goals.md#constraints).** A constraint is given. A principle is chosen, and it settles a choice, so each one rules something out. A pattern is a way of working that several capabilities share.

## Principles

| Principle | What it means | What it rules out |
|---|---|---|
| **Light harness** | Claude Code and Claude Projects run the work | Our own runner, scheduler, threads or memory |
| **Borrow first** | Skills that others maintain do the work, with credit. Trellis says what the result must look like | Writing a skill when a good one exists |
| **Domains first** | Capabilities are grouped by the maintainer's work, and each thing has one name everywhere | Capabilities named after a tool |
| **Opinionated** | Every project follows the same [documentation](../../reference/documentation-standard.md) and [design](../../reference/solution-design-standard.md) standards, one [way to build](../../reference/good-code.md) for each part it has, and one way to review | A layout or stack chosen afresh for each project |
| **Reviewable in minutes** | A summary comes first, with a picture where something moves, because time is short (C1) | A pull request that needs an evening |

Domains first comes from [domain-driven design](https://www.thoughtworks.com/en-au/insights/blog/evolutionary-architecture/domain-driven-design-in-10-minutes-part-one). Every project uses its way of dividing and naming the work. Its code patterns, such as entities and aggregates, are for projects with complex business rules. Trellis has none.

## Patterns

| | Pattern | What it means here |
|---|---|---|
| **P1** | Human gate | Work stops at a pull request until the maintainer merges it. GitHub enforces this only on a public repository or a paid plan (C4) |
| **P2** | Rule plus check | Claude reads each rule and an automated check tests it, because a rule that nothing checks is a wish. Claude can miss an instruction, and Claude Projects do not enforce theirs (C3) |
| **P3** | Fold in | A borrowed skill's output is moved into the standard's own places |
