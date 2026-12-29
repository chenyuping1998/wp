#!/bin/zsh
# Hard Time digger rebuild: split -> knees -> kit (stand34 tree) -> contact shadows -> pose drawings (push, raise) -> frames (idle 25 and 60 fps, all clips 25 fps) -> check + preview
set -e
D=/Users/stone/stake-engine/wp/apps/HardTime/design/cast_v7; P=/Applications/anaconda3/bin/python3; K=/Users/stone/tools/spine-generator-stand34; cd $D
[[ "$1" == nosplit ]] || { $P -I tools/split_digger.py; mkdir -p digger/layers_split; (cd digger/layers && cp leg_*.png pelvis.png foot_*.png ../layers_split/); }
$P -I tools/knees.py digger
(cd $K && node bin/spine-motion.js character $D/digger/layers -o $D/digger/spine --name digger --joints $D/digger/joints.json --params $D/digger/motion.params.json --no-gif | grep -E "流暢度|結論|⚠") || true
$P -I tools/add_shadows.py
$P -I tools/poses.py push raise peek dig throw
$P -I tools/line_props.py spoon
$P -I tools/add_poses.py digger
Q=digger/qa/b2; J=digger/spine/digger.json
node tools/frames.mjs $J $Q/frames.json --fps 25 >/dev/null &
node tools/frames.mjs $J $Q/frames_ship.json --fps 25 --clips idle >/dev/null &
node tools/frames.mjs $J $Q/idle60.json --fps 60 --clips idle >/dev/null &
node tools/frames.mjs $J $Q/poses60.json --fps 60 --clips idle_fidget,win_big,win_big_loop,win_big_end,dig,peek,throw,enter >/dev/null &
(cd $K && node bin/spine-motion.js check $D/$J --loops idle,win_big_loop | grep 分數 | cut -c1-40; node bin/spine-motion.js preview $D/$J -o $D/digger/spine/預覽.html >/dev/null) &
wait
