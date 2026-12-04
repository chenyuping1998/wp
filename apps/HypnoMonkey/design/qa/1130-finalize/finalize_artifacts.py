"""Render current real-rig previews and compare the published art at matching times."""
from pathlib import Path
import sys,json,subprocess,hashlib,shutil,math
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage

APP=Path(__file__).resolve().parents[3]
ROOT=Path('/Users/stone/stake-engine');REVIEW=ROOT/'qc-hub/claude-review'
sys.path.insert(0,str(REVIEW))
from evidence import Textures,attachment_sizes,visible_bounds,render,digest
D=Path(__file__).resolve().parent;CAST=APP/'design/cast_mg'
state=json.loads((REVIEW/'pipeline-state.json').read_text())['games']['hypno-monkey']
assert state['status']=='reviewed',state
report=Path(state['report']);pack=json.loads((report/'report.json').read_text())
g=next(g for g in pack['manifest']['groups'] if g['character_id']=='mg')
inputs=next(p.parent for p in (report/'inputs').glob('*/poses.json') if p.parent.name.startswith('mg-'))
dump=json.loads((inputs/'poses.json').read_text());data=json.loads((APP/'src/game/hypnoCastData.json').read_text())
tex=Textures(data,APP/'src/game/hypnoCastAtlas.json',APP/'static/assets/sprites/hypnoCast/mg-atlas.png');sizes=attachment_sizes(data)
oldroot=D/'before';olddata=json.loads((oldroot/'published-rig.json').read_text())
oldposes=D/'published-poses.json'
subprocess.run(['/usr/local/bin/node',str(REVIEW/'pose_dump.mjs'),str(oldroot/'published-rig.json'),str(oldposes),str(inputs/'options.json')],check=True)
old=json.loads(oldposes.read_text())
oldtex=Textures(olddata,oldroot/'src/game/hypnoCastAtlas.json',oldroot/'static/assets/sprites/hypnoCast/mg-atlas.png')
boxes=[visible_bounds(dump,tex,sizes),visible_bounds(old,oldtex,sizes)]
box=[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
scale=min(600/(box[2]-box[0]),800/(box[3]-box[1]),1)
framesdir=D/'preview-frames';framesdir.mkdir(exist_ok=True)
for v in ['published','current']:(D/'silhouette'/v).mkdir(parents=True,exist_ok=True)
sequence=[];matrix_frames=[];index=0
for ci,(clip,frames) in enumerate(dump['clips'].items()):
 assert len(frames)==len(old['clips'][clip]),clip
 print('Preview',clip,flush=True)
 for i in range(0,len(frames),2):
  f=frames[i];im=render(f,tex,sizes,box,scale)
  bg=Image.new('RGBA',im.size,'#ece2cc');bg.alpha_composite(im)
  labelled=bg.convert('RGB');ImageDraw.Draw(labelled).text((12,12),f'{clip}  {f["t"]:.3f}s  {f["phase"]}',fill='#211829')
  labelled.save(framesdir/f'f{index:05}.png');sequence.append({'index':index,'clip':clip,'frame':i,'time':f['t'],'phase':f['phase']})
  slots=[]
  for slot in f['slots']:
   if slot[4]<.001:continue
   _,name,path,corners,*_=slot;pts=np.array(corners).reshape(4,2);ul,ur,bl=pts[1],pts[2],pts[0];w,h=sizes[path]
   slots.append([path,[(ur[0]-ul[0])*scale/w,-(ur[1]-ul[1])*scale/w,(bl[0]-ul[0])*scale/h,-(bl[1]-ul[1])*scale/h,(ul[0]-box[0])*scale+16,(-ul[1]-box[1])*scale+16]])
  matrix_frames.append({'label':clip,'t':f['t'],'phase':f['phase'],'slots':slots});index+=1
  # 15 fps, plus all attachment switch edges, compares every changed silhouette interval.
  swap=i and {s[0]:s[1] for s in frames[i]['slots']}!={s[0]:s[1] for s in frames[i-1]['slots']}
  if i%4==0 or swap:
   name=f'f{ci:02}_{i:04}.png';bg.convert('RGB').save(D/'silhouette/current'/name)
   oi=render(old['clips'][clip][i],oldtex,sizes,box,scale);ob=Image.new('RGBA',oi.size,'#ece2cc');ob.alpha_composite(oi);ob.convert('RGB').save(D/'silhouette/published'/name)
gif=D/'mg-final.gif'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','30','-i',str(framesdir/'f%05d.png'),'-filter_complex_threads','1','-filter_complex','split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3','-threads','1',str(gif)],check=True)
shutil.copy2(gif,CAST/'qa/final-preview.gif');shutil.copy2(gif,CAST/'cast_mg_spine/預覽.gif')
(CAST/'qa/motion-frames.json').write_text(json.dumps({'source':'actual Spine 4.3 runtime / proper entry-exit routes','width':math.ceil((box[2]-box[0])*scale)+32,'height':math.ceil((box[3]-box[1])*scale)+32,'fps':30,'frames':matrix_frames,'sequence':sequence,'poses':str(inputs/'poses.json')},indent=2)+'\n')
layers={p.name:digest(p) for p in sorted((CAST/'layers').glob('*.png'))}
seal={'date':'2026-11-30','layers':layers,'gifSha256':digest(gif),'spineSha256':digest(CAST/'cast_mg_spine/cast_mg.json'),'matricesSha256':digest(CAST/'qa/motion-frames.json'),'report':str(report),'frame_count':index,'box':box,'scale':scale}
(CAST/'qa/preview-source-manifest.json').write_text(json.dumps(seal,indent=2)+'\n')
manifest=json.loads((CAST/'runtime-manifest.json').read_text());atlas=Image.open(APP/'static/assets/sprites/hypnoCast/mg-atlas.png').convert('RGBA');components={}
for p in sorted((CAST/'layers').glob('*.png')):
 assert digest(p)==digest(CAST/'cast_mg_spine/images'/p.name)==manifest['crops'][p.stem]['sourceSha256'],p.name
 source=Image.open(p).convert('RGBA');part=manifest['crops'][p.stem]
 a=np.array(source.crop((part['cropX'],part['cropY'],part['cropX']+part['width'],part['cropY']+part['height'])))
 b=np.array(atlas.crop((part['x'],part['y'],part['x']+part['width'],part['y']+part['height'])))
 assert np.array_equal(a[...,3],b[...,3]) and np.array_equal(a[a[...,3]>0],b[a[...,3]>0]),p.name
 labels,count=ndimage.label(np.array(source)[...,3]>=128,np.ones((3,3)));components[p.name]=[int(v) for v in np.bincount(labels.ravel())[1:]]
 assert count==1,(p.name,components[p.name])
assert digest(CAST/'assembled.png')==digest(CAST/'master.png')
assert digest(CAST/'cast_mg_spine/cast_mg.json')==digest(APP/'src/game/hypnoCastData.json')
(D/'source-coherence.json').write_text(json.dumps({'passed':True,'layers':32,'components':components,'preview':seal},indent=2)+'\n')
print('PASS: source, Spine images, atlas visible pixels, masters and current preview are synchronized;',index,'frames',flush=True)
