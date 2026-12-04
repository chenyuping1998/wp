#!/bin/zsh
# Deploy the current build/ as the 11-12 Turf-port playtest (stub RGS, math unchanged).
#   wp/apps/HardTime/design/turf_port_20261112/deploy_playtest.sh
# Open: preview "hardtime-turfport-1112" -> /?rgs_url=stub.local&sessionID=playtest
set -e
ROOT=/Users/stone/stake-engine
APP=$ROOT/wp/apps/HardTime
OUT=$ROOT/dist/hardtime-turfport-20261112
mkdir -p $OUT
rsync -a --delete --exclude stub-data.js --exclude stub.js $APP/build/ $OUT/
cp $APP/design/playtest_stub.js $OUT/stub.js
[[ -f $OUT/stub-data.js ]] || cp $ROOT/dist/hardtime-playtest/stub-data.js $OUT/stub-data.js
grep -q "stub.js" $OUT/index.html || perl -0pi -e 's#<head>#<head>\n<script src="./stub-data.js"></script>\n<script src="./stub.js"></script>\n#' $OUT/index.html
echo "deployed $OUT"
