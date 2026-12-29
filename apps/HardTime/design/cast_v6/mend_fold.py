"""12-25: a place on the boss that nothing ever uncovered, until the tucked hand slid out from behind the arm that comes down after the flick (flick.py): behind the
fingers, between jacket and sleeve, a scrap of towel and a bit of skin -> the sleeve going on into the shade. Colour only: same alpha, same mesh, same weights, and only
where the hand lies over it, so the resting figure is the same picture.
Once, before flick.py:   /Applications/anaconda3/bin/python3 design/cast_v6/mend_fold.py"""
import json
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent; SRC, OUT = D / 'src/prisoner', D / 'out/prisoner'; CROP = {l['name']: l['crop'] for l in json.loads((OUT / 'rig.base.json').read_text())['cast']['layers']}


def first(name):
    """the picture as it was before this file"""
    k = SRC / f'{name}.fold.png'
    if not k.exists(): k.write_bytes((SRC / f'{name}.png').read_bytes())
    return np.asarray(Image.open(k).convert('RGBA')).copy()


def poly(*p):
    m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon(p, fill=255); return np.asarray(m) > 0


def save(name, A):
    Image.fromarray(A).save(SRC / f'{name}.png', optimize=True); x, y, w, h = CROP[name]; old, new = first(name)[y:y + h, x:x + w], A[y:y + h, x:x + w]; was = np.asarray(Image.open(OUT / f'{name}.png').convert('RGBA'))
    assert (old[..., 3] == new[..., 3]).all() and (was[..., 3] == new[..., 3]).all(), 'the shipped picture is not this crop'; Image.fromarray(new).save(OUT / f'{name}.png', optimize=True); print(name, 'px changed', int((np.abs(new.astype(int) - old).max(-1) > 0).sum()))


over, hand = (np.asarray(Image.open(SRC / f'{n}.png').convert('RGBA'))[..., 3] for n in ('fore_over', 'fore_under')); H, W = over.shape

A = first('towel'); S = np.asarray(Image.open(SRC / 'arms_upper.png').convert('RGBA')).astype(np.float32); m = poly((665, 547), (684, 543), (684, 606), (673, 606), (668, 585)) & (A[..., 3] > 250) & (cv2.dilate(np.maximum(over, hand), np.ones((5, 5))) > 8) & (A[..., 0] > 95); y, x = np.nonzero(m)      # not the ink and the dark cloth round it; y, x = np.nonzero(m)
edge = np.array([np.nonzero(S[r, 640:, 3] > 250)[0].min() + 640 for r in range(H) if 540 < r < 612]); e = edge[y - 541]; far = np.maximum(e - x, 0); col = S[y, np.minimum(e + 2 + far, W - 1), :3] * np.clip(.86 - far * .035, .42, 1)[:, None]
t = np.clip((y - 549) / 6, 0, 1)[:, None]; dark = np.array([62, 54, 43]); A[y, x, :3] = (dark * (1 - t) + col * t).round(); save('towel', A)
