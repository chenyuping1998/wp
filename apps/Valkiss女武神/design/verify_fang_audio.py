from pathlib import Path
import json,math,hashlib
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parent;APP=ROOT.parent
manifest=json.loads((ROOT/'source/fang_delivery/audio/manifest.json').read_text());rows=[];errors=[]
for item in manifest:
 p=APP/'static/assets/audio/fang'/item['file']
 with sf.SoundFile(p) as stream:
  sr=stream.samplerate;blocks=list(stream.blocks(blocksize=4096,always_2d=True));a=np.concatenate(blocks)
 tp=20*math.log10(max(float(np.abs(resample_poly(a,4,1,axis=0)).max()),1e-10))
 seam=float(np.abs(a[0]-a[-1]).max());tail=float(np.abs(a[-min(len(a),round(.05*sr)):]).max())
 if sr!=44100 or tp>-1:errors.append(f'{p.name}: sample rate / peak {sr} {tp}')
 if item['loop'] and seam>.003:errors.append(f'{p.name}: loop seam {seam}')
 if not item['loop'] and tail>.008:errors.append(f'{p.name}: tail {tail}')
 loud=pyln.Meter(sr).integrated_loudness(a) if item.get('bgm') else None
 if loud is not None and abs(loud+20)>1:errors.append(f'{p.name}: BGM LUFS {loud}')
 if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:errors.append(f'{p.name}: manifest hash mismatch')
 if not (APP/item['source_file']).exists():errors.append(f'{p.name}: source missing')
 rows.append(dict(file=p.name,duration=len(a)/sr,true_peak=tp,seam=seam,lufs=loud))
total=sum(p.stat().st_size for p in (APP/'static/assets/audio').rglob('*') if p.is_file())
if total>10*1024*1024:errors.append(f'combined runtime audio budget {total}')
report=dict(passed=not errors,files=len(rows),total_runtime_bytes=total,errors=errors,rows=rows)
(ROOT/'source/fang_delivery/audio/verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:report[k] for k in ['passed','files','total_runtime_bytes','errors']},indent=2));raise SystemExit(bool(errors))
