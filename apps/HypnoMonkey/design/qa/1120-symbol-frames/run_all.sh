#!/bin/zsh
# Hypno Monkey 11-20: every film, one headless Chrome at a time, against the hypno-dev server on :3047.
cd /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/1120-symbol-frames
export BB_BASE=http://127.0.0.1:3047
run() { local tag=$1; shift; echo "=== $tag $(date +%T)"; node film.mjs "$@" > "log_$tag.txt" 2>&1; grep -v '^acts' "log_$tag.txt" | cut -c1-400; }
for size in 1920x1080 390x844; do
  run "idle_$size" $size idle --allsix=1
  run "land_$size" $size land
  run "win_$size" $size win
  run "bonus_$size" $size bonus --passive=1
  run "auto_$size" $size auto --rounds=8
done
run "auto_turbo_1920" 1920x1080 auto --rounds=8 --turbo=1 --tag=turbo
run "land_turbo_1920" 1920x1080 land --turbo=1 --tag=turbo
echo "=== all done $(date +%T)"
