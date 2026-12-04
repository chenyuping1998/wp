from pathlib import Path
from PIL import Image,ImageDraw
import json,subprocess,shutil
ROOT=Path('/Users/stone/stake-engine');Q=ROOT/'wp/apps/HardTime/design/qa/review_1127';BG=(236,226,204)
r=[]
for who in ['prisoner','warden']:
 for rev in ['before','after']:
  src=Q/'cast-render'/who/rev;out=Q/'cast-normalized'/who/rev;out.mkdir(parents=True,exist_ok=True);files=sorted(src.glob('f*.png'));assert len(files)>100
  for p in files:
   a=Image.open(p).convert('RGBA');b=Image.new('RGB',a.size,BG);b.paste(a,(0,0),a);b.save(out/p.name)
  if rev=='after':
   for n in range(0,len(files),36):
    part=files[n:n+36];sheet=Image.new('RGB',(6*180,6*350),(244,240,229));d=ImageDraw.Draw(sheet)
    for i,p in enumerate(part):
     a=Image.open(p).convert('RGBA');a.thumbnail((178,325));x=i%6*180;y=i//6*350;tile=Image.new('RGB',(180,350),BG if i%2==0 else(27,30,33));tile.paste(a,((180-a.width)//2,20),a);sheet.paste(tile,(x,y));d.text((x+3,y+3),p.stem[2:],fill='black'if i%2==0 else'white')
    sheet.save(Q/f'{who}-motions-{n//36+1}.jpg',quality=94)
 subprocess.run(['/Applications/anaconda3/bin/python3',str(ROOT/'wp/.claude/skills/game-reskin/scripts/silhouette_diff.py'),str(Q/'cast-normalized'/who/'before'),str(Q/'cast-normalized'/who/'after'),str(Q/f'silhouette-{who}')],check=True)
 regions=json.loads((Q/f'silhouette-{who}/regions.json').read_text());r.append({'who':who,'frames':len(files),'regions':len(regions)})
# Positive canary: a real cutout in a rendered forearm / body must be detected.
src=Q/'cast-normalized/prisoner/after';a=Q/'silhouette-canary-before';b=Q/'silhouette-canary-after';a.mkdir(exist_ok=True);b.mkdir(exist_ok=True);p=next(src.glob('f*.png'));im=Image.open(p).convert('RGB');im.save(a/'f_canary.png');d=ImageDraw.Draw(im);d.rectangle((205,300,235,330),fill=BG);im.save(b/'f_canary.png')
subprocess.run(['/Applications/anaconda3/bin/python3',str(ROOT/'wp/.claude/skills/game-reskin/scripts/silhouette_diff.py'),str(a),str(b),str(Q/'silhouette-canary')],check=True);assert len(json.loads((Q/'silhouette-canary/regions.json').read_text()))>0
(Q/'visual-artifact-summary.json').write_text(json.dumps(r,indent=2))
# Show every responsive state together at readable proportions.
files=sorted((Q/'smoke').glob('*_en_/*-screen.jpg'))
for n in range(0,len(files),12):
 part=files[n:n+12];sheet=Image.new('RGB',(1200,1500),'white');d=ImageDraw.Draw(sheet)
 for i,p in enumerate(part):
  a=Image.open(p);a.thumbnail((395,465));x=i%3*400;y=i//3*500;sheet.paste(a,(x+(400-a.width)//2,y+28));d.text((x+3,y+4),p.parent.name+' '+p.stem,fill='black')
 sheet.save(Q/f'responsive-contact-{n//12+1}.jpg',quality=93)
for size in ['1440x900','390x844']:
 paths=[]
 for c in sorted((Q/'showcase'/size).iterdir()):
  if not c.is_dir():continue
  f=sorted(c.glob('f*.jpg'))
  for k in sorted(set([0,len(f)//6,len(f)//3,len(f)//2,len(f)*2//3,len(f)*5//6,len(f)-1])):
   if f:paths.append((c.name,f[k]))
 for n in range(0,len(paths),12):
  sheet=Image.new('RGB',(1200,1500),'white');d=ImageDraw.Draw(sheet)
  for i,(name,p)in enumerate(paths[n:n+12]):
   a=Image.open(p);a.thumbnail((395,465));x=i%3*400;y=i//3*500;sheet.paste(a,(x+(400-a.width)//2,y+28));d.text((x+3,y+4),size+' '+name+' '+p.stem,fill='black')
  sheet.save(Q/f'showcase-contact-{size}-{n//12+1}.jpg',quality=94)
