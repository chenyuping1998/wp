"""v26: recolour the few magenta pixels trapped inside the figure (crotch / glove-cuff pockets the costume key cannot
reach: they never touch the background) with the nearest clean colour; alpha unchanged. The sumo cast wears no
pink-violet, so anything with min(r,b) - g > 45 and r > 140 is key residue. Runs on every m_/q_ of the cheer and
pump and on the round-6 redo drawings (--all: every drawing but the rig render r). Prints before/after counts."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = Path(__file__).resolve().parents[1]; FR = D / 'sumo_frames'
def bad(a):
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    return (al > 0) & (np.minimum(r, b) - g > 45) & (r > 140) & (b > 90)
todo = [p for act in ('mg_cheer', 'fg_cheer', 'mg_pump', 'fg_pump') for p in (FR / act).glob('*.png') if p.stem.startswith(('m_', 'q_'))]
for act in ('mg_shiko', 'mg_salt', 'fg_shiko', 'fg_salt'):
    todo += [FR / act / f"{p['mid']}.png" for p in json.load(open(D / f'art_request_1119f/redo_{act}/pairs.json'))['pairs'].values()]
if '--all' in sys.argv:   # also the keys and earlier in-betweens (their residue is alpha 1-10: invisible, cleaned anyway)
    todo = [p for act in ('mg_cheer', 'fg_cheer', 'mg_pump', 'fg_pump', 'mg_shiko', 'fg_shiko', 'mg_salt', 'fg_salt')
            for p in (FR / act).glob('*.png') if p.stem != 'r']
for p in sorted(todo):
    a = np.array(Image.open(p).convert('RGBA')).astype(float)
    m = bad(a); n0 = int(m.sum())
    if n0:
        m = ndi.binary_dilation(m, iterations=1) & (a[..., 3] > 0)
        clean = (a[..., 3] > 200) & ~m
        _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
        a[..., :3] = np.where(m[..., None], a[iy, ix, :3], a[..., :3])
        Image.fromarray(a.round().astype('uint8')).save(p)
    print(p.parent.name, p.stem, n0, '->', int(bad(np.array(Image.open(p).convert('RGBA')).astype(float)).sum()))
