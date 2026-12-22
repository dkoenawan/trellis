# What Trellis is, and why

**Trellis is one maintainer's standard for how projects are documented, designed and reviewed, plus the skills that hold Claude to it.** A Claude Project runs the work.

```mermaid
flowchart LR
  M([Maintainer<br/>decides, reviews, merges]) --> H[Claude Project<br/>runs the work]
  T[Trellis<br/>the standard, skills and checks] --> H
  S[Borrowed skills<br/>how work gets done] --> H
  H --> G[(GitHub<br/>issues and pull requests)]
  G --> M
```

## Problem

A person with side projects has about an hour a week for them. Claude can do the work in between, but without a standard each project drifts. Docs end up anywhere, decisions are lost, and reviewing takes longer than the hour.

## Who it is for

The maintainer first. Someone who shares these opinions may find it useful.

## Success looks like

- A week's work on a project can be reviewed in an hour.
- Every project answers what, why and how in the same place.
- A choice made once is not argued again, because it is on record.

## Non-goals

- A runtime, scheduler or hosted service. The Claude Project does that.
- Writing its own version of a skill that others maintain well.
- Supporting every stack or taste.
- Merging on the maintainer's behalf.
