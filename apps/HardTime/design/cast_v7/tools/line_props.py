#!/usr/bin/env python3
"""The things that fly along the win lines, as small sprites (SPEC #14): the digger's spoon (cut from batch 2's enlarged spoon, the one in his hand)
and the boss's cigarette end (batch 8 prop-butt). Lying level, spoon bowl to the right, ember to the left.
  /Applications/anaconda3/bin/python3 -I design/cast_v7/tools/line_props.py [spoon] [butt=<candidate letter>]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
R = Path(__file__).resolve().parents[1]; ORD = R.parent / 'cast_brief/inmates_1221'; DEST = R.parents[1] / 'static/assets/sprites/hardTimeFx'


def key(p):
    """off the flat magenta: alpha from how magenta a pixel is, the magenta share taken out of the edge colours"""
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32); m = (np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) / 255; al = np.clip(1 - (m - .12) / .6, 0, 1); al[m < .12] = 1
    c = (a - (1 - al)[..., None] * np.array([255, 0, 255.])) / np.maximum(al, .05)[..., None]; c[..., 1] = np.maximum(c[..., 1], np.minimum(c[..., 0], c[..., 2]) * .72)
    lab, n = ndi.label(al > .5); s = ndi.sum(al > .5, lab, range(1, n + 1)); keep = ndi.binary_dilation(lab == 1 + int(np.argmax(s)), iterations=3); al = al * keep; return np.dstack([c.clip(0, 255), al * 255])


def put(a, long, name, rot=0.0, bowl=False, dest=DEST):
    im = Image.fromarray(a.round().astype(np.uint8)).convert('RGBa')
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    al = np.asarray(im)[..., 3] > 12; ys, xs = np.nonzero(al); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); k = long / im.width
    if bowl:      # nothing sticks out of the bowl's round outline (scraps of the hand's ink hung on its tip)
        q = np.asarray(im).astype(np.float32); m = q[..., 3] > 127; r = int(im.height * .3); Y, X = np.mgrid[-r:r + 1, -r:r + 1]; pm = np.pad(m, r + 2); o = ndi.distance_transform_edt(pm); o = ndi.distance_transform_edt(~(o > r)) <= r + 1
        o = o[r + 2:-r - 2, r + 2:-r - 2]; d = ndi.distance_transform_edt(~o); z = np.arange(im.width)[None] > im.width * .74; q *= np.where(z, np.clip(1.5 - d, 0, 1), 1)[..., None]
        im = Image.merge('RGBa', [Image.fromarray(q[..., c].round().astype(np.uint8)) for c in range(4)]); xs = np.nonzero(np.asarray(im)[..., 3] > 12)[1]; im = im.crop((0, 0, xs.max() + 1, im.height)); k = long / im.width
    im = im.resize((long, round(im.height * k)), Image.LANCZOS); o = Image.new('RGBa', (im.width + 4, im.height + 4)); o.paste(im, (2, 2)); o = o.convert('RGBA'); o.save(dest / f'{name}.png', optimize=True); print(name, o.size, 'ratio', round(o.height / o.width, 3))


for a in sys.argv[1:] or ['spoon']:
    if a == 'spoon':
        k = key(ORD / 'batch2/delivery/digger-spoon-b.png'); h, w = k.shape[:2]; yy, xx = np.mgrid[:h, :w]
        # hair-thin scraps of the hand's ink above the bowl, and the grip's shade beside the neck
        from scipy.ndimage import binary_opening
        core = binary_opening(k[..., 3] > 127, iterations=9); near = ndi.binary_dilation(core, iterations=7); k[..., 3] *= near
        ys, xs = np.nonzero(k[..., 3] > 127); c = np.cov(np.stack([xs, ys])); w_, V = np.linalg.eigh(c); d = V[:, 1]; d = d if d[1] > 0 else -d       # along the handle, downwards
        rot = np.degrees(np.arctan2(d[1], d[0])) + 180; put(k, 220, 'throw_spoon', rot, True)
        put(k, 214, 'prop_spoon', rot, True, R / 'digger/poses')      # the same spoon at the size it has in his hand (entrance toss)
        w, h = Image.open(R / 'digger/poses/prop_spoon.png').size; json.dump({'width': w, 'height': h}, open(R / 'digger/poses/prop_spoon.json', 'w'))
    elif a.startswith('butt='): put(key(ORD / f'batch8/delivery/prop-butt-{a[5:]}.png'), 120, 'throw_butt')
