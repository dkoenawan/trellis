---
name: onboard
description: Use when the person asks to onboard a named repository to Trellis, or to bring it up to the Trellis standard. Not for ordinary requests to write or fix docs.
---

# Onboard a project

One pull request brings a repository to the Trellis standard and switches the docs check on, and the project's board is set up. The person reviews and merges it. Onboarding happens once and everything later builds on it, so get it right rather than fast. Do the steps in order, and run every command shown.

Given with the command, a repository or answers: $ARGUMENTS

## 1. The repository

Onboard only a repository the person asked you to onboard, never one that was only mentioned. If it is not clear which one, ask. If it is not the folder you are in, get it, and work from its root.

```bash
grep -qsE "^[ -]*uses: *[\"']?(dkoenawan/trellis/check@|\./check[\"']?[[:space:]]*(#|\$))" "$(git rev-parse --show-toplevel)/.github/workflows/trellis.yml" && echo onboarded || echo not onboarded
git fetch -q origin 2>/dev/null
git branch --show-current
git branch -a --list '*trellis-onboard'
gh pr list --state open --search '"Onboard to Trellis" in:title' --json url,headRefName,isCrossRepository --jq 'map(select(.isCrossRepository | not))'
ls .github/workflows/trellis.yml 2>/dev/null
cat "$(git rev-parse --git-path trellis-onboard.md)" 2>/dev/null
```

**In a cloud thread you were given a branch: use it wherever this says `trellis-onboard`.** Until it holds commits of yours, saved rounds or changes, no `trellis-onboard` branch is there yet. A half-done onboarding may be on another thread's branch, so its pull request matters: `[]` means none is open, and an error from `gh` means the lookup did not happen, so look with your GitHub tools. A pull request from a fork is not an onboarding.

The saved file records the asking. Its **last heading** of the form `## Round N`, `## Answers N` or `## Agreed` says where it stands.

Take the first that fits:

- **The person merged the onboarding, or asks about blocking merges:** go to step 10.
- **The last heading is `## Round N`:** that round is waiting. Switch to `trellis-onboard`. If the person has now answered it, save the answers as step 4 shows, read what step 3 names and go on with step 4. If not, send the round again and wait.
- **The last heading is `## Answers N`:** switch to `trellis-onboard`, read what step 3 names and go on with step 4.
- **The last heading is `## Agreed`:** asking is over. Switch to `trellis-onboard` and carry on where the branch stopped, from step 5.
- **The person pasted earlier rounds and answers:** treat them as the saved file, and go by the same cases.
- **An open pull request is titled "Onboard to Trellis":** an onboarding is under way. Work from its branch, or merge that branch into the one you were given, and carry on there. Do not open a second one: push your commits to its branch (`git push origin HEAD:BRANCH`). Only if that is refused, open one from your branch and ask the person to close the old one.
- **A `trellis-onboard` branch is listed and not merged:** an onboarding is under way. Switch to it. Changes on it are yours, so skip the clean-tree rule in step 2, and do not ask again what the person has answered. If it has commits or changes of its own, carry on from there. With neither, and no rounds saved or pasted, nothing is agreed: go to step 3.
- **`onboarded`:** do not onboard again. Run the check in step 3 and [set up the board](#8-set-up-the-board), which only adds what is missing. Tell the person only what has drifted and what the board got, and stop.
- **`not onboarded`, but `trellis.yml` exists:** it belongs to something else. Tell the person and stop.

## 2. Make room

```bash
git status --porcelain
git remote get-url origin
for t in python3 node graphify uvx gh; do command -v "$t" >/dev/null && echo "$t yes" || echo "$t no"; done
```

Stop and say what is missing if there is no `python3`, no `node`, or neither `graphify` nor `uvx`. If `git status` shows changes, they are not yours: say so and stop. A repository with no commit needs a first one: say so and stop.

Ask GitHub for the default branch and whether the repository is public. Take `OWNER/REPO` from the remote, and use the GitHub tools you have if there is no `gh`:

```bash
gh api repos/OWNER/REPO --jq '.default_branch, .visibility'
```

**If it is public, or you cannot tell, read [privacy](${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md) and [the guard rule](${CLAUDE_PLUGIN_ROOT}/skills/build/references/guard.md) now,** and follow the rule before your first write. It applies to the branch, commits, issues and pull request as much as to the pages.

Then branch from the default branch. With no remote, leave out the fetch and the last word:

```bash
git fetch origin && git switch --no-track -c trellis-onboard origin/DEFAULT_BRANCH
```

In a cloud thread, stay on the branch you were given.

## 3. Compare

Change nothing yet. First see what the check says. It fails on a project that is not onboarded, and that list is the start of the gap:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" .
```

Read the [documentation standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/documentation-standard.md) and the [solution design standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/solution-design-standard.md). Read the README, `CLAUDE.md`, the docs and the code. **Also read the design and spec files that the README and `CLAUDE.md` point to.** Any of these can be out of date about what the project is for, or describe an app that is being retired. Then map which pages describe which code:

```bash
export GRAPHIFY_OUT="$(mktemp -d)"
if command -v graphify >/dev/null; then trellis_map() { graphify "$@"; }; else trellis_map() { uvx --from graphifyy==0.9.132 graphify "$@"; }; fi
trellis_map update . --no-cluster && trellis_map query "<the main parts of the project, by name>"
```

The map is a short list, so search the text too. If it cannot run, say so in the pull request. Do not run `graphify install`.

Every gap in the templates fails the check until it is filled. List them:

```bash
grep -n "Not agreed yet" "${CLAUDE_PLUGIN_ROOT}"/skills/document/assets/solution-design/*.md
```

Decide now how **each line** gets filled:

- **The code or the docs answer it.** Take it from them, also where the README and the code disagree.
- **Only the person can decide it,** and nothing written does: the architecture type, the problem, the goals and how to check them, what it will not do, the constraints in `02`, and any other choice that changes the design. These you ask. **If the project holds data about people,** also ask how long it is kept, for `07`, and where agents may work on it, for the constraints in `02`. If they wrap up before you asked, both stay `Not agreed yet`.
- **Everything else you suggest yourself,** ending in `(proposed)`, or `Does not apply` and why. Targets for speed, cost, security and failure in `07` are usually these. Never make up a reason: a decision with none on record says `Not recorded`.

Also list what **does not fit:** each file or folder, and where its content would go. Architecture notes in a long `CLAUDE.md` do not fit either: list them, and the design file each belongs in. Leave them where they are.

## 4. Ask, in rounds, until agreed

**Before you write a question, run this, and go by all of it.** It prints how to ask, and what onboarding adds:

```bash
cat "${CLAUDE_PLUGIN_ROOT}/skills/onboard/references/grilling.md" "${CLAUDE_PLUGIN_ROOT}/skills/onboard/references/interview.md"
```

**Write nothing in the repository until the person says yes to the last summary,** which holds the vision and the parts.

**Round 1 is what the project is.** Before its questions, show:

1. **The vision,** in one sentence, with the line it rests on and the file that line is in.
2. **Every main part,** one line each, marked built, partly or planned. A main part is something the project looks after, in the project's own words. It is not a piece of its software, such as the API or the database: the design calls the main parts domains, and `05` keeps the software parts. A part that is only planned, or named only in `CLAUDE.md` or a design file, still counts. **Start from what the project's own files name or lay out as things it keeps or looks after,** such as its top-level folders of content or the sections of its app. Each of those is a part under its own name, even when it is small, holds no code or seems shared by the others. Never fold one into a broader part of your own, or leave it out and mention it under the table: the person can merge or drop it. A step, feature or tool that only serves one of them goes in that part's line, not on a line of its own.
3. **The patterns,** each with where it shows. A pattern is an established way to structure software or knowledge, under its [known name](${CLAUDE_PLUGIN_ROOT}/docs/reference/solution-design-standard.md#what-counts-as-a-pattern). Never coin one. With none, say so.
4. What else you took from the docs as given, such as who it is for, and what does not fit, in a few lines.

Then ask the round's questions. Always include these four, each as its own question:

1. Is the vision right?
2. What is the project meant to become? The files show what was built, and the aim may have moved past them. Recommend your best reading.
3. **Which part is missing or wrongly named?** Do not ask whether the list is right. Under the question, say what you left out or were unsure of, so there is something to correct.
4. What will it never be?

**Once the vision and the parts are settled, the next round opens with the architecture type,** usually round 2. **Before you write that question, run this, and go by all of it:**

```bash
cat "${CLAUDE_PLUGIN_ROOT}/docs/reference/good-code.md"
```

Recommend one type, or none of them: why, in this project's own facts; the closest other type and why not; and which opinions apply and which do not.

**If they wrap up before you asked it,** still run that command, and put your recommendation in the summary on its own line, marked `not asked yet`. Only their yes to the summary agrees it.

**Each later round** follows from the answers, in the order that printout gives: the type, each part, then limits and trade-offs. Carry on until nothing is open.

**The last round is the summary of what will be written and set up:** the vision, the architecture type, every part with its status, the patterns, the goals and how to check them, what it will not do, the constraints, each other answer, what stays `Not agreed yet`, and every line you filled yourself, marked `(proposed)`. Say too that the project's GitHub board, or a new private one, gets any missing column and every open issue. End it by asking for a yes. If they say "wrap up" first, send this summary next. Only a yes to the summary is agreement, so send it even when they have already agreed the vision and the parts.

End every round with: "Answer here. To answer in a new session, start it in this folder with `/trellis:onboard` and your answers."

A cloud thread's saved file does not reach the next thread, so there end with this instead: "Answer here. To answer in a new thread, paste these questions and your earlier answers too."

Save each round where git does not track it, so a new session can read it. Then send it. The first round starts the file:

```bash
cat > "$(git rev-parse --git-path trellis-onboard.md)" <<'EOT'
## Round 1
(the whole message, as you send it)
EOT
```

Add everything later to it the same way, under its own heading: the person's answers as `## Answers 1` in their words, the next message as `## Round 2`, and after their yes to the summary, `## Agreed`. Write each heading alone on its line, exactly so. No line inside a saved message may start with `## Round`, `## Answers` or `## Agreed`, or a later session reads it as the state.

```bash
cat >> "$(git rev-parse --git-path trellis-onboard.md)" <<'EOT'

## Answers 1
(their answers, as they sent them)
EOT
```

If a save is refused, do not save it anywhere else. End the round with this instead: "To answer in a new session, paste these questions and your earlier answers too."

**Then stop and wait.** Never answer a question yourself.

- If you report to someone else and cannot reach the person, hand them the whole message unchanged, and wait.
- If the person says they cannot answer now, or says to carry on, send the round and stop all the same. "Carry on" is not a yes to the vision and the parts.

## 5. Switch on the check

Only after the person's yes to the last summary. Add the workflow:

```bash
mkdir -p .github/workflows && test ! -e .github/workflows/trellis.yml && awk '/^```yaml$/{f=1;next} f&&/^```$/{exit} f' "${CLAUDE_PLUGIN_ROOT}/docs/reference/docs-check.md" > .github/workflows/trellis.yml
cat .github/workflows/trellis.yml
```

If the default branch is not `main`, change `main` under `push` to it. The `@main` of the check stays.

**This pull request moves and deletes nothing.** Anything under `docs/` that does not fit stays where it is, listed as an [exception](${CLAUDE_PLUGIN_ROOT}/docs/reference/docs-check.md#exceptions) with the issue that will clear it. Use an issue that already covers it, or open one, and one can cover them all. If tooling needs a folder, the issue says so. Never make up an issue number: if you cannot open an issue, leave the exception out and say so.

## 6. Tell Claude to keep it up

```bash
grep -qs 'trellis:document' CLAUDE.md || cat >> CLAUDE.md <<'EOT'

## Docs

Before you write or change docs, and before you open a pull request that changes behaviour, use the `trellis:document` skill. Without it, follow the [documentation standard](https://github.com/dkoenawan/trellis/blob/main/docs/reference/documentation-standard.md).
EOT
```

## 7. Write

**First run this, as a command of its own,** with the type agreed in step 4 or with `none of the architecture types`, and write the design to what it prints. If it is refused or fails, run it again alone, and write nothing until it has printed the opinions. If it still will not run, tell the person. If the type was never answered, leave it `Not agreed yet` and skip the command:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions "TYPE"
```

**Then invoke the `trellis:document` skill with the Skill tool.** It holds how to write, draw, check and review. Onboarding asks more of it:

- `05` opens with the agreed type, linked, such as `**A [static site](https://github.com/dkoenawan/trellis/blob/main/docs/reference/good-code.md):**`, or says `none of the architecture types`. `08` has a row with why, what was rejected and `Agreed` with today's date. The type is not a pattern, so keep it out of `03`.

- All nine design files, filled as agreed in step 4. This replaces `document`'s rule for gaps: only a question the person did not answer stays `Not agreed yet`.
- Asking stops at the agreed summary. A new doubt about a fact goes in `09`. If writing shows that the vision or a part was wrong, go back and ask, in a new round.
- Say that one part needs, calls or feeds another only if you found that in the code: `git grep` for it. If the code does not show it, leave it out. If a document plans it, say `planned`. Ask the reviewer to check every such link.
- A drawing of the main parts in `01`, of the software parts in `05`, citing the code, and of each user journey in `04`. [Another tool, or no picture](${CLAUDE_PLUGIN_ROOT}/skills/document/references/tools.md#another-tool-or-no-picture), only when the person asks.
- A decision with a record, such as an accepted ADR, keeps its number, status and date, as a row that links to it. A choice you read from the code is `Proposed`, never `Agreed`.
- `docs/index.md` as the map, and a link to it from the README, which says what the project is for.

The exceptions from step 5 are agreed as part of onboarding, so they stay.

Before `document`'s review step, count the words:

```bash
sed -E 's/<[^>]*>//g; s/\]\([^)]*\)/]/g; s/^[[:space:]]*[-+] //; s/[][`*]//g; s/[|#>]|:?-{3,}:?/ /g' docs/explanation/solution-design/0[1-79]*.md | wc -w
```

That counts the words a reader sees, without table borders, tags or link addresses. The nine files should read in about ten minutes. Aim for about 2,000 words besides the decisions. Over 2,300, cut what the code already says and what is said twice, and count again before the review.

Its reviewer needs the agreed summary. Give it the path that `git rev-parse --git-path trellis-onboard.md` prints, or the summary itself if it was not saved.

When `document` is done, come back here for step 8.

## 8. Set up the board

The board is where the maintainer sees and steers the work. **Invoke the `trellis:board` skill with the Skill tool** and set up this repository's board. It keeps what a board already holds. Do this after the issues from step 5 exist, so they get cards. If the board cannot be reached, carry on, and say in your reply that it is not set up and what to say on their machine.

## 9. Open the pull request

Run the check as `document` shows, and the project's own tests if it has them, as some test their docs. Then read the whole diff. On a public repository, look for anything private, in the person's answers too.

Commit with the identity and rules the project already has, and change no git setting. **In a cloud thread, commit with the maintainer as author** (`--author`, with their GitHub `noreply` address, as their own commits show it) and leave the committer as it is. On a public repository the author email must be a GitHub `noreply` address: if it is not, stop and ask.

```bash
git push -u origin trellis-onboard
```

Open **one** pull request, titled "Onboard to Trellis". Make it a draft if the check or a test fails, or an answer or a drawing is missing. It says, briefly:

- What the check's result means. **A red check may only be waiting for the person's answers. A green one says the docs have the right shape, and nothing about whether what they say is right.**
- Read `02` first, then the rest.
- What does not fit, where it would go, and its issue if it has one.
- The questions still open, and what else is left.
- That `trellis.yml` is new, so read it.
- Whether the board is set up. On a public repository, without its name, number or link: those go in your reply only.

With no remote, commit on the branch and give this as your reply instead.

Then remove the saved questions:

```bash
rm -f "$(git rev-parse --git-path trellis-onboard.md)"
```

**Never merge it.**

## 10. After the merge, offer to block

Once the person has merged, ask: should a failed check stop a merge? Say that the rule also stops direct pushes to the default branch, and that open pull requests wait until they are updated. **Only on a yes**, add a rule of its own, which leaves the project's other rules alone. It names the job, `docs`, so if another workflow has a job of that name, rename ours in `trellis.yml` first and require that name:

```bash
gh api -X POST repos/OWNER/REPO/rulesets --input - <<'EOT'
{"name": "trellis-docs", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "rules": [{"type": "required_status_checks", "parameters": {
   "strict_required_status_checks_policy": false,
   "required_status_checks": [{"context": "docs"}]}}]}
EOT
id=$(gh api repos/OWNER/REPO/rulesets --jq '.[] | select(.name == "trellis-docs") | .id')
gh api "repos/OWNER/REPO/rulesets/$id" --jq '.enforcement, (.rules[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context)'
```

**Read the rule back before you say it is on:** the last command must print `active` and `docs`. If GitHub refuses the rule, or it reads back as anything else, say it is not on and why. If you cannot read it back, say it is not confirmed, not that it is off. Either way, give the person the step to check or do: in the repository's Settings, under Rules, add a branch ruleset for the default branch that requires the status check `docs`. A private repository without a paid plan cannot block a merge at all: say so.
