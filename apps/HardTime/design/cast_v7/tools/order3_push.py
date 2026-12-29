#!/usr/bin/env python3
"""Hard Time digger, Codex batch 3 (12-21): the glasses-push arm again, with the spoon at its master size.

Batch 2's three glasses-push candidates all drew the spoon at about half its size (bowl ~40 px tall on the master
canvas against 88 px at rest), so swapping to the push drawing would shrink the spoon mid-motion. This input is
batch 2's (same crop (380, 130, 780, 730) at 2.56x, same hole) with the spoon's BOWL already painted where the hand
holds it upside down: the bowl from batch 2's accepted full spoon (digger-spoon-b, mapped back to the master), turned
~182 deg (handle up into the fist, bowl down and a little to the right, away from the face) and placed so the grip
point sits at the palm of candidate a's hand (531, 308). The handle and the hand stay in the hole.
  /Applications/anaconda3/bin/python3 -I tools/order3_push.py
writes ../cast_brief/inmates_1221/batch3/inputs/digger-glasses-push-input.png, placement.json, _check.jpg"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from b2lib import back, B2
from splitlib import W, H

OUT = B2.parent / 'batch3'
(OUT / 'inputs').mkdir(parents=True, exist_ok=True)
yy, xx = np.mgrid[0:H, 0:W]

# the bowl of the accepted full spoon, cleaned: grey metal only (the brown speck at the neck and the jacket-brown
# fringe are master pixels from round the spoon), the tick at the bowl tip opened away, largest piece
sp, _ = back('digger-spoon-b')
a = sp[..., 3] >= 128
# measured row widths 12-21: the bowl runs y 454-526 (then the neck, 13 px), the speck sits at x 536-542, y 520-530;
# the metal is warm-tinted all over (reflecting the khaki), so no colour test -- an egg-shaped clip only
bowl_zone = (((xx - 520) / 26.5) ** 2 + ((yy - 491) / 37.5) ** 2 <= 1) & (yy <= 526) & (yy >= 457)   # 457: the dark tick at the tip
m = a & bowl_zone
m = ndi.binary_opening(m, structure=np.ones((3, 3)), iterations=1)
lab, k = ndi.label(m)
m = lab == (1 + int(np.argmax(ndi.sum(m, lab, range(1, k + 1)))))
m = ndi.binary_fill_holes(m)
bowl = np.zeros_like(sp); bowl[m] = sp[m]; bowl[m, 3] = 255

# rest axis: bowl centre (521, 497) -> handle end (563, 661); new: handle up, bowl hanging below the grip
B0, E0 = np.array([521.0, 497.0]), np.array([563.0, 661.0])
ang0 = math.atan2(*(B0 - E0)[::-1])            # handle end -> bowl
d1 = np.array([0.2, 0.98]); d1 /= np.linalg.norm(d1)
ang1 = math.atan2(d1[1], d1[0])
rot = ang1 - ang0
GRIP = np.array([531.0, 308.0])                 # palm of batch-2 candidate a
L_GB = 92.0                                     # grip -> bowl centre along the handle (handle end ~70 px above)
B1 = GRIP + d1 * L_GB
c, s = math.cos(rot), math.sin(rot)
# inverse map: output (x, y) -> source = R^-1 (p - B1) + B0
px, py = xx - B1[0], yy - B1[1]
sx = c * px + s * py + B0[0]
sy = -s * px + c * py + B0[1]
moved = np.stack([ndi.map_coordinates(bowl[..., k].astype(np.float32), [sy, sx], order=1, mode='constant')
                  for k in range(4)], -1)
moved = np.clip(moved, 0, 255).round().astype(np.uint8)
print('rotation deg', round(math.degrees(rot), 1), 'bowl centre', B1.round(1).tolist())

# batch-2 input, same placement
rec = json.load(open(B2 / 'placement.json'))['digger-glasses-push-input.png']
x0, y0, x1, y1 = rec['panels'][0]['crop']; sc = rec['panels'][0]['scale']
inp = np.array(Image.open(B2 / 'inputs' / 'digger-glasses-push-input.png').convert('RGB'))
cw, ch = inp.shape[1], inp.shape[0]
crop = moved[y0:y1, x0:x1]
big = np.stack([np.asarray(Image.fromarray(crop[..., k]).resize((cw, ch), Image.LANCZOS)) for k in range(4)], -1).astype(np.float32)
al = big[..., 3:4] / 255
out = inp.astype(np.float32) * (1 - al) + big[..., :3] * al
out = np.clip(out, 0, 255).round().astype(np.uint8)
# the hole now has to reach round the bowl's top (the handle leaves it upward): keep green above the bowl, and the
# bowl itself fixed; check that the bowl lies inside the old hole (it must, or the master would show through)
green_old = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
bowl_c = big[..., 3] > 127
print('bowl px', int(bowl_c.sum()), 'outside old hole', int((bowl_c & ~green_old).sum()))
Image.fromarray(out).save(OUT / 'inputs' / 'digger-glasses-push-input.png')
rec2 = dict(rec); rec2['note'] = (rec['note'] + f'; batch 3: spoon bowl at master size, rotated {math.degrees(rot):.1f} deg, '
                                   f'centre {B1.round(1).tolist()} (from digger-spoon-b)')
rec2['green_px'] = int(((out[..., 1] > 200) & (out[..., 0] < 80) & (out[..., 2] < 80)).sum())
json.dump({'digger-glasses-push-input.png': rec2}, open(OUT / 'placement.json', 'w'), indent=1)
chk = Image.fromarray(out).resize((cw // 2, ch // 2), Image.LANCZOS)
chk.save(OUT / '_check.jpg', quality=88)
