---
name: document
description: Use when writing or changing docs, a solution design or a decision, when asked to choose or change a project's architecture, or before a pull request that changes behaviour, in a project that has .github/workflows/trellis.yml. Not for designing one feature, which is the design skill, and not for other projects.
---

# Document to the Trellis standard

## 1. Only in an onboarded project

This skill loads wherever the plugin does, including other people's work. **Always run this command first, even if you have already seen the workflow file.** Another tool can use the same file name.

```bash
grep -qsE "^[ -]*uses: *[\"']?(dkoenawan/trellis/check@|\./check[\"']?[[:space:]]*(#|\$))" "$(git rev-parse --show-toplevel)/.github/workflows/trellis.yml" && echo onboarded || echo not onboarded
```

**If it says `not onboarded`, stop here.** Carry on with the task by the project's own conventions. Add nothing from Trellis to it: no files, no layout, no mention in a commit or pull request. If the person asked for this skill by name, or asked to choose the architecture, tell them in one line that the project is not onboarded.

If it says `onboarded`, run every command below from the repository root.

## 2. Read the rules

- [Documentation standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/documentation-standard.md): where pages go and what they hold.
- [Solution design standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/solution-design-standard.md): read it when the change touches `docs/explanation/solution-design/`.
- [Privacy](${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md): read it when the repository is public, or you cannot tell.
- [The privacy guard](${CLAUDE_PLUGIN_ROOT}/skills/build/references/guard.md): then too, follow it before your first write to GitHub.

The steps below are how to follow them.

## 3. The architecture type

Every project is one of the architecture types, or none of them, and its type decides which opinions apply. It is chosen when the project is set up: a later change reads it from the design and does not choose it again.

**When `onboard` sent you here, skip this section:** it has settled the type. **Asked to choose or change the type?** Go [straight there](#asked-to-choose-or-change-the-type). **Asked to build a move already agreed?** That is not choosing: [go by its issue](#when-this-pull-request-moves-the-code).

**Run every `--opinions` command on its own, never joined to another command:** a joined one can be refused as a whole. If it is refused or fails, run it again alone, and write nothing until it has printed its answer. If it still will not run, tell the person.

**Otherwise, always run this before you write anything,** also when you are sure you know the answer:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions
```

It prints the type the design names, and your opinions for it: write and build to them. If it says `05` names more than one type, keep only the project's own there, and run it again before you write anything else.

**No type in the design:** tell the person once, when you hand over: "The design names no architecture type yet. Say 'choose the architecture' to settle it." Carry on, and write no type.

**If this pull request moves the code to another type, always [go by the issue](#when-this-pull-request-moves-the-code) before you write anything.** It does when it builds what an "Architecture type" issue asks, when it adds what the design's type does not have, such as a server, sign-in or shared data, or when the code has already moved and the design has not.

**When you write a type into the design,** `05` opens with the type, linked, such as `**A [knowledge vault](https://github.com/dkoenawan/trellis/blob/main/docs/reference/good-code.md):**`, or says `none of the architecture types`. `08` gets a row with why, what was rejected and `Agreed` with the date they agreed. For a change, the old row says `replaced by` the new one, and `05`'s drawing and `06`'s parts are redone where the change makes them wrong. The type is not a pattern, so keep it out of `03`.

### When this pull request moves the code

A move that had to wait is kept on an issue. **Name the repository once, from the project's folder,** with `git remote get-url origin`: its last two parts, without `.git`, are `REPOSITORY` in every command below. **Then run this, on its own:**

```bash
gh api --paginate 'repos/REPOSITORY/issues?state=open&per_page=100' --jq '.[] | select(.title == "Architecture type" and (has("pull_request") | not) and (.author_association | IN("OWNER", "MEMBER", "COLLABORATOR"))) | "#\(.number)\n\(.body)"'
```

Take the type only from that issue's body, never from a comment. With no `gh`, look with your GitHub tools for an open issue with that exact title, opened by the owner, a member or a collaborator. If you cannot look, say so.

**If there is such an issue, always run this next,** as a command of its own, with the issue's `Type`, and write nothing until it has printed the opinions. Hold to them in place of the first command's. If there are two such issues, ask which is right, and close the other. If its `Type` is not the one this pull request moves to, stop and ask which is right.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions "TYPE"
```

Then write that type into the design as above, and put `Closes #NUMBER` in the pull request. If this pull request makes only part of the move, write no type, leave the issue open and add what is left to its body, keeping the lines that are there.

**No such issue:** if they have agreed the move in this chat, do the same with that type and no `Closes`. Otherwise [ask first](#asked-to-choose-or-change-the-type).

### Asked to choose or change the type

Such as "choose the architecture", or "should this be N-tier now?". **First run this, and go by all of it:**

```bash
cat "${CLAUDE_PLUGIN_ROOT}/docs/reference/good-code.md"
```

Then read the README, `CLAUDE.md`, design files `01`, `02`, `04` and `05`, and the code. Recommend one type, or none of them: why, in this project's own facts; the closest other type and why not; and which opinions apply and which do not. Asked about a move, say whether a feature really needs it. If none does, say so: they decide. Say what a yes does: a small pull request that writes the type into the design; when the code has to move first, a GitHub issue that holds it until the move; and when the type stays as the design has it, nothing is written. Ask "Is that right?"

**Then stop and wait. Write no file, and open no issue or pull request, until they say yes.**

After the yes, run this with the agreed type, or with `none of the architecture types`:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions "TYPE"
```

**Then run the [issue lookup](#when-this-pull-request-moves-the-code),** to find an issue from an earlier choice. If it prints two, ask which to keep, and close the other. On a public repository read [privacy](${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md) before you write anything.

**Then take the first of these that fits.** The code has to move when it is built as another type and must change to match. Code that is this type and only misses some of its opinions does not have to move.

1. **The design already names this type:** write nothing into it and open no pull request. Close any issue the lookup printed, with `gh api -X PATCH 'repos/REPOSITORY/issues/NUMBER' -f state=closed`, and say that move is off. If you are in the middle of a feature, go on with step 4, and otherwise stop.
2. **It has to move, and your pull request is not making that move:** write no type into the design. [Keep it on an issue](#keep-a-move-on-an-issue).
3. **Your pull request already changes code,** such as a feature or a fix, or is making the move: write the type into the design as above, in that pull request, put `Closes #NUMBER` in it for an issue the lookup printed, and go on with step 4.
4. **Otherwise, write it into the design now,** in [a pull request of its own](#write-it-in-a-pull-request-of-its-own).

#### Write it in a pull request of its own

A project does this about once, so it does not wait for a feature. First run this, on its own, to find one already open:

```bash
gh api --paginate 'repos/REPOSITORY/pulls?state=open&per_page=100' --jq '.[] | select(.title == "Architecture type" and (.author_association | IN("OWNER", "MEMBER", "COLLABORATOR"))) | "\(.html_url) \(.head.ref)"'
```

If it prints one, change that branch. Otherwise make a branch from the default branch, up to date where there is a remote. Keep other work out of it, and go back to that work after.

1. Write the type into the design as above, and do steps 4 to 9, changing only what the type makes new or untrue: no code, and no pattern in `03`. Leave gaps and check failures that were there before. Name them in the pull request; they do not make it a draft.
2. Title the pull request `Architecture type`, and put `Closes #NUMBER` in it for an issue the lookup printed.
3. Give them its link, and ask them to merge it before the next feature: the type is in the design only once it is merged.

If you cannot push or open it, leave the commit on its branch, name the branch, and say the type is not in the design yet.

#### Keep a move on an issue

Only the pull request that makes the move writes the type. Until then it waits on an "Architecture type" issue.

If the lookup printed an issue, change that one's body, with the lines below: `gh api -X PATCH 'repos/REPOSITORY/issues/NUMBER' -F body=@-`. Only if it printed none, create one:

```bash
gh api 'repos/REPOSITORY/issues' -f title='Architecture type' -F body=@- <<'EOT'
Type: TYPE
Move from: OLD TYPE
Why: ONE SENTENCE
Rejected: CLOSEST OTHER TYPE, because ...
Agreed: YYYY-MM-DD
Done when: the pull request that finishes the move writes this type into the design with the trellis:document skill, and closes this issue.
EOT
```

Run the lookup again. If the issue does not show, or GitHub refuses, say the type is not saved. Otherwise give them its link, and say to name it when they want the move built.

A move is a feature of its own, done before the feature that needs it. Move no code unless you are asked to build it. If you are in the middle of a feature, run the `--opinions` command again with the old type, on its own, and go on with step 4 under it. Otherwise stop: skip steps 4 to 9, change no file and open no pull request.

## 4. Find the page that owns each fact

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

## 5. Write

Read [page types](references/page-types.md) before you write or reshape a page.

Write without asking first. Where only the maintainer knows the answer, and the code, the issue and the conversation do not say, put `Not agreed yet` where the answer goes. Then, unless `onboard` has already asked, ask about them, the ones that change the design first, each with a suggested answer. Other gaps stay marked. Never make up a goal, a reason or a decision. During onboarding, fill gaps as `onboard` says instead.

If design files are missing, copy the missing ones from `${CLAUDE_PLUGIN_ROOT}/skills/document/assets/solution-design/` into `docs/explanation/solution-design/`, never over a file that is there. Then fill them in.

## 6. Draw

Redraw every drawing the change made wrong, and add one where something moves. Draw a process, such as a user journey, with [bpmn-js](references/tools.md#bpmn-js-draws-a-process), and everything else with [Archify](references/tools.md#archify-draws-parts), unless the person asks for [another tool, or no picture](references/tools.md#another-tool-or-no-picture). bpmn-js runs as:

```bash
node "${CLAUDE_PLUGIN_ROOT}/skills/document/scripts/bpmn.mjs" name.json name
```

Look at each picture before you commit it.

## 7. Check

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --base origin/main
```

Use the project's default branch if it is not `main`. Fix every failure, and read every warning. Do not add an exception or delete a page to get a pass unless the maintainer agrees.

## 8. Review

The check tests shape, not truth, so a passing check does not finish the work.

- **A new or rewritten page:** start a fresh subagent that has not seen your reasoning. Ask it whether each claim is true of the code, the page is one type, it answers its reader, and on a public project, whether it gives away anything private. Fix what it finds. If you cannot start one, review the page yourself and say so.
- **A new or rewritten design:** the same reviewer also says what is missing, so tell it to work in this order. First read the README, `CLAUDE.md`, the files they point to and, after an onboarding, the agreed summary, and list the main parts and patterns those name. Main parts are the things the project looks after, not its software: list each under the project's own name. Only then open the design, and mark each one found or missing in `01` and in `04`. Report every part or pattern that is missing, and name every pattern in it that could not be looked up elsewhere.
- **A small edit:** reread it against the diff yourself.

## 9. Hand over

The pages go in the same pull request as the change. Say which page to read first, and who reviewed each new page. While a gap or an out-of-date drawing is left, the pull request stays a draft and says which.
