#!/bin/zsh
# LootKnight scaffold (2026-12-04): this is still Hairpin Heat's pipeline. Locked until rewritten for LootKnight.
echo "ship.sh: still Hairpin Heat's pipeline (LootKnight scaffold) — stop." >&2; exit 1

# claude-review:after-render (read-only acceptance gate; no API)
if ! /Applications/anaconda3/bin/python3 "/Users/stone/stake-engine/qc-hub/claude-review/check_pipeline.py" "$0"; then
  exit 1
fi
# Hairpin Heat — the packaging pipeline, in the one order that works.
#
# 2026-11-25: rewritten from Bounty Blade's copy (that copy carried an `exit 1` guard because every path
# in it still pointed at upload/BountyBlade). Bounty Blade lives in the SAME worktree (wp-bounty) and is
# still in review: nothing here may read from or write to its app, its math or its upload folder. The
# guard block below refuses to run if any path names it.
#
# The sequence has a dependency that is easy to get wrong by hand: the playtest stub data is generated
# from upload/HairpinHeat/math, so step 3 must run AFTER step 2, not before.
#
#   ./design/ship.sh          full pipeline, staged into upload/HairpinHeat/ — NO zips
#   ./design/ship.sh --zip    the same, and then build the three zips
#   ./design/ship.sh --check  sanity greps only, no rebuild
#   SKIP_STUB=1               keep the playtest stub data (books unchanged; the builder is memory-heavy)
#   SKIP_MATH_CHECKS=1        skip the two published-book rule passes (books unchanged)
#
# What this does NOT do is verify the game. A green run here means the bundle is internally consistent
# and free of playtest/old-game contamination; it says nothing about whether the game looks or plays
# right. See packaging.md §9. Afterwards run game-reskin's preflight.py (printed at the end).
set -e

ROOT=/Users/stone/stake-engine
APP=$ROOT/wp-bounty/apps/HairpinHeat
GAME=hairpin_heat
NAME=HairpinHeat
PKG=hairpin-heat
MATH=$ROOT/math-sdk/games/$GAME
UPLOAD=$ROOT/upload/$NAME
PLAYTEST=$ROOT/dist/hairpinheat-playtest
PY=/Applications/anaconda3/envs/math-sdk/bin/python
GPY=/Applications/anaconda3/bin/python3   # Pillow/numpy for the store-art check (system python3 has neither)
STAKECLI=$HOME/.local/bin/stakecli

# ── Hairpin Heat only ──────────────────────────────────────────────────────────────────────────────
# Every path must be this game's. "wp-bounty" is the worktree's own name, so the test is for the source
# game's names (BountyBlade / bounty_blade / bounty-blade), not for the word "bounty".
for v in "$APP" "$GAME" "$NAME" "$PKG" "$MATH" "$UPLOAD" "$PLAYTEST"; do
  case "${v:l}" in
    *bountyblade*|*bounty_blade*|*bounty-blade*) print -u2 "ship.sh: '$v' names Bounty Blade — stop."; exit 1 ;;
  esac
done
[[ "$APP" == "$ROOT/wp-bounty/apps/HairpinHeat" && "$GAME" == hairpin_heat && "$NAME" == HairpinHeat \
   && "$UPLOAD" == "$ROOT/upload/HairpinHeat" && "$MATH" == "$ROOT/math-sdk/games/hairpin_heat" ]] \
  || { print -u2 "ship.sh: paths are not Hairpin Heat's — stop."; exit 1; }
grep -q "\"name\": \"$PKG\"" "$APP/package.json" || { print -u2 "ship.sh: $APP/package.json is not $PKG — stop."; exit 1; }

# Hairpin Heat's own set is in (1125I: assets/audio/hairpin_heat/, checked by design/check_hairpin_audio.py),
# so nothing of the source game's audio is tolerated: its folder, its file paths and its kunai_* cue keys all
# fail the checks below. Keep this empty.
AUDIO_TODO_TOLERATE=""

say() { print -P "%F{cyan}==> $1%f"; }

checks() {
  say "7. sanity checks (the actual gate, not the zip)"
  local fail=0
  local U=$UPLOAD/frontend
  [[ -f $U/index.html && -d $U/assets ]] || { print "  FAIL: no staged frontend at $U"; return 1; }
  $PY "$APP/design/check_math_bundle.py" "$UPLOAD/math" || fail=1
  $PY "$APP/design/package_manifest.py" --root "$UPLOAD" || fail=1
  $GPY "$ROOT/wp/.claude/skills/game-reskin/scripts/check_thumbnail.py" --upload "$UPLOAD" || fail=1

  # Old-game contamination. Greps the BUILT bundle (index.html carries the inlined bundle; _app has the
  # same code as files) AND every served text file under the staged frontend — JSON manifests, atlases,
  # svg, txt (build-version.txt said "BountyBlade … front v10" until 11-25) — never src: a stale build is how a correct
  # source change still ships the old behaviour. Case-sensitive, player-facing forms only: lowercase
  # internal keys such as 'ronin_strike' or roninRise survive minification and are not player-facing,
  # and "SAMURAI SPIN" is the shared template's default bet-mode copy (state-shared/constants.ts), which
  # is in every game's bundle — so "SAMURAI" in capitals is deliberately not a term.
  local shipped=$(mktemp -t hh_ship_bundle)
  find $U -type f \( -name '*.html' -o -name '*.js' -o -name '*.json' -o -name '*.atlas' -o -name '*.svg' \
       -o -name '*.txt' -o -name '*.css' \) -exec cat {} + > $shipped
  if [[ -n "$AUDIO_TODO_TOLERATE" ]]; then
    # inert while AUDIO_TODO_TOLERATE is empty: would drop a borrowed set's paths and its cue keys
    perl -pi -e "s#${AUDIO_TODO_TOLERATE}/[A-Za-z0-9_/.\-]+##g; s#kunai_(?:throw|hit_\\d)##g" $shipped
  fi
  local term n
  # Hairpin Heat was cut from Bounty Blade (cut from Wild Alchemy, cut from Hard Time, from the Capo /
  # Hot Miami line): none of their words may survive. Bounty's set is from its rulesText.ts
  # (SYMBOL_NAMES, COPY, section titles) and featureRules.ts, plus its cast and theme words.
  for term in "Capo Nostra" "capo_nostra" "CapoNostra" "Hot Miami" "hot_miami" \
              "Tommy Gun" "Vault Frame" "Vault Door" "Silverstars Studio" \
              "Signet Ring" "Black Sedan" "GoBananas" "SOLDIER" "THE DON" \
              "HARD TIME" "Hard Time" "Searchlight" "WARDEN" \
              "WILD ALCHEMY" "Wild Alchemy" "Alchemist" "Homunculus" "Master Adept" \
              "Furnace Keeper" "Multiplier Ladder" "SUPER FREE GAME" \
              "Bounty Blade" "BOUNTY BLADE" "BountyBlade" "bountyBlade" "bounty_blade" "bounty-blade" \
              "BOUNTY HUNT" "Bounty Hunt" "VOLLEY" "Volley" "SLASH SPIN" "Slash Spin" \
              "Ronin" "RONIN" "Kunoichi" "KUNOICHI" "kunoichi" "kunai" "Kunai" "KUNAI" \
              "samurai" "Samurai" "katana" "Katana" "shuriken" "Shuriken" "ninja" "Ninja" "swordsm" \
              "Wanted Poster" "WANTED POSTER" "Oni Mask" "Straw Hat" "Rice Balls" "Gold Koban" "Koban" \
              "手配書" "懸賞令" "鬼面" "小判" "Steckbrief"; do
    n=$(grep -oF -- "$term" $shipped | wc -l | tr -d ' ')
    [[ "$n" != "0" ]] && { print "  FAIL: '$term' x$n in the upload frontend"; fail=1; }
  done
  rm -f $shipped
  # Playtest contamination.
  local hosts=$(grep -rohE "localhost:[0-9]+|stub\.local" $U/index.html $U/_app | sort -u)
  [[ -n "$hosts" ]] && { print "  FAIL: playtest hosts in the upload frontend: $hosts"; fail=1; }
  local stubs=$(ls $U | grep -iE "stub|playtest" || true)
  [[ -n "$stubs" ]] && { print "  FAIL: playtest files in the upload frontend: $stubs"; fail=1; }
  # Old asset folders — across ALL of assets/, not just sprites/.
  #
  # The first version of this check only listed assets/sprites. It reported "all clean" on a bundle that
  # was shipping assets/audio/capo/ — eleven MB of Capo Nostra's audio — because the folder was one level
  # over from where the check looked. A check scoped to where the last bug was is scoped to miss the next.
  # Directories only: hairpinHeat/fx/coin_0..7.png are this game's own coins, sprites/coin was the old
  # sheet (moved out 11-25).
  local old=$(cd $U/assets && find . -type d | grep -iE "capo|hotMiami|gobananas|neon|miami|hard_time|hardtime|htCast|castLayers|wildAlchemy|wild_alchemy|castSpine43|bountyBlade|bounty_blade|ronin|kunoichi|bigwin|coin" || true)
  if [[ -n "$AUDIO_TODO_TOLERATE" ]]; then
    old=$(print -r -- "$old" | grep -vxE "\./audio/${AUDIO_TODO_TOLERATE}(/sfx)?" || true)   # inert (empty)
  fi
  [[ -n "$old" ]] && { print "  FAIL: old-game asset folders shipped:"; print -r -- "$old" | sed 's/^/    /'; fail=1; }
  # assets/audio holds this game's set and the howler sprite, nothing else.
  local allowed=(hairpin_heat sounds.json sounds.wav)
  [[ -n "$AUDIO_TODO_TOLERATE" ]] && allowed+=($AUDIO_TODO_TOLERATE)   # inert (empty)
  local entry
  [[ -d $U/assets/audio ]] || { print "  FAIL: no assets/audio in the upload frontend"; fail=1; }
  for entry in $U/assets/audio/*(N); do
    (( ${allowed[(Ie)${entry:t}]} )) || { print "  FAIL: unexpected entry in assets/audio: ${entry:t}"; fail=1; }
  done
  # The disclaimer line review DICTATED — see review-findings.md §1.
  grep -q "TM and © 2026 Engine\." $U/index.html \
    || { print "  FAIL: the dictated disclaimer line is missing or reworded"; fail=1; }
  # Every mode's max win must match the shipped math (20,000× in every mode, config.ts).
  # The minifier writes 20000 as `2e4`.
  grep -qE "2e4|20000" $U/index.html \
    || { print "  FAIL: 20000x cap not present in the shipped config"; fail=1; }

  [[ $fail == 1 ]] && { print "\nPACKAGE IS CONTAMINATED — do not zip."; return 1; }
  print "  all clean"
}

# ZIPPING IS OPT-IN — `--zip` (Stone 2026-09-20: no zips unless asked; the deliverable is the staged
# folder upload/HairpinHeat/).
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
mkdir -p $UPLOAD/math
$PY "$APP/design/check_math_bundle.py" "$MATH/library/publish_files"
rsync -a --delete $MATH/library/publish_files/ $UPLOAD/math/
$PY "$APP/design/check_math_bundle.py" "$UPLOAD/math"
if [[ -n "$SKIP_MATH_CHECKS" ]]; then
  print "   SKIP_MATH_CHECKS set — published-book rule passes not rerun (books unchanged)"
else
  # Rules-vs-books gate. measure_published.py runs check_car.check_round on every book of every mode
  # (car cells, one special kind per board, line multiplier = sum of the car/duel cells on the line,
  # meter and extra-lap unlocks, the bought board's two cars of 3+ cells) and asserts each book's
  # winInfo sum equals its payoutMultiplier. It prints one "<mode> books N … rules OK" line per mode and
  # "published books obey the car rules" at the end; an assertion stops it with a traceback instead.
  # It reads math-sdk's library/publish_files, which the rsync above has just copied byte for byte.
  # (INHERITED.md's tool row named regress_reference.py + check_car.py: check_car runs inside this; the
  # reference regression tests the round logic, not the bundle, and the math is frozen.)
  st=0
  $PY "$MATH/design/measure_published.py" > "$UPLOAD/MATH-CHECK.txt" 2>&1 || st=$?
  tail -12 "$UPLOAD/MATH-CHECK.txt"
  [[ $st == 0 ]] || { print "  FAIL: measure_published.py exited $st"; exit 1; }
  modes=$($PY -c "import json,sys; print(len(json.load(open(sys.argv[1]))['modes']))" "$UPLOAD/math/index.json")
  [[ "$(grep -cE '^[a-z_]+ +books +[0-9]+ .* rules OK$' "$UPLOAD/MATH-CHECK.txt")" == "$modes" ]] \
    || { print "  FAIL: not every one of the $modes modes in index.json printed 'rules OK'"; exit 1; }
  grep -qx "published books obey the car rules" "$UPLOAD/MATH-CHECK.txt" \
    || { print "  FAIL: measure_published.py did not reach its last line"; exit 1; }
  # Free-game / super-free-game flow on the published books (triggers, retriggers, extra laps, counts,
  # totals): the part of the round no other check here covers.
  st=0
  $PY "$MATH/design/check_feature_flow.py" > "$UPLOAD/FEATURE-FLOW-CHECK.txt" 2>&1 || st=$?
  tail -6 "$UPLOAD/FEATURE-FLOW-CHECK.txt"
  [[ $st == 0 ]] && grep -qx "feature flow holds on the published books" "$UPLOAD/FEATURE-FLOW-CHECK.txt" \
    || { print "  FAIL: check_feature_flow.py did not pass (exit $st)"; exit 1; }
fi
compliance=$(STAKE_NO_UPDATE_CHECK=1 $STAKECLI compliance "$UPLOAD/math") \
  || { print -r -- "$compliance" | tail -20; print "  FAIL: stakecli compliance"; exit 1; }
print -r -- "$compliance" | tail -6

say "3. rebuild the playtest stub data (reads step 2's output)"
mkdir -p $PLAYTEST
if [[ -n "$SKIP_STUB" ]]; then print "   SKIP_STUB set — stub data left as is (books unchanged)"; else $PY design/build_playtest_stub_data.py $UPLOAD/math $PLAYTEST/stub-data.js; fi

say "4. frontend build + guards"
cd $ROOT/wp-bounty && pnpm --filter $PKG build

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
$PY "$APP/design/stage_frontend.py" --root "$UPLOAD"
$PY "$APP/design/package_manifest.py" --write --root "$UPLOAD"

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
  print "   staged bundle is ready at $UPLOAD/"
fi

say "done — next: preflight, then open the playtest shell and actually look at it (packaging.md §9)"
print "   /Applications/anaconda3/bin/python3 $ROOT/wp/.claude/skills/game-reskin/scripts/preflight.py $APP --upload $UPLOAD --source-names 'BountyBlade,Bounty Blade,WildAlchemy,Wild Alchemy,HardTime,Hard Time'"
