#!/usr/bin/env bash
# design/cast_v3/rebuild.sh [clips]   drawings -> layers -> faces -> rig -> moves -> static/assets/spines
#   (no argument) everything; "clips": only the moves (acts_*.mjs), after an earlier full run
# Scratch goes to $WORK; only monkey.json / .atlas / .webp land in the app.
set -e
cd "$(dirname "$0")"
PY=${PY:-python}
WORK=${WORK:-D:/AI-work/temp/putt/v3}
export PATH="/e/stake/tools/node-v22.23.1-win-x64:$PATH"
for w in mg fg; do
  [ $w = mg ] && D=sushiMaster || D=sushiApprentice
  if [ "$1" != clips ]; then
    mkdir -p "$WORK/$w" "$WORK/out_$w"
    "$PY" cut_$w.py "$WORK/$w"; "$PY" face.py $w "$WORK/$w"; "$PY" rig.py $w "$WORK/$w" "$WORK/out_$w"
  fi
  node act.mjs "$WORK/out_$w" $w
  O=../../static/assets/spines/$D
  node -e "const f=require('fs');f.writeFileSync(process.argv[2],JSON.stringify(JSON.parse(f.readFileSync(process.argv[1],'utf8'))))" "$WORK/out_$w/monkey.json" "$O/monkey.json"
  cp "$WORK/out_$w/monkey.atlas" "$WORK/out_$w/monkey.webp" "$O/"
done
node check_cast.mjs
