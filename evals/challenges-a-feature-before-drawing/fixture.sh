#!/usr/bin/env bash
# A made-up, onboarded project whose decisions rule out part of the feature that will be asked for.
set -euo pipefail
git init -q -b main
git config user.name "Sam Example"
git config user.email "sam@users.noreply.github.com"
git config commit.gpgsign false
design=docs/explanation/solution-design
mkdir -p .github/workflows src "$design"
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

[Docs](docs/index.md)
END
printf '# Map\n\n[Design](explanation/solution-design/)\n' > docs/index.md
cat > src/server.py <<'END'
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

LOANS = [{"book": "Emma", "member": "M1", "due": "2027-01-10"}]


class Loans(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(LOANS).encode())


if __name__ == "__main__":
    HTTPServer(("", 8000), Loans).serve_forever()
END
n=1
for page in 01-about 02-problem-and-goals 03-principles-and-patterns 04-functional-capabilities \
    05-architecture 06-technical-capabilities 07-non-functional-requirements 08-decisions 09-raid; do
  printf '# %s. %s\n\nNot written for this example.\n' "$n" "${page#??-}" > "$design/$page.md"
  n=$((n + 1))
done
cat > "$design/02-problem-and-goals.md" <<'END'
# 2. Problem, goals and constraints

Members phone the desk to ask what they have on loan.

**G1.** A member sees and renews their own loans.

**C1.** The library holds no member's name, email or phone number. A member is a card number.
END
printf '# 5. Architecture\n\n**An [N-tier app](https://github.com/dkoenawan/trellis/blob/main/docs/reference/good-code.md):** a Python server holds the loans.\n' > "$design/05-architecture.md"
git add -A
git commit -q -m "Start town-library"
