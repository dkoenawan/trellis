# 5. Architecture

**Trellis is the standard, the skills that guide Claude to it, and the guardrails that stop what breaks it. Everything else is borrowed or provided.**

This is the target. [Technical capabilities](06-technical-capabilities.md) says what exists today. Green parts are the ones we build.

```mermaid
flowchart LR
  M([Maintainer])
  ST[Trellis standard]:::ours
  subgraph Skills[Skills guide]
    SK[Our skills<br/>T4]:::ours
    B[Borrowed skills<br/>T2]
  end
  subgraph Harness[Harness: Claude Code and Claude Projects, T1 and T8]
    CL[Model: Claude<br/>T9]
  end
  subgraph Guardrails[Guardrails stop]
    GD[Guards<br/>T6]:::ours
    CK[Checks<br/>T5]:::ours
  end
  G[(GitHub<br/>T3)]
  M -->|asks and decides| CL
  M -->|reviews and merges| G
  ST --> SK
  ST --> CK
  SK --> CL
  B --> CL
  CL -->|proposes| G
  GD -->|stop a push or merge<br/>before it happens| CL
  CK -->|test each pull request| G
  classDef ours fill:#dcfce7,stroke:#15803d,color:#111
```

- **Skills guide.** Claude can misread or skip one, because an instruction is ["a request, not a guarantee"](https://code.claude.com/docs/en/features-overview).
- **Guardrails stop.** They fail or block what breaks a rule, even when Claude skips a skill. On a private repository without a paid plan, a failed check shows but does not stop the merge (C4).
