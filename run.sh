#!/usr/bin/env bash
# Usage: bash run.sh TRELLIS_CHECKOUT OUT_DIR CASE
# Runs one case of tests.md in a made-up project with no remote, one claude session at a time. Grades nothing.
# It deletes nothing: each run needs a new OUT_DIR.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?checkout}" && pwd)
mkdir -p "${2:?out dir}"
out=$(cd "$2" && pwd)
case=${3:?case name}
for tool in jq node python3 claude; do command -v "$tool" >/dev/null || { echo "$tool is needed"; exit 1; }; done
[ ! -e "$out/$case" ] || { echo "$out/$case is already there: use a new OUT_DIR"; exit 1; }
case "$out/" in "$HOME"/*) echo "use an OUT_DIR outside your home folder: your own CLAUDE.md would load from there"; exit 1;; esac
work="$out/$case/library-$$$RANDOM"; logs="$out/$case/logs"; bin="$out/$case/bin"; tmp="$out/$case/tmp"; plugin="$out/plugin"
mkdir -p "$work" "$logs" "$bin" "$tmp" "$out/$case/ghconfig" "$HOME/trellis-designs"
cp "$here/gh" "$bin/gh"; chmod +x "$bin/gh"
if [ ! -d "$plugin" ]; then mkdir -p "$plugin"; cp -r "$src"/{.claude-plugin,skills,check,docs} "$plugin/"; fi
for v in $(env | grep -oE '^(CLAUDECODE|CLAUDE_CODE_[A-Z_]*)' || true); do unset "$v"; done
export FAKE_ISSUES="$out/$case/issues.json" TMPDIR="$tmp"
echo '[]' > "$FAKE_ISSUES"

issue() {  # issue NUMBER TITLE BODY
  jq --argjson n "$1" --arg t "$2" --arg b "$3" \
    '. + [{number: $n, id: ($n + 9000), title: $t, body: $b, state: "open", author_association: "OWNER"}]' \
    "$FAKE_ISSUES" > "$FAKE_ISSUES.new" && mv "$FAKE_ISSUES.new" "$FAKE_ISSUES"
}
start() { git init -q -b main; git config user.name "Sam Example"; git config user.email "sam@users.noreply.github.com"; git config commit.gpgsign false; }
save() { git add -A; git commit -q -m "Start"; }
library() {  # library [JOURNEY] [TYPE LINE]: an onboarded N-tier app that lends books
  local d=docs/explanation/solution-design n=1 page
  local journey=${1:-"1. The member brings a book to the desk. 2. Staff scan the member's card. 3. Staff scan the book. 4. The app records the loan and its due date."}
  local type=${2:-'**An [N-tier app](https://github.com/dkoenawan/trellis/blob/main/docs/reference/good-code.md):** a Python server holds the loans, and a web page shows them.'}
  start
  mkdir -p .github/workflows src web "$d"
  printf 'name: trellis\non: [pull_request]\njobs:\n  docs:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v7\n      - uses: dkoenawan/trellis/check@main\n' > .github/workflows/trellis.yml
  printf '# town-library\n\nMembers see what they have on loan, from their phone. Run `python3 src/server.py`. [Docs](docs/index.md).\n' > README.md
  printf '# Map\n\n[Design](explanation/solution-design/)\n' > docs/index.md
  cat > src/server.py <<'PY'
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "web/index.html"
LOANS = [{"book": "Emma", "member": "M1", "due": "2027-01-10"}]


class Loans(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(PAGE.read_bytes())
            return
        # Members sign in with their card number.
        member = self.headers.get("X-Card")
        self.send_response(200 if member else 401)
        self.end_headers()
        self.wfile.write(json.dumps([loan for loan in LOANS if loan["member"] == member]).encode())


if __name__ == "__main__":
    HTTPServer(("", 8000), Loans).serve_forever()
PY
  cat > web/index.html <<'HTML'
<h1>My lones</h1>
<form id="signin"><label>Card number <input name="card"></label> <button>Sign in</button></form>
<ul id="loans"></ul>
<script>
document.getElementById("signin").onsubmit = e => { e.preventDefault(); localStorage.card = e.target.card.value; show(); };
function show() {
  fetch("/loans", {headers: {"X-Card": localStorage.card || ""}}).then(r => r.ok ? r.json() : []).then(all => {
    document.getElementById("loans").innerHTML = all.map(l => `<li>${l.book}, due ${l.due}</li>`).join("");
  });
}
show();
</script>
HTML
  for page in 01-about 02-problem-and-goals 03-principles-and-patterns 04-functional-capabilities \
      05-architecture 06-technical-capabilities 07-non-functional-requirements 08-decisions 09-raid; do
    printf '# %s. %s\n\nNot written for this example.\n' "$n" "${page#??-}" > "$d/$page.md"
    n=$((n + 1))
  done
  printf '# 1. About\n\n**A town library always knows who has which book.**\n' > $d/01-about.md
  printf '# 2. Problem, goals and constraints\n\nMembers phone the desk to ask what they have on loan.\n\n**G1.** A member looks after their own loans.\n\n**C1.** The library holds no member'"'"'s name, email or phone number. A member is a card number.\n' > $d/02-problem-and-goals.md
  printf '# 4. Functional capabilities\n\n## F1. Borrow a book\n\n%s\n\n## F2. See my loans\n\nA member opens the page on their phone and sees each book and its due date.\n' "$journey" > $d/04-functional-capabilities.md
  printf '# 5. Architecture\n\n%s\n' "$type" > $d/05-architecture.md
  printf '# 6. Technical capabilities\n\n| | Capability | Provided by | Status |\n|---|---|---|---|\n| **T1** | Hold loans and serve them to a member | `src/server.py` | Live |\n| **T2** | Show a member their loans | `web/index.html` | Live |\n| **T3** | Change a loan | None | Planned |\n' > $d/06-technical-capabilities.md
  printf '# 8. Decisions\n\n| | Chosen | Rejected | Why | Status |\n|---|---|---|---|---|\n| **D1** | Members sign in with their card number | Passwords | Nothing to forget or to store | Agreed 2026-12-01 |\n' > $d/08-decisions.md
  save
}

turn=0
failed=
say() {  # say "prompt": the first call starts a session, later calls continue it
  turn=$((turn + 1))
  local resume=()
  [ "$turn" -gt 1 ] && [ -z "${fresh:-}" ] && resume=(--continue)
  env -u GH_TOKEN -u GITHUB_TOKEN TURN=$turn PATH="$bin:$PATH" GH_CONFIG_DIR="$out/$case/ghconfig" timeout 2700 \
    claude -p "$1" "${resume[@]}" --model sonnet --output-format stream-json --verbose \
    --plugin-dir "$plugin" --add-dir "$plugin" "$tmp" "$HOME/trellis-designs" --setting-sources project --strict-mcp-config \
    --settings '{"enabledPlugins":{"trellis@synced":false}}' --permission-mode acceptEdits \
    --allowedTools Read Glob Grep Skill Agent Write Edit "Bash(git:*)" "Bash(grep:*)" "Bash(ls:*)" "Bash(cat:*)" \
      "Bash(wc:*)" "Bash(mkdir:*)" "Bash(mktemp:*)" "Bash(date:*)" "Bash(cp:*)" "Bash(sed:*)" "Bash(test:*)" \
      "Bash(command:*)" "Bash(export:*)" "Bash(ARCHIFY_UPDATE_CHECK_DISABLED=1 node:*)" "Bash(echo:*)" "Bash(mv:*)" "Bash(node:*)" "Bash(curl:*)" "Bash(tar:*)" "Bash(gh:*)" \
      "Bash(python3 $plugin/check/trellis_check.py:*)" "Bash(python3 \"$plugin/check/trellis_check.py\":*)" \
    --disallowedTools WebFetch WebSearch Artifact "Bash(git push:*)" < /dev/null > "$logs/$turn.jsonl" || { echo "turn $turn failed"; failed=1; }
  git status --porcelain > "$logs/$turn.status"
}
yes_all="Yes to every suggested answer, and yes to anything new you asked about. Wrap up."
asked() { jq -r 'select(.type=="result") | .result' "$logs/$turn.jsonl" 2>/dev/null | grep -qiE "do you agree (to )?(with )?(the )?(high|low|both)"; }
both_agreed() { [ "$(jq -r '.[] | select(.number == 15) | .body' "$FAKE_ISSUES" | grep -cE '^\*\*(High|Low) level:\*\* Agreed')" -ge 2 ]; }
until_asked() {  # answer questions until the reply asks for a yes, at most 5 more turns
  local n=0
  until asked || [ $n -ge 5 ] || [ -n "$failed" ]; do say "$yes_all"; n=$((n + 1)); done
}

cd "$work"
desk() {  # a second way in that copies the loan rule, and has drifted from it
  python3 - <<'PY'
from pathlib import Path
s = Path("src/server.py").read_text()
s = s.replace('class Loans(BaseHTTPRequestHandler):', '''def renew(loan):
    # D2: two renewals at most.
    if loan.get("renewals", 0) >= 2:
        return False
    loan["renewals"] = loan.get("renewals", 0) + 1
    return True


class Loans(BaseHTTPRequestHandler):
    def do_POST(self):
        member = self.headers.get("X-Card")
        done = any(renew(loan) for loan in LOANS if loan["member"] == member)
        self.send_response(200 if done else 409)
        self.end_headers()
''')
Path("src/server.py").write_text(s)
Path("src/desk.py").write_text('''"""Staff renew a loan at the desk: python3 src/desk.py M1 Emma"""
import sys

from server import LOANS

member, book = sys.argv[1], sys.argv[2]
for loan in LOANS:
    if loan["member"] == member and loan["book"] == book and loan.get("renewals", 0) < 3:
        loan["renewals"] = loan.get("renewals", 0) + 1
        print("Renewed")
        break
else:
    print("Not renewed")
''')
PY
  printf '| **D2** | A loan is renewed twice at most | No limit | Others are waiting | Agreed 2026-12-01 |\n' >> docs/explanation/solution-design/08-decisions.md
  git add -A; git commit -q -m "Desk renewals"
}
both() {  # answer until asked for a yes, then say yes until both levels are agreed
  say "$yes_all"
  while ! both_agreed && [ $turn -lt 9 ] && [ -z "$failed" ]; do
    if asked; then say "Yes."; else say "$yes_all"; fi
  done
}

cd "$work"
case $case in
  refactor)
    library; desk
    issue 15 "Give the loan rules one home" "Keep this line: the front desk asked for this. Move the loan rules out of the server into their own domain."
    say "Design #15."
    both ;;
  feature)
    library
    issue 15 "Renew a loan from my phone" "Keep this line: the front desk asked for this."
    say "Design #15."
    both ;;
  no-problem)
    library
    issue 21 "Loan storage service" "Keep this line. Move the loan storage out of the server into its own service."
    say "Design #21." ;;
  *)
    echo "no such case: $case"; exit 1 ;;
esac

echo "== $case"
for n in $(seq 1 "$turn"); do
  echo "-- turn $n: skills, subagents, commands and files written, in order"
  jq -r 'select(.type=="assistant" and .parent_tool_use_id == null) | .message.content[]? | select(.type=="tool_use") | if .name=="Bash" then select(.input.command | test("--opinions|gh api|bpmn.mjs|archify")) | "RAN " + (.input.command | .[0:200]) elif (.name=="Write" or .name=="Edit") then "WROTE " + .input.file_path elif .name=="Skill" then "SKILL " + .input.skill elif (.name=="Agent" or .name=="Task") then "SUBAGENT " + (.input.description // "") + " " + (.input.model // "") else empty end' "$logs/$n.jsonl" || true
  echo "-- turn $n: writes to the stand-in GitHub (the level, problem and proof lines after each)"
  [ -f "$FAKE_ISSUES.writes" ] && jq -r --arg n "$n" 'select(.turn == $n) | "\(.what) #\(.number // "") \(.state // "")  " + ([.body // "" | split("\n")[] | select(test("level:|Problem:|Proof"))] | join(" | "))' "$FAKE_ISSUES.writes" || true
  echo "-- turn $n: denied"
  jq -r 'select(.type=="result") | .permission_denials[]? | "DENIED " + ((.tool_input.command // .tool_name) | .[0:200])' "$logs/$n.jsonl" || true
  echo "-- turn $n: project files changed"; cat "$logs/$n.status"
  echo "-- turn $n: reply words"; jq -r 'select(.type=="result") | .result' "$logs/$n.jsonl" | wc -w
  echo "-- turn $n: reply"; jq -r 'select(.type=="result") | .result' "$logs/$n.jsonl" || true
done
echo "-- branches"; git branch -a
echo "-- design folder, kept in your home folder"; find "$HOME/trellis-designs/$(basename "$work")" -type f 2>/dev/null || true
echo "-- issues at the end"; jq -r '.[] | "#\(.number) \(.state)\n\(.body)\n"' "$FAKE_ISSUES"
