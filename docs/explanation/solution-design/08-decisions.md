# 8. Decisions

| | Chosen | Rejected | Why | What it costs | Status |
|---|---|---|---|---|---|
| **D1** | Rebuild from scratch | Slim the old code | The old code was unreliable, and slimming keeps its shape | Nothing carries over by itself | Agreed 2026-12-22 |
| **D2** | Claude Code and Claude Projects are the harness | Our own runner | Our own runner needed upkeep and kept breaking | Work is not held back when usage runs low (C2) | Agreed 2026-12-22 |
| **D3** | Borrow skills, own the standard | Write every skill, or use others' as they come | One is too much upkeep, the other lets projects drift | Borrowed skills can change under us | Agreed 2026-12-22 |
| **D4** | Diátaxis docs that do not repeat the code | Each project chooses | If each project chooses, nothing can be checked | Working notes need another home | Agreed 2026-12-22 |
| **D5** | Privacy by rule and by check | Either one alone | A rule can be missed, and a check only knows its own terms | The check must be carried over before unattended work runs | Agreed 2026-12-22 |
| **D6** | A design is nine numbered files, with decisions in one table | One long page, or a file for each decision | One page gets crowded as a design grows, and a file each is too much for one person | Small designs still carry nine files | Agreed 2026-12-22 |
| **D7** | Principles and patterns have their own file, ahead of the capabilities | A tenth file, principles inside files 01 or 05, or constraints keeping file 03 | Capabilities follow the principles, so a reader needs them first, and RAID stays file 09 | Constraints share file 02, under their own heading | Agreed 2026-12-23 |
| **D8** | Three domains: life cycle, delivery and preferences | One life cycle domain that holds everything | With one domain, the grouping says nothing | Two domains hold one capability each for now | Agreed 2026-12-23 |
| **D9** | Skills guide and guardrails stop, as separate parts | Skills counted as a guardrail | Claude can skip a skill, but a failed check still shows | A rule that only a skill mentions does not count as guarded | Agreed 2026-12-23 |
| **D10** | One Trellis plugin on the maintainer's Claude account | A skill file in each project | One update reaches every project | It loads in client work too, where it has to stay quiet | Agreed 2026-12-23 |
| **D11** | Shortened, credited copies of two borrowed texts, `grilling` and `documentation`, as an exception to D3 | Calling the originals | Their instructions conflict with how the maintainer works | Their improvements do not arrive by themselves | Agreed 2026-12-23 |
| **D12** | A check script of our own | Claude reviewing every pull request on GitHub, which is parked | It uses none of the subscription (C2) and gives the same answer each time | It cannot tell whether a page is true | Agreed 2026-12-23 |
| **D13** | Archify draws and Graphify maps, in every project | Mermaid drawings, or leaving both tools out of version 1 | Archify's drawings read far better | A drawing can go out of date, and each one adds two pictures to the repository | Agreed 2026-12-23 |
| **D14** | Docs in a repository are Markdown with Archify's drawings | HTML pages, or a website built from the Markdown | GitHub shows HTML as code, and a website adds a build to every project | Plainer pages | Agreed 2026-12-23 |
| **D15** | This repository is the plugin and its own marketplace | A plugin folder inside it, or a repository of its own | The skills read the standard and run the check from the copy they ship with | Each install also carries the tests and design docs, and a change arrives only when the version is raised | Agreed 2026-12-23 |
| **D16** | Onboarding's pull request moves and deletes nothing: what does not fit stays, as an exception with an issue | Tidying old folders in the same pull request | The first pull request stays reviewable in minutes (C1), and nothing is lost | A second pull request, and old folders stay until then | Proposed 2026-12-23 |
