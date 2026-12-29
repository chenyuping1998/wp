#!/bin/zsh
# LakeThing — the packaging pipeline, in the one order that works. The playtest stub is made from the maths library and
# the staged frontend from the build, so the steps cannot be run in another order.
#
#   ./design/ship.sh          full pipeline, staged into upload/LakeThing/ — NO zips
#   ./design/ship.sh --zip    the same, and then the three zips (only when they are asked for)
#   ./design/ship.sh --front  the frontend only (maths untouched)
#   ./design/ship.sh --check  the checks only
#
# A green run says the package is consistent and holds nothing of another game or of the playtest. It does not say the game
# looks or plays right (packaging.md §9).
set -e

command -v rg >/dev/null 2>&1 || { print "ship.sh: rg not found - the checks cannot run"; exit 1; }

APP=${0:A:h:h}
WP=${APP:h:h}
ROOT=${WP:h}
GAME=lake_thing
NAME=LakeThing
# the maths SDK's Python (zstandard), and the folder with the house's checking scripts: set in the environment, not here
PY=${MATH_PYTHON:?set MATH_PYTHON to the Python of the maths SDK}
HOUSE=${HOUSE_SCRIPTS:?set HOUSE_SCRIPTS to the folder that holds check_thumbnail.py}
MATH=$ROOT/math-sdk/games/$GAME
PLAYTEST=$ROOT/dist/lake-playtest
# the pictures of the shop, the text for the review and the package's readme are made outside the repository; the pictures carry the public name
SOURCES=$ROOT/new-games/lake-thing
SHOP=OnePartMissing
FRONT=$ROOT/upload/$NAME/frontend

say() { print -P "%F{cyan}==> $1%f"; }

checks() {
  say "checks"
  local fail=0
  [[ -f $MATH/library/MINI_RUN.txt ]] && { print "  FAIL: the maths library is a mini run"; fail=1; }
  $PY "$APP/design/check_math_bundle.py" "$ROOT/upload/$NAME/math" || fail=1
  $PY "$APP/design/package_manifest.py" || fail=1
  # everything that can only pass once the art, the motions, the sounds and the sixteen languages are in
  (cd $WP && pnpm --silent --filter lake-thing check:art) || { print "  FAIL: check:art"; fail=1; }
  [[ -f $FRONT/assets/audio/lake/GREYBOX ]] && { print "  FAIL: the silent stand-in sounds are in the package"; fail=1; }
  python3 "$HOUSE/check_thumbnail.py" --upload "$ROOT/upload/$NAME" || fail=1
  # Another game's words. The BUILT bundle, never src: a stale build is how a right source still ships the old thing.
  local term n
  for term in "Tan Lines" "TAN LINES" "TanLines" "tan_lines" "Lifeguard" "volleyball" "WARM UP" "POWER SERVE" "ROUND OF 16" \
              "Aurum" "Alchem" "Capo Nostra" "CapoNostra" "Hot Miami" "hot_miami" "HARD TIME" "Hard Time" "Early Bid" "EARLY BID" "Sold to the Swan" "SOLD TO THE SWAN" "swanCopy" "gavel" "paddle" "Here Be Snails" "HERE BE SNAILS" "HereBeSnails" "GILT TRIP" "HEAD COUNT" "strikeOut" "parchment" "Sausage" "sausage" "dachshund" "Dachshund"; do
    n=$(rg -o --glob "*.html" --glob "*.js" --glob "*.json" --glob "*.css" --glob "*.txt" "$term" $FRONT 2>/dev/null | wc -l | tr -d ' ')
    [[ "$n" != "0" ]] && { print "  FAIL: '$term' x$n in the upload frontend"; fail=1; }
  done
  # Playtest and dev leftovers.
  local hosts=$(rg -oN --no-filename "localhost:[0-9]+|stub\.local|mock\.local" $FRONT --glob "*.html" --glob "*.js" | sort -u)
  [[ -n "$hosts" ]] && { print "  FAIL: playtest hosts in the upload frontend: $hosts"; fail=1; }
  local stubs=$(ls $FRONT | grep -iE "stub|playtest" || true)
  [[ -n "$stubs" ]] && { print "  FAIL: playtest files in the upload frontend: $stubs"; fail=1; }
  # Another game's folders, across ALL of assets/.
  local old=$(cd $FRONT/assets 2>/dev/null && find . -type d | grep -iE "tan_?lines|alchemy|capo|miami|hard_?time|castDrawn|/swan|auction|snails|marginalia" || true)
  [[ -n "$old" ]] && { print "  FAIL: old-game asset folders shipped:"; print "$old" | sed 's/^/    /'; fail=1; }
  # The disclaimer line review DICTATED (review-findings.md §1).
  grep -q "TM and © 2026 Engine\." $FRONT/index.html || { print "  FAIL: the dictated disclaimer line is missing or reworded"; fail=1; }
  # Every mode's max win is the shipped one (the minifier writes 25e3), and all seven modes are there. Read next to the
  # mode's RTP: a sound is called max_win too, and its seconds are not a win.
  local caps=$(grep -rhoE "rtp:[0-9.e]+,max_win:[0-9.e]+" $FRONT/_app 2>/dev/null | sed "s/.*max_win:/max_win:/" | sort | uniq -c | tr -s " " | sed "s/^ //")
  [[ "$caps" == "7 max_win:25e3" ]] || { print "  FAIL: max_win in the bundle is not 25,000 for all seven modes: $caps"; fail=1; }
  diff -rq $MATH/library/publish_files/ $ROOT/upload/$NAME/math >/dev/null || { print "  FAIL: staged math differs from the math library"; fail=1; }
  local f
  for f in cover/$SHOP-Cover-BG.png cover/$SHOP-Cover-FG.png thumbnail/$SHOP-Thumbnail-BG.png thumbnail/$SHOP-Thumbnail-FG.png thumbnail/Silverstars-Logo.png README.md SUBMISSION_TEXT.md; do
    [[ -f $ROOT/upload/$NAME/$f ]] || { print "  FAIL: missing in the package: $f"; fail=1; }
  done
  [[ $fail == 1 ]] && { print "\nPACKAGE IS NOT READY."; return 1; }
  print "  all clean"
}

if [[ "$1" == "--check" ]]; then checks; exit $?; fi
ZIP=0; FRONT_ONLY=0
for arg in "$@"; do [[ "$arg" == "--zip" ]] && ZIP=1; [[ "$arg" == "--front" ]] && FRONT_ONLY=1; done

if [[ $FRONT_ONLY == 0 ]]; then
  say "1. sync the math config and the copy into the frontend"
  cd $APP && $PY design/sync_math_config.py && $PY design/sync_copy.py && $PY design/sync_audio.py --check

  say "2. check the books, copy the math library into the package"
  ROWS=$(mktemp -d /tmp/lake-rows-XXXXXX)
  $PY $MATH/design/check_books.py --rows $ROWS
  $PY "$APP/design/check_math_bundle.py" "$MATH/library/publish_files"
  mkdir -p $ROOT/upload/$NAME/math
  rsync -a --delete $MATH/library/publish_files/ $ROOT/upload/$NAME/math/

  say "3. playtest stub and dev books"
  mkdir -p $PLAYTEST
  $PY $MATH/design/build_stub.py $ROWS $PLAYTEST/stub-data.js
  rm -rf $ROWS
  $PY design/pick_dev_books.py && node design/check_replay_order.mjs
fi

say "4. frontend build + guards"
$PY "$APP/design/stamp_version.py"
cd $WP && pnpm --filter lake-thing build

say "5. playtest build"
rsync -a --exclude stub-data.js --exclude scenarios.json --exclude stub.js --delete-after $APP/build/ $PLAYTEST/
cp $APP/design/playtest_stub.js $PLAYTEST/stub.js
# index.html comes fresh from the build: put the stub tags back
PLAYTEST=$PLAYTEST $PY - <<'PYEOF'
import os
p = os.environ["PLAYTEST"] + "/index.html"
s = open(p).read()
if "stub.js" not in s:
    open(p, "w").write(s.replace("<head>", '<head>\n<script src="./stub-data.js"></script>\n<script src="./stub.js"></script>\n', 1))
PYEOF

say "6. stage the frontend, the shop's pictures and the papers"
$PY "$APP/design/stage_frontend.py"
cmp -s $APP/static/build-version.txt $FRONT/build-version.txt || { print "  FAIL: the staged build-version.txt is not this build's"; exit 1; }
for kind in thumbnail cover media; do
  mkdir -p $ROOT/upload/$NAME/$kind
  rsync -a --delete $SOURCES/art/final/store/$kind/ $ROOT/upload/$NAME/$kind/
done
cp $SOURCES/release/Silverstars-Logo.png $ROOT/upload/$NAME/thumbnail/
# written once: from then on the ones in the package are kept up by hand (which version is out, what the shop has)
for paper in README.md SUBMISSION_TEXT.md; do
  [[ -f $ROOT/upload/$NAME/$paper ]] || cp $SOURCES/release/$paper $ROOT/upload/$NAME/$paper
done
$PY "$APP/design/package_manifest.py" --write

checks

if [[ "$ZIP" == "1" ]]; then
  say "7. zip (asked for with --zip)"
  cd $ROOT/upload
  rm -f $NAME-frontend.zip $NAME-math.zip $NAME-upload.zip
  zip -qr $NAME-frontend.zip $NAME/frontend
  zip -qr $NAME-math.zip $NAME/math
  zip -qr $NAME-upload.zip $NAME
  ls -lh $NAME-*.zip
fi
say "done — staged in $ROOT/upload/$NAME/. Now open the playtest shell and look at it"
