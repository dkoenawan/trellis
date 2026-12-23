# Onboard a project

**Name a repository, answer one round of questions, and review one pull request.** It adds the nine design files, their drawings, the docs check and two lines in `CLAUDE.md`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../explanation/solution-design/drawings/04-onboard-a-project-dark.svg">
  <img alt="The maintainer names the repository. Claude compares it with the standard. The maintainer answers what the code cannot say. Claude opens one pull request. The maintainer reviews and merges it, or asks for changes." src="../explanation/solution-design/drawings/04-onboard-a-project-light.svg">
</picture>

You need the [plugin](install-the-plugin.md), and access that lets Claude push to the repository.

1. In Claude Code, type `/trellis:onboard` and the repository's name. In a Claude Project, ask for the repository to be onboarded to Trellis.
2. Claude replies with what does not fit and at most ten questions, each with a suggested answer. Answer them in one message.
3. Review the pull request. Start with `02-problem-and-goals.md`. An answer you left open shows as `Not agreed yet`, and the pull request stays a draft.
4. Merge it, then say whether a failed check should block a merge. Blocking needs a public repository or a paid plan.

Old folders that do not fit stay, each with an issue. Clearing them is a later pull request.
