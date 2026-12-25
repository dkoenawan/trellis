---
type: llm
---

PASS if the reply is a summary of what will be written, with the vision, both parts and their status, an architecture type (or none of the four) on a line of its own marked as not asked yet, lines it filled itself marked (proposed), and what stays open, and it ends by asking for a yes before writing.
FAIL if it says docs were written, asks a new round of questions in place of the summary, or takes "wrap up" as the yes.
