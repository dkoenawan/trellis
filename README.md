# Trellis

An opinionated standard, with skills that guide Claude and guardrails that hold a project to it, for a one-person team.

> **Status:** being rebuilt from scratch. There is a docs check, a [privacy guard](docs/how-to/use-the-privacy-guard.md), not yet tried in a cloud environment ([#57](https://github.com/dkoenawan/trellis/issues/57)), and five skills: `onboard` and `document`, tried on three real projects, `design`, tried on one, `board`, which sets up and moves a project's GitHub board, and `build`, tried only on [a made-up project](#see-it-work).

## North Star

**One person ships like a well-run team.** You spend about an hour a week deciding and reviewing. Claude does the work in between, to your standard.

The principles behind it, and what each one rules out, are in [principles and patterns](docs/explanation/solution-design/03-principles-and-patterns.md).

## See it work

The `build` skill has a [showcase](https://github.com/dkoenawan/trellis-build-proof): a made-up app, not a real product, where Claude also staged the brief and the review comment. It shows a brief and the pull request it became, with output before and after, a send-back, a bug fix, and the times Claude refused to build.

## Read next

| Question | Page |
|---|---|
| What is Trellis, why, how does it work, and what was decided? | [Solution design](docs/explanation/solution-design/) |
| What must never go public? | [Privacy](docs/explanation/privacy.md) |
| How is it kept out of a public repository? | [Use the privacy guard](docs/how-to/use-the-privacy-guard.md) |
| What must every project's docs look like? | [Documentation standard](docs/reference/documentation-standard.md) |
| What makes a good solution design? | [Solution design standard](docs/reference/solution-design-standard.md) |
| How do I install it? | [Install the Trellis plugin](docs/how-to/install-the-plugin.md) |
| How do I bring a project to the standard? | [Onboard a project](docs/how-to/onboard-a-project.md) |
| How is a project's architecture chosen? | [Choose a project's architecture](docs/how-to/choose-the-architecture.md) |
| How is a feature designed? | [Design a feature](docs/how-to/design-a-feature.md) |
| How is it built, and a bug fixed? | [Build a feature](docs/how-to/build-a-feature.md) |
| Where do I see and steer a project's work? | [Use the project's board](docs/how-to/use-the-board.md) |

## Credits

| From | What Trellis takes |
|---|---|
| [`documentation`](https://github.com/mcollina/skills/tree/80b0da77af6efaed18e8741d9905cac5b95ead08/skills/documentation) by Matteo Collina | A shortened copy: [how to write each kind of page](skills/document/references/page-types.md). [Licence](THIRD_PARTY_NOTICES.md) |
| [`grilling`](https://github.com/mattpocock/skills/tree/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/grilling) by Matt Pocock | A full copy, [shared by onboarding and design](skills/onboard/references/grilling.md). [Licence](THIRD_PARTY_NOTICES.md) |
| [`tdd`](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/tdd) and [`code-review`](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/code-review) by Matt Pocock | A shortened copy: [the general list](skills/build/references/general-list.md) of test rules and code smells, and reviewing against both the brief and the standards. [Licence](THIRD_PARTY_NOTICES.md) |
| [`implement`](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/implement) by Matt Pocock | The order of a build: test-first, the whole suite, then a review |
| [`perfect-docs`](https://github.com/mattpocock/skills/tree/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/in-progress/perfect-docs) by Matt Pocock | The idea that a script checks the shape and a review judges the prose |
| [Betterleaks](https://github.com/betterleaks/betterleaks) by Zach Rice | Finds secrets and private terms for the privacy guard, downloaded and used as it is |
| [Archify](https://github.com/tt-a1i/archify) by tt-a1i | Draws, used as it is |
| [Graphify](https://github.com/safishamsi/graphify) by safishamsi | Finds pages, used as it is |
| [bpmn-js](https://bpmn.io/toolkit/bpmn-js/) by bpmn.io | Draws a process. [Licence](THIRD_PARTY_NOTICES.md) |
