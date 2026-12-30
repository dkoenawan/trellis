# Onboard a project

**Name a repository, agree with Claude what the project is, and review one pull request.** It adds the nine design files, their drawings, the docs check and two lines in `CLAUDE.md`, and sets up the project's [board](use-the-board.md). Onboarding happens once, so give it time.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../explanation/solution-design/drawings/04-onboard-a-project-dark.svg">
  <img alt="The maintainer names the repository. Claude shows what it thinks the project is. The maintainer answers round by round. Claude sums up what was agreed and the maintainer says yes. Claude writes one pull request. The maintainer reviews and merges it, or asks for changes." src="../explanation/solution-design/drawings/04-onboard-a-project-light.svg">
</picture>

You need the [plugin](install-the-plugin.md), and access that lets Claude push to the repository.

1. In Claude Code, type `/trellis:onboard` and the repository's name. In a Claude Project, ask for the repository to be onboarded to Trellis.
2. Claude shows what it thinks the project is: the vision, every main part and the patterns, with the first round of questions. Say which part is missing or wrongly named. Each question has a recommended answer, and "yes" accepts it.
3. Answer round by round. The questions move from what the project is, to its [architecture type](choose-the-architecture.md) and each part, to limits and trade-offs. Say "wrap up" to stop early. To answer in a new session, start it in the same folder with `/trellis:onboard` and your answers. A new cloud thread needs the questions and your earlier answers pasted in too.
4. Claude sums up what you agreed, and lists what it filled in itself as `(proposed)`. Nothing is written, and the board is not touched, until you say yes to that summary.
5. Review the pull request. Start with `02-problem-and-goals.md`. An answer you left open shows as `Not agreed yet`, and the pull request stays a draft.
6. Merge it, then say whether a failed check should block a merge. Blocking needs a public repository or a paid plan. Claude reads the rule back before it says it is on, and otherwise gives you the step to do yourself.

For a project that is already onboarded, the same request checks its docs and adds what its board is missing.

Old folders that do not fit stay, each with an issue. Clearing them is a later pull request.
