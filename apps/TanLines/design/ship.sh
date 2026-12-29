#!/bin/zsh
# Tan Lines (scaffolded from Aurum Tower 12-16) — the packaging pipeline, in the one order that works.
#
# Written on the FIRST packaging pass rather than after the fifth, because the
# sequence has a dependency that is easy to get wrong by hand: the playtest stub
# data is generated from upload/TanLines/math, so step 3 must run AFTER step 2,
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

# ripgrep: the word checks below use it (rg -P for word-start matches). This Mac only has Claude Code's bundled
# copy, which a script does not inherit; without it every count was 0 and printed "all clean" (preflight A2).
if ! command -v rg >/dev/null 2>&1; then
  if [[ -x /Users/stone/.local/bin/claude ]]; then rg() { ARGV0=rg /Users/stone/.local/bin/claude "$@"; }
  else print "ship.sh: rg not found - the sanity checks cannot run"; exit 1; fi
fi

ROOT=/Users/stone/stake-engine
APP=$ROOT/wp-tanlines/apps/TanLines
GAME=tan_lines
NAME=TanLines
PY=/Applications/anaconda3/envs/math-sdk/bin/python
PLAYTEST=$ROOT/dist/tanlines-playtest

say() { print -P "%F{cyan}==> $1%f"; }

checks() {
  say "7. sanity checks (the actual gate, not the zip)"
  local fail=0
  $PY "$APP/design/check_math_bundle.py" "$ROOT/upload/$NAME/math" || fail=1
  $PY "$APP/design/package_manifest.py" || fail=1
  python3 "$ROOT/wp/.claude/skills/game-reskin/scripts/check_thumbnail.py" --upload "$ROOT/upload/$NAME" || fail=1
  # the list of cast swaps close enough to blend must match the drawings it was measured from (12-21)
  # Old-game contamination. Greps the BUILT bundle, never src: a stale build is
  # how a correct source change still ships the old behaviour.
  # Wild Alchemy was cut from Hard Time: its words must not survive in the copy
  # (the interim HT art PATHS are allowed for now, see HANDOFF 23:20; the HT
  # audio folder is gone since 2026-11-10 and is now an old-asset FAIL below).
  # Tan Lines was cut from Aurum Tower (Wild Alchemy), which was cut from Hard Time. Internal wildAlchemy*/alchemy*
  # asset keys and folder names are known leftovers until the art is replaced; these are the PLAYER-VISIBLE words.
  # "Alchem" only where it starts a word, so the wildAlchemyHud identifier does not count.
  local m=$(rg -oP --glob "*.html" --glob "*.js" --glob "*.json" "(?<![A-Za-z_$])(Alchem|ALCHEM)" $ROOT/upload/$NAME/frontend 2>/dev/null | wc -l | tr -d ' ')
  [[ "$m" != "0" ]] && { print "  FAIL: 'Alchem…' x$m in the upload frontend"; fail=1; }
  for term in "Capo Nostra" "capo_nostra" "CapoNostra" "Hot Miami" "hot_miami" \
              "Tommy Gun" "Vault Frame" "Vault Door" "Silverstars Studio" \
              "Signet Ring" "Black Sedan" "GoBananas" "SOLDIER" "THE DON" \
              "HARD TIME" "Hard Time" "Searchlight" "WARDEN" \
              "Aurum" "AURUM" "Homunculus" "HOMUNCULUS" "Philosopher" "PHILOSOPHER" "Elixir" "ELIXIR" \
              "Cauldron" "CAULDRON" "Potion" "POTION" "Flask" "FLASK" "Transmut" "TRANSMUT" "Blood Count" "BLOOD COUNT" \
              "Whistle" "WHISTLE"; do
    local n=$(rg -o --glob "*.html" --glob "*.js" --glob "*.json" "$term" $ROOT/upload/$NAME/frontend 2>/dev/null | wc -l | tr -d ' ')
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
  local old=$(cd $ROOT/upload/$NAME/frontend/assets 2>/dev/null && find . -type d | grep -iE "capo|hotMiami|gobananas|neon|miami|hard_time|hardtime|htCast|castLayers|alchemy|alchemist|homunculus" || true)
  [[ -n "$old" ]] && { print "  FAIL: old-game asset folders shipped:"; print "$old" | sed 's/^/    /'; fail=1; }
  # The disclaimer line review DICTATED — see review-findings.md §1.
  grep -q "TM and © 2026 Engine\." $ROOT/upload/$NAME/frontend/index.html \
    || { print "  FAIL: the dictated disclaimer line is missing or reworded"; fail=1; }
  # Every mode's max win must match the shipped math. The minifier writes the cap as max_win:25e3 (Fishnet 12-14: a
  # loose "25000" pattern passed only because unrelated timing numbers contained it) — match the key itself.
  grep -rqE "max_win:(25e3|25000|2\.5e4)[,}]" $ROOT/upload/$NAME/frontend/_app 2>/dev/null \
    || { print "  FAIL: 25,000x cap not present in the shipped bundle"; fail=1; }
  [[ $(grep -rhoE "max_win:[0-9.e]+" $ROOT/upload/$NAME/frontend/_app 2>/dev/null | sort -u | wc -l) -eq 1 ]] \
    || { print "  FAIL: modes disagree on max_win in the shipped bundle"; fail=1; }
  # The shipped cast is the packed final revision (AGENTS.md): each staged castSpine43/<who>/cast.json carries the
  # sha256 of the source rig it was exported from (build_game_cast.py, tanLines.sourceSha256_16); it must be the
  # source rig's current hash, and the hub's export hash must match the staged file (no hub edit left unexported).
  # 12-17: was the Aurum-era design/cast_tanlines/runtime-manifest.json, which this game's export never writes.
  APP=$APP ROOT=$ROOT NAME=$NAME python3 - <<'CASTEOF' || fail=1
import glob, hashlib, json, os, sys
app, up = os.environ["APP"], os.path.join(os.environ["ROOT"], "upload", os.environ["NAME"], "frontend")
art = os.path.join(os.environ["ROOT"], "new-games", "tan-lines", "art", "cast")
known = json.load(open(os.path.join(app, "design", "cast_export_hashes.json")))
bad = 0
for who in ("ace", "captain"):
    staged = glob.glob(os.path.join(up, "**", "castSpine43", who, "cast.json"), recursive=True) or \
        [p for p in glob.glob(os.path.join(up, "**", "*.json"), recursive=True) if '"tanLines"' in open(p, errors="ignore").read(4096) and f"/{who}/" in p]
    src = os.path.join(app, "static", "assets", "castSpine43", who, "cast.json")
    stamp = json.load(open(src)).get("tanLines", {})
    rig = os.path.join(art, stamp.get("source", "?"))
    now = hashlib.sha256(open(rig, "rb").read()).hexdigest()[:16] if os.path.exists(rig) else None
    if not stamp or stamp.get("sourceSha256_16") != now:
        print(f"  FAIL: {who} cast.json was not exported from the current source rig ({stamp.get('sourceSha256_16')} vs {now})"); bad = 1
    if hashlib.sha256(open(src, "rb").read()).hexdigest()[:16] != known.get(who):
        print(f"  FAIL: {who} cast.json differs from the last export (hub edit not exported? build_game_cast.py)"); bad = 1
    if not any(hashlib.sha256(open(p, "rb").read()).digest() == hashlib.sha256(open(src, "rb").read()).digest() for p in staged):
        print(f"  FAIL: {who} cast.json is not in the staged frontend as built"); bad = 1
sys.exit(bad)
CASTEOF
  diff -rq $ROOT/math-sdk/games/$GAME/library/publish_files/ $ROOT/upload/$NAME/math >/dev/null \
    || { print "  FAIL: staged math differs from the math library"; fail=1; }
  for f in cover/TanLines-Cover-BG.png cover/TanLines-Cover-FG.png thumbnail/TanLines-Thumbnail-BG.png thumbnail/TanLines-Thumbnail-FG.png; do
    [[ -f $ROOT/upload/$NAME/$f ]] || { print "  FAIL: store art missing: $f"; fail=1; }
  done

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
# Hard Time's check_rules_match_wins.mjs knows Neon Frames and the Collector, not
# this game; the rules-vs-books gate here is the Aurum-machine regression (50
# lines, blocks, WILD conversion, ladder) over the same run's plain books.
# On the books that are actually shipped (library/books is whatever the last smoke run left), streamed straight from the
# staged .zst. Until 12-28 this unpacked all seven books first (16 GB in /tmp): that filled the disk, stopped the
# packaging and, because of `set -e`, left the unpacked copies behind.
# new-games/tan-lines/qa/regress_books.py (12-16): rules + DRAW start step read from the book + POWER SERVE spike on every paid spin
if [[ -n "$SKIP_MATH_CHECKS" ]]; then print "   SKIP_MATH_CHECKS set — books not re-checked here (run regress_books.py on upload/$NAME/math yourself)"
else python3 -I /Users/stone/stake-engine/new-games/tan-lines/qa/regress_books.py "$ROOT/upload/$NAME/math" --l4-three 0.1; fi

say "3. rebuild the playtest stub data (reads step 2's output)"
# the folder must exist before the stub is written: on the first packaging pass (12-17) it did not, and step 3 stopped
mkdir -p $PLAYTEST
if [[ -n "$SKIP_STUB" ]]; then print "   SKIP_STUB set — stub data left as is (books unchanged)"; else $PY design/build_playtest_stub_data.py $ROOT/upload/$NAME/math $PLAYTEST/stub-data.js; fi

say "4. frontend build + guards"
cd $ROOT/wp-tanlines && pnpm --filter tan-lines build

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
