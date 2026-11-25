"""Check the actual weighted-shoulder bake, including every clip and transition."""
from pathlib import Path
from PIL import Image
import copy, hashlib, json, sys
import numpy as np

APP=Path(__file__).resolve().parents[1]

def check(cast, data):
    base=APP/'design/sumo_cast'/cast
    spec=json.loads((base/'shoulder-mesh-spec.json').read_text())
    for name,digest in spec['sourceHashes'].items():
        assert hashlib.sha256((base/'layers'/name).read_bytes()).hexdigest()==digest,f'{cast}: stale mesh source {name}'
    crops=json.loads((base/'crops.json').read_text())
    name=spec['name'];tri=np.array(spec['triangles']).reshape(-1,3)
    points=np.array(spec['points']);local=points-np.array(crops[name][:2])
    alpha=np.array(Image.open(base/'layers'/f'{name}.png'))[:,:,3]
    centers=np.round(points[tri].mean(axis=1)).astype(int)
    ink=alpha[centers[:,1],centers[:,0]]>127
    index=data['names'].index(name);mins=[];maxs=[];poses=[]
    distal=np.array(spec['ownWeights'])>.999999
    def area(v):
        a=v[tri[:,1]]-v[tri[:,0]];b=v[tri[:,2]]-v[tri[:,0]]
        return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    def inspect(actual,rigid,where):
        assert np.isfinite(actual).all(),f'{cast} {where}: nonfinite vertices'
        ratios=area(actual)[ink]/area(rigid)[ink]
        assert ratios.min()>.35,f'{cast} {where}: folded/compressed shoulder ({ratios.min():.3f})'
        assert ratios.max()<1.8,f'{cast} {where}: stretched shoulder ({ratios.max():.3f})'
        # Affine coefficients are rounded to 4 decimals, then multiplied by
        # crop coordinates. Account for that known bake quantization bound.
        tolerance=float(np.max(np.abs(local).sum(axis=1)))*.00005*np.sqrt(2)+.001
        assert np.max(np.linalg.norm(actual[distal]-rigid[distal],axis=1))<tolerance,f'{cast} {where}: distal arm moved'
        mins.append(float(ratios.min()));maxs.append(float(ratios.max()))
    for clip,c in data['clips'].items():
        assert len(c['frames'])==len(c['meshFrames'][name]),f'{cast} {clip}: mesh frame count'
        for f,frame in enumerate(c['frames']):
            a,b,cc,d,x,y=frame[index]
            rigid=local@np.array([[a,b],[cc,d]])+[x,y]
            actual=np.array(c['meshFrames'][name][f]).reshape(-1,2)
            inspect(actual,rigid,f'{clip}@{f}')
            if f in [0,len(c['frames'])//2,len(c['frames'])-1]:poses.append((actual,rigid,clip,f))
    # Keep the legacy convex-pose guard as well as the native transition samples.
    for v,a,n,f in poses:
        for w,b,m,g in poses:
            for blend in [.25,.5,.75]:inspect(v+(w-v)*blend,a+(b-a)*blend,f'{n}@{f}->{m}@{g}/{blend}')
    return {'cast':cast,'min_area_ratio':min(mins),'max_area_ratio':max(maxs),'poses_and_blends':len(mins),'distal_motion':'unchanged'}

results=[]
for cast in ['mg','fg']:
    data=json.loads((APP/f'src/game/sumoMotion_{cast}.json').read_text())
    result=check(cast,data);results.append(result);print(json.dumps(result))
    if '--runtime' in sys.argv:
        directory=Path(sys.argv[sys.argv.index('--runtime')+1])
        for kind in ['native','sequences']:
            evaluated=json.loads((directory/f'{cast}-{kind}.json').read_text())
            runtime_result=check(cast,evaluated);runtime_result['kind']=kind
            results.append(runtime_result);print(json.dumps(runtime_result))
    if '--prove-guard' in sys.argv:
        broken=copy.deepcopy(data)
        spec=json.loads((APP/f'design/sumo_cast/{cast}/shoulder-mesh-spec.json').read_text())
        points=np.array(spec['points']);tri=np.array(spec['triangles']).reshape(-1,3)
        alpha=np.array(Image.open(APP/f'design/sumo_cast/{cast}/layers/arm_front_upper.png'))[:,:,3]
        centers=np.round(points[tri].mean(axis=1)).astype(int)
        ink_triangle=tri[np.flatnonzero(alpha[centers[:,1],centers[:,0]]>127)[0]]
        broken['clips']['punch']['meshFrames']['arm_front_upper'][0][int(ink_triangle[0])*2]+=10000
        try:check(cast,broken)
        except AssertionError:print(cast,'known broken mesh correctly rejected')
        else:raise AssertionError('guard accepted an injected broken mesh')
if '--report' in sys.argv:
    path=Path(sys.argv[sys.argv.index('--report')+1]);path.write_text(json.dumps(results,indent=2)+'\n')
