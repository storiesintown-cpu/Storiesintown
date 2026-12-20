#!/usr/bin/env bash
# Saves data/ (state, plan, stories) back to the repository after a run.
# state.json is merged as JSON (scripts/merge_state.py), never as text: text merges nested keys and lost videos.
set -euo pipefail
git config user.name "in-this-town-bot"
git config user.email "bot@users.noreply.github.com"
git add data/
if git diff --cached --quiet; then echo "no changes"; exit 0; fi
cp data/state.json /tmp/state_mine.json
git commit -m "bot: update state [skip ci]"
for i in 1 2 3 4; do
  git fetch -q origin main
  git show origin/main:data/state.json > /tmp/state_theirs.json
  git reset -q --soft origin/main 2>/dev/null || true
  git checkout -q origin/main -- data/state.json 2>/dev/null || true
  python3 scripts/merge_state.py /tmp/state_mine.json /tmp/state_theirs.json data/state.json
  git add data/
  git diff --cached --quiet && { echo "nothing new after merge"; exit 0; }
  git commit -q -m "bot: update state [skip ci]" && git push -q origin HEAD:main && exit 0
  sleep 5
done
exit 1
