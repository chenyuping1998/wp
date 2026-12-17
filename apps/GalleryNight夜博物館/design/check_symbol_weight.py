"""Validate the delivered flat-ink cards by layer coverage/contrast, not the
retired Alchemy style-frame's whole-card brightness (90..115 / 185 median).
The new briefs deliberately use dark wood/stone and warm flat gold.
"""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];manifest=json.loads((ROOT/'src/game/artBriefSymbols.json').read_text());folder=ROOT/'static/assets/artBriefSymbols';problems=[];data={}
def image(file):return np.asarray(Image.open(folder/file).convert('RGBA')).astype(float)
for name,rig in manifest['rigs'].items():
 plate=image(rig['plate']);subject=Image.new('RGBA',(512,512))
 for part in rig['parts']:
  if part['motion']!='eyes':subject=Image.alpha_composite(subject,Image.open(folder/part['file']).convert('RGBA'))
 actor=np.asarray(subject).astype(float);mask=actor[:,:,3]>128
 check=lambda ok,msg: problems.append(name+': '+msg) if not ok else None
 check(mask.any(),'empty subject layer');check(plate.shape==(512,512,4),'wrong card dimensions')
 delta=np.abs((actor[:,:,:3]-plate[:,:,:3])@[.2126,.7152,.0722]);contrast=float(delta[mask].mean());coverage=float(mask.mean())
 check(contrast>=15,'subject merges into its plate');check(np.isfinite(actor).all(),'invalid pixels')
 if rig['kind']=='high':check(coverage>=.18,'portrait too small to read')
 if rig['kind']=='low':check(.015<=coverage<=.22,'glyph must remain simpler/smaller than portraits')
 if rig['frame']:
  frame=image(rig['frame']);check((frame[:,:,3]>128).mean()>.01,'missing fixed painted border');check(bool(rig['polygon']),'actor is not masked inside border')
 # Recompose the actual painted stack in premultiplied alpha.
 composite=Image.open(folder/rig['plate']).convert('RGBA')
 for p in rig['parts']:
  if p['motion']=='eyes':continue
  part=Image.open(folder/p['file']).convert('RGBA')
  if rig['mask']:
   a=np.asarray(part).copy();m=np.asarray(Image.open(folder/rig['mask']).convert('RGBA'))[:,:,3];a[:,:,3]=(a[:,:,3].astype(float)*m/255).astype('uint8');part=Image.fromarray(a)
  composite=Image.alpha_composite(composite,part)
 if rig['frame']:composite=Image.alpha_composite(composite,Image.open(folder/rig['frame']).convert('RGBA'))
 a=np.asarray(composite).astype(float);y=a[:,:,:3]@[.2126,.7152,.0722];paint=a[:,:,3]>128;data[name]=float(y[paint].mean())
 if rig['kind']=='scatter':check(.20<float(paint.mean())<.95,'scatter must retain a separate badge silhouette')
 print(name,'subject contrast',round(contrast,1),'coverage',round(coverage,3),'card luminance',round(data[name],1))
for i in range(1,5):
 if data[f'w_h{i}']<data[f'h{i}']+18:problems.append(f'w_h{i}: gold WILD does not separate from its portrait')
if len(manifest['rigs'])!=13:problems.append('expected all 13 delivered symbol rigs')
for problem in problems:print('FAIL',problem)
print('OK: readable subject layers, fixed borders and distinct gold WILD variants' if not problems else f'{len(problems)} failures')
sys.exit(bool(problems))
