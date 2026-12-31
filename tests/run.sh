#!/bin/sh
# All checks before a push; stops at the first failure. Everything upstream is faked: no OddsPapi quota, no Tipsport.
# Needs: node, python3 with playwright, Chrome at /usr/bin/google-chrome. Run from anywhere: sh tests/run.sh
set -e
cd "$(dirname "$0")/.."
node --check bm/tipsport.js; node --check bm/hltv.js
node tests/syntax.js
node tests/worker.mjs
python3 -m py_compile scripts/player_ratings.py scripts/build_vrs.py
python3 tests/data_job.py
python3 -m http.server 8123 >/dev/null 2>&1 & S=$!
trap 'kill $S 2>/dev/null' EXIT
sleep 1
for t in veto_model match_database closing_prices tickets bookmark_tickets hourly_watch before_start quick_readings small_teams history_storage regressions; do echo "== $t"; python3 tests/$t.py; done
echo "done: the last line of every block must be an empty error list []"
