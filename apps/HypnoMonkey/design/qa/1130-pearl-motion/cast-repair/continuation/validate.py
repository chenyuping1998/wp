#!/usr/bin/env python3
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent;manifest=json.loads((R/'verified/manifest.json').read_text());result={}
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in manifest['sources'].items()),'Production source changed'
for who in ['mg','fg']:
 for sub in ['','sequence-win_big_loop/','sequence-win_big_end/']:
  base=R/f'verified/checks/{who}'/sub
  assert (base/f'before/{who}_limb.json').read_bytes()==(base/f'after/{who}_limb.json').read_bytes()
 root=R/f'verified/evidence/{who}/native-wrists';folders=[p for p in root.iterdir() if p.is_dir()]
 result[who]={'native_motion_count':len(folders),'native_frame_count':sum(len(list(p.glob('f*.png'))) for p in folders),'changed_png':manifest['changed'][who]}
 data=R/f'verified/mirror/{who}/{who}.json';target=R/f'integration-candidate/src/game/{"hypnoCast" if who=="mg" else "hypnoAssistant"}Data.json'
 assert data.read_bytes()==target.read_bytes()
for name in ['current-atlas-audit.json','integration-audit.json']:
 audit=json.loads((R/name).read_text());assert all(not x['visible_mismatch'] for x in audit.values())
result['production_sources_unchanged']=True
result['status']='NEEDS_ART'
(R/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
