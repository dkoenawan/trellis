#!/usr/bin/env bash
# lib.sh — shared helpers for the controller scripts (sourced).
CONTROLLER_CONFIG="${TRELLIS_CONTROLLER_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/trellis/controller.json}"
CONTROLLER_STATE="${TRELLIS_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/trellis}"
RUNS_LOG="$CONTROLLER_STATE/runs.jsonl"
cfg() { jq -r "$1 // empty" "$CONTROLLER_CONFIG"; }
now_local() { TZ="$(cfg .timezone)" date -d "${TRELLIS_NOW:-now}" "$1"; }

# --- shared by auto (run.sh) and manual (manual.sh) runs ---------------------
# A claimed issue has this label. pick-task.sh skips it, whoever claimed it.
CLAIM_LABEL="trellis:in-progress"

# Claim and release run inside the target repo.
claim_issue() { # <issue>
  "${GH_BIN:-gh}" label create "$CLAIM_LABEL" --color d4a72c --description "A trellis run is working on this" >/dev/null 2>&1 || true
  "${GH_BIN:-gh}" issue edit "$1" --add-label "$CLAIM_LABEL" >/dev/null
}
release_issue() { "${GH_BIN:-gh}" issue edit "$1" --remove-label "$CLAIM_LABEL" >/dev/null; } # <issue>

title_slug() { tr '[:upper:]' '[:lower:]' <<<"$1" | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//' | cut -d- -f1-5; }

log_event() { # status, then key=value pairs (values are strings or numbers)
  local status="$1"; shift
  local args=(--arg date "$(now_local +%F)" --arg status "$status" --arg at "$(now_local +%FT%T%z)")
  local expr='{date:$date, at:$at, status:$status'
  local kv k v
  for kv in "$@"; do k="${kv%%=*}"; v="${kv#*=}"; args+=(--arg "$k" "$v"); expr+=", $k:(\$$k|tonumber? // \$$k)"; done
  mkdir -p "$CONTROLLER_STATE"
  jq -nc "${args[@]}" "$expr}" >> "$RUNS_LOG"
}
