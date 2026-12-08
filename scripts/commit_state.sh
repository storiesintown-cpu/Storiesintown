#!/usr/bin/env bash
# Saves data/ (state, plan, stories) back to the repository after a run.
set -euo pipefail
git config user.name "in-this-town-bot"
git config user.email "bot@users.noreply.github.com"
git add data/
if git diff --cached --quiet; then echo "no changes"; exit 0; fi
git commit -m "bot: update state [skip ci]"
for i in 1 2 3; do
  git pull --rebase -X theirs && git push && exit 0
  sleep 5
done
exit 1
