# Working in this repository

Read before any work: the North Star in [README.md](README.md) and the [solution design](docs/explanation/solution-design/). When a choice is unclear, its [principles](docs/explanation/solution-design/03-principles-and-patterns.md) settle it.

- Work on a branch and open a pull request. Only the maintainer merges.
- In a cloud thread, commit with the maintainer as author (`--author`, with their GitHub `noreply` address) and Claude as committer, which is the default there. The thread signs with Claude's key, so GitHub only verifies the commit that way. On the maintainer's own machine, change nothing.
- Nothing private goes into a public place. See [privacy](docs/explanation/privacy.md).
- Docs follow the [documentation standard](docs/reference/documentation-standard.md). Do not restate the code. Before a pull request, run `python3 check/trellis_check.py --base origin/main`.
- A design follows the [solution design standard](docs/reference/solution-design-standard.md).
- A choice that shapes later work gets a row in the [decisions](docs/explanation/solution-design/08-decisions.md), in the same pull request.
