---
name: board
description: 'Use to set up a GitHub board, to move a card or to say what is on the board, such as "move #12 to Ready", also when another session asks for one of these. Only in a project onboarded to Trellis or being onboarded.'
---

# The project's board

Each project has one private GitHub board, where the maintainer sees and steers its work. A card is an issue.

Given with the command: $ARGUMENTS

| Column | A card there is | Who moves it there |
|---|---|---|
| **Backlog** | not picked up yet | Setting up the board, for each open issue |
| **Ready** | ready for Claude to design | The maintainer |
| **Design** | being designed, or agreed and not yet building | The `design` skill, when a design starts |
| **In progress** | being built, also after the maintainer sends it back | The `build` skill, before it starts or changes anything |
| **In review** | waiting for the maintainer to review its pull request | The `build` skill, just before it marks the pull request ready |
| **Done** | merged, or closed | The board itself, when its `Item closed` workflow is on. Otherwise whoever closes the issue |

Moving a card to **Done** closes its issue on most boards, so move one there only when the maintainer says so.

## Do it

**A client's or an employer's project: ask before you make a board or add to one.**

**Settle `OWNER/REPO` once, before anything else:** take it from the request or from the skill that sent you. Otherwise run `git remote get-url origin` in the project's own folder. Use that name in every later command, and never read it again from the folder you happen to be in, which can be another project's. Run one of these, as a command of its own:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/board/trellis_board.py" show OWNER/REPO
```

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/board/trellis_board.py" setup OWNER/REPO
```

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/board/trellis_board.py" move OWNER/REPO NUMBER "COLUMN"
```

`setup` finds the project's board or makes a private one, adds the columns that are missing, and puts each open issue that has no column in Backlog. It removes no column or card and moves no card out of its column, so run it again whenever something is missing. When it says a workflow is off, pass that on with its link: only the maintainer can turn it on.

**Change a board only through this script.** It keeps cards in their columns when a column is added, which a hand-written call can undo.

**Say what happened, with the links it printed.** A board is private: never write its name, number or link in a file, commit, issue or pull request of a public repository.

- **`STOPPED:`** says what has to be decided or done first. With no board, or a column missing, run `setup` and then the move again, and say that you did. For anything else, ask the maintainer. **Add `--board NUMBER` only when the maintainer has said to use that board.**
- **`BOARD NOT REACHED:`** is below.

## When this session cannot reach the board

A cloud thread cannot reach boards. **The board step still happens, on the maintainer's own machine.** Take the first way there is:

1. **In a Claude Project:** ask the coordinator to have a thread on their machine do it.
2. **With tools for their machine,** such as `list_devices`: do it there, in a Remote Control session.

Send these words, filled in: `Use the trellis:board skill: move OWNER/REPO #NUMBER to COLUMN.` Or `set up the board of OWNER/REPO`. **Say the board has changed only once that session sends back what the script printed.** A question you sent is not an answer.

**If neither way is there, or it fails, tell the maintainer that the card has not moved** (or the board is not set up), why, and the words to say in Claude Code on their own machine. Never leave it out of your reply, and never say it is done.
