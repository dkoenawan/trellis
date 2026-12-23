---
name: document
description: Use when writing or changing docs, a solution design or a decision, or before a pull request that changes behaviour, in a project that has .github/workflows/trellis.yml. Not for other projects.
---

# Document to the Trellis standard

## 1. Only in an onboarded project

This skill loads wherever the plugin does, including other people's work. Run this first:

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

- Search before you write. Run `git grep -in "<name>" -- docs README.md CLAUDE.md` for each name, command or setting you touched, then use [Graphify](references/tools.md#graphify-finds-pages). Neither finds everything.
- Change the page that already holds the fact, and link to it from elsewhere. Start a new page only when none does, and add it to `docs/index.md`.
- A choice that shapes later work is a row in `solution-design/08-decisions.md`.

If no page is wrong and there is nothing new to say, change nothing and say so.

## 4. Write

Read [page types](references/page-types.md) before you write or reshape a page.

Write without asking first. Where only the maintainer knows the answer, and the code, the issue and the conversation do not say, put `Not agreed yet` where the answer goes. Then ask in one round, ten questions at most, the ones that change the design first, each with a suggested answer. Other gaps stay marked. Never make up a goal, a reason or a decision.

If design files are missing, copy the missing ones from `${CLAUDE_PLUGIN_ROOT}/skills/document/assets/solution-design/` into `docs/explanation/solution-design/`, never over a file that is there. Then fill them in.

## 5. Draw

Redraw every drawing the change made wrong, and add one where something moves. See [Archify](references/tools.md#archify-draws). Look at the picture before you commit it.

## 6. Check, then review

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --base origin/main
```

Use the project's default branch if it is not `main`. Fix every failure, and read every warning. Do not add an exception or delete a page to get a pass unless the maintainer agrees.

The check tests shape, not truth. For a new or rewritten page, have a fresh subagent that has not seen your reasoning test it: is each claim true of the code, is it one page type, does it answer its reader, and on a public project, does it give away anything private. For a small edit, reread it against the diff yourself.

## 7. Hand over

The pages go in the same pull request as the change. Say which page to read first. While a gap or an out-of-date drawing is left, the pull request stays a draft and says which.
