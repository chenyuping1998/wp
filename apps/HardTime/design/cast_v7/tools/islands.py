# Detached pieces over the idle (12-17): alpha components (alpha > 0.25 rendered on white vs black) not connected to the
# main body, per frame. A speck that floats free of the figure at any frame is listed with its size and position
# (pieces over 400 px are other whole parts in the box, e.g. the captain's ball, and are skipped).
#   python3 tools/islands.py <who> x0,y0,x1,y1 [--images DIR]
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).parent))
import render as R
args = sys.argv[1:]; IMGS = None
if '--images' in args:
    i = args.index('--images'); IMGS = Path(args[i + 1]); del args[i:i + 2]
who = args[0]; box = tuple(int(v) for v in args[1].split(','))
D = Path(__file__).resolve().parent.parent / who / 'spine'
IMGS = IMGS or D / 'images'
fr = json.load(open(D / 'idle_frames.json')); lst = fr['clips']['idle']; fps = fr['fps']
hits = []
for i, f in enumerate(lst):
    w = np.asarray(R.render_frame(IMGS, f['slots'], 1, box, (255, 255, 255))).astype(float)
    b = np.asarray(R.render_frame(IMGS, f['slots'], 1, box, (0, 0, 0))).astype(float)
    a = 1 - (w - b).mean(-1) / 255
    lab, n = ndi.label(a > 0.25, structure=np.ones((3, 3)))
    if n < 2: continue
    sz = ndi.sum(np.ones_like(a), lab, range(1, n + 1))
    main = 1 + int(np.argmax(sz))
    for k in range(1, n + 1):
        if k == main or sz[k - 1] > 400: continue
        yy, xx = np.nonzero(lab == k)
        hits.append((i / fps, int(sz[k - 1]), int(xx.mean()) + box[0], int(yy.mean()) + box[1]))
print(f'{len(hits)} detached pieces in {len(set(h[0] for h in hits))} of {len(lst)} frames')
for t, s, x, y in sorted(hits, key=lambda h: -h[1])[:15]:
    print(f'  {t:.2f}s {s}px @({x},{y})')
