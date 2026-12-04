"""Check this game's actual delivery (upload/YachtParty), not an inherited template's.

    /Applications/anaconda3/bin/python3 design/check_package.py [stage]

Scaffold state (2026-12-04): the store-art names, the cast folders and the mode
costs are this game's, but the cast and the buy prices are not decided yet, so
those lines FAIL on purpose until they are filled in. Never loosen a FAIL to
get a stage through; fill in the decided value.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
GAME = 'YachtParty'
stage = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'upload' / GAME
front = stage / 'frontend'
failures = []
def need(condition, message):
    if not condition: failures.append(message)

# ── undecided at scaffold time: fill these in, do not delete the checks ─────
# the two live cast rigs under static/assets/castSpine43/<who>/ (MG host, FG captain)
CAST = None          # e.g. ['host', 'captain'] once the rigs are in the game
# mode -> cost; base 1 and ante 1.5 are decided, the two buys are set by simulation
MODE_COSTS = {'base': 1, 'ante': 1.5, 'buy_fg': None, 'buy_bonus': None}

need(stage.is_dir(), f'stage {stage} does not exist')
need((front/'index.html').is_file(), 'frontend/index.html missing')
for path in [f'thumbnail/{GAME}-BG.png', f'thumbnail/{GAME}-FG.png', 'thumbnail/Silverstars-Logo.png',
             f'cover/{GAME}-Cover-BG.png', f'cover/{GAME}-Cover-FG.png', 'README.md']:
    need((stage/path).is_file(), path+' missing')
if CAST is None:
    failures.append('CAST not set in design/check_package.py: the cast rigs are not in the game yet')
else:
    for who in CAST:
        for filename in ['cast.json','cast_atlas.json','cast_atlas.png']:
            need((front/'assets/castSpine43'/who/filename).is_file(), f'{who}/{filename} missing')

# Files and text left over from the source app (and the app it came from).
RETIRED_PATH = r'(tunnel|teller|miner|dynamite|pickle|pepper|chef|_inherited|placeholder|playtest|stub(?:-data)?\.js)'
# 'Yacht Party' / bare 'Yacht' was the working name (renamed Starboard Sweetheart 12-04). Case-sensitive
# and word-bounded, so the internal id YachtParty and the lowercase asset folder yacht/ pass; a
# capitalised theme word 'Yacht' in player copy would trip it - write it lowercase or reword.
RETIRED_TEXT = r'TunnelTeller|Tunnel Teller|TUNNEL TELLER|PicklePanic|Pickle Panic|Yacht Party|YACHT PARTY|\bYacht\b|localhost:\d+|stub\.local|mock\.local'
if front.is_dir():
    for p in front.rglob('*'):
        if not p.is_file(): continue
        rel = str(p.relative_to(front))
        need(not re.search(RETIRED_PATH, rel, re.I), 'retired/dev file: '+rel)
        if p.suffix in {'.js','.html'}:
            text = p.read_text(errors='replace')
            bad = re.search(RETIRED_TEXT, text)
            need(not bad, 'retired/dev text in '+rel+(': '+bad.group() if bad else ''))

index_file = stage/'math/index.json'
need(index_file.is_file(), 'math index missing')
undecided = [m for m, c in MODE_COSTS.items() if c is None]
if undecided:
    failures.append('mode costs not decided in design/check_package.py: ' + ', '.join(undecided))
if index_file.is_file() and not undecided:
    index = json.loads(index_file.read_text())
    need({m['name']: m['cost'] for m in index['modes']} == MODE_COSTS, 'mode names/costs do not match the approved maths')
if index_file.is_file():
    source = ROOT/'math-sdk/games'/GAME/'library/publish_files'
    for p in (stage/'math').iterdir():
        original = source/p.name
        need(original.is_file(), 'unexpected math file '+p.name)
        if original.is_file(): need(hashlib.sha256(original.read_bytes()).digest()==hashlib.sha256(p.read_bytes()).digest(), 'math differs from verified source: '+p.name)

if failures:
    print('\n'.join('FAIL: '+f for f in failures)); sys.exit(1)
print(f'OK: {GAME} stage, live rigs {CAST}, math modes {MODE_COSTS} and five store layers; no inherited or dev files')
