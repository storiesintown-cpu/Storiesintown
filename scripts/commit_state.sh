#!/usr/bin/env bash
# Saves data/ (state, plan, stories) back to the repository after a run.
# Only the data files this run changed are written on top of the latest main (never the run's whole old checkout,
# which would undo code pushed while the run worked). state.json is merged as JSON (scripts/merge_state.py).
set -euo pipefail
git config user.name "in-this-town-bot"
git config user.email "bot@users.noreply.github.com"
mapfile -t CHANGED < <( { git diff --name-only HEAD -- data/; git ls-files -o --exclude-standard data/; } | sort -u )
if [ ${#CHANGED[@]} -eq 0 ]; then echo "no changes"; exit 0; fi
rm -rf /tmp/data_mine && mkdir -p /tmp/data_mine
for f in "${CHANGED[@]}"; do [ -e "$f" ] && { mkdir -p "/tmp/data_mine/$(dirname "$f")"; cp "$f" "/tmp/data_mine/$f"; }; done
cp data/state.json /tmp/state_mine.json
git show HEAD:data/state.json > /tmp/state_base.json 2>/dev/null || echo "{}" > /tmp/state_base.json
for i in 1 2 3 4 5; do
  git fetch -q origin main
  git reset -q --hard origin/main
  for f in "${CHANGED[@]}"; do
    [ "$f" = "data/state.json" ] && continue
    if [ -e "/tmp/data_mine/$f" ]; then mkdir -p "$(dirname "$f")"; cp "/tmp/data_mine/$f" "$f"; else rm -f "$f"; fi
  done
  python3 scripts/merge_state.py /tmp/state_mine.json data/state.json data/state.json /tmp/state_base.json
  git add -A data/
  git diff --cached --quiet && { echo "nothing new after merge"; exit 0; }
  git commit -q -m "bot: update state [skip ci]" && git push -q origin HEAD:main && exit 0
  sleep 5
done
exit 1
