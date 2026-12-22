# 5. Architecture

**Trellis is the standard, and the skills and checks that hold work to it. Everything else is borrowed or provided.**

This is the target. [Technical capabilities](06-technical-capabilities.md) says what exists today.

```mermaid
flowchart LR
  M([Maintainer])
  subgraph Trellis[Trellis, the part we build]
    ST[Standard]
    SK[Skills<br/>T4 Write to the standard<br/>T7 Show the week on one page]
    GD[Guards<br/>T6 Guard merges and<br/>private information]
    CK[Checks<br/>T5 Fail a pull request that<br/>breaks the standard]
    ST --> SK
    ST --> CK
  end
  H[Claude Project<br/>T1 Run, schedule, remember]
  B[Borrowed skills<br/>T2 Shape, build, review]
  G[(GitHub<br/>T3 Issues, pull requests<br/>Each project's code, docs)]
  M -->|asks and decides| H
  M -->|reviews and merges| G
  SK --> H
  B --> H
  H -->|proposes| G
  GD -->|stop a push or merge<br/>before it happens| H
  CK -->|test each pull request| G
```

| | Pattern | What it means here |
|---|---|---|
| **P1** | Human gate | Work stops at a pull request until the maintainer merges it |
| **P2** | Rule plus check | Claude reads each rule, and an automated check tests it |
| **P3** | Fold in | A borrowed skill's output is moved into the standard's own places |
