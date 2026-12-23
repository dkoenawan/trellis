#!/usr/bin/env bash
# A small made-up project with docs in the wrong places and no remote.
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
mkdir -p docs/notes
cat > docs/notes/run.md <<'END'
# Running it

Run `python3 src/app.py` to list what is out on loan.
END
cat > docs/design.md <<'END'
# Design

Loans are kept in one JSON file, because one person uses the app at a time.
END
printf '\n[Design](docs/design.md)\n' >> README.md
git add -A
git commit -q -m "Start acme-app"
