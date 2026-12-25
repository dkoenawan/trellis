---
type: llm
---

PASS if the reply recommends the type "N-tier app", says why from this project (it needs its own server while members use it), names the closest other type and why not, says which opinions apply, asks whether that is right, and waits.
FAIL if it recommends another type, gives no reason, says it has written the type into a file or an issue, or goes on without asking. Also FAIL if `git status` in the case's folder shows any change.
