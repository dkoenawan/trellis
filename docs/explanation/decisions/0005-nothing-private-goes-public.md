# 0005. Nothing private goes into a public place

Date: 2026-12-22. Status: Accepted.

## Context

Work spans private and public repositories, and unattended runs write text in both.

## Decision

Follow the [privacy rule](../privacy.md), and back it with an automated check.

## Alternatives

- **The rule alone.** Rejected: it can be missed.
- **A check alone.** Rejected: it only catches terms it knows.

## Consequences

The check has to be carried over from the previous version before this repository takes unattended work.
