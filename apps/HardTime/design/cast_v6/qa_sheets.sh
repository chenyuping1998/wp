#!/bin/zsh
# QA sheets for every shipped reaction over the running idle (the game's own
# CastDirector via sim.mjs), rendered the way Pixi draws them.
#   design/cast_v6/qa_sheets.sh <outdir> <who> [crop] [scale] [fps]
set -e
cd "$(dirname $0)/../.."
Q=$1; who=$2; crop=${3:-0,0,1024,2048}; scale=${4:-0.3}; fps=${5:-10}
mkdir -p $Q
for ev in idle win winBig trigger wild; do
  if [[ $ev == idle ]]; then E=(); D=2.0; else E=(--events $ev@0.0); D=2.2; fi
  node design/cast_v6/sim.mjs design/cast_v6/out/$who $Q/${who}_$ev.json --fps $fps --dur $D $E >/dev/null
  /Applications/anaconda3/bin/python3 design/cast_v6/render.py $Q/${who}_$ev.json $Q --scale $scale --sheet 12 --label \
    --tex design/cast_v6/out/$who --crop=$crop --name ${who}_$ev >/dev/null
  rm $Q/${who}_$ev.json
done
ls $Q
