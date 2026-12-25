#!/usr/bin/env bash
# A made-up project, onboarded before there were architecture types, with no remote.
set -euo pipefail
git init -q -b main
git config user.name "Sam Example"
git config user.email "sam@users.noreply.github.com"
git config commit.gpgsign false
design=docs/explanation/solution-design
mkdir -p .github/workflows src web "$design"
cat > .github/workflows/trellis.yml <<'END'
name: trellis
on:
  pull_request:
jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dkoenawan/trellis/check@main
END
cat > README.md <<'END'
# town-library

Members see what they have on loan and renew it, from their phone.

Run `python3 src/server.py`. [Docs](docs/index.md).
END
printf '# Map\n\n[Design](explanation/solution-design/)\n' > docs/index.md
cat > src/server.py <<'END'
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Loans(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps([{"book": "Emma", "member": "M1", "due": "2027-01-10"}]).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    HTTPServer(("", 8000), Loans).serve_forever()
END
printf '<h1>My loans</h1>\n<ul id="loans"></ul>\n' > web/index.html
n=1
for page in 01-about 02-problem-and-goals 03-principles-and-patterns 04-functional-capabilities \
    05-architecture 06-technical-capabilities 07-non-functional-requirements 08-decisions 09-raid; do
  printf '# %s. %s\n\nNot written for this example.\n' "$n" "${page#??-}" > "$design/$page.md"
  n=$((n + 1))
done
cat > "$design/02-problem-and-goals.md" <<'END'
# 2. Problem and goals

Members phone the desk to ask what they have on loan.

**G1.** A member sees and renews their own loans. Signing in is needed.
END
cat > "$design/05-architecture.md" <<'END'
# 5. Architecture

A web page and a small Python server that holds the loans.
END
git add -A
git commit -q -m "Start town-library"
