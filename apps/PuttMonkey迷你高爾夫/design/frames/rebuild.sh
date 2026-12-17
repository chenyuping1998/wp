#!/usr/bin/env bash
# design/frames/rebuild.sh : re-bake the golfer's frames after any change to his rig
# (design/swing/rebuild.sh, build_cast_mesh.py Putt, polish_cast_motion.mjs).
# Scratch goes to D:/stake-tmp/putt-frames; only the sheets and the JSON land in the app.
set -e
cd "$(dirname "$0")/../.."
PY=E:/stake/math-sdk/env/Scripts/python.exe
export PATH="/e/stake/tools/node-v22.23.1-win-x64:$PATH"
TMP=${TMP_FRAMES:-D:/stake-tmp/putt-frames}
node design/polish_cast_motion.mjs >/dev/null
node design/frames/bake_golfer_frames.mjs "$TMP" 12
# eight renderers, clips spread by frame count
IFS='|' read -ra G <<< "$(node -e "const i=require('$TMP/index.json');const k=Object.entries(i.clips).sort((a,b)=>b[1].n-a[1].n).map(e=>e[0]);const g=Array.from({length:8},()=>[]),s=Array(8).fill(0);for(const c of k){const j=s.indexOf(Math.min(...s));g[j].push(c);s[j]+=i.clips[c].n}console.log(g.map(x=>x.join(' ')).join('|'))")"
for g in "${G[@]}"; do $PY -I design/frames/render_golfer_frames.py "$TMP" "$TMP/out" 0.6 $g >/dev/null & done
wait
$PY -I design/frames/pack_golfer_frames.py "$TMP" "$TMP/out"
node --experimental-strip-types --no-warnings design/frames/check_golfer_player.mjs
