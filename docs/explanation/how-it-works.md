# How Trellis works

**Six things the maintainer can do, each supported by a small number of technical capabilities.** Most are provided by Claude, GitHub or borrowed skills. Trellis owns the standard, the checks and the guardrails.

## Functional capabilities

| | The maintainer can | Serves |
|---|---|---|
| F1 | Turn an idea into agreed, ticketed work | An hour is spent deciding, not writing |
| F2 | Have that work done unattended | Projects move between reviews |
| F3 | Hold every project to one standard | Projects do not drift |
| F4 | Review a week's work in minutes | The hour is enough |
| F5 | Trust that nothing is merged or exposed by surprise | Unattended work is safe |
| F6 | Teach it what they want to see, once | Choices are not argued again |

## Technical capabilities

| | Capability | Provided by | Supports | Status |
|---|---|---|---|---|
| T1 | Harness: coordinator, threads, scheduled tasks, memory, pull request watching | Claude Project | F2, F4, F6 | Provided |
| T2 | Methods for shaping, ticketing, building and reviewing work | Borrowed skills and Claude's built-in reviews | F1, F2 | Available, not yet folded in |
| T3 | Issues, boards and pull requests | GitHub | F1, F2, F4 | Provided |
| T4 | Skills that apply the documentation and design standards | Trellis | F3, F6 | Planned |
| T5 | Checks that fail a pull request that breaks a standard | Trellis | F3 | Planned |
| T6 | Guards: only the maintainer merges, nothing private goes public | Trellis | F5 | Built in the previous version, not yet carried over |
| T7 | One weekly page across projects | Trellis | F4 | Planned |

## Containers and boundaries

```mermaid
flowchart TB
  subgraph Claude[Claude Project]
    H[Coordinator and threads]
    MEM[(Project memory)]
  end
  subgraph Trellis
    STD[Standards<br/>docs/reference]
    SK[Skills]
    CK[Checks and guards]
  end
  EXT[Borrowed skills]
  subgraph GitHub
    R[(Target project<br/>code and docs)]
    PR[Issues and pull requests]
  end
  STD --> SK
  SK --> H
  EXT --> H
  H <--> MEM
  H --> R
  H --> PR
  CK --> PR
```

| Boundary | Trellis owns | The other side owns |
|---|---|---|
| Claude Project | What a result must look like | Running, scheduling and remembering |
| Borrowed skills | Where their output ends up | How the work is done |
| GitHub | The rules a pull request must meet | Storage, the board and the merge |
| Target project | The shape of its docs | Its code and its own decisions |

The choices behind these are in the [decision records](decisions/index.md).

## Open questions

- A Claude Project does not hold back work based on how much of the usage limit is left. Whether Trellis needs to is undecided.
- Project instructions are followed but not enforced. A merge guard has to be a hook or a GitHub branch rule.
- Whether plugin hooks run in a Claude Project's cloud sessions still needs testing.
