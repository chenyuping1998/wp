"""Round 6 part B: redraw the round-4 doubling in-betweens that came back lopsided (the new drawing nearly a copy of
one neighbour on a big step, so that step still jumps). Measured by silhouette distance: t = d(q,a)/(d(q,a)+d(q,b)),
redone when t < .25 or t > .75 and the step a->b is large (1 - IoU > .08). Same input sheets as round 4.
Writes redo_<action>/<name>-input.png + .txt + pairs.json (mid = the same q_ name, replaced in sumo_frames)."""
import json, shutil
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
R4 = HERE.parent / 'art_request_1119d'
FR = HERE.parent / 'sumo_frames'
def m(p): return np.array(Image.open(p).getchannel('A').resize((375, 288))) > 128
def iou(a, b): return (a & b).sum() / (a | b).sum()
n = 0
for act in ['mg_shiko', 'mg_salt', 'fg_shiko', 'fg_salt']:
    src = json.load(open(R4 / f'dbl_{act}' / 'pairs.json')); keep = {}
    for name, p in src['pairs'].items():
        A, B, Q = (m(FR / act / f'{p[k]}.png') for k in ('a', 'b', 'mid'))
        da, db = 1 - iou(Q, A), 1 - iou(Q, B); t = da / (da + db)
        if not ((t < .25 or t > .75) and 1 - iou(A, B) > .08): continue
        keep[name] = p; out = HERE / f'redo_{act}'; out.mkdir(exist_ok=True)
        shutil.copy(R4 / f'dbl_{act}' / f'{name}-input.png', out / f'{name}-input.png')
        side = ('LEFT' if p['layout'] == 'cols' else 'TOP') if t < .5 else ('RIGHT' if p['layout'] == 'cols' else 'BOTTOM')
        text = (R4 / f'dbl_{act}' / f'{name}.txt').read_text(encoding='utf-8').rstrip()
        text += (f"\n\nIMPORTANT: an earlier attempt came back almost identical to the {side} drawing, so the motion still "
                 "jumps. The new figure must sit visibly between the two: every part that moves (legs, knees, gloves, elbows, "
                 "head, belly) placed at the MIDPOINT of its travel from one drawing to the other, clearly different from both.\n")
        (out / f'{name}.txt').write_text(text, encoding='utf-8'); n += 1
        print(act, p['mid'], 't=%.2f' % t, 'close to', side)
    if keep: json.dump({'frames': src['frames'], 'pairs': keep}, open(HERE / f'redo_{act}' / 'pairs.json', 'w'), indent=1)
print(n, 'redo sheets')
