#!/usr/bin/env python3
"""Read-only runtime/source coherence audit; report always inside ownership."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--app',type=Path,default=HERE.parents[4]);ap.add_argument('--out',type=Path,default=HERE/'current-atlas-audit.json');a=ap.parse_args();app=a.app.resolve();out=a.out.resolve()
if not out.is_relative_to(HERE.parent):ap.error('report must stay inside cast-repair')
report={}
for c,base,png in [('mg','hypnoCast','mg-atlas.png'),('fg','hypnoAssistant','fg-atlas.png')]:
 atlaspath=app/f'src/game/{base}Atlas.json';texpath=app/f'static/assets/sprites/hypnoCast/{png}'
 at=json.loads(atlaspath.read_text());tex=Image.open(texpath).convert('RGBA');bad=[];layers={}
 for name,p in at['parts'].items():
  path=app/f'design/cast_{c}/layers/{name}.png';layers[name]=hashlib.sha256(path.read_bytes()).hexdigest()
  im=Image.open(path).convert('RGBA');t=np.array(tex.crop((p['x'],p['y'],p['x']+p['width'],p['y']+p['height']))).astype(float);s=np.array(im.crop((p['cropX'],p['cropY'],p['cropX']+p['width'],p['cropY']+p['height']))).astype(float)
  diff=np.abs(t[...,:3]*t[...,3:4]/255-s[...,:3]*s[...,3:4]/255);ad=np.abs(t[...,3]-s[...,3]);sig=(diff.max(2)>1)|(ad>1)
  if sig.any():bad.append({'part':name,'pixels':int(sig.sum()),'alphaMax':float(ad.max()),'premulRGBMax':float(diff.max())})
 report[c]={'parts':len(at['parts']),'visible_mismatch':bad,'tolerance':'1/255 premultiplied RGB or alpha, hidden RGB ignored','atlasSha256':hashlib.sha256(texpath.read_bytes()).hexdigest(),'sourceHashes':layers}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:{'parts':v['parts'],'visible_mismatch':v['visible_mismatch']} for k,v in report.items()},indent=2))
