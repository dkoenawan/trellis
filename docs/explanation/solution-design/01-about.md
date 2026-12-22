# 1. About

**Trellis is one maintainer's standard for how projects are documented, designed and reviewed, with the skills and checks that hold Claude to it.** It is built for its maintainer first. Someone who shares these opinions may find it useful.

- **Claude Project:** a [project in Claude Code](https://code.claude.com/docs/en/claude-projects), where Claude runs and remembers the work. Trellis calls it the harness.
- **Borrowed skills:** skills that others maintain, such as pstack from [cursor/plugins](https://github.com/cursor/plugins).

```mermaid
flowchart LR
  M([Maintainer]) -->|asks and decides| H[Claude Project]
  T[Trellis<br/>standard, skills, checks] --> H
  S[Borrowed skills] --> H
  H -->|proposes| G[(GitHub)]
  T -->|checks pull requests| G
  M -->|reviews and merges| G
```
