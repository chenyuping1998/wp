"""Stage the verified shoulder repair; no platform writes.

The unchanged v19 audio produces preflight B10. Run only after Stone has
explicitly accepted that existing issue for this release, or after it is fixed.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import hashlib, json, shutil

APP=Path(__file__).resolve().parents[1]
ROOT=APP.parents[2]
QA=APP/'design/qa/shoulder_20261115'
BACKUP=Path((QA/'backup.txt').read_text().strip())
U=ROOT/'upload/SumoMonkey'
BUILD=APP/'build'

def h(p):
    digest=hashlib.sha256()
    with Path(p).open('rb') as stream:
        for block in iter(lambda:stream.read(1<<20),b''):digest.update(block)
    return digest.hexdigest()

def tree(path):
    return {str(p.relative_to(path)):h(p) for p in sorted(Path(path).rglob('*')) if p.is_file()}

def put(src,dst):
    dst=Path(dst);dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():dst.chmod(0o644)
    shutil.copyfile(src,dst)
    return str(dst)

assert json.loads((QA/'source-consistency.json').read_text())['mg']['original_motion_unchanged']
assert all(not (QA/d/'problems.txt').read_text().strip() for d in ['game-mg','game-fg','game-mobile'])
index=(BUILD/'index.html').read_bytes()
assert not any(term in index for term in [b'__SUMO_QA__',b'stub-data.js',b'stub.local'])
assert (BUILD/'index.html').stat().st_mtime>=(APP/'src/components/SumoFigure.svelte').stat().st_mtime
before_math=json.loads((BACKUP/'math-before.json').read_text())
assert tree(U/'math')==before_math
before_store=json.loads((BACKUP/'store-before.json').read_text())
store=lambda:{**{'thumbnail/'+k:v for k,v in tree(U/'thumbnail').items()},**{'cover/'+k:v for k,v in tree(U/'cover').items()}}
assert store()==before_store

new,old=tree(BUILD),tree(U/'frontend')
changed=sorted(p for p in new if new[p]!=old.get(p))
removed=sorted(set(old)-set(new))
assert all(p.startswith('_app/immutable/bundle.') or p in ['index.html','_app/version.json'] for p in changed+removed),changed+removed
fb=BACKUP/'frontend-v19'
assert not fb.exists(),'Stage once; do not overwrite the v19 rollback snapshot'
shutil.copytree(U/'frontend',fb)
for name in ['README.md','sumo-current-motion.gif','preview-current-desktop.jpg','preview-current-desktop-fg.jpg']:
    if (U/name).exists():put(U/name,BACKUP/'previous-previews'/name)
for name in changed:put(BUILD/name,U/'frontend'/name)
for name in removed:(U/'frontend'/name).unlink()
assert tree(BUILD)==tree(U/'frontend')

# Same final source project, mesh recipe, runtime bake and preview everywhere.
archive=U/'art-source/shoulder-20261116'
for cast in ['mg','fg']:
    base=APP/'design/sumo_cast'/cast
    shutil.copytree(base,U/'art-source/cast'/cast,dirs_exist_ok=True,copy_function=put)
    shutil.copytree(base/f'{cast}_spine',U/'spine43'/cast,dirs_exist_ok=True,copy_function=put)
    put(base/'layers/shoulder.weights.json',U/'spine43'/cast/'shoulder.weights.json')
    put(base/'shoulder-mesh-spec.json',archive/cast/'shoulder-mesh-spec.json')
    put(base/'shoulder-region-binding.json',archive/cast/'shoulder-region-binding.json')
    put(APP/f'src/game/sumoMotion_{cast}.json',archive/f'sumoMotion_{cast}.json')
    # The original delivery's current Spine project is also a derived output.
    delivery=ROOT/f'角色生圖_相撲猴/四肢加粗_20261107/交件/{cast.upper()}'
    if (delivery/f'{cast}_spine').exists():
        shutil.copytree(delivery/f'{cast}_spine',BACKUP/'delivery-spine'/cast,copy_function=put)
        shutil.copytree(base/f'{cast}_spine',delivery/f'{cast}_spine',dirs_exist_ok=True,copy_function=put)
        put(base/'layers/shoulder.weights.json',delivery/'layers/shoulder.weights.json')

for relative in ['design/sumo_generate_motion.ts','design/sumo_shoulder_weights.py','design/sumo_skin_shoulders.ts',
                 'design/sumo_export_motion.ts','design/sumo_render_cast.py','design/sumo_preview_motion.py',
                 'design/check_sumo_shoulders.py','design/stage_shoulders_20261116.py',
                 'src/components/SumoFigure.svelte','src/game/sumoCastTypes.ts','src/game/sumoCastPlacement.json']:
    put(APP/relative,archive/'source'/relative)
for name in ['geometry-check.json','source-consistency.json','game-punch-proof.jpg',
             'mg-final-shoulder-detail.jpg','fg-final-shoulder-detail.jpg','mg-before-after.gif','fg-before-after.gif',
             'mg-all-motion-contact.jpg','fg-all-motion-contact.jpg']:
    put(QA/name,archive/'qa'/name)
for name in ['game-mg','game-fg','game-mobile']:
    shutil.copytree(QA/name,archive/'qa'/name,dirs_exist_ok=True,copy_function=put)

frames=[]
for filename in sorted(p.name for p in (QA/'mg/after').glob('f*.png')):
    panel=Image.new('RGBA',(848,542),(236,226,204,255))
    for cast,x in [('mg',0),('fg',428)]:
        panel.alpha_composite(Image.open(QA/cast/'after'/filename).convert('RGBA'),(x,22))
    ImageDraw.Draw(panel).text((8,5),'SUMO MONKEY / MG | FG / current weighted shoulders',fill='black')
    frames.append(panel.convert('RGB'))
frames[0].save(U/'sumo-current-motion.gif',save_all=True,append_images=frames[1:],duration=120,loop=0)
for cast,name in [('mg','preview-current-desktop.jpg'),('fg','preview-current-desktop-fg.jpg')]:
    Image.open(QA/f'game-{cast}/00-full.png').convert('RGB').save(U/name,quality=92)
Image.open(QA/'game-mobile/cutin-900.png').convert('RGB').save(U/'preview-current-portrait-cutin.jpg',quality=92)
assert tree(U/'math')==before_math and store()==before_store
result={'updated':changed,'removed':removed,'frontend_files':len(new),'math':'unchanged',
        'store_art':'unchanged; source drawing and setup pose unchanged','platform':'not updated yet'}
(QA/'stage-result.json').write_text(json.dumps(result,indent=2))
put(QA/'stage-result.json',archive/'stage-result.json')
print(json.dumps(result))
