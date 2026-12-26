# Choose a project's architecture

**Say "choose the architecture", agree the type Claude recommends, and merge the small pull request that writes it into the design. Later features are designed with your opinions for it.** The [types](../reference/good-code.md#architecture-types) are listed on the good code page, and a project can also be none of them.

You need a project that is already [onboarded](onboard-a-project.md). A new one is asked for its type during onboarding.

1. In the project's chat, say "choose the architecture".
2. Claude recommends one type, with why, the closest other type and which opinions apply. Say yes, or correct it. Nothing is written before that.
3. Claude opens a small pull request of its own: the type in `05-architecture.md`, and the reason in `08-decisions.md`. If Claude is already changing code, it goes in that pull request. If code has to move first, see [below](#change-it-later).
4. Merge it. Until you do, a new chat does not see the type.

Until then the [docs check](../reference/docs-check.md) warns that no type is named. It does not fail.

## Change it later

Ask, for example "should this be N-tier now?". Claude says whether a feature really needs the move, and you decide. A change that moves no code, such as a correction, is written the same way as the first choice. If the type stays as it is, nothing is written, and Claude closes the issue for a move you have dropped.

When code has to move, the design must not describe it early. Moving it is a feature of its own, done before the feature that needs it. Until then the agreed type waits on a GitHub issue called "Architecture type".

When you want the move made, ask Claude to build it and name the issue. The pull request that moves the code writes the type into the design and closes the issue. Other changes read the type from the design and do not look for the issue, so it stays open until then.

## Add a type or a pattern

Ask for it in Trellis. Both live on the [good code page](../reference/good-code.md), which the skills and the check read:

- **A type:** a row in the types table, linked to a new section that holds its opinions.
- **A pattern:** a row in the section of the type it belongs to.

Then [release the change](install-the-plugin.md#release-a-change), so your projects get it. A pattern that only one project uses goes in that project's `03-principles-and-patterns.md` instead.
