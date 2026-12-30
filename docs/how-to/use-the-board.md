# Use the project's board

**Each project has one private GitHub board, where you see where its work stands and steer it.** Claude sets it up when the project is onboarded, and moves a card as its [design](design-a-feature.md) and [build](build-a-feature.md) go.

| Column | A card there is |
|---|---|
| **Backlog** | not picked up yet |
| **Ready** | ready for Claude to design. You put it there |
| **Design** | being designed, or agreed and not yet building |
| **In progress** | being built, also after you send it back |
| **In review** | waiting for you to review its pull request |
| **Done** | merged, and its issue closed |

Nothing deploys yet, so no skill moves a card to **Done**.

A closed issue's card moves to **Done** by itself only when the board's `Item closed` workflow is on. Setup says when it is off. Turn it on in the board's settings, under Workflows.

You need the [plugin](install-the-plugin.md), and `gh` on your own machine, signed in with the `project` scope. Add it with `gh auth refresh -s project`.

1. To set up or complete a board, say "set up the board". It adds missing columns and puts each open issue that has no column in **Backlog**. It removes nothing, and moves no card out of its column.
2. To choose what is next, drag its card to **Ready**, or say "move #12 to Ready".
3. To see where things stand, open the board or say "what is on the board".
4. To start work, say "design #12". Claude moves its card to **Design** before its first question. To build, say "build #12" or "fix #12": no card, no build.

**A cloud thread cannot reach boards.** It has a session on your own machine do the step. If it cannot, it tells you that the card has not moved, and what to say on your machine.
