"""Compact animated contact sheet of the actual runtime skinning poses."""
from pathlib import Path
import json,cv2,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
D=Path(__file__).resolve().parent;S=196;P=36;C=S+P*2
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v3'
if not VERSION.isalnum():raise ValueError('Invalid preview version')
poses=json.loads((D/'.volt_preview_poses.json').read_text());keys=list(poses)
assets=D.parent/'static/assets/sprites/voltSymbols';frames=[]
yy,xx=np.mgrid[-P:S+P,-P:S+P].astype('float32');xy=np.dstack([xx,yy]);grid=np.mgrid[0:49,0:49].transpose(1,2,0)[:,:,::-1].astype('float32')/48*(S-1)
art={}
for key in keys:
 k=key.lower();art[key]=[np.asarray(Image.open(assets/f'{k}_{suffix}.webp').convert('RGBA').resize((S,S)),dtype='float32')/255 for suffix in ['plate','subject']]
for f in range(31):
 sheet=Image.new('RGB',(C*6,(C+24)*2+32),'#15202b');d=ImageDraw.Draw(sheet);d.text((12,10),'VOLT MONSTER  /  object acting, fixed shells',fill='#caffef')
 for i,key in enumerate(keys):
  disp=np.asarray(poses[key]['frames'][f],dtype='float32').reshape(49,49,2)/256*S
  field=cv2.resize(disp,(S,S),interpolation=cv2.INTER_LINEAR);uv=xy.copy()
  for _ in range(4):
   off=cv2.remap(field,uv[:,:,0],uv[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);uv=xy-off
  plate,subject=art[key];warped=cv2.remap(subject,uv[:,:,0],uv[:,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
  plate=np.pad(plate,((P,P),(P,P),(0,0)))
  bg=np.full((C,C,3),[.083,.125,.169],dtype='float32');bg=bg*(1-plate[:,:,3:])+plate[:,:,:3]*plate[:,:,3:]
  alpha=np.clip(warped[:,:,3:],0,1);rgb=bg*(1-alpha)+warped[:,:,:3]*alpha
  if poses[key]['parts']:
   src=Image.fromarray((subject*255).astype('uint8'));base=src.copy();pieces=[]
   for part in poses[key]['parts']:
    mask=Image.new('L',(S,S));mp=ImageDraw.Draw(mask);outline=np.asarray(part['outline']).reshape(-1,2)/256*S;mp.polygon([tuple(v) for v in outline],fill=255)
    piece=src.copy();piece.putalpha(Image.fromarray((np.asarray(src.getchannel('A'),dtype='float32')*np.asarray(mask)/255).astype('uint8')));pieces.append(piece)
    a=np.asarray(base.getchannel('A')).copy();a[np.asarray(mask)>0]=0;base.putalpha(Image.fromarray(a))
    if part.get('well'):
     colors=([4,174,187],[16,215,213],[7,141,158]) if part['well']=='glass' else ([46,149,24],[79,181,10],[67,119,9]) if part['well']=='potion' else ([84,43,141],[100,52,152],[73,39,121]) if part['well']=='plasma' else ([112,68,34],[241,161,72],[132,73,35])
     lo,hi=(85,170) if part['well']=='glass' else (78,178) if part['well']=='potion' else (107,148) if part['well']=='plasma' else (198,236)
     xs=np.clip((np.arange(S)*256/S-lo)/(hi-lo),0,1);grad=np.empty((S,S,4),dtype='uint8');grad[:,:,3]=255
     for ch in range(3):grad[:,:,ch]=np.where(xs<.5,colors[0][ch]+(colors[1][ch]-colors[0][ch])*xs*2,colors[1][ch]+(colors[2][ch]-colors[1][ch])*(xs-.5)*2)[None,:]
     well=Image.fromarray(grad);well.putalpha(mask);base=Image.alpha_composite(well,base)
   tile=Image.fromarray((np.clip(bg,0,1)*255).astype('uint8')).convert('RGBA');tile.alpha_composite(base,(P,P))
   for part,piece,pose in zip(poses[key]['parts'],pieces,poses[key]['acting'][f]):
    px,py=np.asarray(part['pivot'])*S/256;angle=pose['rot']*np.pi/180;co,si=np.cos(angle),np.sin(angle);dx,dy=pose['x']*S/256,pose['y']*S/256
    # Inverse affine, matching Pixi's pivot -> rotation -> translation.
    tx=px+dx+P;ty=py+dy+P
    matrix=(co,si,px-co*tx-si*ty,-si,co,py+si*tx-co*ty)
    moved=piece.transform((C,C),Image.Transform.AFFINE,matrix,Image.Resampling.BICUBIC)
    if part.get('clip'):
     mask=Image.new('L',(C,C));ImageDraw.Draw(mask).polygon([tuple(v) for v in np.asarray(part['clip']).reshape(-1,2)/256*S+P],fill=255)
     a=(np.asarray(moved.getchannel('A'),dtype='float32')*np.asarray(mask)/255).astype('uint8');moved.putalpha(Image.fromarray(a))
    tile=Image.alpha_composite(tile,moved)
   rgb=np.asarray(tile.convert('RGB'),dtype='float32')/255
  tile=Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).convert('RGBA')
  overlay=Image.new('RGBA',(C,C));pen=ImageDraw.Draw(overlay);scale=S/256
  for c in poses[key]['fx'][f]:
   color=c['color'];rgba=((color>>16)&255,(color>>8)&255,color&255,round(c['alpha']*255));width=max(1,round(c.get('width',1)*scale))
   if c['kind']=='circle':
    px,py,r=c['x']*scale+P,c['y']*scale+P,c['r']*scale
    pen.ellipse((px-r,py-r,px+r,py+r),outline=rgba,width=width)
   else:
    pts=list(zip(c['points'][::2],c['points'][1::2]));pts=[(a*scale+P,b*scale+P) for a,b in pts]
    if c['paint']=='fill':pen.polygon(pts,fill=rgba)
    else:pen.line(pts,fill=rgba,width=width)
  tile=Image.alpha_composite(tile,overlay).convert('RGB')
  x=i%6*C;y=i//6*(C+24)+32;sheet.paste(tile,(x,y));d.text((x+C/2-10,y+C-6),key,fill='#caffef')
 frames.append(sheet)
out=D/f'source/volt_delivery/symbol_motion_{VERSION}.gif';frames[0].save(out,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)
frames[8].save(D/f'source/volt_delivery/symbol_motion_{VERSION}_contact.png')
(D/'.volt_preview_poses.json').unlink()
print(out)
