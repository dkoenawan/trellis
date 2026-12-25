# 5. Architecture

**An [agent harness](../../reference/good-code.md#agent-harness): the standard, the skills that guide Claude to it, and the guardrails that stop what breaks it. Everything else is borrowed or provided.**

This is the target. [Technical capabilities](06-technical-capabilities.md) says what exists today.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/05-parts-dark.svg">
  <img alt="The standard feeds our skills and the checks. Our skills and borrowed skills guide the model, Claude, which runs inside the harness and proposes changes on GitHub. Guards stop a push or merge, and checks test each pull request. The maintainer asks and decides, then reviews and merges." src="drawings/05-parts-light.svg">
</picture>

- **The harness runs the model.** It is Claude Code and Claude Projects, which Trellis uses as they are. Trellis is a harness in the other sense, the type that shapes how agents work.
- **Skills guide.** Claude can misread or skip one, because an instruction is ["a request, not a guarantee"](https://code.claude.com/docs/en/features-overview).
- **Guardrails stop.** They fail or block what breaks a rule, even when Claude skips a skill. On a private repository without a paid plan, a failed check shows but does not stop the merge (C4).
