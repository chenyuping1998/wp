# -*- coding: utf-8 -*-
"""Draw any subset of the rig at idle t=0 into the rest_<who>.png frame (1 px per rig unit, origin ox, oy), from the
triangles dump_mesh.mjs writes (frames/mesh_<who>.json) and the rig's own atlas page - the same pixels the game draws.

    /Applications/anaconda3/bin/python3 rig_layers.py check      # all slots vs frames/rest_<who>.png (the game's render)
    /Applications/anaconda3/bin/python3 rig_layers.py legs       # frames/legs_<who>.png: the two legs alone; trunk_<who>.png

Rasterised at SS x supersampling with bilinear texture lookup, straight alpha composited in draw order.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, 'frames')
SPINES = os.path.abspath(os.path.join(HERE, '..', '..', 'static/assets/spines'))
RIG = {'cook': 'pickleBoss', 'pepper': 'picklePepper'}
SS = 3


def render(who, keep=lambda s: True):
    M = json.load(open(os.path.join(FR, f'mesh_{who}.json')))
    R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
    W, H = R['W'], R['H']
    page = np.asarray(Image.open(os.path.join(SPINES, RIG[who], M['page']['file'])).convert('RGBA')).astype(np.float32) / 255
    ph, pw = page.shape[:2]
    pm = page.copy(); pm[..., :3] *= pm[..., 3:4]  # premultiplied for filtering
    acc = np.zeros((H * SS, W * SS, 4), np.float32)  # premultiplied
    for s in M['slots']:
        if not keep(s['slot']) or s['color'][3] <= 0:
            continue
        v = np.array(s['v'], np.float32).reshape(-1, 2)
        v = (v + [R['ox'], R['oy']]) * SS
        uv = np.array(s['uvs'], np.float32).reshape(-1, 2) * [pw, ph]
        col = np.array(s['color'], np.float32)
        t = np.array(s['tris']).reshape(-1, 3)
        for a, b, c in t:
            P = v[[a, b, c]]
            x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int) + 1
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W * SS), min(y1, H * SS)
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
            if abs(d) < 1e-9:
                continue
            l0 = ((P[1, 1] - P[2, 1]) * (gx - P[2, 0]) + (P[2, 0] - P[1, 0]) * (gy - P[2, 1])) / d
            l1 = ((P[2, 1] - P[0, 1]) * (gx - P[2, 0]) + (P[0, 0] - P[2, 0]) * (gy - P[2, 1])) / d
            l2 = 1 - l0 - l1
            inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
            if not inside.any():
                continue
            U = l0 * uv[a, 0] + l1 * uv[b, 0] + l2 * uv[c, 0] - 0.5
            V = l0 * uv[a, 1] + l1 * uv[b, 1] + l2 * uv[c, 1] - 0.5
            ui, vi = np.floor(U).astype(int), np.floor(V).astype(int)
            fu, fv = (U - ui)[..., None], (V - vi)[..., None]
            ui0, vi0 = np.clip(ui, 0, pw - 1), np.clip(vi, 0, ph - 1)
            ui1, vi1 = np.clip(ui + 1, 0, pw - 1), np.clip(vi + 1, 0, ph - 1)
            px = (pm[vi0, ui0] * (1 - fu) * (1 - fv) + pm[vi0, ui1] * fu * (1 - fv) + pm[vi1, ui0] * (1 - fu) * fv + pm[vi1, ui1] * fu * fv)
            px = px * col  # tint (premultiplied: rgb*a scaled by tint rgb, alpha by tint a)
            px[..., :3] *= col[3]
            px *= inside[..., None]
            dst = acc[y0:y1, x0:x1]
            dst[:] = px + dst * (1 - px[..., 3:4])
    out = acc.reshape(H, SS, W, SS, 4).mean((1, 3))
    a = out[..., 3:4]
    rgb = np.where(a > 1e-6, out[..., :3] / np.maximum(a, 1e-6), 0)
    return Image.fromarray((np.concatenate([rgb, a], -1).clip(0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    for who in ('cook', 'pepper'):
        if mode == 'check':
            im = render(who)
            im.save(f'/private/tmp/claude-501/s/278647799536/scratchpad/rigfull_{who}.png')
            ref = np.asarray(Image.open(os.path.join(FR, f'rest_{who}.png')).convert('RGBA')).astype(int)
            got = np.asarray(im).astype(int)
            da = np.abs(ref[..., 3] - got[..., 3])
            both = (ref[..., 3] > 200) & (got[..., 3] > 200)
            drgb = np.abs(ref[..., :3] - got[..., :3]).sum(-1)[both]
            print(who, 'alpha |d| mean', round(float(da.mean()), 3), '>64:', int((da > 64).sum()),
                  '| rgb sum|d| mean', round(float(drgb.mean()), 2), 'p99', int(np.percentile(drgb, 99)))
        elif mode == 'legs':
            im = render(who, lambda s: 'leg' in s)
            im.save(os.path.join(FR, f'legs_{who}.png'))
            print(who, 'legs', im.getbbox())
            im = render(who, lambda s: s == 'torso_0_trunk')
            im.save(os.path.join(FR, f'trunk_{who}.png'))
            print(who, 'trunk', im.getbbox())


if __name__ == '__main__':
    main()
