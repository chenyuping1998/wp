"""Stage the 2026-11-18 front-shoulder pivot fix (MG+FG); frontend + Spine project only, math/store untouched."""
from pathlib import Path
import json,hashlib,shutil
APP=Path(__file__).resolve().parents[1];ROOT=APP.parents[2];Q=APP/'design/qa/arm_seam_20261117';U=ROOT/'upload/SumoMonkey'
B=Path((Q/'release-backup.txt').read_text().strip())
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb') as f:
  for a in iter(lambda:f.read(1<<20),b''):d.update(a)
 return d.hexdigest()
def tree(p):return {str(f.relative_to(p)):h(f) for f in sorted(Path(p).rglob('*')) if f.is_file()}
def put(a,b):
 b=Path(b);b.parent.mkdir(parents=True,exist_ok=True)
 if b.exists():b.chmod(0o644)
 shutil.copyfile(a,b)
for d in ['game-fg','game-mobile']:assert not (Q/d/'problems.txt').read_text().strip(),d
for n in ['math','thumbnail','cover']:assert tree(U/n)==json.loads((B/f'{n}-before.json').read_text()),n
index=(APP/'build/index.html').read_bytes();assert not any(s in index for s in [b'__SUMO_QA__',b'stub-data.js',b'stub.local'])
new,old=tree(APP/'build'),tree(U/'frontend');changed=sorted(k for k in new if new[k]!=old.get(k));removed=sorted(set(old)-set(new))
assert all(k.startswith('_app/immutable/bundle.') or k in ['index.html','_app/version.json'] for k in changed+removed),(changed,removed)
for k in changed:put(APP/'build'/k,U/'frontend'/k)
for k in removed:(U/'frontend'/k).unlink()
assert tree(U/'frontend')==new
# Same final rig everywhere: game source, staged Spine project, art-source copy.
for cast in ['mg','fg']:
 base=APP/f'design/sumo_cast/{cast}'
 assert tree(base/'layers'/'..'/'layers')  # exists
 for name in ['joints.json','shoulder.weights.json']:put(base/'layers'/name,U/f'art-source/cast/{cast}/layers/{name}')
 put(base/'approved-fist-tracks.json',U/f'art-source/cast/{cast}/approved-fist-tracks.json')
 for f in (base/f'{cast}_spine').iterdir():
  if f.is_file():
   put(f,U/f'spine43/{cast}/{f.name}');put(f,U/f'art-source/cast/{cast}/{cast}_spine/{f.name}')
 put(base/'layers/shoulder.weights.json',U/f'spine43/{cast}/shoulder.weights.json')
 for name in ['shoulder-mesh-spec.json','shoulder-region-binding.json']:
  if (base/name).exists():put(base/name,U/f'art-source/cast/{cast}/{name}')
 assert h(base/f'{cast}_spine/{cast}.json')==h(U/f'spine43/{cast}/{cast}.json')
 assert tree(base/'layers')==tree(U/f'art-source/cast/{cast}/layers'),cast
archive=U/'art-source/arm-seam-20261118'
for rel in ['design/sumo_generate_motion.ts','design/stage_armseam_20261118.py','src/game/sumoMotion_mg.json','src/game/sumoMotion_fg.json']:put(APP/rel,archive/'source'/rel)
for name in ['報告.md','修前修後_肩膀.png','修前修後_全身.png','game-fg-sheet.jpg','game-fg-shoulder-zoom.jpg','release-authorization.json']:put(Q/name,archive/'qa'/name)
from PIL import Image
Image.open(Q/'game-fg/00-full.png').convert('RGB').save(U/'preview-current-desktop-fg.jpg',quality=93)
Image.open(Q/'game-mobile/cutin-900.png').convert('RGB').save(U/'preview-current-portrait-cutin.jpg',quality=93)
assert all(tree(U/n)==json.loads((B/f'{n}-before.json').read_text()) for n in ['math','thumbnail','cover'])
r={'frontend_files':len(new),'changed':changed,'removed':removed,'matches_build':True,'math_and_store':'unchanged','cast_layers':'unchanged','rig':'new shoulderF pivot, rigid upper arm'}
(Q/'stage-result.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
