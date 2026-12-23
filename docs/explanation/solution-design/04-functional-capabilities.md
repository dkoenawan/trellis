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

Not designed yet, so it has no journey or functional requirements. **Also meets:** N1 to N4.

### F1. Onboard a project

**What it can do:** bring a new or existing repository up to the standard, show what does not fit, and switch on the checks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/04-onboard-a-project-dark.svg">
  <img alt="The maintainer names the repository. Claude compares it with the standard. The maintainer answers what the code cannot say. Claude opens one pull request. The maintainer reviews and merges it, or asks for changes." src="drawings/04-onboard-a-project-light.svg">
</picture>

| | It must | Also needs |
|---|---|---|
| **F1.1** | Compare the repository with the standard, and show what does not fit | T4 |
| **F1.2** | Ask only what the code cannot say | T4 |
| **F1.3** | Write the docs to the standard | T2, T4 |
| **F1.4** | Switch on the checks | T3, T5 |
| **F1.5** | Open one pull request | T3, T6 |

**Also meets:** N1 to N6. **Patterns:** P1, P2, P3.

### F5. Close a project

**What it can do:** archive a project, or take Trellis out of it.

Not designed yet, so it has no journey or functional requirements. **Also meets:** N1 to N4.

## Delivery

### F2. Deliver a change (SDLC)

**What it can do:** take an idea to a merged pull request, with the docs and decisions updated in the same pull request.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/04-deliver-a-change-dark.svg">
  <img alt="The maintainer brings an idea. Claude asks questions and drafts the issues. The maintainer agrees what done means. Claude builds until the checks pass. The maintainer reviews and merges, or asks for changes." src="drawings/04-deliver-a-change-light.svg">
</picture>

| | It must | Also needs |
|---|---|---|
| **F2.1** | Turn an idea into issues that say what done means | T2, T3, T4 |
| **F2.2** | Build until the checks pass | T2, T5 |
| **F2.3** | Update the docs and decisions in the same pull request | T4 |
| **F2.4** | Open a pull request that waits for the maintainer | T3, T6 |
| **F2.5** | Show the week's changes on one page | T4 |

**Also meets:** N1 to N4. **Patterns:** P1, P2, P3.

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

**Also meets:** N1 to N4. **Patterns:** P1, P2.
