"""Render transparent-layer proof from Spine4.3 baked transforms, all six clips."""
from pathlib import Path
from PIL import Image, ImageDraw
import json,math
from sumo_render_cast import render, images
R=Path(__file__).resolve().parent
for cast in ['mg','fg']:
 data=json.loads((R.parent/'src/game'/f'sumoMotion_{cast}.json').read_text())
 source=R.parent/'static/assets/sumoCast'/cast
 textures=images(source,data['names'])
 frames=[]; S=.265; W,H=420,520
 for name,clip in data['clips'].items():
  for k in range(max(1,math.ceil(clip['duration']*12))):
   index=min(len(clip['frames'])-1,round(k/12*clip['fps']))
   frame=Image.new('RGBA',(W,H),(29,34,48,255))
   frame.alpha_composite(render(data,textures,name,index,size=(W,H),scale=S,origin=(160,492)))
   ImageDraw.Draw(frame).text((12,12),f'SUMO MONKEY / {cast.upper()} / {name}',fill='#efe2bd')
   frames.append(frame.convert('RGB'))
 out=R/'sumo_cast'/cast/f'{cast}_spine'/'預覽.gif'
 frames[0].save(out,save_all=True,append_images=frames[1:],duration=83,loop=0)
 print(out,len(frames))
