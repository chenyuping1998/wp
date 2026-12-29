import sys, json, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from notes import ORDER
clip=sys.argv[1]; who=clip.split('-')[0]; sc=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
UP=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=json.load(open(f'{UP}/frames/rest_{who}.json')); ox=int(R['ox'])
box=(ox-330,300,ox+330,1110)
font=ImageFont.truetype('/System/Library/Fonts/PingFang.ttc',20)
def tile(n,bg):
    im=Image.open(f'{UP}/frames_hf/{clip}/{n}.png').convert('RGBA').crop(box)
    b=Image.new('RGBA',im.size,bg+(255,)); b.alpha_composite(im); b=b.convert('RGB').resize((int(im.width*sc),int(im.height*sc)),Image.LANCZOS)
    ImageDraw.Draw(b).text((4,2),n,font=font,fill=(220,40,40)); return b
rows=[]
for chunk in (ORDER[:7],ORDER[7:]):
    for bg in [(236,226,200),(52,58,84)]:
        rows.append([tile(n,bg) for n in chunk])
w,h=rows[0][0].size
c=Image.new('RGB',(w*7,h*4),(255,255,255))
for r,row in enumerate(rows):
    for i,t in enumerate(row): c.paste(t,(i*w,r*h))
out=f'review/upper_{clip}.jpg'; c.save(out,quality=90); print(out,c.size)
