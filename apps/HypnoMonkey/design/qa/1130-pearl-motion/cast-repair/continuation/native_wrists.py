#!/usr/bin/env python3
"""Native-pixel wrist crops: both hands, light/dark, real evaluated attachment corners."""
import argparse,importlib.util,json
from pathlib import Path
from types import SimpleNamespace
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,default=HERE/'verified');a=ap.parse_args();dest=a.candidate.resolve()
if not dest.is_relative_to(HERE.parent):ap.error('output outside ownership')
spec=importlib.util.spec_from_file_location('limb',HERE/'tools/check_limb_pose.py');limb=importlib.util.module_from_spec(spec);spec.loader.exec_module(limb)
for who in ['mg','fg']:
 d=json.loads((dest/f'{who}-poses.json').read_text());tex=limb.Textures(SimpleNamespace(images=str(dest/f'mirror/{who}/layers'),atlas=None))
 for clip,base in d['clips'].items():
  frames=json.loads((dest/f'{who}-{clip}-sequence.json').read_text())['clips'][clip] if clip in ['win_big_loop','win_big_end'] else base
  tiles=[]
  indexes=sorted(set(list(range(0,len(frames),7))+[min(k,len(frames)-1) for k in [0,14,18,25,30,31,35,36,37,63,64,70,74,75,85,len(frames)-1]]))
  for i in indexes:
   fr=frames[i];tile=Image.new('RGB',(960,265),'white');dr=ImageDraw.Draw(tile)
   for j,arm in enumerate(limb.arms(d)):
    x,y=fr['bones'][arm['hand_bone']][:2];box=(x-120,-y-120,x+120,-y+120)
    for k,bg in enumerate([(28,28,28),(245,245,245)]):
     im=limb.render(fr,tex,box,1,pad=0,bg=bg);col=j*2+k;tile.paste(im,(col*240,25));dr.text((col*240+3,3),f'{who} {clip} f{i} {arm["hand_slot"]} '+['dark','light'][k],fill='black')
   p=dest/f'evidence/{who}/native-wrists/{clip}/f{i:04}.png';p.parent.mkdir(parents=True,exist_ok=True);tile.save(p)
   preview=tile.resize((960,265));tiles.append(preview)
  # Multi-page contact sheets keep viewer scale readable.
  for page in range(0,len(tiles),6):
   subset=tiles[page:page+6];sheet=Image.new('RGB',(960,265*len(subset)),'white')
   for j,tile in enumerate(subset):sheet.paste(tile,(0,265*j))
   sheet.save(dest/f'evidence/{who}/native-wrists/{clip}-{page//6:02}.jpg',quality=94)
print('native wrist evidence:',dest)
