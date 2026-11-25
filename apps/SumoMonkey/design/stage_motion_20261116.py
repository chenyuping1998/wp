"""Stage the verified Dragon Tide-inspired playback revision; frontend only."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw
APP=Path(__file__).resolve().parents[1];ROOT=APP.parents[2]
QA=APP/'design/qa/motion_dragon_20261116';U=ROOT/'upload/SumoMonkey';B=Path((QA/'backup.txt').read_text().strip())
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb') as f:
  for a in iter(lambda:f.read(1<<20),b''):d.update(a)
 return d.hexdigest()
def tree(p):return {str(f.relative_to(p)):h(f) for f in sorted(p.rglob('*')) if f.is_file()}
def put(a,b):
 b=Path(b);b.parent.mkdir(parents=True,exist_ok=True)
 if b.exists():b.chmod(0o644)
 shutil.copyfile(a,b)
for c in ['mg','fg','mobile']:assert not (QA/f'game-{c}/problems.txt').read_text().strip(),c
for name in ['math','thumbnail','cover']:assert tree(U/name)==json.loads((B/f'{name}-before.json').read_text()),name
old_source=json.loads((B/'source-art-before.json').read_text())
consistency={}
for cast,files in old_source.items():
 base=APP/f'design/sumo_cast/{cast}'
 assert all(h(base/rel)==v for rel,v in files.items()),f'{cast}: source unexpectedly changed'
 for rel in ['layers','images']:
  if rel=='layers':a=base/'layers';b=U/f'art-source/cast/{cast}/layers'
  else:a=base/f'{cast}_spine/images';b=U/f'spine43/{cast}/images'
  assert tree(a)==tree(b),(cast,rel)
 assert h(base/f'{cast}_spine/{cast}.json')==h(U/f'spine43/{cast}/{cast}.json')
 assert h(APP/f'src/game/sumoMotion_{cast}.json')==h(B/f'src/game/sumoMotion_{cast}.json')
 consistency[cast]={'source_layers_unchanged':True,'rig_and_six_motions_unchanged':True,'bake_unchanged':True,'package_source_images_match':True}
index=(APP/'build/index.html').read_bytes();assert not any(x in index for x in [b'__SUMO_QA__',b'stub-data.js',b'stub.local'])
assert (APP/'build/index.html').stat().st_mtime>=(APP/'src/game/sumoMotionScene.ts').stat().st_mtime
new=tree(APP/'build');old=tree(U/'frontend');changed=sorted(k for k,v in new.items() if old.get(k)!=v);removed=sorted(set(old)-set(new))
assert all(k.startswith('_app/immutable/bundle.') or k in ['index.html','_app/version.json'] for k in changed+removed),(changed,removed)
for k in changed:put(APP/'build'/k,U/'frontend'/k)
for k in removed:(U/'frontend'/k).unlink()
assert tree(U/'frontend')==new
for cast in ['mg','fg']:
 base=APP/f'design/sumo_cast/{cast}/{cast}_spine'
 put(QA/f'{cast}-live-sequence.gif',base/'播放銜接.gif')
 (base/'播放銜接.md').write_text('2026-11-16：原始六動作、骨架與肩膀權重不變。遊戲改由 app-local Spine 4.3.13 AnimationState 即時混合，入慶祝 0.30 秒、一般出手 0.12 秒、回待機 0.24 秒。播放銜接.gif 由同一個 sumoMotionScene 的實際矩陣和網格逐格渲染。原始預覽.gif 為單獨動作，不含遊戲事件與入出混合。\n')
 for dest in [U/f'spine43/{cast}',U/f'art-source/cast/{cast}/{cast}_spine',ROOT/f'角色生圖_相撲猴/四肢加粗_20261107/交件/{cast.upper()}/{cast}_spine']:
  for name in ['播放銜接.gif','播放銜接.md']:put(base/name,dest/name)
archive=U/'art-source/motion-dragon-20261116'
for rel in ['src/components/SumoFigure.svelte','src/components/Mascot.svelte','src/game/sumoMotionScene.ts','src/game/sumoMotionDirector.ts','src/game/bookEventHandlerMap.ts','design/check_sumo_motion.mjs','design/check_sumo_shoulders.py','design/stage_motion_20261116.py','package.json','tsconfig.json']:put(APP/rel,archive/'source'/rel)
shutil.copytree(APP/'src/vendor/spine43',archive/'source/src/vendor/spine43',dirs_exist_ok=True,copy_function=put)
shutil.copytree(QA,archive/'qa',dirs_exist_ok=True,copy_function=put)
# A current playback preview, with MG/FG from the actual native-solver sequences.
frames=[]
for name in sorted(p.name for p in (QA/'mg/sequence').glob('f*.png')):
 canvas=Image.new('RGB',(840,520),(236,226,204))
 for cast,x in [('mg',0),('fg',420)]:canvas.paste(Image.open(QA/cast/'sequence'/name).convert('RGB'),(x,0))
 frames.append(canvas)
frames[0].save(U/'sumo-current-motion.gif',save_all=True,append_images=frames[1:],duration=117,loop=0)
for cast,name in [('mg','preview-current-desktop.jpg'),('fg','preview-current-desktop-fg.jpg')]:Image.open(QA/f'game-{cast}/00-full.png').convert('RGB').save(U/name,quality=93)
Image.open(QA/'game-mobile/cutin-900.png').convert('RGB').save(U/'preview-current-portrait-cutin.jpg',quality=93)
consistency['frontend']={'files':len(new),'changed':changed,'removed':removed,'matches_build':True,'no_stub':True}
consistency['math_and_store_art']='unchanged'
(QA/'revision-consistency.json').write_text(json.dumps(consistency,indent=2));put(QA/'revision-consistency.json',archive/'qa/revision-consistency.json')
print(json.dumps(consistency,indent=2))
