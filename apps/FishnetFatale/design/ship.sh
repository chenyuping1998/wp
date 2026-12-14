#!/bin/zsh

# claude-review:after-render (read-only acceptance gate; no API)
if ! /Applications/anaconda3/bin/python3 "/Users/stone/stake-engine/qc-hub/claude-review/check_pipeline.py" "$0"; then
  exit 1
fi
# Fishnet Fatale — stage the release into upload/FishnetFatale/ (forked from Delft Tulips 2026-12-13, which came from
# Dragon Tide 2026-11-12). Ported from HypnoMonkey's
# design/ship.sh (this app is a Hypno/Medusa reskin; its ?mock=1 dev RGS never ships:
# it is gated on import.meta.env.DEV).
#
#   ./design/ship.sh          full pipeline, staged into upload/FishnetFatale/ — NO zips
#   ./design/ship.sh --zip    the same, and then build the three zips
#   ./design/ship.sh --check  sanity greps only, no rebuild
#
# Store art is built separately (python3 design/build_store_art.py) and only verified here.
# A green run is not a verified game — open the build and look.
set -e

# ripgrep: the sanity checks need it. This Mac only has Claude Code's bundled copy, which an
# interactive shell reaches through a function a script does not inherit; without it every
# grep below counted 0 and printed "all clean" (preflight A2). No rg at all = stop.
if ! command -v rg >/dev/null 2>&1; then
  if [[ -x /Users/stone/.local/bin/claude ]]; then rg() { ARGV0=rg /Users/stone/.local/bin/claude "$@"; }
  else print "ship.sh: rg not found - the sanity checks cannot run"; exit 1; fi
fi

ROOT=/Users/stone/stake-engine
APP=$ROOT/wp-fishnet/apps/FishnetFatale
GAME=fishnet_fatale
NAME=FishnetFatale
OUT=$ROOT/upload/$NAME

say() { print -P "%F{cyan}==> $1%f"; }

checks() {
  say "6. sanity checks (the actual gate, not the zip)"
  local fail=0
  # Medusa Gaze -> Hypno Monkey -> Dragon Tide. Internal medusa*/hypno* identifiers, folder
  # names and audio keys are known leftovers; these are the PLAYER-VISIBLE words.
  # "Medusa" only where it starts a word: soundMedusa / medusaAction event keys are code.
  local m=$(rg -oP --glob "*.html" --glob "*.js" --glob "*.json" "(?<![A-Za-z_$])Medusa(?![A-Z][a-z]*[(:=,.])" $OUT/frontend 2>/dev/null | wc -l | tr -d ' ')
  [[ "$m" != "0" ]] && { print "  FAIL: 'Medusa' x$m in the upload frontend"; fail=1; }
  for term in "MEDUSA" "Aegis" "AEGIS" "Gorgon" "Petrif" "PETRIF" "Hypno Monkey" "HYPNO" "Hypnotist" "HYPNOTIST" \
              "Dragon Tide" "DRAGON TIDE" "Dragon King" "DRAGON KING" "Dragon Princess" "Dragon Pearl" "DRAGON PEARL" "Dragon Gate" "DRAGON GATE" "dragon pearl" "dragon gate" "Dragon pearl" "every pearl" "the pearls" "pocket watch" "Pocket Watch" "POCKET WATCH" "WATCHES" "Watches" "WATCH " "Circus" "CIRCUS" "Sunglasses" "sunglasses" "Obsidian Sun" "OBSIDIAN SUN" "Sun Stone" "SUN STONE" "SUN TEMPLE" \
              "Plumed Altar" "PLUMED ALTAR" "Smoking Mirror" "SMOKING MIRROR" "Calendar Stone" "CALENDAR STONE" "Feathered" "Jaguar" "JAGUAR" "sun gem" "Sun gem" "SUN GEM" \
              "High Altar" "HIGH ALTAR" "Choose your rite" "CHOOSE YOUR RITE" "Sun Tumble" "SUN TUMBLE" "Sun Gems" "SUN GEMS" \
              "Delft" "DELFT" "Tulip" "TULIP" "tulip" "Bulb" "BULB" "bulb" "Canal" "CANAL" "Painter" "PAINTER" "Guilder" "GUILDER" "Windmill" "WINDMILL" "Medallion" "MEDALLION"; do
    # 11-25: renamed Delft Tulips (Aztec theme dropped); 12-13: Fishnet Fatale — no Delft word may ship either
    local n=$(rg -o --glob "*.html" --glob "*.js" --glob "*.json" "$term" $OUT/frontend 2>/dev/null | wc -l | tr -d ' ')
    # the perfume atomizer's squeeze bulb (H3's dev description, never on screen) is not a Delft tulip bulb;
    # only that exact sentence is let through
    if [[ "$term" == "bulb" ]]; then
      local atomizer=$(rg -o --glob "*.html" --glob "*.js" --glob "*.json" "Perfume atomizer: the bulb is squeezed" $OUT/frontend 2>/dev/null | wc -l | tr -d ' ')
      n=$((n - atomizer))
    fi
    [[ "$n" != "0" ]] && { print "  FAIL: '$term' x$n in the upload frontend"; fail=1; }
  done
  local hosts=$(rg -o --glob "*.html" --glob "*.js" "localhost:[0-9]+|stub\.local|mock\.local" $OUT/frontend | sort -u)
  [[ -n "$hosts" ]] && { print "  FAIL: dev hosts in the upload frontend: $hosts"; fail=1; }
  rg -q "TM and © 2026 Engine\." $OUT/frontend \
    || { print "  FAIL: the dictated disclaimer line is missing or reworded"; fail=1; }
  # 12-14: the minifier writes the cap as max_win:25e3; the old pattern ("2.5e4|25000") only ever passed because two
  # timing numbers in castDrawnData.ts happened to contain "25000" — look for the cap itself on every mode
  grep -rqE "max_win:(25e3|25000|2\.5e4)[,}]" $OUT/frontend/_app 2>/dev/null \
    || { print "  FAIL: 25,000x cap not present in the shipped bundle"; fail=1; }
  [[ $(grep -rhoE "max_win:[0-9.e]+" $OUT/frontend/_app 2>/dev/null | sort -u | wc -l) -eq 1 ]] \
    || { print "  FAIL: modes disagree on max_win in the shipped bundle"; fail=1; }
  # the shipped cast is the packed final revision (AGENTS.md: same final revision everywhere). Fishnet Fatale keeps its
  # own manifest at design/cast_fishnet/runtime-manifest.json (build_runtime.py); a missing one FAILS (the Delft cast
  # must never pass as ours)
  local castman=$APP/design/cast_fishnet/runtime-manifest.json
  if [[ ! -f $castman ]]; then print "  FAIL: no Fishnet Fatale cast manifest ($castman) - the cast is not built yet"; fail=1
  else
    for k in mg fg; do
      local want=$(python3 -c "import json;print(json.load(open('$castman'))['$k']['atlasSha256'])")
      local got=$(shasum -a 256 $OUT/frontend/assets/sprites/dragonCast/$k-atlas.png | cut -d' ' -f1)
      [[ "$want" != "$got" ]] && { print "  FAIL: shipped $k cast atlas is not the packed final one"; fail=1; }
    done
  fi
  diff -rq $ROOT/math-sdk/games/$GAME/library/publish_files/ $OUT/math >/dev/null \
    || { print "  FAIL: staged math differs from the math library"; fail=1; }
  for f in cover/FishnetFatale-Cover-BG.png cover/FishnetFatale-Cover-FG.png thumbnail/FishnetFatale-Thumbnail-BG.png thumbnail/FishnetFatale-Thumbnail-FG.png; do
    [[ -f $OUT/$f ]] || { print "  FAIL: store art missing: $f"; fail=1; }
  done
  [[ $fail == 1 ]] && { print "\nPACKAGE IS CONTAMINATED — do not upload."; return 1; }
  print "  all clean"
}

ZIP=0
for arg in "$@"; do [[ "$arg" == "--zip" ]] && ZIP=1; done
if [[ "$1" == "--check" ]]; then checks; exit $?; fi

say "1. math library -> upload/$NAME/math"
mkdir -p $OUT/math
rsync -a --delete $ROOT/math-sdk/games/$GAME/library/publish_files/ $OUT/math/

say "2. frontend build + guards (syncs the math config first)"
cd $APP && pnpm run build

say "3. upload frontend (fresh copy)"
rsync -a --delete $APP/build/ $OUT/frontend/

say "4. thumbnail and cover — built by the store-art script (design/INTERIM.md until it exists), verified in checks"

say "5. README"
cp $APP/design/UPLOAD_README.md $OUT/README.md

checks

if [[ "$ZIP" == "1" ]]; then
  say "7. zip (asked for with --zip)"
  cd $ROOT/upload
  rm -f $NAME-frontend.zip $NAME-math.zip $NAME-upload.zip
  zip -qr $NAME-frontend.zip $NAME/frontend
  zip -qr $NAME-math.zip $NAME/math
  zip -qr $NAME-upload.zip $NAME
  ls -lh $NAME-*.zip
else
  say "7. zip — SKIPPED (pass --zip to build them)"
  print "   staged bundle is ready at $OUT/"
fi
