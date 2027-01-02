# 6. Technical capabilities

| Part | | Capability | Provided by | Supports | Status |
|---|---|---|---|---|---|
| **Model** | **T9** | Read, reason and write | Claude | F1, F2, F3 | Live |
| **Harness** | **T1** | Run, schedule and remember work | Claude Code, Claude Projects | F1, F2, F3 | Live |
| | **T8** | Load Trellis's skills in every project | Claude Code | F1, F2, F3 | Live: the [plugin](../../how-to/install-the-plugin.md), with updates |
| **Skills** | **T2** | Follow skills and tools that others maintain | Matt Pocock's skills, Archify, bpmn-js (D18, D44) | F1, F2 | Partly: usable, not folded in |
| | **T4** | Follow Trellis's own skills | Trellis | F1, F2, F3 | Partly: `onboard` and `document`, tried on three real projects, `design` and `board` on one, and `build` on a throwaway one |
| **Guardrails** | **T5** | Fail a pull request that breaks the standard or targets another branch than the default | [Trellis checks](../../reference/docs-check.md) | F1, F2, F3 | Partly: runs on Trellis, on no other project yet |
| | **T6** | Stop a merge or a push of private information | Trellis guards, with Betterleaks (D60) | F1, F2, F3 | Partly: the [privacy guard](../../how-to/use-the-privacy-guard.md) checks pushes and `gh` writes where it is installed, and is not yet tried in a cloud environment ([#57](https://github.com/dkoenawan/trellis/issues/57)). Nothing stops a merge |
| **GitHub** | **T3** | Hold issues, pull requests and each project's board | GitHub | F1, F2, F3 | Live. Cloud threads cannot reach its boards, so board work runs on the maintainer's machine |

T7 is retired: it is now F2.5.
