# Use the privacy guard

**Install it in each place Claude works, list your private names, and a push or post to a public GitHub repository that holds one is refused before it leaves.** It also refuses personal email addresses, home paths, secrets and files it cannot read.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/privacy-guard-dark.svg">
  <img alt="Claude pushes or posts. If the repository is not public it goes out unscanned. If it is public and holds nothing private it goes out. Otherwise the guard refuses and says what and where, and Claude takes it out or asks the maintainer to allow a false alarm, then tries again." src="drawings/privacy-guard-light.svg">
</picture>

Drawn with [bpmn.io](https://bpmn.io).

Installing the [plugin](install-the-plugin.md) does not install the guard. It needs Linux, git and Python 3.10 or newer.

## On your machine

1. Ask Claude to "install the trellis guard", or run `python3 guard/install.py` in a copy of Trellis. Each user account on the machine needs its own install.
2. Stop your Claude sessions and `claude remote-control`, which interrupts their work. Open a new terminal or tmux window and start them again by typing the command there. A Claude session takes its `PATH` from what started it, so one started from a terminal that was open before the install is not guarded.
3. Ask a new Claude session, started as you normally start one, to run `~/.trellis/guard check`. It prints `guard ready`, the version and how many private names it has, and it answers only for where it runs.
4. Say "keep Acme Corp private", or write one name on each line of `~/.trellis/private-names`.

Programs that set their own `PATH`, such as scheduled jobs, go round it.

## In a cloud environment

**Not yet tried in a real cloud environment** ([#57](https://github.com/dkoenawan/trellis/issues/57)). Treat a cloud thread as unguarded until `~/.trellis/guard check` says `guard ready` there and you have seen it refuse a made-up name.

A cloud thread's home folder does not last, so the environment holds the guard and your lists.

1. Create an environment named `Trellis`.
2. Add its variables. Semicolons separate the entries. Anyone who uses the environment can read them.

   ```
   TRELLIS_PRIVATE_NAMES="Acme Corp; Atlas"
   TRELLIS_ALLOWED_TERMS="me/acme-app: Atlas"
   ```

3. Add this setup script:

   ```bash
   set -e
   curl -fsSL https://codeload.github.com/dkoenawan/trellis/tar.gz/refs/heads/main | tar -xz -C /tmp
   python3 /tmp/trellis-main/guard/install.py --system
   ```

4. Choose that environment for each project's threads, and ask a new thread to "check the trellis guard".

## When it refuses

The refusal names the kind and the place of each match, never the match itself. Claude takes it out, also from commits not yet pushed, and tries again.

For a false alarm, say "allow Atlas". That exact text then passes in the GitHub repositories the folder's remotes point to, and nowhere else. In a fork that is both of them. In a cloud thread, also add it to `TRELLIS_ALLOWED_TERMS`.

Nothing can be allowed in a gist, and a file the guard cannot read cannot be allowed either. Add such a file on github.com.

Git's correcting of a mistyped command is off, as it would run the corrected one unchecked.

After it has checked a `gh` write, `gh` runs with its prompts and editor off, so that nothing unchecked can be added. Claude gives the text in a flag or a file.

## What you can ask for

| You want to | Claude runs `~/.trellis/guard` with |
|---|---|
| Add a private name | `private "Atlas"` |
| Allow a false alarm | `allow "Atlas"` |
| Undo either | `forget "Atlas"` |
| Bring in the newest guard | `update` |
| Take it away, keeping both lists | `remove` |

## What it checks

| What goes out | The guard |
|---|---|
| A push, or a write with `gh`, to a public repository, or one GitHub will not say is private | Checks it |
| A gist, with `gh` or `git push` | Checks it, as anyone with the link can read it |
| Making a repository public, or a draft card an issue, with `gh` | Refuses, as it has not read what would be published. Do it on github.com |
| A project board, a read, a private repository, another host | Leaves it alone |

| Refused | Let through |
|---|---|
| A private name as whole words, in any case, also inside `AcmeCorpClient` | The exact text you allowed |
| An email address | `noreply` addresses, GitHub's own, and ones kept for examples, such as `@example.com` |
| A path in someone's home folder | The usual home folders of cloud machines, and placeholders such as `username` |
| A secret, as [Betterleaks](https://github.com/betterleaks/betterleaks) finds them | |
| A file that is not text, such as a PDF or a zip | Pictures, which it names so that Claude looks at them |

## What it does not see

It does not see names you have not listed, text inside pictures, edits on github.com, files `git lfs` uploads on its own, GitHub connector tools, or any program that calls `git` by its full path. It looks at what is added, not at what is already public. Claude still reads what it sends against the [privacy page](../explanation/privacy.md).
