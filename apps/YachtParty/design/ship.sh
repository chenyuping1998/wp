#!/bin/zsh
# Ahoy Sweetheart (internal id YachtParty; titled Starboard Sweetheart until 12-10): build, verify and stage. --check verifies the existing stage.
# --zip is optional; the normal deliverable is upload/YachtParty/.
# Staging is blocked while design/WORK_IN_PROGRESS exists (created at scaffold, 2026-12-04).
set -eu
ROOT=/Users/stone/stake-engine
GAME=YachtParty
APP=$ROOT/wp-banandit/apps/$GAME
STAGE=$ROOT/upload/$GAME
MATH=$ROOT/math-sdk/games/$GAME/library/publish_files
PLAYTEST=$ROOT/dist/yachtparty-playtest
PY=/Applications/anaconda3/bin/python3

# claude-review:after-render (read-only acceptance gate; no API)
$PY "$ROOT/qc-hub/claude-review/check_pipeline.py" "$0"

if [[ "${1:-}" == "--check" ]]; then
  $PY "$APP/design/check_package.py" "$STAGE"
  exit $?
fi
if [[ -f "$APP/design/WORK_IN_PROGRESS" ]]; then
  # A one-off override needs Stone's word and a reason, and is logged (2026-12-06: the greybox's first platform
  # upload, Stone 「Starboard 先傳一版」). The file itself stays until INHERITED.md / INTERIM.md are resolved.
  if [[ -z "${ALLOW_WIP_STAGE:-}" ]]; then
    print 'Ahoy Sweetheart is still in production (design/WORK_IN_PROGRESS); staging is blocked.'
    print 'One-off override (Stone asked for it): ALLOW_WIP_STAGE="<who said what, date>" zsh design/ship.sh'
    exit 1
  fi
  print "$(date '+%Y-%m-%d %H:%M:%S') staged while WORK_IN_PROGRESS: $ALLOW_WIP_STAGE" >> "$APP/design/WORK_IN_PROGRESS.overrides.log"
  print "WORK_IN_PROGRESS override: $ALLOW_WIP_STAGE"
fi
cd "$APP"
[[ -f "$MATH/index.json" ]] || { print "no published maths at $MATH"; exit 1; }
# 12-23 (Stone: no rope ring on any card at rest): a reinstall of the delivered cards (install_symbols_a.py,
# tier_tiles.py) brings the rings back; design/strip_rope_rings.py takes them off again
$PY design/strip_rope_rings.py --check || { print 'cards wear rope rings again: run design/strip_rope_rings.py'; exit 1; }
node design/sync_math_config.mjs
node design/build_app.mjs

# NO_PLAYTEST=1 skips the local playtest shell (its stub data is a memory-heavy job: ask Stone first); the
# upload stage below does not need it.
if [[ -z "${NO_PLAYTEST:-}" ]]; then
# Rebuild the sampled shell's data unless SKIP_STUB is set and the data exists.
mkdir -p "$PLAYTEST"
if [[ ! -s "$PLAYTEST/stub-data.js" || -z "${SKIP_STUB:-}" ]]; then
  /Applications/anaconda3/envs/math-sdk/bin/python design/build_playtest_stub_data.py "$MATH" "$PLAYTEST/stub-data.js"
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
fi

# Preserve any earlier complete stage before replacing it. Nothing is zipped
# for delivery unless --zip was passed.
if [[ -d "$STAGE/frontend" ]]; then
  mkdir -p "$ROOT/_upload_backups"
  tar -czf "$ROOT/_upload_backups/$GAME-stage-$(date +%Y%m%d-%H%M%S).tgz" -C "$ROOT/upload" $GAME
fi
mkdir -p "$STAGE/frontend" "$STAGE/math" "$STAGE/thumbnail" "$STAGE/cover"
rsync -a --delete build/ "$STAGE/frontend/"
rsync -a --delete "$MATH/" "$STAGE/math/"
cp design/thumbnail/$GAME-BG.png design/thumbnail/$GAME-FG.png design/thumbnail/Silverstars-Logo.png "$STAGE/thumbnail/"
cp design/cover/$GAME-Cover-BG.png design/cover/$GAME-Cover-FG.png "$STAGE/cover/"
cp design/UPLOAD_README.md "$STAGE/README.md"
$PY design/check_package.py "$STAGE"
$PY "$ROOT/wp/.claude/skills/game-reskin/scripts/preflight.py" "$APP" --upload "$STAGE" --source-names TunnelTeller,"Tunnel Teller",Tunnel,PicklePanic,Pickle,"Yacht Party",Starboard --docs "$ROOT/new-games/yacht-party"

if [[ "${1:-}" == "--zip" ]]; then
  cd "$ROOT/upload"
  zip -qr $GAME-frontend.zip $GAME/frontend
  zip -qr $GAME-math.zip $GAME/math
  zip -qr $GAME-upload.zip $GAME
fi
print "Verified stage: $STAGE"
print "Playtest: $PLAYTEST (rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en)"
