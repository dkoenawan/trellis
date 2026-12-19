#!/usr/bin/env bash
# manual_test.sh
# Auto and manual run modes (#111): a claimed issue is never started by the
# controller, both modes claim and release, and a manual run is logged as
# manual without using up the auto budget. The gh stub keeps labels and runs
# the scripts' own -q filters over them. Nothing real is touched.

set -uo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# shellcheck source=../lib.sh
source "$REPO_ROOT/tests/lib.sh"
S="$REPO_ROOT/skills/controller/scripts"

work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
git init -q --bare -b main "$work/origin.git"
repo="$work/side"; git init -q -b main "$repo"
git -C "$repo" config user.email t@e.com; git -C "$repo" config user.name T
echo a > "$repo/README"; git -C "$repo" add . && git -C "$repo" commit -qm seed
git -C "$repo" remote add origin "$work/origin.git"; git -C "$repo" push -q origin main; git -C "$repo" remote set-head origin main

export TRELLIS_STATE_DIR="$work/state" TRELLIS_CONTROLLER_CONFIG="$work/controller.json"
export CLAUDE_CONFIG_DIR="$work/claude-home" CLAUDE_CODE_SESSION_ID=sess-1
jq -n --arg r "$repo" '{timezone:"UTC", slots:["02:00"], runs_per_day:1, max_minutes:5, model:"sonnet", label:"trellis:ready",
  projects:[{repo:$r, role:"side"}], compass_repo:"/nowhere", brief_repo:$r}' > "$TRELLIS_CONTROLLER_CONFIG"
log="$TRELLIS_STATE_DIR/runs.jsonl"

reset_issues() {
  jq -n '[{number:7, title:"Page one skips items", state:"OPEN", createdAt:"1", labels:[{name:"trellis:ready"}]},
          {number:9, title:"Later work",           state:"OPEN", createdAt:"2", labels:[{name:"trellis:ready"}]}]' > "$work/issues.json"
}
labels_of() { jq -r --argjson n "$1" '.[] | select(.number==$n) | [.labels[].name] | join(",")' "$work/issues.json"; }
reset_issues
echo '[]' > "$work/prs.json"
pr() { echo "[{\"number\":$1,\"state\":\"$2\"}]" > "$work/prs.json"; }
cat > "$work/gh" <<STUB
#!/usr/bin/env bash
q=""; label=""; add=""; rm=""; prev=""
for a in "\$@"; do
  case "\$prev" in -q) q="\$a" ;; --label) label="\$a" ;; --add-label) add="\$a" ;; --remove-label) rm="\$a" ;; esac
  prev="\$a"
done
f="$work/issues.json"
case "\$1 \$2" in
  "issue list") jq --arg l "\$label" 'map(select(any(.labels[]; .name == \$l)))' "\$f" | jq -r "\$q" ;;
  "issue view") jq --argjson n "\$3" '.[] | select(.number == \$n)' "\$f" | jq -r "\$q" ;;
  "issue edit")
    [[ -f "$work/edit-fails" ]] && exit 1
    jq --argjson n "\$3" --arg add "\$add" --arg rm "\$rm" 'map(if .number == \$n then .labels |= (map(select(.name != \$rm)) + (if \$add == "" then [] else [{name:\$add}] end) | unique) else . end)' "\$f" > "\$f.tmp" && mv "\$f.tmp" "\$f" ;;
  "pr list") if [[ "\$*" == *--head* ]]; then jq -r "\$q" "$work/prs.json" | grep -vx null; fi ;;  # gh prints nothing for null
esac
exit 0
STUB
cat > "$work/claude" <<STUB
#!/usr/bin/env bash
case "\$2" in /pstack:poteto-mode*)
  jq -r '.[] | select(any(.labels[]; .name == "trellis:in-progress")) | .number' "$work/issues.json" > "$work/claimed-during-run"
  printf '%s\n' "\$2" > "$work/build-prompt"
  echo '{"type":"result","modelUsage":{"sonnet":{"outputTokens":400}}}' ;;
esac
STUB
chmod +x "$work/gh" "$work/claude"
export GH_BIN="$work/gh" CLAUDE_BIN="$work/claude"
manual() { (cd "$repo" && bash "$S/manual.sh" "$@"); }

# --- start claims the issue, and the controller leaves it alone ----------------
out="$(TRELLIS_NOW="2026-11-10 01:00" manual start 7)" || fail "start should succeed"
assert_eq "trellis/7-page-one-skips-items" "$(jq -r .branch <<<"$out")" "start names the branch"
assert_eq "trellis/7-page-one-skips-items" "$(git -C "$repo" branch --show-current)" "start switches to it"
assert_contains "$(labels_of 7)" "trellis:in-progress" "start claims the issue"
assert_eq $'9\tLater work' "$(bash "$S/pick-task.sh" "$repo" trellis:ready)" "the controller skips a claimed issue"

# The manual checkout is open: the controller must not switch it to another issue.
TRELLIS_NOW="2026-11-10 02:00" bash "$S/run.sh"
assert_eq "checkout in use by claimed issue #7" "$(tail -1 "$log" | jq -r .reason)" "a manual checkout is left alone"
assert_eq "trellis/7-page-one-skips-items" "$(git -C "$repo" branch --show-current)" "branch unchanged"
assert_not_contains "$(labels_of 9)" "trellis:in-progress" "a skipped run claims nothing"

# Repeating start resumes; a claim somebody else holds is refused.
CLAUDE_CODE_SESSION_ID=sess-2 manual start 7 >/dev/null || fail "start should resume this run"
jq 'map(if .number==9 then .labels += [{name:"trellis:in-progress"}] else . end)' "$work/issues.json" > "$work/i" && mv "$work/i" "$work/issues.json"
manual start 9 >/dev/null 2>&1 && fail "an issue another run holds must be refused"

# --- finish: needs a PR, logs a manual run, releases -----------------------------
manual finish 7 >/dev/null 2>&1 && fail "finish without a PR should be refused"
assert_contains "$(labels_of 7)" "trellis:in-progress" "a refused finish keeps the claim"

msg() { printf '{"type":"assistant","timestamp":"%s","message":{"id":"%s","usage":{"output_tokens":%s}}}\n' "$@"; }
p="$CLAUDE_CONFIG_DIR/projects/x"; mkdir -p "$p/sess-1/subagents"
{ msg 2026-11-10T00:30:00.000Z before 1000          # before the claim
  msg 2026-11-10T01:05:00.000Z a 100; msg 2026-11-10T01:05:01.000Z a 100   # one message, two lines
  echo 'not json'; } > "$p/sess-1.jsonl"
msg 2026-11-10T01:10:00.000Z sub 20 > "$p/sess-1/subagents/agent-1.jsonl"
msg 2026-11-10T01:20:00.000Z b 3 > "$p/sess-2.jsonl"

# build runs the pstack mode on the claimed branch and keeps its transcript.
rm -f "$work/build-prompt"
bout="$(manual build 7)" || fail "build should succeed"
assert_contains "$(cat "$work/build-prompt")" "Task: GitHub issue #7" "build passes the run rule to the pstack mode"
assert_contains "$(cat "$work/build-prompt")" "trellis/7-page-one-skips-items" "on the claimed branch"
assert_eq 400 "$(jq -r .output_tokens <<<"$bout")" "build reports its transcript's tokens"
manual build 9 >/dev/null 2>&1 && fail "build needs this run's claim"
manual build 7 'bad mode!' >/dev/null 2>&1 && fail "a mode name is checked"

pr 11 CLOSED
manual finish 7 >/dev/null 2>&1 && fail "a closed, unmerged PR is not this run's result"
pr 12 OPEN
touch "$work/edit-fails"
TRELLIS_NOW="2026-11-10 02:30" manual finish 7 >/dev/null 2>&1 && fail "finish should fail when the claim can't be released"
assert_not_contains "$(cat "$log")" '"mode":"manual"' "nothing is logged until the claim is released"
rm "$work/edit-fails"
TRELLIS_NOW="2026-11-10 02:30" manual finish 7 >/dev/null || fail "finish should succeed"
last="$(tail -1 "$log")"
assert_eq "manual ran side 7 12" "$(jq -r '"\(.mode) \(.status) \(.role) \(.issue) \(.pr)"' <<<"$last")" "the manual run is logged"
assert_eq 523 "$(jq -r .output_tokens <<<"$last")" "the whole run: both sessions and subagents since the claim, plus the build session"
assert_eq 90 "$(jq -r .minutes <<<"$last")" "claim to finish"
assert_not_contains "$(labels_of 7)" "trellis:in-progress" "finish releases the claim"
manual finish 7 >/dev/null 2>&1 && fail "a second finish must not log twice"
assert_eq 1 "$(grep -c '"mode":"manual"' "$log")" "one line per manual run"

# --- auto: claims while it runs, releases after, and has its own budget ----------
git -C "$repo" switch -q main; echo '[]' > "$work/prs.json"; reset_issues
TRELLIS_NOW="2026-11-10 02:00" bash "$S/run.sh"
assert_eq 7 "$(cat "$work/claimed-during-run")" "the manual run didn't use the auto budget, and auto claimed #7 while working"
assert_eq "auto failed" "$(tail -1 "$log" | jq -r '"\(.mode) \(.status)"')" "no PR: a failed auto run"
assert_not_contains "$(labels_of 7)" "trellis:in-progress" "a failed auto run releases its claim, so it can be retried"

# --- release and failed finish ----------------------------------------------------
git -C "$repo" switch -q main
manual start 9 >/dev/null || fail "start 9"
n="$(wc -l < "$log")"
manual release 9 >/dev/null || fail "release should succeed"
assert_not_contains "$(labels_of 9)" "trellis:in-progress" "release drops the claim"
assert_eq "$n" "$(wc -l < "$log")" "release logs nothing"
manual start 9 >/dev/null || fail "start 9 again"
manual finish 9 --failed >/dev/null || fail "a failed finish needs no PR"
assert_eq "manual failed none" "$(tail -1 "$log" | jq -r '"\(.mode) \(.status) \(.pr)"')" "logged as failed"

# A dirty tree on another branch is not switched, and nothing is claimed.
git -C "$repo" switch -q main; echo dirty > "$repo/x"
manual start 7 >/dev/null 2>&1 && fail "start should refuse to switch a dirty tree"
assert_not_contains "$(labels_of 7)" "trellis:in-progress" "a refused start claims nothing"

git -C "$repo" checkout -q -- . ; rm "$repo/x"

# --- one owner per claim ----------------------------------------------------------
# A second manual run must not switch a checkout that another claim holds.
reset_issues; manual start 7 >/dev/null || fail "start 7"
manual start 9 >/dev/null 2>&1 && fail "the checkout is in use by #7"
assert_eq "trellis/7-page-one-skips-items" "$(git -C "$repo" branch --show-current)" "the checkout stays on #7"
assert_not_contains "$(labels_of 9)" "trellis:in-progress" "#9 is not claimed"
manual release 7 >/dev/null; git -C "$repo" switch -q main

# A manual claim taken after the controller picked the issue: the controller
# backs off and leaves the claim alone. The claim file is there, the label is
# not yet visible to the picker.
manual start 7 >/dev/null || fail "start 7 again"; git -C "$repo" switch -q main
reset_issues
TRELLIS_NOW="2026-11-12 02:00" bash "$S/run.sh"
assert_contains "$(tail -1 "$log" | jq -r .reason)" "claimed by another run" "the claim file stops the auto run"
assert_eq "main" "$(git -C "$repo" branch --show-current)" "no branch switch"
manual finish 7 --failed >/dev/null || fail "the manual claim is still the operator's"

# The other way round: manual refuses an issue an auto run holds.
cat > "$work/claude" <<STUB
#!/usr/bin/env bash
case "\$2" in /pstack:poteto-mode*)
  CLAUDE_CODE_SESSION_ID= bash "$S/manual.sh" finish 7 --failed >/dev/null 2>&1 && touch "$work/stole"
  bash "$S/manual.sh" start 7 >/dev/null 2>&1 && touch "$work/stole" ;;
esac
STUB
git -C "$repo" switch -q main; reset_issues
TRELLIS_NOW="2026-11-13 02:00" bash "$S/run.sh"
[[ ! -f "$work/stole" ]] || fail "a manual run must not take over an auto run's claim"

# --- a run that crosses midnight counts for the day it started --------------------
mkdir "$work/bin"
cat > "$work/bin/date" <<STUB
#!/usr/bin/env bash
if [[ "\$1 \$2" == "-d now" ]]; then shift 2; exec $(command -v date) -d "\$(cat "$work/now")" "\$@"; fi
exec $(command -v date) "\$@"
STUB
printf '#!/usr/bin/env bash\necho "2026-11-15 00:30" > "%s"\n' "$work/now" > "$work/claude"
chmod +x "$work/bin/date"; echo "2026-11-14 02:00" > "$work/now"
git -C "$repo" switch -q main; reset_issues
PATH="$work/bin:$PATH" bash "$S/run.sh"
assert_eq "2026-11-14" "$(tail -1 "$log" | jq -r .date)" "logged on the day it started"
assert_contains "$(tail -1 "$log" | jq -r .at)" "2026-11-15T00:30" "with the time it ended"

# --- a symlinked project is logged under its configured path ----------------------
ln -s "$repo" "$work/linked"
jq --arg r "$work/linked" '.projects[0].repo = $r' "$TRELLIS_CONTROLLER_CONFIG" > "$work/c" && mv "$work/c" "$TRELLIS_CONTROLLER_CONFIG"
git -C "$repo" switch -q main; reset_issues
manual start 9 >/dev/null || fail "start 9 via symlinked config"
manual finish 9 --failed >/dev/null || fail "finish 9"
assert_eq "$work/linked" "$(tail -1 "$log" | jq -r .repo)" "the configured path is logged"

echo "ok: run modes validated"
