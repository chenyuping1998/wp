#!/usr/bin/env python3
"""Build an app-shaped integration candidate, entirely inside ownership directory.
Does not invoke production build_runtime.py or review hooks (they write outside ownership).
"""
import argparse,hashlib,json,shutil
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;BOUND=HERE.parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--candidate',type=Path,default=HERE/'verified')
ap.add_argument('--dest',type=Path,default=HERE/'integration-candidate')
a=ap.parse_args();src=a.candidate.resolve();dest=a.dest.resolve()
if not dest.is_relative_to(BOUND) or dest in (BOUND,HERE,src) or src.is_relative_to(dest):ap.error('destination must be an isolated directory under cast-repair')
if not (src/'manifest.json').exists():ap.error('repair.py must complete first')
manifest=json.loads((src/'manifest.json').read_text());out={'status':'NEEDS_ART / NOT APPROVED','files':{}}
for p,digest in manifest['sources'].items():
 if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=digest:ap.error('Source changed since checks: '+p)
for who,rig,atlasname in [('mg','hypnoCast','mg-atlas.png'),('fg','hypnoAssistant','fg-atlas.png')]:
    mir=src/f'mirror/{who}';design=dest/f'design/cast_{who}';layers=design/'layers';images=design/f'cast_{who}_spine/images'
    layers.mkdir(parents=True,exist_ok=True);images.mkdir(parents=True,exist_ok=True)
    entries=[]
    for p in (mir/'layers').glob('*.png'):
        shutil.copyfile(p,layers/p.name);shutil.copyfile(p,images/p.name)
        im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox()
        if box:entries.append((p.stem,im.crop(box),box,hashlib.sha256(p.read_bytes()).hexdigest()))
    shutil.copyfile(mir/'joints.json',design/'joints.json')
    shutil.copyfile(mir/f'{who}.json',design/f'cast_{who}_spine/cast_{who}.json')
    entries.sort(key=lambda item:item[1].height,reverse=True)
    atlas=Image.new('RGBA',(2048,2048));x=y=row=2;mapping={}
    for name,im,box,digest in entries:
        if x+im.width+2>2048:x=2;y+=row+2;row=0
        assert y+im.height+2<=2048,'atlas overflow'
        atlas.alpha_composite(im,(x,y));mapping[name]={'x':x,'y':y,'width':im.width,'height':im.height,'cropX':box[0],'cropY':box[1],'sourceSha256':digest}
        x+=im.width+4;row=max(row,im.height)
    tex=dest/f'static/assets/sprites/hypnoCast/{atlasname}';tex.parent.mkdir(parents=True,exist_ok=True);atlas.save(tex,optimize=True)
    game=dest/'src/game';game.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(mir/f'{who}.json',game/f'{rig}Data.json')
    (game/f'{rig}Atlas.json').write_text(json.dumps({'width':2048,'height':2048,'parts':mapping},indent=2)+'\n')
for p in dest.rglob('*'):
 if p.is_file() and p.name!='integration-manifest.json':out['files'][str(p.relative_to(dest))]=hashlib.sha256(p.read_bytes()).hexdigest()
(dest/'integration-manifest.json').write_text(json.dumps(out,indent=2)+'\n')
print(dest)
