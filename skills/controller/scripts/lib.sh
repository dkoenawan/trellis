#!/usr/bin/env bash
# lib.sh — shared helpers for the controller scripts (sourced).
CONTROLLER_CONFIG="${TRELLIS_CONTROLLER_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/trellis/controller.json}"
CONTROLLER_STATE="${TRELLIS_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/trellis}"
RUNS_LOG="$CONTROLLER_STATE/runs.jsonl"
cfg() { jq -r "$1 // empty" "$CONTROLLER_CONFIG"; }
now_local() { TZ="$(cfg .timezone)" date -d "${TRELLIS_NOW:-now}" "$1"; }

# --- shared by auto (run.sh) and manual (manual.sh) runs ---------------------
# A claim has two parts. The claim file says who owns it, and creating it is
# atomic, so two runs on this machine can't both take an issue. The label
# shows it on GitHub, and pick-task.sh skips labelled issues.
CLAIM_LABEL="trellis:in-progress"
claim_file() { local r; r="$(realpath -m "$1")"; echo "$CONTROLLER_STATE/claims/${r//\//-}-$2.json"; } # <repo> <issue>
take_claim() { # <file> <json>: fails if the claim file already exists
  mkdir -p "$(dirname "$1")"
  (set -o noclobber; echo "$2" > "$1") 2>/dev/null
}

# These run inside the target repo.
label_claim() { # <issue>
  "${GH_BIN:-gh}" label create "$CLAIM_LABEL" --color d4a72c --description "A trellis run is working on this" >/dev/null 2>&1 || true
  "${GH_BIN:-gh}" issue edit "$1" --add-label "$CLAIM_LABEL" >/dev/null
}
release_issue() { "${GH_BIN:-gh}" issue edit "$1" --remove-label "$CLAIM_LABEL" >/dev/null; } # <issue>
# Prints the claimed issue whose branch is checked out here, unless it's <except>.
checkout_held() { # [except]
  local b; b="$(git symbolic-ref --quiet --short HEAD)" || return 0
  [[ "$b" =~ ^trellis/([0-9]+)- && "${BASH_REMATCH[1]}" != "${1:-}" ]] || return 0
  local n="${BASH_REMATCH[1]}"
  "${GH_BIN:-gh}" issue list --state open --label "$CLAIM_LABEL" --limit 100 --json number -q '.[].number' | grep -x "$n" || true
}

title_slug() { tr '[:upper:]' '[:lower:]' <<<"$1" | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//' | cut -d- -f1-5; }

log_event() { # status, then key=value pairs (values are strings or numbers)
  local status="$1"; shift
  local args=(--arg date "${LOG_DATE:-$(now_local +%F)}" --arg status "$status" --arg at "$(now_local +%FT%T%z)")
  local expr='{date:$date, at:$at, status:$status'
  local kv k v
  for kv in "$@"; do k="${kv%%=*}"; v="${kv#*=}"; args+=(--arg "$k" "$v"); expr+=", $k:(\$$k|tonumber? // \$$k)"; done
  mkdir -p "$CONTROLLER_STATE"
  jq -nc "${args[@]}" "$expr}" >> "$RUNS_LOG"
}
