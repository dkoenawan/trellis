#!/usr/bin/env bash
# manual.sh start <issue> | build <issue> [pstack mode] | finish <issue> [--failed] | release <issue>
# The bookkeeping for a manual run: the operator leads the session, and this
# claims the issue and logs the run the way run.sh does for auto runs. Run it
# from inside the repo.
#
#   start    claim the issue (trellis:in-progress) and switch to its
#            trellis/<n>-* branch. Refuses an issue another run holds. Safe to
#            repeat, for example from a second session.
#   build    run the pstack mode (poteto-mode by default) on the claimed branch
#            as its own claude session. pstack modes start only from a typed
#            command (disable-model-invocation), so the session that runs
#            manual mode can't hand over by itself; this starts the mode the
#            way run.sh does. The transcript is kept with the claim, so finish
#            counts its tokens.
#   finish   log the run with mode "manual" and release the claim. Needs the
#            PR, unless --failed.
#   release  drop a claim without logging, including one a killed run left.
set -euo pipefail
SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(cd "$SCRIPTS/../../.." && pwd)"
# shellcheck source=lib.sh
source "$SCRIPTS/lib.sh"
GH="${GH_BIN:-gh}"
CLAUDE="${CLAUDE_BIN:-claude}"

die() { echo "[manual] $*" >&2; exit 1; }
usage() { echo "usage: manual.sh start <issue> | build <issue> [pstack mode] | finish <issue> [--failed] | release <issue>" >&2; exit 64; }
cmd="${1:-}" issue="${2:-}" flag="${3:-}"
issue="${issue#\#}"
[[ "$cmd" =~ ^(start|build|finish|release)$ && "$issue" =~ ^[0-9]+$ ]] || usage
[[ -z "$flag" || ( "$cmd" == finish && "$flag" == --failed ) || ( "$cmd" == build && "$flag" =~ ^[a-z0-9-]+$ ) ]] || usage
[[ -f "$CONTROLLER_CONFIG" ]] || die "no config at $CONTROLLER_CONFIG (/trellis:controller install writes it)"
top="$(git rev-parse --show-toplevel 2>/dev/null)" || die "run this inside the repo the issue belongs to"
# The main checkout names the project, also when you work in a worktree.
repo="$(git -C "$top" worktree list --porcelain | sed -n '1s/^worktree //p')"
claim="$(claim_file "$repo" "$issue")"
mine() { [[ -f "$claim" ]] && [[ "$(jq -r .mode "$claim")" == manual ]]; }
# Log the project under its configured path, which may be a symlink: the brief
# matches runs to projects by name.
while IFS= read -r p; do
  [[ "$(realpath -m "$p")" != "$(realpath -m "$repo")" ]] || { repo="$p"; break; }
done < <(jq -r '.projects[].repo, .compass_repo // empty' "$CONTROLLER_CONFIG")
session="${CLAUDE_CODE_SESSION_ID:-}"

# Output tokens the run's sessions wrote since the claim, from their transcripts.
session_tokens() { # <since-epoch> <session-id>...
  local since projects="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/projects" s files=()
  since="$(date -u -d "@$1" +%FT%TZ)"; shift
  for s in "$@"; do
    mapfile -t -O "${#files[@]}" files < <(find "$projects" -type f \( -name "$s.jsonl" -o -path "*/$s/subagents/*.jsonl" \) 2>/dev/null)
  done
  [[ ${#files[@]} -gt 0 ]] || return 0
  # A message spans several lines that repeat its usage: count each id once.
  cat "${files[@]}" | jq -R 'fromjson? | select(.type == "assistant" and .timestamp >= "'"$since"'") | {id: .message.id, o: (.message.usage.output_tokens // 0)}' |
    jq -s 'group_by(.id) | map(map(.o) | max) | add // 0'
}

# Output tokens of the build transcripts manual.sh started, as run.sh counts them.
transcript_tokens() { # <file>...
  local f files=()
  for f in "$@"; do [[ -f "$f" ]] && files+=("$f"); done
  [[ ${#files[@]} -gt 0 ]] || return 0
  cat "${files[@]}" | jq -R 'fromjson? | select(.type == "result") | (.modelUsage // {}) | to_entries[] | .value.outputTokens // 0' | jq -s 'add // 0'
}

case "$cmd" in
start)
  IFS=$'\t' read -r state claimed title < <("$GH" issue view "$issue" --json state,labels,title \
    -q '[.state, any(.labels[]; .name == "'"$CLAIM_LABEL"'"), .title] | @tsv') || die "can't read issue #$issue"
  [[ "$state" == OPEN ]] || die "issue #$issue is not open"
  held_msg="#$issue is already claimed: a run is working on it. If that run is dead: manual.sh release $issue"
  if mine; then
    branch="$(jq -r .branch "$claim")"
  else
    [[ "$claimed" != true && ! -f "$claim" ]] || die "$held_msg"
    default="$(bash "$PLUGIN_ROOT/hooks/lib/default-branch.sh" "$top")" || die "can't name the default branch"
    git -C "$top" fetch -q origin || echo "[manual] fetch failed, using local refs" >&2
    # Carry on with an earlier run's branch if there is one, here or on origin.
    branch="$(git -C "$top" for-each-ref --count=1 --format='%(refname:short)' "refs/heads/trellis/$issue-*")"
    if [[ -z "$branch" ]]; then
      branch="$(git -C "$top" for-each-ref --count=1 --format='%(refname:lstrip=3)' "refs/remotes/origin/trellis/$issue-*")"
    fi
    [[ -n "$branch" ]] || branch="trellis/$issue-$(title_slug "$title")"
  fi
  current="$(git -C "$top" symbolic-ref --quiet --short HEAD || true)"
  if [[ "$current" != "$branch" ]]; then
    held="$(cd "$top" && checkout_held "$issue")"
    [[ -z "$held" ]] || die "this checkout is in use by claimed issue #$held. Finish or release it, or use another worktree"
    [[ -z "$(git -C "$top" status --porcelain)" ]] || die "working tree not clean; commit or stash before switching to $branch"
  fi
  fresh=0
  if ! mine; then
    take_claim "$claim" "$(jq -nc --arg r "$repo" --argjson i "$issue" --arg b "$branch" --arg t "$(now_local +%s)" \
      '{mode:"manual", repo:$r, issue:$i, branch:$b, started:($t|tonumber), sessions:[]}')" || die "$held_msg"
    fresh=1
  fi
  # Undo a claim this call made. A resumed claim stays.
  undo() { [[ $fresh -eq 0 ]] || { release_issue "$issue" || true; rm -f "$claim"; }; }
  label_claim "$issue" || { undo; die "could not claim #$issue"; }
  if [[ "$current" != "$branch" ]]; then
    if git -C "$top" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
      git -C "$top" switch -q "$branch"
    elif git -C "$top" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
      git -C "$top" switch -q --track "origin/$branch"
    else
      git -C "$top" switch -q --no-track -c "$branch" "origin/$default" 2>/dev/null || git -C "$top" switch -q -c "$branch" "$default"
    fi || { undo; die "could not switch to $branch"; }
  fi
  jq --arg s "$session" '.sessions = (.sessions + [$s] | map(select(. != "")) | unique)' "$claim" > "$claim.tmp" && mv "$claim.tmp" "$claim"
  jq -n --argjson i "$issue" --arg title "$title" --arg b "$branch" --arg trail "docs/trails/$(now_local +%F)-$issue-${branch#trellis/$issue-}.tsv" \
    '{issue:$i, title:$title, branch:$b, trail:$trail}'
  ;;
build)
  mine || die "no manual claim on #$issue in $repo: run manual.sh start $issue first"
  branch="$(jq -r .branch "$claim")"
  [[ "$(git -C "$top" symbolic-ref --quiet --short HEAD || true)" == "$branch" ]] || die "not on $branch: run manual.sh start $issue to switch"
  mode="${flag:-poteto-mode}"
  title="$("$GH" issue view "$issue" --json title -q .title)" || die "can't read issue #$issue"
  trail="docs/trails/$(now_local +%F)-$issue-${branch#trellis/$issue-}.tsv"
  run_dir="$CONTROLLER_STATE/runs/$(now_local +%F)-$(basename "$repo")-$issue-manual"; mkdir -p "$run_dir"
  out="$run_dir/build-$(now_local +%H%M%S).jsonl"
  rule="$(sed -e "s|{issue}|$issue|g" -e "s|{repo}|$(basename "$repo")|g" -e "s|{branch}|$branch|g" -e "s|{trail}|$trail|g" "$PLUGIN_ROOT/skills/controller/reference/run-rule.md")"
  rule="${rule//\{title\}/$title}"
  jq --arg f "$out" '.transcripts = ((.transcripts // []) + [$f])' "$claim" > "$claim.tmp" && mv "$claim.tmp" "$claim"
  echo "[manual] running /pstack:$mode on $branch; transcript $out" >&2
  set +e
  (cd "$top" && timeout "$(cfg .max_minutes)m" "$CLAUDE" -p "/pstack:$mode $rule" --model "$(cfg .model)" --permission-mode acceptEdits \
     --allowedTools "Bash,Read,Edit,Write,Glob,Grep,Agent,TodoWrite,Skill" --output-format stream-json --verbose </dev/null >"$out" 2>"${out%.jsonl}.err")
  rc=$?; set -e
  jq -n --argjson i "$issue" --arg b "$branch" --arg t "$out" --argjson rc "$rc" --argjson o "$(transcript_tokens "$out")" \
    '{issue:$i, branch:$b, transcript:$t, exit:$rc, output_tokens:($o // 0)}'
  exit "$rc"
  ;;
finish)
  mine || die "no manual claim on #$issue in $repo (already finished?)"
  branch="$(jq -r .branch "$claim")"; started="$(jq -r .started "$claim")"
  # A closed, unmerged PR is an abandoned attempt, not this run's result.
  pr="$("$GH" pr list --head "$branch" --state all --json number,state -q 'map(select(.state != "CLOSED"))[0].number // empty')" || die "can't list pull requests"
  status=ran
  if [[ "$flag" == --failed ]]; then status=failed
  elif [[ -z "$pr" ]]; then die "no PR from $branch yet. Open it, or use: manual.sh finish $issue --failed"
  fi
  mapfile -t sessions < <({ jq -r '.sessions[]' "$claim"; [[ -z "$session" ]] || echo "$session"; } | sort -u)
  mapfile -t transcripts < <(jq -r '.transcripts // [] | .[]' "$claim")
  # The whole run: the operator's sessions since the claim, plus every build
  # session manual.sh started.
  extra=() tokens="" built=""
  if [[ ${#sessions[@]} -gt 0 ]]; then tokens="$(session_tokens "$started" "${sessions[@]}")" || tokens=""; fi
  if [[ ${#transcripts[@]} -gt 0 ]]; then built="$(transcript_tokens "${transcripts[@]}")" || built=""; fi
  if [[ -n "$tokens$built" ]]; then extra+=(output_tokens="$(( ${tokens:-0} + ${built:-0} ))"); fi
  minutes=$(( ($(now_local +%s) - started + 59) / 60 ))
  role=side
  [[ "$(realpath -m "$(cfg .compass_repo)")" != "$(realpath -m "$repo")" ]] || role=compass
  release_issue "$issue" || die "could not release #$issue; nothing logged, so run finish again"
  log_event "$status" mode=manual role="$role" repo="$repo" issue="$issue" branch="$branch" pr="${pr:-none}" minutes="$minutes" "${extra[@]}"
  rm -f "$claim"
  tail -1 "$RUNS_LOG"
  ;;
release)
  release_issue "$issue" || die "could not release #$issue"
  rm -f "$claim"
  echo "released #$issue"
  ;;
esac
