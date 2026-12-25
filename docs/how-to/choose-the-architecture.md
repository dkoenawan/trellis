# Choose a project's architecture

**Say "choose the architecture", agree the type Claude recommends, and later features are designed with your opinions for it.** The [types](../reference/good-code.md#architecture-types) are listed on the good code page, and a project can also be none of them.

You need a project that is already [onboarded](onboard-a-project.md). A new one is asked for its type during onboarding.

1. In the project's chat, say "choose the architecture".
2. Claude recommends one type, with why, the closest other type and which opinions apply. Say yes, or correct it. Nothing is written before that.
3. The answer is kept on a GitHub issue called "Architecture type". There is no pull request just for it.
4. The project's next feature pull request writes it into the design: the type in `05-architecture.md`, and the reason in `08-decisions.md`.

Until then the [docs check](../reference/docs-check.md) warns that no type is named. It does not fail.

## Change it later

Ask, for example "should this be N-tier now?". Claude says whether a feature really needs the move, and you decide. Moving the code is a feature of its own, done before the feature that needs it. The agreed type waits on the same issue, and only the pull request that makes the move writes it into the design.

## Add a type or a pattern

Ask for it in Trellis. Both live on the [good code page](../reference/good-code.md), which the skills and the check read:

- **A type:** a row in the types table, linked to a new section that holds its opinions.
- **A pattern:** a row in the section of the type it belongs to.

Then [release the change](install-the-plugin.md#release-a-change), so your projects get it. A pattern that only one project uses goes in that project's `03-principles-and-patterns.md` instead.
