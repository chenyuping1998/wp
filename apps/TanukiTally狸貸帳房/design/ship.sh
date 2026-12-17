#!/bin/zsh
# Tunnel Teller: build, verify and stage. --check verifies the existing stage.
# --zip is optional; the normal deliverable is upload/TunnelTeller/.
set -eu
ROOT=/Users/stone/stake-engine
APP=$ROOT/wp-banandit/apps/TunnelTeller
STAGE=$ROOT/upload/TunnelTeller
PLAYTEST=$ROOT/dist/tunnelteller-playtest
PY=/Applications/anaconda3/bin/python3

# claude-review:after-render (read-only acceptance gate; no API)
$PY "$ROOT/qc-hub/claude-review/check_pipeline.py" "$0"

if [[ "${1:-}" == "--check" ]]; then
  $PY "$APP/design/check_package.py" "$STAGE"
  exit $?
fi
if [[ -f "$APP/design/WORK_IN_PROGRESS" ]]; then
  print 'Tunnel Teller is still awaiting final acceptance; staging is blocked.'
  exit 1
fi
cd "$APP"
node design/sync_math_config.mjs
node design/build_tunnel.mjs

# The books have not changed since the verified 11-27 run. Rebuild the sampled
# shell only when explicitly requested or when its data does not exist.
mkdir -p "$PLAYTEST"
if [[ ! -s "$PLAYTEST/stub-data.js" || -z "${SKIP_STUB:-}" ]]; then
  /Applications/anaconda3/envs/math-sdk/bin/python design/build_playtest_stub_data.py "$ROOT/math-sdk/games/TunnelTeller/library/publish_files" "$PLAYTEST/stub-data.js"
fi
rsync -a --delete --exclude stub-data.js --exclude stub.js build/ "$PLAYTEST/"
cp design/playtest_stub.js "$PLAYTEST/stub.js"
$PY - "$PLAYTEST/index.html" <<'PYEOF'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
if 'stub-data.js' not in s:
 s=s.replace('</head>', '<script src="./stub-data.js"></script>\n<script src="./stub.js"></script>\n</head>',1)
p.write_text(s)
PYEOF

# Preserve any earlier complete stage before replacing it. Nothing is zipped
# for delivery unless --zip was passed.
if [[ -d "$STAGE/frontend" ]]; then
  mkdir -p "$ROOT/_upload_backups"
  tar -czf "$ROOT/_upload_backups/TunnelTeller-stage-$(date +%Y%m%d-%H%M%S).tgz" -C "$ROOT/upload" TunnelTeller
fi
mkdir -p "$STAGE/frontend" "$STAGE/math" "$STAGE/thumbnail" "$STAGE/cover"
rsync -a --delete build/ "$STAGE/frontend/"
rsync -a --delete "$ROOT/math-sdk/games/TunnelTeller/library/publish_files/" "$STAGE/math/"
cp design/thumbnail/TunnelTeller-BG.png design/thumbnail/TunnelTeller-FG.png design/thumbnail/Silverstars-Logo.png "$STAGE/thumbnail/"
cp design/cover/TunnelTeller-Cover-BG.png design/cover/TunnelTeller-Cover-FG.png "$STAGE/cover/"
cp design/UPLOAD_README.md "$STAGE/README.md"
$PY design/check_package.py "$STAGE"
$PY "$ROOT/wp/.claude/skills/game-reskin/scripts/preflight.py" "$APP" --upload "$STAGE" --source-names PicklePanic,Pickle --docs "$ROOT/new-games/tunnel-teller"

if [[ "${1:-}" == "--zip" ]]; then
  cd "$ROOT/upload"
  zip -qr TunnelTeller-frontend.zip TunnelTeller/frontend
  zip -qr TunnelTeller-math.zip TunnelTeller/math
  zip -qr TunnelTeller-upload.zip TunnelTeller
fi
print "Verified stage: $STAGE"
print "Playtest: $PLAYTEST (rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en)"
