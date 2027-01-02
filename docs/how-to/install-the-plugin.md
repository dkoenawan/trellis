# Install the Trellis plugin

**Add Trellis to your Claude account once, and Claude Code loads its skills on your own machine and in cloud threads.** It needs no copy in any project.

## Add it

1. In claude.ai or the desktop app, open **Customize > Plugins**.
2. Select **Add > Add marketplace**, enter `dkoenawan/trellis`, and turn on **Sync automatically**.
3. Add the `trellis` plugin.
4. Start a new Claude Code session, signed in to the same account, on version 2.1.273 or later.

`claude plugin list` then shows `trellis@synced`. Install it this way only, not with a second copy from the command line.

The plugin does not install the [privacy guard](use-the-privacy-guard.md), which is a step of its own.

Drawings need Node and Chrome, and fetch their tools when they first run. Maps need [uv](https://docs.astral.sh/uv/), unless Graphify is already installed.

## Use it in a project

[Onboard the project](onboard-a-project.md) first. After that the `document`, [`design`](design-a-feature.md) and [`build`](build-a-feature.md) skills work there: they are for projects that run the [docs check](../reference/docs-check.md#set-it-up), and anywhere else their first step tells Claude to stop.

## Release a change

Before a release, run the cases in `evals/`. Where `claude plugin eval` can sandbox, this runs each with and without the plugin, and a skill that does no better than plain Claude is cut. The runs need `bubblewrap` and `socat` on Linux, and Node and uv installed outside your home directory:

```sh
claude plugin eval . --model sonnet --scaffold --allow-tools Write Edit Bash
```

Where it cannot sandbox, which includes an Ubuntu machine that blocks `bubblewrap`, run them with `claude -p` instead. It runs each case once, with the plugin, in a throwaway folder, on your Claude subscription:

```sh
evals/run.sh
```

It grades nothing. For each case, read its `graders/` against the reply and the folder that the script prints. These runs are not sandboxed: Claude gets a short list of commands, and no GitHub sign-in.

Then raise `version` in `.claude-plugin/plugin.json` and merge it, for any change to the skills, the check or the standards that your sessions should get. Projects run the check from `main`, so until then a session can hold older rules than the check that tests them.

With **Sync automatically** on, a new version arrives by itself. Start a new session to use it. If it has not arrived, select **Check for updates** on the Plugins page.

## Remove it

Open the plugin under **Customize > Plugins** and select **Remove**.
