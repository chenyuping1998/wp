# Half-transparent patches (ghosts) over the idle: pixels with total alpha 0.08-0.85 that survive a 2x2 opening, so a
# 1 px anti-aliased outline drops out and a soft wedge 2+ px thick stays (12-17; the first version also required solid
# all round and could not see a wedge on the outline). The master's own count over the same box is the baseline.
#   python3 tools/semi_probe.py <who> x0,y0,x1,y1 [top] [--k 2|3] [--images DIR]   (DIR: another revision's full-canvas images)
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).parent))
import render as R
args = sys.argv[1:]
K = 2; IMGS = None
if '--k' in args:
    i = args.index('--k'); K = int(args[i + 1]); del args[i:i + 2]
if '--images' in args:
    i = args.index('--images'); IMGS = Path(args[i + 1]); del args[i:i + 2]
who = args[0]; box = tuple(int(v) for v in args[1].split(',')); top = int(args[2]) if len(args) > 2 else 8
C = Path(__file__).resolve().parent.parent / who
D = C / 'spine'
IMGS = IMGS or D / 'images'
fr = json.load(open(D / 'idle_frames.json')); lst = fr['clips']['idle']; fps = fr['fps']


def patches(a):
    semi = ndi.binary_opening((a > 0.08) & (a < 0.85), structure=np.ones((K, K)))
    lab, n = ndi.label(semi, structure=np.ones((3, 3)))
    out = []
    for k in range(1, n + 1):
        yy, xx = np.nonzero(lab == k)
        out.append((len(yy), int(xx.mean()) + box[0], int(yy.mean()) + box[1]))
    return sorted(out, reverse=True)


def alpha(sl):
    w = np.asarray(R.render_frame(IMGS, sl, 1, box, (255, 255, 255))).astype(float)
    b = np.asarray(R.render_frame(IMGS, sl, 1, box, (0, 0, 0))).astype(float)
    return 1 - (w - b).mean(-1) / 255


M = np.asarray(Image.open(C / 'approved' / 'full.png'))[..., 3].astype(float) / 255
base = patches(M[box[1]:box[3], box[0]:box[2]])
print(f'master: total {sum(p[0] for p in base)} ' + ' '.join(f'{n}px@({x},{y})' for n, x, y in base[:6]))
res = []
for i, f in enumerate(lst):
    p = patches(alpha(f['slots']))
    res.append((sum(q[0] for q in p), i / fps, p))
print(f'frames: max total {max(r[0] for r in res)}, median {int(np.median([r[0] for r in res]))}')
for s, t, p in sorted(res, key=lambda r: -r[0])[:top]:
    print(f'{t:.2f}s total {s}: ' + ' '.join(f'{n}px@({x},{y})' for n, x, y in p[:6]))
