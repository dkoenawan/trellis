# Install the Trellis plugin

**Add Trellis to your Claude account once, and Claude Code loads its skills on your own machine and in cloud threads.** It needs no copy in any project.

## Add it

1. In claude.ai or the desktop app, open **Customize > Plugins**.
2. Select **Add > Add marketplace**, enter `dkoenawan/trellis`, and turn on **Sync automatically**.
3. Add the `trellis` plugin.
4. Start a new Claude Code session, signed in to the same account, on version 2.1.273 or later.

`claude plugin list` then shows `trellis@synced`. Install it this way only, not with a second copy from the command line.

Drawings need Node and Chrome. Maps need [uv](https://docs.astral.sh/uv/), unless Graphify is already installed.

## Use it in a project

The `document` skill works only in a project that runs the [docs check](../reference/docs-check.md#set-it-up). Everywhere else it stops before doing anything.

## Release a change

Raise `version` in `.claude-plugin/plugin.json` and merge it. Installs keep the old copy until the version changes. If the new one does not arrive, select **Check for updates** on the Plugins page.

## Remove it

Open the plugin under **Customize > Plugins** and select **Remove**.
