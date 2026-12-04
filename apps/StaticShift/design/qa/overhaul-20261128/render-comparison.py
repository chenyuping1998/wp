from pathlib import Path
import sys,json
from PIL import Image
ROOT=Path('/Users/stone/stake-engine');sys.path.insert(0,str(ROOT/'qc-hub/claude-review'))
from evidence import Textures,attachment_sizes,render
APP=ROOT/'wp-banandit/apps/StaticShift';Q=Path(__file__).resolve().parent
for who in ['dj','host']:
 for version in ['before','after']:
  rig=Q/'before-cast'/f'{who}-cast.json' if version=='before' else APP/f'static/assets/castSpine43/{who}/cast.json'
  skeleton=json.loads(rig.read_text());art=APP/f'static/assets/castSpine43/{who}'
  textures=Textures(skeleton,art/'cast_atlas.json',art/'cast_atlas.png');sizes=attachment_sizes(skeleton)
  poses=json.loads((Q/f'{who}-{version}-poses.json').read_text())
  for clip,frames in poses['clips'].items():
   out=Q/'silhouette'/who/clip/version;out.mkdir(parents=True,exist_ok=True)
   for i,frame in enumerate(frames):
    im=render(frame,textures,sizes,(-900,-1550,900,50),.32)
    bg=Image.new('RGB',im.size,(236,226,204));bg.paste(im,mask=im.getchannel('A'));bg.save(out/f'f{i:04}.png')
 print(who,'all comparison frames rendered',flush=True)
