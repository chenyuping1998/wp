"""Stage the verified FG opening-row presentation repair, preserving math/art."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw
APP=Path(__file__).resolve().parents[1];ROOT=APP.parents[2];Q=APP/'design/qa/fg_row_20261116';U=ROOT/'upload/SumoMonkey';B=Path((Q/'backup.txt').read_text().strip())
def h(p):
 d=hashlib.sha256()
 with p.open('rb') as f:
  for a in iter(lambda:f.read(1<<20),b''):d.update(a)
 return d.hexdigest()
def tree(p):return {str(f.relative_to(p)):h(f) for f in p.rglob('*') if f.is_file()}
def put(a,b):
 b=Path(b);b.parent.mkdir(parents=True,exist_ok=True)
 if b.exists():b.chmod(0o644)
 shutil.copyfile(a,b)
for device in ['desktop','mobile']:
 assert not (Q/device/'problems.txt').read_text().strip()
 states=json.loads((Q/device/'states.json').read_text());assert states[-1]['phase']=='first-real-fg-reveal';assert states[-1]['first']['board']==states[-1]['expected'];assert states[-1]['previewCount']==0
 for s in states[:4]:
  assert all(c['strip']+c['preview']>=s['rows'] for c in s['rendered'])
for n in ['math','thumbnail','cover']:assert tree(U/n)==json.loads((B/f'{n}-before.json').read_text())
for cast in ['mg','fg']:
 source=APP/f'design/sumo_cast/{cast}';assert tree(source/'layers')==tree(U/f'art-source/cast/{cast}/layers');assert h(source/f'{cast}_spine/{cast}.json')==h(U/f'spine43/{cast}/{cast}.json')
index=(APP/'build/index.html').read_bytes();assert not any(s in index for s in [b'__SUMO_QA__',b'stub-data.js',b'stub.local'])
new,old=tree(APP/'build'),tree(U/'frontend');changed=sorted(k for k in new if new[k]!=old.get(k));removed=sorted(set(old)-set(new));assert all(k.startswith('_app/immutable/bundle.')or k in ['index.html','_app/version.json'] for k in changed+removed)
for k in changed:put(APP/'build'/k,U/'frontend'/k)
for k in removed:(U/'frontend'/k).unlink()
assert tree(U/'frontend')==new
archive=U/'art-source/fg-row-20261116'
for rel in ['src/components/SymbolWrap.svelte','src/components/Board.svelte','src/components/BoardExpansionPreview.svelte','src/game/expansionPreview.ts','design/check_expansion_preview.mjs','design/stage_fg_row_20261116.py']:put(APP/rel,archive/'source'/rel)
shutil.copytree(Q,archive/'qa',dirs_exist_ok=True,copy_function=put)
for device in ['desktop','mobile']:Image.open(Q/device/'superbonus-opening.png').convert('RGB').save(U/f'preview-fg-opening-{device}.jpg',quality=93)
a=Image.open(Q/'before/row-5.png').convert('RGB').crop((400,80,1040,700));b=Image.open(Q/'desktop/row-5.png').convert('RGB').crop((400,80,1040,700));proof=Image.new('RGB',(1280,650),'white');proof.paste(a,(0,30));proof.paste(b,(640,30));draw=ImageDraw.Draw(proof);draw.text((8,8),'FG 4 -> 5 rows / BEFORE',fill='black');draw.text((648,8),'AFTER / filled opening row',fill='black');proof.save(U/'preview-fg-row-before-after.jpg',quality=95)
r={'frontend_files':len(new),'changed':changed,'removed':removed,'matches_build':True,'math_and_store':'unchanged','cast_sources':'unchanged','first_fg_reveal':'matches authoritative book in desktop and mobile','preview_removed_on_reveal':True};(Q/'stage-result.json').write_text(json.dumps(r,indent=2));put(Q/'stage-result.json',archive/'qa/stage-result.json');print(json.dumps(r,indent=2))
