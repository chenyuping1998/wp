#!/bin/zsh
# Front-only staging, run after `pnpm --filter tan-lines build`: ship.sh steps 5-7 without re-running the math
# regression (math untouched; the closing --check still compares the staged math with the library). Any math change: ship.sh.
set -e
ROOT=/Users/stone/stake-engine; APP=$ROOT/wp-tanlines/apps/TanLines; NAME=TanLines
PY=/Applications/anaconda3/envs/math-sdk/bin/python; PLAYTEST=$ROOT/dist/tanlines-playtest
rsync -a --exclude stub-data.js --exclude stub.js --delete-after $APP/build/ $PLAYTEST/
cp $APP/design/playtest_stub.js $PLAYTEST/stub.js
PLAYTEST=$PLAYTEST $PY - <<'P'
import os
p=os.environ["PLAYTEST"]+"/index.html"; s=open(p).read()
if "stub.js" not in s:
    open(p,"w").write(s.replace("<head>","<head>\n"+'<script src="./stub-data.js"></script>\n<script src="./stub.js"></script>\n',1))
P
$PY "$APP/design/stage_frontend.py"
$PY "$APP/design/package_manifest.py" --write
zsh $APP/design/ship.sh --check
