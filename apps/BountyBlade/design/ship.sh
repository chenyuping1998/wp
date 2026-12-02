#!/bin/zsh

# claude-review:after-render (read-only acceptance gate; no API)
if ! /Applications/anaconda3/bin/python3 "/Users/stone/stake-engine/qc-hub/claude-review/check_pipeline.py" "$0"; then
  exit 1
fi
# Bounty Blade — the packaging pipeline, in the one order that works.
#
# Written on the FIRST packaging pass rather than after the fifth, because the
# sequence has a dependency that is easy to get wrong by hand: the playtest stub
# data is generated from upload/BountyBlade/math, so step 3 must run AFTER step 2,
# not before. Capo Nostra retyped this sequence five times in one session.
#
#   ./design/ship.sh          full pipeline, staged into upload/<Game>/ — NO zips
#   ./design/ship.sh --zip    the same, and then build the three zips
#   ./design/ship.sh --check  sanity greps only, no rebuild
#
# What this does NOT do is verify the game. A green run here means the bundle is
# internally consistent and free of playtest/old-game contamination; it says
# nothing about whether the game looks or plays right. See packaging.md §9.
set -e

ROOT=/Users/stone/stake-engine
APP=$ROOT/wp-bounty/apps/BountyBlade
GAME=bounty_blade
NAME=BountyBlade
PY=/Applications/anaconda3/envs/math-sdk/bin/python
PLAYTEST=$ROOT/dist/bountyblade-playtest

say() { print -P "%F{cyan}==> $1%f"; }

checks() {
  say "7. sanity checks (the actual gate, not the zip)"
  local fail=0
  $PY "$APP/design/check_math_bundle.py" "$ROOT/upload/$NAME/math" || fail=1
  $PY "$APP/design/package_manifest.py" || fail=1
  python3 "$ROOT/wp/.claude/skills/game-reskin/scripts/check_thumbnail.py" --upload "$ROOT/upload/$NAME" || fail=1
  # Old-game contamination. Greps the BUILT bundle, never src: a stale build is
  # how a correct source change still ships the old behaviour.
  # Bounty Blade was cut from Wild Alchemy (itself cut from Hard Time): none of
  # their words may survive in the player-facing copy.
  for term in "Capo Nostra" "capo_nostra" "CapoNostra" "Hot Miami" "hot_miami" \
              "Tommy Gun" "Vault Frame" "Vault Door" "Silverstars Studio" \
              "Signet Ring" "Black Sedan" "GoBananas" "SOLDIER" "THE DON" \
              "HARD TIME" "Hard Time" "Searchlight" "WARDEN" \
              "WILD ALCHEMY" "Wild Alchemy" "Alchemist" "Homunculus" "Master Adept" \
              "Furnace Keeper" "Multiplier Ladder" "SUPER FREE GAME"; do
    local n=$(grep -o "$term" $ROOT/upload/$NAME/frontend/index.html 2>/dev/null | wc -l | tr -d ' ')
    [[ "$n" != "0" ]] && { print "  FAIL: '$term' x$n in the upload frontend"; fail=1; }
  done
  # Playtest contamination.
  local hosts=$(grep -oE "localhost:[0-9]+|stub\.local" $ROOT/upload/$NAME/frontend/index.html | sort -u)
  [[ -n "$hosts" ]] && { print "  FAIL: playtest hosts in the upload frontend: $hosts"; fail=1; }
  local stubs=$(ls $ROOT/upload/$NAME/frontend | grep -iE "stub|playtest" || true)
  [[ -n "$stubs" ]] && { print "  FAIL: playtest files in the upload frontend: $stubs"; fail=1; }
  # Old asset folders — across ALL of assets/, not just sprites/.
  #
  # The first version of this check only listed assets/sprites. It reported
  # "all clean" on a bundle that was shipping assets/audio/capo/ — eleven MB of
  # Capo Nostra's audio including the Tommy Gun's gunfire — because the folder
  # was one level over from where the check looked. Found by listing the zip,
  # not by the gate. A check scoped to where the last bug was is scoped to miss
  # the next one.
  local old=$(cd $ROOT/upload/$NAME/frontend/assets 2>/dev/null && find . -type d | grep -iE "capo|hotMiami|gobananas|neon|miami|hard_time|hardtime|htCast|castLayers|wildAlchemy|wild_alchemy|castSpine43" || true)
  [[ -n "$old" ]] && { print "  FAIL: old-game asset folders shipped:"; print "$old" | sed 's/^/    /'; fail=1; }
  # The disclaimer line review DICTATED — see review-findings.md §1.
  grep -q "TM and © 2026 Engine\." $ROOT/upload/$NAME/frontend/index.html \
    || { print "  FAIL: the dictated disclaimer line is missing or reworded"; fail=1; }
  # Every mode's max win must match the shipped math.
  # The minifier writes 12000 as `12e3`. The first version of this check grepped
  # for "12000", found nothing, and reported a correct bundle as broken.
  grep -qE "2e4|20000" $ROOT/upload/$NAME/frontend/index.html \
    || { print "  FAIL: 20000x cap not present in the shipped config"; fail=1; }

  [[ $fail == 1 ]] && { print "\nPACKAGE IS CONTAMINATED — do not zip."; return 1; }
  print "  all clean"
}

# ZIPPING IS OPT-IN — `--zip`.
#
# The user's standing instruction (2026-09-20): do not produce zips unless they
# ask for them. The deliverable of a normal run is the STAGED BUNDLE at
# upload/<Game>/ — frontend, math, thumbnail, README, all checked. The zips are
# a separate, explicit step because they are what gets handed to the platform,
# and that is the user's call to make, not a side effect of rebuilding.
ZIP=0
for arg in "$@"; do
  [[ "$arg" == "--zip" ]] && ZIP=1
done

if [[ "$1" == "--check" ]]; then
  checks
  exit $?
fi

say "1. sync the math config into the frontend"
cd $APP && $PY design/sync_math_config.py $ROOT/math-sdk

say "2. copy the math library into the upload package"
mkdir -p $ROOT/upload/$NAME/math
$PY "$APP/design/check_math_bundle.py" "$ROOT/math-sdk/games/$GAME/library/publish_files"
rsync -a --delete $ROOT/math-sdk/games/$GAME/library/publish_files/ $ROOT/upload/$NAME/math/
$PY "$APP/design/check_math_bundle.py" "$ROOT/upload/$NAME/math"
# Rules-vs-books gate: every staged book is checked against this game's own rules (one kind of
# special per board, blades never on the VOLLEY reel, line multiplier = sum of the expanded reels
# on the line, retriggers +2/+4, meter and SLASH SPIN unlocks, SLASH counts) and the frequencies
# are printed. It reads library/publish_files, which step 2 has just copied byte for byte.
$PY "$ROOT/math-sdk/games/$GAME/design/measure_published.py" | tee "$ROOT/upload/$NAME/MATH-CHECK.txt" | tail -30
[[ "$(grep -c "rule checks: all pass" "$ROOT/upload/$NAME/MATH-CHECK.txt")" == "5" ]] || { print "  FAIL: not all five modes passed their rule checks"; exit 1; }
STAKE_NO_UPDATE_CHECK=1 stakecli compliance "$ROOT/upload/$NAME/math" | tail -6

say "3. rebuild the playtest stub data (reads step 2's output)"
mkdir -p $PLAYTEST
if [[ -n "$SKIP_STUB" ]]; then print "   SKIP_STUB set — stub data left as is (books unchanged)"; else $PY design/build_playtest_stub_data.py $ROOT/upload/$NAME/math $PLAYTEST/stub-data.js; fi

say "4. frontend build + guards"
cd $ROOT/wp-bounty && pnpm --filter bounty-blade build

say "5. deploy the playtest build"
mkdir -p $PLAYTEST
rsync -a --exclude stub-data.js --exclude stub.js --delete-after $APP/build/ $PLAYTEST/
cp $APP/design/playtest_stub.js $PLAYTEST/stub.js
# rsync overwrites index.html from the fresh build, which strips the stub tags.
# Re-inject rather than assume they survived.
PLAYTEST=$PLAYTEST $PY - <<'PYEOF'
import os
p = os.environ["PLAYTEST"] + "/index.html"
s = open(p).read()
if "stub.js" not in s:
    tags = '<script src="./stub-data.js"></script>\n<script src="./stub.js"></script>\n'
    open(p, "w").write(s.replace("<head>", "<head>\n" + tags, 1))
    print("   stub scripts re-injected")
else:
    print("   stub scripts already present")
PYEOF

say "6. deploy the upload frontend"
$PY "$APP/design/stage_frontend.py"
$PY "$APP/design/package_manifest.py" --write

checks

if [[ "$ZIP" == "1" ]]; then
  say "8. zip (asked for with --zip)"
  cd $ROOT/upload
  rm -f $NAME-frontend.zip $NAME-math.zip $NAME-upload.zip
  zip -qr $NAME-frontend.zip $NAME/frontend
  zip -qr $NAME-math.zip $NAME/math
  zip -qr $NAME-upload.zip $NAME
  ls -lh $NAME-*.zip
else
  say "8. zip — SKIPPED (pass --zip to build them)"
  print "   staged bundle is ready at $ROOT/upload/$NAME/"
fi

say "done — now open the playtest shell and actually look at it (packaging.md §9)"
