#!/bin/zsh
# Hard Time bruiser rebuild: split -> knees -> kit -> straight punch arm -> half raised and both arms up (celebrate) -> frames (25 fps for sheets, 60 fps punch for the swap frames)
set -e
D=/Users/stone/stake-engine/wp/apps/HardTime/design/cast_v7; P=/Applications/anaconda3/bin/python3; cd $D
[[ "$1" == nosplit ]] || { $P -I tools/split_bruiser.py; mkdir -p bruiser/layers_split; (cd bruiser/layers && cp leg_*.png pelvis.png ../layers_split/); }
$P -I tools/knees.py bruiser
(cd /Users/stone/tools/spine-generator && node bin/spine-motion.js character $D/bruiser/layers -o $D/bruiser/spine --name bruiser --joints $D/bruiser/joints.json --params $D/bruiser/motion.params.json --no-gif | grep -E "流暢度|結論|⚠")
$P -I tools/add_punch_arm.py
$P -I tools/poses.py cheer half thump
$P -I tools/add_poses.py bruiser
node tools/frames.mjs bruiser/spine/bruiser.json bruiser/qa/b2/frames.json --fps 25 --clips idle,idle_weave,punch,hit,jump,celebrate >/dev/null &
node tools/frames.mjs bruiser/spine/bruiser.json bruiser/qa/b2/frames_ship.json --fps 25 --clips idle,punch,hit >/dev/null &
node tools/frames.mjs bruiser/spine/bruiser.json bruiser/qa/b2/punch60.json --fps 60 --clips punch >/dev/null &
node tools/frames.mjs bruiser/spine/bruiser.json bruiser/qa/b2/poses60.json --fps 60 --clips celebrate,thump >/dev/null &
(cd /Users/stone/tools/spine-generator && node bin/spine-motion.js check $D/bruiser/spine/bruiser.json --loops idle,idle_weave | grep 分數 | cut -c1-40; node bin/spine-motion.js preview $D/bruiser/spine/bruiser.json -o $D/bruiser/spine/預覽.html >/dev/null) &
wait
