"""Lay out bright original store layers using the same revised cast as the game."""
from pathlib import Path
from PIL import Image,ImageOps
import shutil
APP=Path(__file__).resolve().parents[1];D=APP/'design';SP=APP/'static/assets/sprites'
# 2026-11-14: the review-fix studio plate the game now uses (審核修正_20261113/選定/MG底圖),
# lifted toward the light (store art must not be dark: the platform auto-lightens a
# dark BG; house rule G2). A gamma curve keeps the ink black and opens the mid-tones.
src=D/'審核修正_20261113/選定/MG底圖.png'
bg=Image.open(src).convert('RGB').point(lambda v:round(255*(v/255)**0.52)).convert('RGBA')
# 2026-11-09: the stand34 cast the game now draws (design/cast_v2/交件, art r7/r7.1),
# not the retired source/{mg,fg} cut — store art and game show the same people
CAST={'mg':'dj','fg':'host'}
def assembled(cast):
 # 2026-11-12: cast v3 加粗 (design/cast_v3_加粗_20261110/拆層), same layers the game rig uses
 im=Image.open(D/'cast_v3_加粗_20261110'/'拆層'/CAST[cast]/'assembled.png').convert('RGBA')
 return im.crop(im.getbbox())
mg=assembled('mg');fg=assembled('fg')
def scaled(im,h):return im.resize((round(im.width*h/im.height),h),Image.Resampling.LANCZOS)
for kind in ['thumbnail','cover']:
 out=D/kind;out.mkdir(exist_ok=True)
 if kind=='thumbnail':
  size=(1024,1024);back=ImageOps.fit(bg,size,centering=(.55,.5));front=Image.new('RGBA',size)
  bust=scaled(mg.crop((0,0,mg.width,round(mg.height*.61))),1000);front.alpha_composite(bust,((1024-bust.width)//2,38));prefix='StaticShift'
 else:
  size=(1920,1080);back=ImageOps.fit(bg,size);front=Image.new('RGBA',size)
  front.alpha_composite(scaled(mg,980),(570,80));front.alpha_composite(scaled(fg,980),(1110,80));prefix='StaticShift-Cover'
 back.convert('RGB').save(out/(prefix+'-BG.png'));front.save(out/(prefix+'-FG.png'))
 composite=Image.alpha_composite(back,front);composite.save(out/'composite.png');composite.thumbnail((356,200));composite.save(out/'200px.png')
 print(kind,'built')
