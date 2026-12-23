# 1. About

**Trellis is one maintainer's standard for how projects are documented, designed and reviewed, with skills that guide Claude and guardrails that hold the work to it.** It is built for its maintainer first. Someone who shares these opinions may find it useful.

- **Harness:** what runs Claude and remembers the work. Here it is [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) and [Claude Projects](https://code.claude.com/docs/en/claude-projects).
- **Borrowed skills:** skills that others maintain, such as pstack from [cursor/plugins](https://github.com/cursor/plugins).

```mermaid
flowchart LR
  M([Maintainer]) -->|asks and decides| H[Claude Code and<br/>Claude Projects]
  T[Trellis<br/>standard, skills, guardrails] --> H
  S[Borrowed skills] --> H
  H -->|proposes| G[(GitHub)]
  T -->|checks pull requests| G
  M -->|reviews and merges| G
```
