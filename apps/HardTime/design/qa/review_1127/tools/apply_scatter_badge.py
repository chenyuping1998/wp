"""Compose the generated painted badge and the unchanged gate's eight poses.
Raw art and immutable input poses remain in the QA folder. No anatomy is edited.
"""
from pathlib import Path
import json,shutil,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
cv2.setNumThreads(1)
APP=Path('/Users/stone/stake-engine/wp/apps/HardTime');Q=APP/'design/qa/review_1127';DST=APP/'static/assets/sprites/hardTimeSymbols';OLD=Q/'scatter-originals'
raw=Path('/Users/stone/.codex/generated_images/01a2186f-389a-7c21-aaf0-1c0fa4862ff2/exec-541e900d-0434-462b-b068-db98ee23b88e.png');shutil.copy2(raw,Q/'raw/scatter-star-raw.png')
a=np.array(Image.open(raw).convert('RGBA'));core=np.uint8(a[:,:,3]>200);n,labels,stats,_=cv2.connectedComponentsWithStats(core);big=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]));support=cv2.dilate(np.uint8(labels==big),np.ones((5,5),np.uint8))>0;a[(~support)|(a[:,:,3]<8)]=0
badge=Image.fromarray(a).resize((512,512),Image.Resampling.LANCZOS);badge.save(Q/'scatter-badge-clean.png')
f=TTFont(APP/'static/fonts/Saira-latin.woff2');f.flavor=None;f.save(Q/'Saira-bold.ttf');font=ImageFont.truetype(str(Q/'Saira-bold.ttf'),56);font.set_variation_by_axes([700])
letter=Image.new('RGBA',(512,512));d=ImageDraw.Draw(letter);b=d.textbbox((0,0),'SCATTER',font=font,stroke_width=3);d.text((256-(b[0]+b[2])/2,403-(b[1]+b[3])/2),'SCATTER',font=font,fill=(245,231,204),stroke_width=3,stroke_fill=(31,22,18));letter.save(Q/'scatter-lettering.png')
def composite(src,frame):
 # 512 artwork coordinates; the act files retain their 128px surrounding pad.
 size=768 if frame else 512;pad=128 if frame else 0
 out=Image.new('RGBA',(size,size));out.alpha_composite(badge,(pad,pad))
 # Both the original and generated poses have the same 512px registration.
 source=src.resize((size,size),Image.Resampling.LANCZOS);gate=source.resize((round(size*.64),round(size*.64)),Image.Resampling.LANCZOS)
 cx=size/2;cy=size/2-33
 out.alpha_composite(gate,(round(cx-gate.width/2),round(cy-gate.height/2)))
 out.alpha_composite(letter,(pad,pad))
 if frame:out=out.resize((384,384),Image.Resampling.LANCZOS)
 return out
r=[]
for name in ['fs.png',*[f'fs_f{i}.webp'for i in range(2,8)]]:
 frame=name.endswith('.webp');src=OLD/name;out=composite(Image.open(src).convert('RGBA'),frame);p=DST/'frames1127'/name if frame else DST/name
 if frame:out.save(p,lossless=True,method=6)
 else:out.save(p,optimize=True)
 r.append({'file':str(p.relative_to(APP)),'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
# Keep original generation's registration reference immutable after the rest asset is upgraded.
p=Q/'art-generation.json';j=json.loads(p.read_text())
for row in j:
 if row['name']=='fs':row['reference']=str(OLD/'fs.png')
p.write_text(json.dumps(j,ensure_ascii=False,indent=2))
(Q/'scatter-badge-composition.json').write_text(json.dumps({'raw':str(raw),'prompt':'scatter-badge-prompt.txt','tool':'built-in image_gen','font':'Saira 700 from app self-hosted font','gate_scale':.64,'gate_center_y':223,'ribbon_ink_center_y':403,'files':r},indent=2))
sheet=Image.new('RGB',(8*256,330),(232,225,211));draw=ImageDraw.Draw(sheet)
for i,name in enumerate(['fs.png',*[f'fs_f{k}.webp'for k in range(2,8)],'fs.png']):
 frame=name.endswith('.webp');p=DST/'frames1127'/name if frame else DST/name;im=Image.open(p).convert('RGBA');im.thumbnail((256,256));sheet.paste(im,(i*256,10),im);draw.text((i*256+5,275),'S pose '+str(i+1),fill='black')
sheet.save(Q/'scatter-eight-poses.jpg',quality=95)
# 66px acceptance beside every rest symbol.
names=['h1','h2','h3','h4','h5','l1','l2','l3','l4','w','sw','fs'];small=Image.new('RGB',(12*82,110),(21,23,25));draw=ImageDraw.Draw(small)
for i,n in enumerate(names):
 im=Image.open(DST/(n+'.png')).convert('RGBA');im.thumbnail((66,66));small.paste(im,(i*82+8,7),im);draw.text((i*82+12,82),n,fill='white')
small.save(Q/'scatter-66px.jpg',quality=97)
print('Badge composed consistently into the rest and 6 animated files;',sum(x['bytes']for x in r),'bytes')
