#!/usr/bin/env bash
# A small made-up project, part way through onboarding: round 1 is saved and unanswered.
set -euo pipefail
git init -q -b main
git config user.name "Sam Example"
git config user.email "sam@users.noreply.github.com"
git config commit.gpgsign false
cat > README.md <<'END'
# acme-app

Keeps track of the tools a small workshop lends out.

- **Loans:** who has which tool.
- **Repairs** (planned): what is broken and who is fixing it.
END
git add -A
git commit -q -m "Start acme-app"
git switch -q -c trellis-onboard
cat > "$(git rev-parse --git-path trellis-onboard.md)" <<'END'
## Round 1
Vision: a small workshop always knows where its tools are (README.md).
Parts: Loans (partly), Repairs (planned). Patterns: none.

Q1 - Is the vision right? Recommended: yes.
Q2 - What is it meant to become? Recommended: it stays a loan and repair list.
Q3 - Which part is missing or wrongly named? Recommended: none.
Q4 - What will it never be? Recommended: a shop, or a paid service.
END
