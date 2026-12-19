---
date: 2026-12-15
type: risk
title: Manual mode has not run in a live session or written a real label
pr: #130
issue: #111
---

# Manual mode has not run in a live session or written a real label

| Checked | Not checked |
|---|---|
| Scripts against a `gh` stub | A live manual session from start to finish |
| A read-only query with real `gh`, a token count from a real transcript | Creating, adding and removing the label on GitHub |

- The run was unattended and could write only to its branch and PR.
- A failure in the handover or the label calls would first appear on real work.
- Try `/trellis:controller manual <n>` on a small issue before relying on it.

Evidence: tests/controller/manual_test.sh · trail row 2026-12-15T01:10:08Z (open) · PR #130
