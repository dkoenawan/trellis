---
name: document
description: Use when writing or changing docs, a solution design or a decision, or before a pull request that changes behaviour, in a project that has .github/workflows/trellis.yml. Not for other projects.
---

# Document to the Trellis standard

## 1. Only in an onboarded project

This skill loads wherever the plugin does, including other people's work. **Always run this command first, even if you have already seen the workflow file.** Another tool can use the same file name.

```bash
grep -qsE "^[ -]*uses: *[\"']?(dkoenawan/trellis/check@|\./check[\"']?[[:space:]]*(#|\$))" "$(git rev-parse --show-toplevel)/.github/workflows/trellis.yml" && echo onboarded || echo not onboarded
```

**If it says `not onboarded`, stop here.** Carry on with the task by the project's own conventions. Add nothing from Trellis to it: no files, no layout, no mention in a commit or pull request. If the person asked for this skill by name, tell them in one line that the project is not onboarded.

If it says `onboarded`, run every command below from the repository root.

## 2. Read the rules

- [Documentation standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/documentation-standard.md): where pages go and what they hold.
- [Solution design standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/solution-design-standard.md): read it when the change touches `docs/explanation/solution-design/`.
- [Privacy](${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md): read it when the repository is public, or you cannot tell.

The steps below are how to follow them.

## 3. Find the page that owns each fact

List what the change made new, different or untrue. For each one:

- Search before you write, for each name, command or setting you touched: `git grep -in "<name>" -- docs README.md CLAUDE.md`.
- When a value changed, search for the **old** one too, in digits and in words: `git grep -inwE "10|ten" -- docs README.md CLAUDE.md`.
- Change the page that already holds the fact, and link to it from elsewhere. Start a new page only when none does, and add it to `docs/index.md`.
- A choice that shapes later work is a row in `solution-design/08-decisions.md`. Its status is `Proposed` with the date. Write `Agreed` only after the person has agreed to that choice.

**Then always run [Graphify](references/tools.md#graphify-finds-pages)**, which can find pages the text search missed:

```bash
export GRAPHIFY_OUT="$(mktemp -d)"
if command -v graphify >/dev/null; then trellis_map() { graphify "$@"; }; else trellis_map() { uvx --from graphifyy==0.9.132 graphify "$@"; }; fi
trellis_map update . --no-cluster && trellis_map query "<what changed, in words and file names>"
```

If it cannot run, carry on with the text search and say in your handover that Graphify did not run.

If no page is wrong and there is nothing new to say, change nothing and say so.

## 4. Write

Read [page types](references/page-types.md) before you write or reshape a page.

Write without asking first. Where only the maintainer knows the answer, and the code, the issue and the conversation do not say, put `Not agreed yet` where the answer goes. Then, unless `onboard` has already asked, ask about them, the ones that change the design first, each with a suggested answer. Other gaps stay marked. Never make up a goal, a reason or a decision. During onboarding, fill gaps as `onboard` says instead.

If design files are missing, copy the missing ones from `${CLAUDE_PLUGIN_ROOT}/skills/document/assets/solution-design/` into `docs/explanation/solution-design/`, never over a file that is there. Then fill them in.

## 5. Draw

Redraw every drawing the change made wrong, and add one where something moves. Draw with [Archify](references/tools.md#archify-draws), unless the person asks for [another tool, or no picture](references/tools.md#another-tool-or-no-picture). Look at the picture before you commit it.

## 6. Check

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --base origin/main
```

Use the project's default branch if it is not `main`. Fix every failure, and read every warning. Do not add an exception or delete a page to get a pass unless the maintainer agrees.

## 7. Review

The check tests shape, not truth, so a passing check does not finish the work.

- **A new or rewritten page:** start a fresh subagent that has not seen your reasoning. Ask it whether each claim is true of the code, the page is one type, it answers its reader, and on a public project, whether it gives away anything private. Fix what it finds. If you cannot start one, review the page yourself and say so.
- **A new or rewritten design:** the same reviewer also says what is missing, so tell it to work in this order. First read the README, `CLAUDE.md`, the files they point to and, after an onboarding, the agreed summary, and list the main parts and patterns those name. Main parts are the things the project looks after, not its software: list each under the project's own name. Only then open the design, and mark each one found or missing in `01` and in `04`. Report every part or pattern that is missing, and name every pattern in it that could not be looked up elsewhere.
- **A small edit:** reread it against the diff yourself.

## 8. Hand over

The pages go in the same pull request as the change. Say which page to read first, and who reviewed each new page. While a gap or an out-of-date drawing is left, the pull request stays a draft and says which.
