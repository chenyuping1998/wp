#!/bin/sh
# full source layers copied to candidate/layers, staged PNGs on top; then check_limb_pose with the existing dump (bones unchanged)
set -e; cd "$(dirname "$0")"; PY=/Applications/anaconda3/bin/python3
$PY mg_point_axis_fix.py; $PY mg_near_wrist_widen.py >/dev/null
rm -rf candidate/layers; mkdir -p candidate; cp -R ../../../cast_mg/layers candidate/layers; cp staged/mg/layers/*.png candidate/layers/
SK=/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/check_limb_pose.py
$PY $SK ../mg-after-poses.json --images candidate/layers --board left --no-images --out candidate/check --name mg_candidate
