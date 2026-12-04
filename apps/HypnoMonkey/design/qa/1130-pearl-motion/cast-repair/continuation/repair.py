#!/usr/bin/env python3
"""Isolated source repair + unchanged-rig 60fps checks. All writes stay under cast-repair.
Run with /Applications/anaconda3/bin/python3 repair.py [--dest DIR] [--app DIR].
No production integration: the coordinator may consume mirror/ after acceptance.
"""
import argparse, hashlib, importlib.util, json, shutil, subprocess, sys, fcntl
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image, ImageDraw
HERE=Path(__file__).resolve().parent
BOUND=HERE.parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--app',type=Path,default=BOUND.parents[3])
ap.add_argument('--dest',type=Path,default=HERE/'verified')
a=ap.parse_args(); app=a.app.resolve(); dest=a.dest.resolve()
if not dest.is_relative_to(BOUND) or dest in (BOUND,HERE):
    ap.error('--dest must be a dedicated subdirectory of cast-repair (ownership bound)')
dest.mkdir(parents=True,exist_ok=True)
lock=open(HERE/'run.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
def run(args,ok=(0,)):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True)
    if r.returncode not in ok: raise RuntimeError(r.stdout+r.stderr)
    return r
spec=importlib.util.spec_from_file_location('limb',HERE/'tools/check_limb_pose.py');limb=importlib.util.module_from_spec(spec);spec.loader.exec_module(limb)
manifest={'app':str(app),'method':'Frozen existing patch, idempotent; point +30 degrees, wrist width56. Current official source already matches; no rig changes','sources':{},'changed':{},'checks':{},'limitations':['No production writes / atlas integration / API review / game playtest.','Independent idle->loop/end diagnostic is not the gameplay sequence; see separate sequence check.']}
for who,rig in [('mg','hypnoCastData'),('fg','hypnoAssistantData')]:
    src=app/f'design/cast_{who}'; mir=dest/f'mirror/{who}'; images=mir/'layers';images.mkdir(parents=True,exist_ok=True)
    sources=list((src/'layers').glob('*.png'))+[src/'joints.json',app/f'src/game/{rig}.json']
    for p in sources: manifest['sources'][str(p)]=sha(p)
    for p in (src/'layers').glob('*.png'):shutil.copyfile(p,images/p.name)
    shutil.copyfile(src/'joints.json',mir/'joints.json')
    shutil.copyfile(app/f'src/game/{rig}.json',mir/f'{who}.json')
    if who=='mg':
        frozen=json.loads((HERE/'patches/sha256.json').read_text())
        for name,digest in frozen.items():
            patch=HERE/'patches'/name
            assert sha(patch)==digest, 'Frozen patch corrupted'
            current=images/name
            if sha(current)==digest: continue # already integrated; do not apply a second rotation/warp
            if name=='hand_l_point.png' and hashlib.sha1(current.read_bytes()).hexdigest()=='1dafca0fae272c8c68019827ef55b7ba133386e9':
                shutil.copyfile(patch,current)
            else: raise RuntimeError('Unknown source revision; refusing repeated repair: '+str(current))
    manifest['changed'][who]=[p.name for p in images.glob('*.png') if sha(p)!=sha(src/'layers'/p.name)]
    # Full canvas remains 1024x1536, matching every runtime attachment; no crop-space guessing.
    for p in images.glob('*.png'):assert Image.open(p).size==(1024,1536)
    dump=dest/f'{who}-poses.json'
    run(['node',HERE/'tools/limb_pose_dump.mjs',mir/f'{who}.json',dump,'--fps','60','--mix','0.12'])
    for label,imgdir in [('before',src/'layers'),('after',images)]:
        out=dest/f'checks/{who}/{label}'
        r=run([sys.executable,HERE/'tools/check_limb_pose.py',dump,'--images',imgdir,'--board','left','--no-images','--out',out,'--name',who],ok=(0,1))
        assert r.stdout.startswith('# ') and (out/f'{who}_limb_report.md').exists(),r.stderr
        manifest['checks'][f'{who}/{label}']={'exit':r.returncode,'report':str(out/f'{who}_limb_report.md')}
    for clip,prior in [('win_big_loop','idle,win_big'),('win_big_end','idle,win_big,win_big_loop')]:
        seqdump=dest/f'{who}-{clip}-sequence.json'
        run(['node',HERE/'tools/limb_pose_dump.mjs',mir/f'{who}.json',seqdump,'--fps','60','--mix','0.12','--clips',clip,'--sequence',prior])
        for label,imgdir in [('before',src/'layers'),('after',images)]:
            out=dest/f'checks/{who}/sequence-{clip}/{label}'
            r=run([sys.executable,HERE/'tools/check_limb_pose.py',seqdump,'--images',imgdir,'--board','left','--no-images','--out',out,'--name',who],ok=(0,1))
            assert r.stdout.startswith('# ') and (out/f'{who}_limb_report.md').exists(),r.stderr
            manifest['checks'][f'{who}/sequence-{clip}/{label}']={'exit':r.returncode,'report':str(out/f'{who}_limb_report.md')}
    # Inspect all attachments alone at native pixels on both backgrounds; alpha loss/gain in red/green.
    hands=sorted(p for p in images.glob('*.png') if p.stem.startswith(('hand_','arm_')))
    panels=[]
    for p in hands:
        old=Image.open(src/'layers'/p.name).convert('RGBA');new=Image.open(p).convert('RGBA')
        boxes=[im.getbbox() for im in [old,new] if im.getbbox()]
        box=(max(0,min(b[0] for b in boxes)-12),max(0,min(b[1] for b in boxes)-12),min(1024,max(b[2] for b in boxes)+12),min(1536,max(b[3] for b in boxes)+12))
        old=old.crop(box);new=new.crop(box);w,h=old.size
        panel=Image.new('RGB',(w*5,h+24),'white');dr=ImageDraw.Draw(panel)
        for i,(im,bg) in enumerate([(old,(28,28,28)),(new,(28,28,28)),(old,(245,245,245)),(new,(245,245,245))]):
            bgim=Image.new('RGBA',im.size,bg+(255,));bgim.alpha_composite(im);panel.paste(bgim,(i*w,24));dr.text((i*w+3,3),['before dark','after dark','before light','after light'][i],fill='black')
        oa=np.array(old.getchannel('A'));na=np.array(new.getchannel('A'));delta=np.zeros((h,w,3),np.uint8)+60
        delta[na.astype(int)-oa.astype(int)>16]=[30,255,80];delta[oa.astype(int)-na.astype(int)>16]=[255,40,40]
        panel.paste(Image.fromarray(delta),(w*4,24));dr.text((w*4+3,3),'lost red / gained green',fill='black')
        out=dest/f'evidence/{who}/layers/{p.stem}.png';out.parent.mkdir(parents=True,exist_ok=True);panel.save(out)
    # Source-layer affine composition from runtime-evaluated corners (premultiplied alpha, bilinear).
    d=json.loads(dump.read_text());tex0=limb.Textures(SimpleNamespace(images=str(src/'layers'),atlas=None));tex1=limb.Textures(SimpleNamespace(images=str(images),atlas=None))
    for clip in d['clips']:
        frames=(json.loads((dest/f'{who}-{clip}-sequence.json').read_text())['clips'][clip] if clip in ('win_big_loop','win_big_end') else d['clips'][clip]);indexes=sorted(set([0,len(frames)-1]+list(range(0,len(frames),7))+[min(len(frames)-1,k) for k in (30,35,36,37,63,64,74,75,85)]))
        # Fixed upper-body crop at 1:1 scale (upperArmB/foreArmB/handB etc included). Separate full-cast sheets at 0.35 scale.
        rows=[];fullrows=[]
        for i in indexes:
            fr=frames[i];bones=fr['bones']; upper=[v for k,v in bones.items() if any(s in k.lower() for s in ['arm','hand','head','neck'])]
            if not upper:upper=list(bones.values())
            x0=min(v[0] for v in upper)-160;x1=max(v[0] for v in upper)+160;y0=-max(v[1] for v in upper)-180;y1=-min(v[1] for v in upper)+140
            box=(x0,y0,x1,y1)
            pair=[]
            for tex,bg in [(tex0,(28,28,28)),(tex1,(28,28,28)),(tex0,(245,245,245)),(tex1,(245,245,245))]:pair.append(limb.render(fr,tex,box,1,pad=0,bg=bg))
            w,h=pair[0].size;row=Image.new('RGB',(w*4,h+25),'white');dr=ImageDraw.Draw(row)
            for col,im in enumerate(pair):row.paste(im,(col*w,25));dr.text((col*w+4,4),f'{clip} f{i} {fr["t"]:.3f}s '+['before dark','after dark','before light','after light'][col],fill='black')
            out=dest/f'evidence/{who}/{clip}/f{i:04}.jpg';out.parent.mkdir(parents=True,exist_ok=True);row.save(out,quality=94)
            thumb=row.copy();thumb.thumbnail((1400,400));rows.append(thumb)
            bf=(-900,-1550,900,100)
            fullpair=[limb.render(fr,t,bf,.35,pad=0) for t in [tex0,tex1]]
            tile=Image.new('RGB',(1260,603),'white');tile.paste(fullpair[0],(0,25));tile.paste(fullpair[1],(630,25));ImageDraw.Draw(tile).text((5,5),f'{clip} f{i} BEFORE / AFTER (0.35x)',fill='black');fullrows.append(tile)
        for suffix,tiles in [('arms',rows),('full',fullrows)]:
            sheet=Image.new('RGB',(max(t.width for t in tiles),sum(t.height for t in tiles)),'white');y=0
            for im in tiles:sheet.paste(im,(0,y));y+=im.height
            sheet.save(dest/f'evidence/{who}/{clip}-{suffix}.jpg',quality=90)
# Source stability guards: another worker's source update invalidates this run rather than silently mixing revisions.
for p,digest in manifest['sources'].items():assert sha(Path(p))==digest,f'Source changed during run: {p}'
write(dest/'manifest.json',manifest)
print(json.dumps({'dest':str(dest),'changed':manifest['changed'],'checks':manifest['checks']},indent=2))
