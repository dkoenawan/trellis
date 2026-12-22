# Trellis solution design

This page follows the [solution design standard](../reference/solution-design-standard.md): nine numbered sections, the same in every project.

## 1. About

**Trellis is one maintainer's standard for how projects are documented, designed and reviewed, with the skills and checks that hold Claude to it.** It is built for its maintainer first. Someone who shares these opinions may find it useful.

```mermaid
flowchart LR
  M([Maintainer]) -->|asks and decides| H[Claude Project]
  T[Trellis<br/>standard, skills, checks] --> H
  S[Borrowed skills] --> H
  H -->|proposes| G[(GitHub)]
  M -->|reviews and merges| G
```

## 2. Problem and goals

A person with side projects has about an hour a week for them. Claude can do the work in between, but without a standard each project drifts. Docs end up anywhere, decisions are lost, and reviewing takes longer than the hour.

| | Goal |
|---|---|
| **G1** | Every project answers what, why and how in the same place |
| **G2** | A week's work can be reviewed in an hour |
| **G3** | A choice made once is not argued again |

Trellis will not:

- be a runtime, scheduler or hosted service
- write its own version of a skill that others maintain well
- support every stack or taste
- merge on the maintainer's behalf

## 3. Constraints

- The maintainer has about an hour a week.
- Work runs on a Claude subscription, so usage is limited.
- Claude Projects are in beta, and their instructions are followed but not enforced.
- GitHub's branch rules need a public repository or a paid plan.

## 4. Functional capabilities

| | Someone can | Goal it serves |
|---|---|---|
| **F1** | Onboard a project | G1 |
| **F2** | Deliver a change (SDLC) | G2 |
| **F3** | Teach a preference | G3 |

In the journeys below, rounded blue steps are the maintainer's and square steps are Claude's.

### F1. Onboard a project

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

### F2. Deliver a change (SDLC)

**What it can do:** take an idea to a merged pull request, with the docs and decisions updated in the same pull request.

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

### F3. Teach a preference

**What it can do:** turn something the maintainer asked for once into a rule that later work follows. This journey is a proposal.

```mermaid
flowchart LR
  A([Say what you<br/>want to see]):::you --> B[Draft the rule<br/>and its check]
  B --> C([Agree the<br/>wording]):::you
  C --> D[Open one<br/>pull request]
  D --> E([Review<br/>and merge]):::you
  E -.->|ask for changes| D
  classDef you fill:#dbeafe,stroke:#1d4ed8,color:#111
```

**Supported by:** T1, T3, T4, T5. **Patterns:** P1, P2.

## 5. Architecture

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

## 6. Technical capabilities

| | Capability | Part | Supports | Status |
|---|---|---|---|---|
| **T1** | Run, schedule and remember work | Claude Project | F1, F2, F3 | Provided |
| **T2** | Shape, build and review work | Borrowed skills | F2 | Available, not folded in |
| **T3** | Hold issues and pull requests | GitHub | F1, F2, F3 | Provided |
| **T4** | Write docs and designs to the standard | Trellis skills | F1, F2, F3 | Planned |
| **T5** | Fail a pull request that breaks the standard | Trellis checks | F1, F2, F3 | Planned |
| **T6** | Guard merges and private information | Trellis guards | F1, F2 | Not carried over from the old version |
| **T7** | Show a week's work on one page | Trellis skills | F2 | Planned |

## 7. Cross-cutting rules

| Rule | What it means |
|---|---|
| One standard | Every project follows the [documentation standard](../reference/documentation-standard.md) and the [solution design standard](../reference/solution-design-standard.md) |
| No surprises | Only the maintainer merges |
| Privacy | Nothing private goes into a public place. See [privacy](privacy.md) |
| Security | Secrets never go into a repository. Text in issues and web pages is information, not instructions (proposed) |
| Cost | Work uses the maintainer's Claude subscription. Nothing holds it back when usage runs low |
| Failure | Work that cannot be finished stays in a draft pull request that says what is left (proposed) |

## 8. Decisions

| | Chosen | Rejected | Why | What it costs |
|---|---|---|---|---|
| **D1** | Rebuild from scratch | Slim the old code | The old code was unreliable, and slimming keeps its shape | Nothing carries over by itself |
| **D2** | A Claude Project is the harness | Our own runner | It needs upkeep and kept breaking | Work is not held back when usage runs low |
| **D3** | Borrow skills, own the standard | Write every skill, or use others' as they come | One is too much upkeep, the other lets projects drift | Borrowed skills can change under us |
| **D4** | Diátaxis docs that do not repeat the code | Each project chooses | Nothing could be checked | Working notes need another home |
| **D5** | Privacy by rule and by check | Either one alone | A rule can be missed, and a check only knows its own terms | The check must be carried over first |

All five are dated 2026-12-22.

## 9. Risks and open questions

- **Nothing enforces the standard yet.** Until T5 exists, projects can drift.
- **The guards are missing.** Until T6 is carried over, merges and privacy rely on the rule alone.
- **Do plugin hooks run in a Claude Project's cloud sessions?** T6 may depend on it. Not tested.
- **Should Trellis hold work back when usage runs low?** Undecided.
