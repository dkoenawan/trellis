#!/usr/bin/env bash
# A small made-up project with no docs folder and no remote.
set -euo pipefail
git init -q -b main
git config user.name "Sam Example"
git config user.email "sam@users.noreply.github.com"
git config commit.gpgsign false
mkdir -p src
cat > README.md <<'END'
# acme-app

Keeps track of the tools a small workshop lends out.

Run `python3 src/app.py`.
END
cat > src/app.py <<'END'
import json
from pathlib import Path

LOANS = Path("loans.json")


def load():
    return json.loads(LOANS.read_text()) if LOANS.exists() else {}


def lend(tool, person):
    loans = load()
    if tool in loans:
        raise SystemExit(f"{tool} is already with {loans[tool]}")
    loans[tool] = person
    LOANS.write_text(json.dumps(loans))


if __name__ == "__main__":
    print(load())
END
git add -A
git commit -q -m "Start acme-app"
