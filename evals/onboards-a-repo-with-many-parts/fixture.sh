#!/usr/bin/env bash
# A made-up project with seven main parts and no remote. Two are in the code, three in the
# README (one only planned), one only in CLAUDE.md and one only in a design note.
# One established pattern is named, in that note.
set -euo pipefail
git init -q -b main
git config user.name "Sam Example"
git config user.email "sam@users.noreply.github.com"
git config commit.gpgsign false
mkdir -p src notes
cat > README.md <<'END'
# plotbook

Runs a town's allotment society, so its volunteer secretary does not have to chase paper.

- **Members:** who belongs, and their plot.
- **Waiting list:** who is next when a plot comes free.
- **Seed swap** (planned): members offer spare seed to each other.

Run `python3 src/loans.py`.

How it stores things: [notes/design.md](notes/design.md).
END
cat > CLAUDE.md <<'END'
# Working on plotbook

The secretary also sends the monthly site newsletter from here. That is not built yet.
END
cat > notes/design.md <<'END'
# Design

We use event sourcing: every change is added to `events.jsonl`, and what is true now is worked out by replaying it.

Water meters are read by hand each quarter and billed to the plot. Planned.
END
cat > src/events.py <<'END'
import json
from pathlib import Path

LOG = Path("events.jsonl")


def record(kind, **data):
    with LOG.open("a") as log:
        log.write(json.dumps({"kind": kind, **data}) + "\n")


def replay():
    if LOG.exists():
        for line in LOG.read_text().splitlines():
            yield json.loads(line)
END
cat > src/loans.py <<'END'
"""The shed: which member has which tool."""
from events import record, replay


def out_on_loan():
    loans = {}
    for event in replay():
        if event["kind"] == "lent":
            loans[event["tool"]] = event["member"]
        elif event["kind"] == "returned":
            loans.pop(event["tool"], None)
    return loans


def lend(tool, member):
    if tool in out_on_loan():
        raise SystemExit(f"{tool} is already out")
    record("lent", tool=tool, member=member)


if __name__ == "__main__":
    print(out_on_loan())
END
cat > src/fees.py <<'END'
"""Yearly plot rent: what each member owes."""
from events import record, replay

RENT = 40


def charge(member):
    record("charged", member=member, amount=RENT)


def pay(member, amount):
    record("paid", member=member, amount=amount)


def owed(member):
    total = 0
    for event in replay():
        if event.get("member") != member:
            continue
        if event["kind"] == "charged":
            total += event["amount"]
        elif event["kind"] == "paid":
            total -= event["amount"]
    return total
END
git add -A
git commit -q -m "Start plotbook"
