# Design a feature

**Say "design this one", answer Claude's questions, and agree the design. It is saved as a brief on the feature's issue, and your last yes starts the [build](build-a-feature.md).**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../explanation/solution-design/drawings/04-deliver-a-change-dark.svg">
  <img alt="The maintainer says design this one. Claude gives the problem and a draft and asks, the maintainer answers, and Claude designs it until the maintainer agrees. Then the brief is saved, and building, the review, the real run, the pull request, the merge and deploy follow." src="../explanation/solution-design/drawings/04-deliver-a-change-light.svg">
</picture>

Drawn with [bpmn.io](https://bpmn.io).

The feature's card moves to **Design** on the [board](use-the-board.md) once Claude has the problem.

You need a project that is [onboarded](onboard-a-project.md) and has its [architecture type](choose-the-architecture.md) settled.

1. In the project's chat, say "design this one", or "design #12" for an issue you already have.
2. Claude reads the project, then gives you the problem as it sees it, a draft page, the issue and its card. **Say first whether that is the problem.** Then decide on its objections and answer its questions. Each has a suggested answer. Say "wrap up" to have it fill the rest, marked `(proposed)`.
3. If the design needs something new, such as a new service, say yes or no to it before you are asked to approve the design. A draft may show it first.
4. Read the private page. If Claude cannot publish it, it gives you a file, kept in `~/trellis-designs/` on that machine. Agree the **high level**: the problem, today's architecture and the proposed one, what proof you will see, and the words of the brief.
5. Then agree the **low level**: the core changes, such as a new adapter or domain, and what would be hard to undo. It holds no code to be written. If nothing is hard to undo, one yes covers both.
6. The brief is on the issue, under `Brief`, and every save gives you the link. Nothing is built before your last yes, which starts it. To agree the design and build later, say so with your yes.

A level is agreed only by your yes. To change your mind, say so: that level goes back to `Not agreed yet` before anything else happens. A change to the high level reopens both.

A bug fix or a small job needs none of this: say ["fix #12"](build-a-feature.md), or just ask when it has no issue. A refactor uses it only when it changes the architecture.
