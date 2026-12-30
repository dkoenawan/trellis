# Design a feature

**Say "design this one", answer Claude's questions, and agree the design. It is saved as a brief on the feature's issue, ready to build.** Nothing is built yet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../explanation/solution-design/drawings/04-deliver-a-change-dark.svg">
  <img alt="The maintainer says design this one. Claude challenges it and asks, the maintainer answers, and Claude designs it until the maintainer agrees. Then the brief is saved, and building, the pull request, the merge and deploy follow." src="../explanation/solution-design/drawings/04-deliver-a-change-light.svg">
</picture>

Drawn with [bpmn.io](https://bpmn.io).

The feature's card moves to **Design** on the [board](use-the-board.md) when this starts.

You need a project that is [onboarded](onboard-a-project.md) and has its [architecture type](choose-the-architecture.md) settled.

1. In the project's chat, say "design this one", or "design #12" for an issue you already have.
2. Claude reads the project, then says what it would object to and the simplest other way. Decide, and answer its questions. Each has a suggested answer. Say "wrap up" to have it fill the rest, marked `(proposed)`.
3. If the design needs something new, such as a new service, say yes or no to it before it is drawn.
4. Read the private page. If Claude cannot publish it, it gives you a file, kept in `~/trellis-designs/` on that machine. Agree the **high level**: what it does, the steps, the parts and the words of the brief.
5. Then agree the **low level**: what would be hard to undo, such as data or names that other things rely on. If nothing is, one yes covers both.
6. The brief is on the issue, under `Brief`. Designing builds nothing.

A level is agreed only by your yes. To change your mind, say so: that level goes back to `Not agreed yet` before anything else happens. A change to the high level reopens both.

A bug fix or a small job needs none of this: just ask for it.
