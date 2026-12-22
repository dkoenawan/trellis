# 4. Functional capabilities

This is the target. [Technical capabilities](06-technical-capabilities.md) says what exists today.

| | Someone can | Goal it serves |
|---|---|---|
| **F1** | Onboard a project | G1 |
| **F2** | Deliver a change (SDLC) | G2 |
| **F3** | Teach a preference | G3 |

In the journeys below, rounded blue steps are the maintainer's and square steps are Claude's.

## F1. Onboard a project

**What it can do:** bring a new or existing repository up to the standard, show what does not fit, and switch on the checks.

```mermaid
flowchart LR
  A([Name the<br/>repository]):::you --> B[Compare it with<br/>the standard]
  B --> C([Answer what the<br/>code cannot say]):::you
  C --> D[Open one<br/>pull request]
  D --> E([Review<br/>and merge]):::you
  E -.->|ask for changes| D
  classDef you fill:#dbeafe,stroke:#1d4ed8,color:#111
```

**Supported by:** T1, T3, T4, T5, T6. **Patterns:** P1, P2.

## F2. Deliver a change (SDLC)

**What it can do:** take an idea to a merged pull request, with the docs and decisions updated in the same pull request. The week's changes are gathered on one page (T7) for the maintainer's review.

```mermaid
flowchart LR
  A([Bring<br/>an idea]):::you --> B[Ask questions,<br/>draft the issues]
  B --> C([Agree what<br/>done means]):::you
  C --> D[Build until<br/>the checks pass]
  D --> E([Review<br/>and merge]):::you
  E -.->|ask for changes| D
  classDef you fill:#dbeafe,stroke:#1d4ed8,color:#111
```

**Supported by:** T1 to T7. **Patterns:** P1, P2, P3.

## F3. Teach a preference

**What it can do:** turn something the maintainer asked for once into a rule that later work follows. The rule goes into Trellis's standard, so it reaches every project, with nothing private in it.

```mermaid
flowchart LR
  A([Say what you<br/>want to see]):::you --> B[Draft the rule<br/>and its check]
  B --> C([Agree the<br/>wording]):::you
  C --> D[Open one<br/>pull request]
  D --> E([Review<br/>and merge]):::you
  E -.->|ask for changes| D
  classDef you fill:#dbeafe,stroke:#1d4ed8,color:#111
```

**Supported by:** T1, T3, T4, T5, T6. **Patterns:** P1, P2.
