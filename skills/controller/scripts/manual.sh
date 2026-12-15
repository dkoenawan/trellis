#!/usr/bin/env bash
# manual.sh start <issue> | finish <issue> [--failed] | release <issue>
# The bookkeeping for a manual run: the operator leads the session, and this
# claims the issue and logs the run the way run.sh does for auto runs. Run it
# from inside the repo.
#
#   start    claim the issue (trellis:in-progress) and switch to its
#            trellis/<n>-* branch. Refuses an issue another run holds. Safe to
#            repeat, for example from a second session.
#   finish   log the run with mode "manual" and release the claim. Needs the
#            PR, unless --failed.
#   release  drop a claim without logging, including one a killed run left.
set -euo pipefail
SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(cd "$SCRIPTS/../../.." && pwd)"
# shellcheck source=lib.sh
source "$SCRIPTS/lib.sh"
GH="${GH_BIN:-gh}"

die() { echo "[manual] $*" >&2; exit 1; }
usage() { echo "usage: manual.sh start <issue> | finish <issue> [--failed] | release <issue>" >&2; exit 64; }
cmd="${1:-}" issue="${2:-}" flag="${3:-}"
issue="${issue#\#}"
[[ "$cmd" =~ ^(start|finish|release)$ && "$issue" =~ ^[0-9]+$ ]] || usage
[[ -z "$flag" || ( "$cmd" == finish && "$flag" == --failed ) ]] || usage
[[ -f "$CONTROLLER_CONFIG" ]] || die "no config at $CONTROLLER_CONFIG (/trellis:controller install writes it)"
top="$(git rev-parse --show-toplevel 2>/dev/null)" || die "run this inside the repo the issue belongs to"
# The main checkout names the project, also when you work in a worktree.
repo="$(git -C "$top" worktree list --porcelain | sed -n '1s/^worktree //p')"
claim="$CONTROLLER_STATE/claims/${repo//\//-}-$issue.json"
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

case "$cmd" in
start)
  IFS=$'\t' read -r state claimed title < <("$GH" issue view "$issue" --json state,labels,title \
    -q '[.state, any(.labels[]; .name == "'"$CLAIM_LABEL"'"), .title] | @tsv') || die "can't read issue #$issue"
  [[ "$state" == OPEN ]] || die "issue #$issue is not open"
  if [[ -f "$claim" ]]; then
    branch="$(jq -r .branch "$claim")"
  else
    [[ "$claimed" != true ]] || die "#$issue is already claimed ($CLAIM_LABEL): a run is working on it. If that run is dead: manual.sh release $issue"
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
  if [[ "$current" != "$branch" && -n "$(git -C "$top" status --porcelain)" ]]; then
    die "working tree not clean; commit or stash before switching to $branch"
  fi
  claim_issue "$issue" || die "could not claim #$issue"
  if [[ "$current" != "$branch" ]]; then
    if git -C "$top" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
      git -C "$top" switch -q "$branch"
    elif git -C "$top" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
      git -C "$top" switch -q --track "origin/$branch"
    else
      git -C "$top" switch -q --no-track -c "$branch" "origin/$default" 2>/dev/null || git -C "$top" switch -q -c "$branch" "$default"
    fi || { [[ -f "$claim" ]] || release_issue "$issue"; die "could not switch to $branch"; }
  fi
  mkdir -p "$(dirname "$claim")"
  if [[ -f "$claim" ]]; then
    jq --arg s "$session" '.sessions = (.sessions + [$s] | map(select(. != "")) | unique)' "$claim" > "$claim.tmp"
  else
    jq -n --arg r "$repo" --argjson i "$issue" --arg b "$branch" --arg t "$(now_local +%s)" --arg s "$session" \
      '{repo:$r, issue:$i, branch:$b, started:($t|tonumber), sessions:([$s] | map(select(. != "")))}' > "$claim.tmp"
  fi
  mv "$claim.tmp" "$claim"
  jq -n --argjson i "$issue" --arg title "$title" --arg b "$branch" --arg trail "docs/trails/$(now_local +%F)-$issue-${branch#trellis/$issue-}.tsv" \
    '{issue:$i, title:$title, branch:$b, trail:$trail}'
  ;;
finish)
  [[ -f "$claim" ]] || die "no manual claim on #$issue in $repo (already finished?)"
  branch="$(jq -r .branch "$claim")"; started="$(jq -r .started "$claim")"
  pr="$("$GH" pr list --head "$branch" --state all --json number -q '.[0].number')" || die "can't list pull requests"
  status=ran
  if [[ "$flag" == --failed ]]; then status=failed
  elif [[ -z "$pr" ]]; then die "no PR from $branch yet. Open it, or use: manual.sh finish $issue --failed"
  fi
  mapfile -t sessions < <({ jq -r '.sessions[]' "$claim"; [[ -z "$session" ]] || echo "$session"; } | sort -u)
  extra=()
  if [[ ${#sessions[@]} -gt 0 ]]; then
    tokens="$(session_tokens "$started" "${sessions[@]}")" || tokens=""
    [[ -z "$tokens" ]] || extra+=(output_tokens="$tokens")
  fi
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
