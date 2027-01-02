# 4. Functional capabilities

This is the target. [Technical capabilities](06-technical-capabilities.md) says what exists today.

Capabilities are grouped by [domain](../../reference/solution-design-standard.md#what-counts-as-a-domain), and every one works within the [constraints](02-problem-and-goals.md#constraints).

| Domain | Looks after | Someone can | Goal it serves |
|---|---|---|---|
| **Life cycle** | Where Trellis is in place | **F4** Set up the environment | G4 |
| | | **F1** Onboard a project | G1 |
| | | **F5** Close a project | G4 |
| **Delivery** | A change | **F2** Deliver a change (SDLC) | G2 |
| **Preferences** | A rule | **F3** Teach a preference | G3 |

Every requirement needs the model (T9) and the harness (T1), and T4 always needs T8 to load it. The tables list what else each one needs.

## Life cycle

### F4. Set up the environment

**What it can do:** get a person ready to use Trellis, once: a Claude account, Trellis with the skills it borrows, and an optional always-on machine with Claude Code and Remote Control.

Not designed yet, so it has no journey or functional requirements. The [privacy guard](../../how-to/use-the-privacy-guard.md) is installed as part of it, once in each place (D59). **Also meets:** N1 to N4.

### F1. Onboard a project

**What it can do:** bring a new or existing repository up to the standard, show what does not fit, and switch on the checks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/04-onboard-a-project-dark.svg">
  <img alt="The maintainer names the repository. Claude shows what it thinks the project is. The maintainer answers round by round. Claude sums up what was agreed and the maintainer says yes. Claude writes one pull request. The maintainer reviews and merges it, or asks for changes." src="drawings/04-onboard-a-project-light.svg">
</picture>

| | It must | Also needs |
|---|---|---|
| **F1.1** | Compare the repository with the standard, and show what does not fit | T4 |
| **F1.2** | Ask in rounds until the maintainer agrees the vision, the main parts and the [architecture type](../../reference/good-code.md#architecture-types), asking only what they alone can decide or confirm | T4 |
| **F1.3** | Write the docs to the standard | T2, T4 |
| **F1.4** | Switch on the checks | T3, T5 |
| **F1.5** | Open one pull request | T3, T6 |
| **F1.6** | Agree the project's [architecture type](../../reference/good-code.md#architecture-types) with the maintainer, and change it only on their yes | T3, T4, T5 |
| **F1.7** | Set up the project's [board](../../how-to/use-the-board.md), keeping what it holds | T3, T4 |

**Also meets:** N1 to N6. **Patterns:** P1, P4, P5.

### F5. Close a project

**What it can do:** archive a project, or take Trellis out of it.

Not designed yet, so it has no journey or functional requirements. **Also meets:** N1 to N4.

## Delivery

### F2. Deliver a change (SDLC)

**What it can do:** take one [feature](../../reference/solution-design-standard.md#what-counts-as-an-epic-and-a-feature) from requirements to design, build, test and deploy, with its docs and decisions updated in the same pull request.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/04-deliver-a-change-dark.svg">
  <img alt="Lanes for the maintainer and Claude. The maintainer says design this one. Claude gives the problem and a draft and asks, the maintainer answers in rounds, and Claude designs it and argues against it until the maintainer agrees. Claude saves the brief on the issue, builds test-first, has the change argued against, runs it for real and gives a pull request to review. The maintainer merges it or sends it back. Then deploy, which is proposed." src="drawings/04-deliver-a-change-light.svg">
</picture>

Drawn with [bpmn.io](https://bpmn.io).

| | It must | Also needs |
|---|---|---|
| **F2.1** | Turn an idea into a brief on the issue that starts from an agreed problem: design, what done means and the proof | T1, T2, T3, T4, T5, T6 |
| **F2.6** | Build a feature only from a brief whose high and low level both say agreed. A bug or small job needs no brief, only an issue that says what should change (D53) | T3, T4 |
| **F2.2** | Build test-first until the checks pass | T2, T4, T5 |
| **F2.3** | Update the docs and decisions in the same pull request | T4 |
| **F2.8** | Run the change for real, with made-up data, before the maintainer reviews it, after a fresh Claude has argued against it | T1 |
| **F2.4** | Open a pull request into the default branch that waits for the maintainer | T3, T5, T6 |
| **F2.7** | Deploy the change in the project's own way | T1 |
| **F2.5** | Show the week's changes on one page. Parked (D25) | T4 |

Talk happens in the Claude Project. The epic, feature, brief and pull request are kept on GitHub. The maintainer starts each feature by hand by saying [design this one](../../how-to/design-a-feature.md), which is not a gate, and the yes to its low level starts the [build](../../how-to/build-a-feature.md). The design is agreed in two steps, its high level and then its core changes and what is hard to undo (D42, D46), and together they are gate 1. It starts from the problem, with a draft page from the first questions (D45). On the project's [board](../../how-to/use-the-board.md), the maintainer puts a card in **Ready**, meaning ready to design, and Claude moves it to **Design** when the design starts (D48). The build moves it to **In progress** and then **In review**, and does not start without its card (D57). A scheduled run will pick up the next feature later, once the maintainer is comfortable. One feature at a time per project (D21), and a fix may go ahead beside it (D53).

The pull request is gate 2 (D49). Deploy, and doing it on merge, are (proposed).

**Also meets:** N1 to N4. **Patterns:** P1, P4, P5.

## Preferences

### F3. Teach a preference

**What it can do:** turn something the maintainer asked for once into a rule that later work follows, in every project.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/04-teach-a-preference-dark.svg">
  <img alt="The maintainer says what they want to see. Claude drafts the rule and its check. The maintainer agrees the wording. Claude opens one pull request. The maintainer reviews and merges it, or asks for changes." src="drawings/04-teach-a-preference-light.svg">
</picture>

| | It must | Also needs |
|---|---|---|
| **F3.1** | Draft the rule from what the maintainer asked for | T4 |
| **F3.2** | Add the check that tests it | T5 |
| **F3.3** | Put the rule in Trellis's own standard, so it reaches every project | T4 |
| **F3.4** | Open one pull request | T3, T6 |

**Also meets:** N1 to N4. **Patterns:** P1.
