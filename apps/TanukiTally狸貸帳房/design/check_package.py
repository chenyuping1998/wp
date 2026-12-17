"""Check this game's actual delivery, rather than inherited template names."""
import hashlib
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
stage = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'upload/TunnelTeller'
front = stage / 'frontend'
failures = []
def need(condition, message):
    if not condition: failures.append(message)

need((front/'index.html').is_file(), 'frontend/index.html missing')
for path in ['thumbnail/TunnelTeller-BG.png','thumbnail/TunnelTeller-FG.png','thumbnail/Silverstars-Logo.png','cover/TunnelTeller-Cover-BG.png','cover/TunnelTeller-Cover-FG.png','README.md']:
    need((stage/path).is_file(), path+' missing')
for who in ['miner','teller']:
    for filename in ['cast.json','cast_atlas.json','cast_atlas.png']:
        need((front/'assets/castSpine43'/who/filename).is_file(), f'{who}/{filename} missing')

for p in front.rglob('*'):
    if not p.is_file(): continue
    rel = str(p.relative_to(front))
    need(not re.search(r'(pickle|pepper|chef|_inherited|placeholder|playtest|stub(?:-data)?\.js)',rel,re.I), 'retired/dev file: '+rel)
    if p.suffix in {'.js','.html'}:
        text=p.read_text(errors='replace')
        bad=re.search(r'PicklePanic|Pickle Panic|picklePepper|pickleBoss|Diner Service|Extra Dill|localhost:\d+|stub\.local|mock\.local',text)
        need(not bad,'retired/dev text in '+rel+(': '+bad.group() if bad else ''))

index_file=stage/'math/index.json'
need(index_file.is_file(),'math index missing')
if index_file.is_file():
    index=json.loads(index_file.read_text())
    expected={'base':1,'buy_coin':30,'bonus':80,'bonus_plus':250}  # math v3 2026-12-02 (55/79 before)
    need({m['name']:m['cost'] for m in index['modes']}==expected,'mode names/costs do not match approved maths')
    for p in (stage/'math').iterdir():
        original=ROOT/'math-sdk/games/TunnelTeller/library/publish_files'/p.name
        need(original.is_file(), 'unexpected math file '+p.name)
        if original.is_file(): need(hashlib.sha256(original.read_bytes()).digest()==hashlib.sha256(p.read_bytes()).digest(),'math differs from verified source: '+p.name)

if failures:
    print('\n'.join('FAIL: '+f for f in failures));sys.exit(1)
print('OK: Tunnel Teller stage, both live rigs, four verified math modes and five store layers; no inherited or dev files')
