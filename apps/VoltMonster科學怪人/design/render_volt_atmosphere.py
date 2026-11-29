"""Render the actual background drawing commands and pinned meshes for review."""
from pathlib import Path
import json,math,cv2,numpy as np
from PIL import Image,ImageDraw
cv2.setNumThreads(1)
D=Path(__file__).resolve().parent;A=D.parent/'static/assets/sprites/voltBackground';OUT=D/'source/volt_delivery';K=.5
data=json.loads((D/'.volt_atmosphere_frames.json').read_text(encoding='utf-8'))
names={'voltGear':'gear','voltLamp':'lamp','voltCables':'cables','voltElectrodes':'electrodes','voltTubes':'tubes','voltIndicators':'indicators','voltCoil':'coil','voltScope':'scope','voltBattery':'battery','voltValve':'valve','voltBeacon':'beacon','voltGauge':'gauge'}
art={name:Image.open(A/(name+'.webp')).convert('RGBA') for name in names.values()};sky=Image.open(A/'bg_base_sky.webp').convert('RGBA').resize((960,540),Image.Resampling.LANCZOS)
def paint(im,c):
 alpha=round(c.get('alpha',1)*255)
 if alpha<=0:return
 color=c['color'];rgba=((color>>16)&255,(color>>8)&255,color&255,alpha);layer=Image.new('RGBA',im.size);pen=ImageDraw.Draw(layer);w=max(1,round(c.get('width',1)*K))
 if c['kind']=='poly':
  pts=[(x*K,y*K) for x,y in zip(c['points'][::2],c['points'][1::2])]
  if c['paint']=='stroke':pen.line(pts,fill=rgba,width=w,joint='curve')
  else:pen.polygon(pts,fill=rgba)
 else:
  x,y=c['x']*K,c['y']*K
  if c['kind']=='circle':r=c['r']*K;pen.ellipse((x-r,y-r,x+r,y+r),fill=rgba if c['paint']=='fill' else None,outline=rgba if c['paint']=='stroke' else None,width=w)
  elif c['kind']=='roundRect':pen.rounded_rectangle((x,y,x+c['w']*K,y+c['h']*K),radius=c['r']*K,fill=rgba)
  else:pen.rectangle((x,y,x+c['w']*K,y+c['h']*K),fill=rgba)
 return Image.alpha_composite(im,layer)
contacts=[]
for mode,frames in data.items():
 far=Image.open(A/f'bg_{"holdandspin" if mode=="hold" else mode}_far.webp').convert('RGBA').resize((960,540),Image.Resampling.LANCZOS);result=[]
 for frame in frames:
  im=far.copy()
  if frame['storm']:
   flash=sky.copy();flash.putalpha(flash.getchannel('A').point(lambda a:round(a*frame['storm'])));im=Image.alpha_composite(im,flash)
  for p in frame['parts']:
   w,h=round(p['w']*K),round(p['h']*K);image=art[names[p['texture']]].resize((w,h),Image.Resampling.LANCZOS);x,y=round(p['x']*K),round(p['y']*K)
   if p['deform']:
    pad=14;field=np.asarray(p['offsets'],dtype='float32').reshape(p['rows']+1,p['cols']+1,2)*K;field=cv2.resize(field,(w,h),interpolation=cv2.INTER_LINEAR)
    yy,xx=np.mgrid[-pad:h+pad,-pad:w+pad].astype('float32');xy=np.dstack([xx,yy]);uv=xy.copy()
    for _ in range(4):uv=xy-cv2.remap(field,uv[:,:,0],uv[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    warped=cv2.remap(np.asarray(image),uv[:,:,0],uv[:,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);im.alpha_composite(Image.fromarray(warped),(x-pad,y-pad))
   else:
    rotated=image.rotate(-math.degrees(p['angle']),Image.Resampling.BICUBIC,expand=True);im.alpha_composite(rotated,(x-(rotated.width-w)//2,y-(rotated.height-h)//2))
  for c in frame['commands']:im=paint(im,c) or im
  ImageDraw.Draw(im).text((16,14),f'VOLT MONSTER / {mode.upper()} / background motion v2',fill='#d4ffed')
  result.append(im.convert('RGB'))
 palette=result[max(range(len(frames)),key=lambda i:len(frames[i]['commands']))].quantize(colors=256,method=Image.Quantize.FASTOCTREE)
 indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in result]
 indexed[0].save(OUT/f'background_{mode}_v2.gif',save_all=True,append_images=indexed[1:],duration=100,loop=0,optimize=True)
 # Electrical/contact views: choose the busiest frame, without the storm flash.
 best=max(range(len(frames)),key=lambda i:len(frames[i]['commands']) if not frames[i]['storm'] else 0);result[best].save(OUT/f'background_{mode}_v2.png');contacts.append(result[best])
sheet=Image.new('RGB',(960,540*3));[sheet.paste(im,(0,i*540)) for i,im in enumerate(contacts)];sheet.save(OUT/'background_motion_v2_contact.png')
(D/'.volt_atmosphere_frames.json').unlink();print('Rendered base / feature / hold background motion v2')
