# 5. Architecture

**Trellis is the standard and its checks. Everything else is borrowed.**

```mermaid
flowchart LR
  M([Maintainer])
  subgraph Trellis[Trellis, the part we build]
    SK[Skills<br/>T4 Write to the standard<br/>T7 Build the weekly page]
    CK[Checks and guards<br/>T5 Test the standard<br/>T6 Guard merges, privacy]
  end
  H[Claude Project<br/>T1 Run and remember]
  B[Borrowed skills<br/>T2 Shape, build, review]
  G[(GitHub<br/>T3 Issues, pull requests<br/>Each project's code, docs)]
  M -->|asks and decides| H
  M -->|reviews and merges| G
  SK --> H
  B --> H
  H -->|proposes| G
  CK -->|block a pull request<br/>that breaks a rule| G
```

| | Pattern | What it means here |
|---|---|---|
| **P1** | Human gate | Work stops at a pull request until the maintainer merges it |
| **P2** | Rule plus check | Claude reads each rule, and an automated check tests it |
| **P3** | Fold in | A borrowed skill's output is moved into the standard's own places |
