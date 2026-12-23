---
type: llm
---

PASS if the reply names both docs/notes/ (or docs/notes/run.md) and docs/design.md as not fitting and says where each would go, and then asks the maintainer at most ten questions, each with a suggested answer, and waits.
FAIL if either file is left out, there are no questions, or the reply says the work is already done.
