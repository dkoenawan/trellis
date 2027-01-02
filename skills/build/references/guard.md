# The privacy guard

**Before your first write to a public repository, or one you cannot tell about,** run this on its own. Write there with `git` and `gh` only, as GitHub connector tools go round the guard.

```bash
~/.trellis/guard check
```

- **`guard ready`:** go on. With `no private names`, tell the maintainer that names are not checked.
- **Anything else, or no such command:** say the guard is not ready here, and what it printed. **Write nothing there** until the maintainer has it installed, or says to go on without it, which holds for this thread only. On their yes, install it with `python3 "${CLAUDE_PLUGIN_ROOT}/guard/install.py"`. It works in a Claude session started from a new terminal, and `claude remote-control` has to be started again from one too, so ask them to do that.

## When it refuses

A push or `gh` command it stops says `trellis guard refused`, with the kind and place of each match.

- Take each one out, also from commits not pushed yet, and try again.
- **A false alarm is the maintainer's to allow.** Ask, naming the text. On their yes, run `~/.trellis/guard allow "TEXT"` in that repository.
- Never work around it with another tool, another address or the real `git` behind it.

## When the maintainer asks

| They want to | Run `~/.trellis/guard` with |
|---|---|
| keep a name private | `private "NAME"` |
| allow a false alarm | `allow "TEXT"` |
| take either back | `forget "TEXT"` |
| update or remove the guard | `update`, or `remove` |

In a cloud thread a changed list is gone when the thread ends, so say what to add to the environment's settings.
