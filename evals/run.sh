#!/usr/bin/env bash
# Runs the eval cases with `claude -p`, for a machine where `claude plugin eval` cannot sandbox.
# Usage: evals/run.sh [case ...]
# Each case gets a throwaway repository and a copy of the plugin without the evals. Nothing
# is graded here: read each case's graders against the reply and the folder it prints.
set -euo pipefail
source=$(cd "$(dirname "$0")/.." && pwd)
out=$(mktemp -d)
mkdir "$out/gh" "$out/plugin"
cp -r "$source"/{.claude-plugin,skills,check,docs} "$out/plugin/"
plugin="$out/plugin"
for v in $(env | grep -oE '^(CLAUDECODE|CLAUDE_CODE_[A-Z_]*)' || true); do unset "$v"; done

cases=("$@")
[ ${#cases[@]} -gt 0 ] || for c in "$source"/evals/*/; do cases+=("$(basename "$c")"); done

for name in "${cases[@]}"; do
  work="$out/$name"
  mkdir "$work"
  (
    cd "$work"
    bash "$source/evals/$name/fixture.sh"
    prompt=$(awk 'n >= 2; /^---$/ { n++ }' "$source/evals/$name/prompt.md")
    env -u GH_TOKEN -u GITHUB_TOKEN GH_CONFIG_DIR="$out/gh" claude -p "$prompt" --model sonnet \
      --plugin-dir "$plugin" --add-dir "$plugin" --setting-sources project --strict-mcp-config \
      --settings '{"enabledPlugins":{"trellis@synced":false}}' --permission-mode acceptEdits \
      --allowedTools Read Glob Grep Skill Agent Write Edit "Bash(git:*)" "Bash(grep:*)" "Bash(ls:*)" \
        "Bash(cat:*)" "Bash(wc:*)" "Bash(mkdir:*)" "Bash(awk:*)" "Bash(python3 $plugin/check/trellis_check.py:*)" "Bash(python3 \"$plugin/check/trellis_check.py\":*)" \
      --disallowedTools WebFetch WebSearch "Bash(git push:*)" < /dev/null > "$out/$name.reply.md"
  ) || echo "$name: the run failed"
  echo "$name: reply $out/$name.reply.md, folder $work"
done
