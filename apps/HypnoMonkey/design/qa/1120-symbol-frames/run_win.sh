#!/bin/zsh
# Hypno Monkey 11-20 phase 2 (win acts): every film, one headless Chrome at a time, against hypno-dev :3047.
cd /Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/qa/1120-symbol-frames
export BB_BASE=http://127.0.0.1:3047
run() { local tag=$1; shift; echo "=== $tag $(date +%T)"; node film.mjs "$@" > "w_log_$tag.txt" 2>&1; grep -v '^acts' "w_log_$tag.txt" | grep -v '^boot\|^loading\|^problems\|^scatter' | cut -c1-330; }
for size in 1920x1080 390x844; do
  r=$([ $size = 1920x1080 ] && echo 1 || echo 2)
  for h in H1 H2 H3 H4 H5; do run "win${h}_$size" $size win --book=baseWin$h --res=$r --tag=w$h; done
  run "winTopH1_$size" $size win --book=baseWinTopH1 --arm=H1 --topOnly=1 --res=$r --tag=wTopH1
  run "winTopH5_$size" $size win --book=baseWinTopH5 --arm=H5 --topOnly=1 --res=$r --tag=wTopH5
  run "chain_$size" $size bonus --passive=1 --book=baseTumbleChain --tag=wchain
  run "bonus_$size" $size bonus --passive=1 --tag=wbonus
  run "hold_$size" $size hold --secs=20 --book=baseTumbleChain --tag=whold
  run "autoN_$size" $size auto --rounds=8 --book=baseTumbleChain --tag=wautoN
  run "autoT_$size" $size auto --rounds=8 --turbo=1 --book=baseTumbleChain --tag=wautoT
  run "ambient_$size" $size ambient --tag=wambient
done
echo "=== all done $(date +%T)"
