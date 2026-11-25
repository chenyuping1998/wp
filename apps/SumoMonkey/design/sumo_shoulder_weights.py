"""Build shoulder-only skin weights from the approved, unchanged source layers."""
from pathlib import Path
import hashlib, json
import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
cv2.setNumThreads(1)
for cast in ['mg', 'fg']:
    base = APP / 'design/sumo_cast' / cast
    layers = base / 'layers'
    joints = json.loads((layers / 'joints.json').read_text())
    cfg = json.loads((layers / 'shoulder.weights.json').read_text())
    crops = json.loads((base / 'crops.json').read_text())
    x0, y0, x1, y1 = crops['arm_front_upper']
    xs = np.linspace(x0, x1, int(np.ceil((x1-x0)/cfg['grid']))+1)
    ys = np.linspace(y0, y1, int(np.ceil((y1-y0)/cfg['grid']))+1)
    nx, ny = len(xs), len(ys)
    # Spine's hull vertices come first, in perimeter order.
    ring = ([(x,0) for x in range(nx)] + [(nx-1,y) for y in range(1,ny)]
            + [(x,ny-1) for x in range(nx-2,-1,-1)] + [(0,y) for y in range(ny-2,0,-1)])
    cells = ring + [(x,y) for y in range(1,ny-1) for x in range(1,nx-1)]
    index = {p:i for i,p in enumerate(cells)}
    points = np.array([[xs[x],ys[y]] for x,y in cells])
    s = np.array([joints['shoulderF']['x'],joints['shoulderF']['y']])
    e = np.array([joints['elbowF']['x'],joints['elbowF']['y']])
    axis = (e-s)/np.linalg.norm(e-s)
    t = (points-s) @ axis
    w = np.clip((t-cfg['start'])/(cfg['end']-cfg['start']),0,1)
    w = w*w*(3-2*w)
    torso = np.array(Image.open(layers/'torso.png').convert('RGBA'))[:,:,3].astype(np.float32)/255
    coverage = cv2.GaussianBlur(torso,(0,0),cfg['coverageBlur'])
    xy = np.round(points).astype(int)
    body = coverage[np.clip(xy[:,1],0,torso.shape[0]-1),np.clip(xy[:,0],0,torso.shape[1]-1)]
    w = 1-(1-w)*body*cfg['strength']
    triangles=[]
    for y in range(ny-1):
        for x in range(nx-1):
            a,b,c,d=[index[p] for p in [(x,y),(x+1,y),(x,y+1),(x+1,y+1)]]
            triangles += [a,b,c,b,d,c]
    spec={'name':'arm_front_upper','torso':'torso','points':points.round(6).tolist(),
          'ownWeights':w.round(8).tolist(),'triangles':triangles,'hull':len(ring),'config':cfg,
          'sourceHashes':{n:hashlib.sha256((layers/n).read_bytes()).hexdigest()
                          for n in ['arm_front_upper.png','torso.png','joints.json','shoulder.weights.json']}}
    (base/'shoulder-mesh-spec.json').write_text(json.dumps(spec,separators=(',',':')))
    print(cast, len(points),'shoulder vertices')
