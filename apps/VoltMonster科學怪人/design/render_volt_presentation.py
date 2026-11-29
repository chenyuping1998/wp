from pathlib import Path
import json,math,sys
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
D=Path(__file__).resolve().parent;APP=D.parent;OUT=D/'source/volt_delivery'
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v2'
if not VERSION.isalnum():raise ValueError('Invalid preview version')
data=json.loads((D/'.volt_presentation_frames.json').read_text())
def paint(image,c):
 alpha=round(max(0,min(1,c.get('alpha',1)))*255)
 if alpha==0:return
 color=c.get('color',0xffffff);rgba=((color>>16)&255,(color>>8)&255,color&255,alpha)
 width=max(1,round(c.get('width',1)));kind=c['kind'];pad=width/2+2
 if kind=='poly':
  pts=list(zip(c['points'][::2],c['points'][1::2]));xs,ys=zip(*pts);bounds=(min(xs),min(ys),max(xs),max(ys))
 elif kind=='circle':bounds=(c['x']-c['r'],c['y']-c['r'],c['x']+c['r'],c['y']+c['r'])
 else:bounds=(c['x'],c['y'],c['x']+c['w'],c['y']+c['h'])
 x0=max(0,math.floor(bounds[0]-pad));y0=max(0,math.floor(bounds[1]-pad));x1=min(image.width,math.ceil(bounds[2]+pad));y1=min(image.height,math.ceil(bounds[3]+pad))
 if x1<=x0 or y1<=y0:return
 layer=Image.new('RGBA',(x1-x0,y1-y0));pen=ImageDraw.Draw(layer);box=(bounds[0]-x0,bounds[1]-y0,bounds[2]-x0,bounds[3]-y0)
 if kind=='poly':
  points=[(x-x0,y-y0) for x,y in pts]
  if c['paint']=='fill':pen.polygon(points,fill=rgba)
  else:pen.line(points+([points[0]] if c.get('closed') else []),fill=rgba,width=width,joint='curve')
 elif kind=='circle':pen.ellipse(box,fill=rgba if c['paint']=='fill' else None,outline=rgba if c['paint']=='stroke' else None,width=width)
 elif kind=='roundRect':pen.rounded_rectangle(box,radius=c['r'],fill=rgba if c['paint']=='fill' else None,outline=rgba if c['paint']=='stroke' else None,width=width)
 else:pen.rectangle(box,fill=rgba if c['paint']=='fill' else None,outline=rgba if c['paint']=='stroke' else None,width=width)
 image.alpha_composite(layer,(x0,y0))
back=Image.open(OUT/'gameplay_verified_v3.png').convert('RGBA').resize((960,540),Image.Resampling.LANCZOS)
frames=[]
for f in data['transition']:
 im=back.copy()
 for c in f['commands']:paint(im,c)
 frames.append(im.convert('RGB'))
frames[0].save(OUT/f'lightning_transition_{VERSION}.gif',save_all=True,append_images=frames[1:],duration=40,loop=0,optimize=False)
frames[10].save(OUT/f'lightning_transition_{VERSION}_contact.png')
cell=data['cell'];left=data['left'];top=data['top'];board=Image.new('RGBA',(cell*5+left*2,cell*5+top+28),'#15232d')
ink=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',16)
ink.text((left,12),'VOLT MONSTER / WINNING CIRCUIT',fill='#caffee',font=font)
paid={(p['reel'],p['row']) for win in data['fixture']['wins'] for p in win['positions']}
for reel,column in enumerate(data['fixture']['board']):
 for row,raw in enumerate(column[1:6],1):
  name=raw['name'].lower();folder=APP/'static/assets/sprites/voltSymbols'
  tile=Image.open(folder/f'{name}_plate.webp').convert('RGBA');tile.alpha_composite(Image.open(folder/f'{name}_subject.webp').convert('RGBA'));tile=tile.resize((cell,cell),Image.Resampling.LANCZOS)
  if (reel,row)not in paid:tile=ImageEnhance.Brightness(tile).enhance(.52)
  board.alpha_composite(tile,(left+reel*cell,top+(row-1)*cell))
frames=[]
for f in data['circuits']:
 im=board.copy()
 for c in f['commands']:paint(im,c)
 pen=ImageDraw.Draw(im)
 for a in f['amounts']:
  if a['alpha']<=0:continue
  face=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',max(8,round(a['fontSize'])))
  pen.text((a['x'],a['y']),a['text'],anchor='mm',font=face,fill='#eafff9')
 frames.append(im.convert('RGB'))
frames[0].save(OUT/'winning_circuit_v1.gif',save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)
frames[11].save(OUT/'winning_circuit_v1_contact.png')
(D/'.volt_presentation_frames.json').unlink()
print('Rendered laboratory transition and winning-circuit previews')
