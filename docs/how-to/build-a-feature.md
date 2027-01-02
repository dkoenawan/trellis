# Build a feature

**Agree a design, or say "fix #12", and next you see a pull request that was built, argued against and run for real, with its card in In review.** You merge it or send it back.

You need a project that is [onboarded](onboard-a-project.md) and has a [board](use-the-board.md).

1. **For a feature,** [design it](design-a-feature.md). Your yes to the low level starts the build. To start or carry on one later, say "build #12" or "build this one".
2. **For a bug or a small job,** write on its issue what should change, then say "fix #12". It needs no brief. One with no issue is just done.
3. Claude moves the card to **In progress**, builds test-first with the docs, has a fresh Claude argue against the change, then runs the final version with made-up data. It stops what it started for that run.
4. Review the pull request. Its body holds the proof, as real output, and what the review found. The card is in **In review**.
5. **Merge it,** or say what to change. The card goes back to **In progress**, the same pull request is changed and the proof is run again. On GitHub, only comments from someone with access count.

## When it waits

| It waits when | What you do |
|---|---|
| A level of the brief is not agreed, or the feature has no design | [Design it](design-a-feature.md) |
| Someone without access opened the issue | Open an issue of your own that links to it |
| Another feature is being built or waits for your review | Say "build #12" once that one is merged or closed. A fix need not wait |
| It needs work you have not merged | Merge that first. It never stacks pull requests |
| A public repository has no privacy guard | [Install it](use-the-privacy-guard.md), or say to go on without it for that thread |
| The board cannot be reached | Say "build #12" when it can. A finished build stays a draft until its card moves |
| It cannot be built as agreed | Answer its question, and agree the changed level again |
| Your usage ran out | Say "build #12". Work is pushed as it goes |
| It cannot be run for real | The pull request stays a draft and says what is left |

Nothing is merged or deployed for you.

**On a public repository** Claude checks that the [privacy guard](use-the-privacy-guard.md) is ready before its first write, and still reads what it sends against the [privacy page](../explanation/privacy.md). It fixes what the guard refuses and tries again.

## What good code is

When two of these disagree, the earlier one wins:

1. The agreed brief.
2. The project's own tools and written rules.
3. The `Agreed` opinions for its [type](../reference/good-code.md), for new code.
4. A [general list](../../skills/build/references/general-list.md) of code smells and test rules, where a finding is a judgement.
