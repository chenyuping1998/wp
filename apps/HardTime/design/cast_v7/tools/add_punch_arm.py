#!/usr/bin/env python3
"""Hard Time bruiser: the lead arm painted as ONE drawing for the punch, twice: straight (Codex batch 4 candidate c, Stone 12-22
加畫伸直手臂) and half extended (batch 5, Stone 12-22: the step between the guard and the straight arm, both ways).
Runs after the kit (it rewrites bruiser/spine/bruiser.json, so this is a step of the rebuild, tools/build_bruiser.sh):
  /Applications/anaconda3/bin/python3 -I tools/add_punch_arm.py
- spine/images/<slot>.png: the delivery's hole content, colour-matched to the master, keyed, on a 1024x1536 canvas shifted by
  `shift` (the fist lies past x 1024), its shoulder end carried 14 px under the vest.
- slots arm_front_punch / arm_front_half on `chest`, right after arm_front_upper (behind the torso like the arm they replace).
- punch: guard pieces .. HALF_IN half .. SWAP_IN straight .. SWAP_OUT half .. HALF_OUT guard pieces. A painted arm is never bent:
  no joint to break. The kit's pieces are only seen at 108 deg of bend and more (painted at 127): the fist's way back is
  re-timed (RESUME) so the first frame after the swap is already bent that far."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import fills as FL
from b2lib import despill

HERE = Path(__file__).resolve().parent.parent; B = HERE / 'bruiser'
ORD = HERE.parent / 'cast_brief/inmates_1221'
# slot: batch folder, item, picked candidate, shift (layer px = frame px - shift in x), box (y0, y1, x0, x1) on the delivery with
# the master's own fist, wraps and forearm for the colour level
ARMS = {'arm_front_punch': ('batch4', 'bruiser-punch-arm', 'c', 250, (430, 700, 970, 1460)),
        'arm_front_half': ('batch5', 'bruiser-half-arm', os.environ.get('HALF', 'c'), 150, (300, 700, 930, 1300))}
HALF_IN, SWAP_IN, SWAP_OUT, HALF_OUT = 0.308, 0.342, 0.692, 0.742    # s; 60 fps frames 19-20 | 21-41 | 42-44 (33 ms out: seen at Turbo 2x too)
RESUME = float(os.environ.get('RESUME', 0.765))                      # the kit's own time whose fist pose follows the last swap
PIECES = ('arm_front_upper', 'arm_front_lower', 'fist_front')
W, H = 1024, 1536
rgb = lambda p: np.asarray(Image.open(p).convert('RGB'))
isbg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110)
wj = json.load(open(B / 'joints.json'))['waist']                     # chest origin; chest points straight up (world 90 deg)


def painted_arm(slot):
    """write spine/images/<slot>.png, return its attachment on `chest`"""
    batch, item, cand, SHIFT, (by0, by1, bx0, bx1) = ARMS[slot]; D = ORD / batch
    P = json.load(open(D / 'pose.json')); X0, Y0 = P['crop'][:2]; SC = P['scale']
    inp, dl, gd = rgb(D / f'inputs/{item}-input.png'), rgb(D / f'delivery/{item}-{cand}.png'), rgb(D / f'inputs/{item}-guide.png')
    hole = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80)
    # colour: mean offset to the master's own fist, wraps and forearm (guide = the master's pieces in the same place)
    ok = ~ndi.binary_dilation(isbg(gd) | isbg(dl), iterations=3); box = np.zeros_like(ok); box[by0:by1, bx0:bx1] = True
    off = (gd[ok & box].astype(float) - dl[ok & box]).mean(0)
    col, al = despill(np.clip(dl + off * (~isbg(dl))[..., None], 0, 255).astype(np.uint8))
    al = np.where(ndi.binary_dilation(hole, iterations=1), al, 0)
    lab, k = ndi.label(al > 8); al = np.where(lab == 1 + int(np.argmax(ndi.sum(al > 8, lab, range(1, k + 1)))), al, 0)
    # paint ends on the hole's edge at the vest: carry the arm on under the vest (nearest own colour, softened)
    fig = ~isbg(inp) & ~hole
    ext = ndi.binary_dilation(al >= 250, iterations=int(14 * SC)) & fig & (al < 250)
    L = np.dstack([col, al.astype(np.uint8)])
    src = ndi.binary_erosion(al >= 250, iterations=2) | ((al >= 250) & ~ndi.binary_dilation(fig, iterations=3))
    L = FL.nearest_fill(L, ext | ((al >= 250) & ndi.binary_dilation(fig, iterations=2)), src)
    bl = np.stack([ndi.gaussian_filter(L[..., c].astype(np.float32) * (L[..., 3] > 0), 2.5) for c in range(3)], -1) / \
        (ndi.gaussian_filter((L[..., 3] > 0).astype(np.float32), 2.5)[..., None] + 1e-6)
    L[ext, :3] = np.clip(bl[ext], 0, 255).round()
    # canvas px -> layer px, premultiplied; layer pixel centre (x + .5) sits at canvas ((x + .5 + SHIFT) - X0) * SC
    pm = np.dstack([L[..., :3].astype(np.float32) * (L[..., 3:4] / 255.0), L[..., 3].astype(np.float32)])
    sz = (round(L.shape[1] / SC), round(L.shape[0] / SC))
    sm = np.stack([np.asarray(Image.fromarray(pm[..., c]).resize(sz, Image.LANCZOS)) for c in range(4)], -1)
    out = np.zeros((H, W, 4), np.float32); ox, oy = X0 - SHIFT, Y0
    xs0, xs1 = max(0, -ox), min(sm.shape[1], W - ox)
    out[oy:oy + sm.shape[0], ox + xs0:ox + xs1] = sm[:, xs0:xs1]
    a = np.clip(out[..., 3], 0, 255); c3 = np.where(a[..., None] > 0.5, out[..., :3] * 255 / np.maximum(a[..., None], 0.5), 0)
    IMG = np.dstack([np.clip(c3, 0, 255), a]).round().astype(np.uint8); IMG[IMG[..., 3] < 8] = 0
    e = IMG[..., 3] < 250; IMG[..., 1][e] = np.minimum(IMG[..., 1], IMG[..., [0, 2]].max(-1))[e]      # keyed edge: no green left in the ink
    assert IMG[:, 0, 3].max() == 0 and IMG[:, -1, 3].max() == 0, f'{slot} touches the layer edge'
    Image.fromarray(IMG).save(B / f'spine/images/{slot}.png')
    # chest at the painted frame: canvas affine of the torso layer -> where the layer canvas sits in rest space of `chest`
    c = np.array(P['torso_corners']); UL, UR, BL = c[:2], c[2:4], c[4:]
    A = np.stack([(UR - UL) / W, (BL - UL) / H], 1)                  # rest canvas px -> frame px
    ang = math.degrees(math.atan2(A[1, 0], A[0, 0]))                 # y-down turn of the chest at that frame
    ctr = np.linalg.inv(A) @ (np.array([W / 2 + SHIFT, H / 2]) - UL)    # layer centre in REST canvas px
    dx, dy = ctr[0] - wj['x'], wj['y'] - ctr[1]                      # y up
    print(slot, item, cand, 'colour offset', off.round(1), 'arm px', int((IMG[..., 3] > 0).sum()), 'under vest', int(ext.sum()))
    return dict(x=round(dy, 3), y=round(-dx, 3), rotation=round(-90 + ang, 3), width=W, height=H)


J = json.load(open(B / 'spine/bruiser.json'))
J['slots'] = [s for s in J['slots'] if s['name'] not in ARMS]
i = [s['name'] for s in J['slots']].index('arm_front_upper')
for slot in ARMS:
    J['slots'].insert(i + 1, {'name': slot, 'bone': 'chest'})
    J['skins'][0]['attachments'][slot] = {slot: painted_arm(slot)}
an = J['animations']['punch']; sl = an.setdefault('slots', {})
sl['arm_front_half'] = {'attachment': [{'name': None}, {'time': HALF_IN, 'name': 'arm_front_half'}, {'time': SWAP_IN, 'name': None},
                                       {'time': SWAP_OUT, 'name': 'arm_front_half'}, {'time': HALF_OUT, 'name': None}]}
sl['arm_front_punch'] = {'attachment': [{'name': None}, {'time': SWAP_IN, 'name': 'arm_front_punch'}, {'time': SWAP_OUT, 'name': None}]}
for n in PIECES:
    sl[n] = {'attachment': [{'name': n}, {'time': HALF_IN, 'name': None}, {'time': HALF_OUT, 'name': n}]}


# the fist's way back: the kit's path from RESUME to the end, stretched over HALF_OUT..end
def bez(keys, t):
    ks = [(q.get('time', 0), q['value'], q.get('curve')) for q in keys]
    if t >= ks[-1][0]: return ks[-1][1]
    for (t0, v0, cv), (t1, v1, _) in zip(ks, ks[1:]):
        if t0 <= t < t1:
            if cv == 'stepped': return v0
            if not cv: return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
            lo, hi = 0.0, 1.0
            f = lambda u, a, b, c_, d: (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c_ + u ** 3 * d
            for _ in range(40):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if f(m, t0, cv[0], cv[2], t1) < t else (lo, m)
            return f(lo, v0, cv[1], cv[3], v1)
    return ks[0][1]


tl = an['bones']['ik-fist-front']; END = max(q.get('time', 0) for q in tl['translatex'])
for ax in ('translatex', 'translatey'):
    ks = tl[ax]; head = [dict(q) for q in ks if q.get('time', 0) < HALF_OUT - 1e-6]
    head[-1]['curve'] = 'stepped'
    n = 12
    tail = [{'time': round(HALF_OUT + (END - HALF_OUT) * q / n, 5), 'value': round(bez(ks, RESUME + (END - RESUME) * q / n), 4)} for q in range(n + 1)]
    tl[ax] = head + tail
json.dump(J, open(B / 'spine/bruiser.json', 'w'), ensure_ascii=False)
