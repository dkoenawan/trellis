---
name: onboard
description: Use when the person asks to onboard a named repository to Trellis, or to bring it up to the Trellis standard. Not for ordinary requests to write or fix docs.
---

# Onboard a project

One pull request brings a repository to the Trellis standard and switches the docs check on. The person reviews and merges it. Do the steps in order, and run every command shown.

Named with the command: $ARGUMENTS

## 1. The repository

Onboard only a repository the person asked you to onboard, never one that was only mentioned. If it is not clear which one, ask. If it is not the folder you are in, get it, and work from its root.

```bash
grep -qsE "^[ -]*uses: *[\"']?(dkoenawan/trellis/check@|\./check[\"']?[[:space:]]*(#|\$))" "$(git rev-parse --show-toplevel)/.github/workflows/trellis.yml" && echo onboarded || echo not onboarded
git fetch -q origin 2>/dev/null
git branch --show-current
git branch -a --list '*trellis-onboard'
ls .github/workflows/trellis.yml 2>/dev/null
```

Take the first that fits:

- **The person merged the onboarding, or asks about blocking merges:** go to step 9.
- **A `trellis-onboard` branch is listed and not merged:** an onboarding is under way. Switch to it and carry on where it stopped. Changes on it are yours, so skip the clean-tree rule in step 2, and do not ask again what the person has answered.
- **`onboarded`:** do not onboard again. Run the check in step 3, tell the person only what has drifted, and stop.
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

**If it is public, or you cannot tell, read [privacy](${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md) now.** It applies to the branch, commits, issues and pull request as much as to the pages.

Then branch from the default branch. With no remote, leave out the fetch and the last word:

```bash
git fetch origin && git switch --no-track -c trellis-onboard origin/DEFAULT_BRANCH
```

## 3. Compare

Change nothing yet. First see what the check says. It fails on a project that is not onboarded, and that list is the start of the gap:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" .
```

Read the [documentation standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/documentation-standard.md) and the [solution design standard](${CLAUDE_PLUGIN_ROOT}/docs/reference/solution-design-standard.md). Read the README, `CLAUDE.md`, the docs and the code. Then map which pages describe which code:

```bash
export GRAPHIFY_OUT="$(mktemp -d)"
if command -v graphify >/dev/null; then trellis_map() { graphify "$@"; }; else trellis_map() { uvx --from graphifyy==0.9.132 graphify "$@"; }; fi
trellis_map update . --no-cluster && trellis_map query "<the main parts of the project, by name>"
```

The map is a short list, so search the text too. If it cannot run, say so in the pull request. Do not run `graphify install`.

Sort what you found into three lists:

- **The code answers it.** Also where the README and the code disagree.
- **It does not fit.** Each file or folder, and where its content would go.
- **Only the person knows.** Goals, limits, who it is for, and why a choice was made.

## 4. Ask, once

Read [how to ask](references/interview.md) now, before you write a question. Then send **one message**: what does not fit, in a few lines, and at most ten questions, each with a suggested answer.

**Then stop and wait.** Never answer a question yourself, and write no page yet.

- If you report to someone else and cannot reach the person, hand them the whole message unchanged, and wait.
- Only if the person says they cannot answer now, carry on. Every answer you lack stays `Not agreed yet`, and your reply repeats the questions.

## 5. Switch on the check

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

**Invoke the `trellis:document` skill with the Skill tool.** It holds how to write, draw, check and review. Onboarding asks more of it:

- All nine design files, filled from the code and the answers. You have had your one round, so ask nothing more.
- A drawing of the surroundings in `01`, of the parts in `05`, citing the code, and of each user journey in `04`.
- A decision with a record, such as an accepted ADR, keeps its number, status and date, as a row that links to it. A choice you read from the code is `Proposed`, never `Agreed`.
- `docs/index.md` as the map, and a link to it from the README, which says what the project is for.

The exceptions from step 5 are agreed as part of onboarding, so they stay.

When it is done, come back here for step 8.

## 8. Open the pull request

Run the check as `document` shows, and the project's own tests if it has them, as some test their docs. Then read the whole diff. On a public repository, look for anything private, in the person's answers too.

Commit with the identity and rules the project already has, and change no git setting. On a public repository the email must be a GitHub `noreply` address: if it is not, stop and ask.

```bash
git push -u origin trellis-onboard
```

Open **one** pull request. Make it a draft if the check or a test fails, or an answer or a drawing is missing. It says, briefly:

- Read `02` first, then the rest.
- What does not fit, where it would go, and the issue for each.
- The questions still open, and what else is left.
- That `trellis.yml` is new, so read it.

With no remote, commit on the branch and give this as your reply instead.

**Never merge it.**

## 9. After the merge, offer to block

Once the person has merged, ask: should a failed check stop a merge? Say that the rule also stops direct pushes to the default branch, and that open pull requests wait until they are updated. **Only on a yes**, add a rule of its own, which leaves the project's other rules alone. It names the job, `docs`, so if another workflow has a job of that name, rename ours in `trellis.yml` first and require that name:

```bash
gh api -X POST repos/OWNER/REPO/rulesets --input - <<'EOT'
{"name": "trellis-docs", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "rules": [{"type": "required_status_checks", "parameters": {
   "strict_required_status_checks_policy": false,
   "required_status_checks": [{"context": "docs"}]}}]}
EOT
```

A private repository without a paid plan cannot block a merge. If GitHub refuses, say why and leave it.
