# -*- coding: utf-8 -*-
"""Held-cel lower body for the drawn moves (preflight A27, house-rules H1c; Tunnel Teller v37 rejection 12-20).

Every drawing was generated on its own, so the planted legs, socks and boots were redrawn a little differently in each
one (they boil), and differently from the rig's (the hand-over r -> drawing popped at the feet). Here every drawing
keeps its own upper body (head, arms, torso, apron: the move) and stands on the RIG's legs, rendered from the rig itself
at idle t=0 (rig_layers.py legs -> frames/legs_<who>.png): the same pixels in every drawing and in the rest render, so
the lower body is a held cel and the hand-over is seamless there (Tunnel's fix, steps 2-3, without its arm puppet: in
these moves the whole upper body moves).

Per drawing: tone onto the rest's inks first (tone.py; the legs must not be re-toned per drawing), take out the apron
(its cream and stripe, closed and filled, plus its ink outline), drop what is left below it that reaches the boot
soles (the drawn legs; a hand at the hip is a separate piece and stays), and lay the result over the rig legs. The rig's thighs reach 30-80 px up under
the apron; the drawn hems sit within +-15 px of the rest hem.

    /Applications/anaconda3/bin/python3 compose_held.py   -> frames_held/<who>-<sheet>/<name>.png + review sheets
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_dilation, binary_fill_holes, gaussian_filter, label, find_objects

sys.path.insert(0, '/Users/stone/stake-engine/new-games/tunnel-teller/art/2026-12-02-cast-frames')
from tone import tone  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, 'frames')
OUT = os.path.join(HERE, 'frames_held')
MOVES = {'cook': ['bigwin', 'trigger'], 'pepper': ['bigwin', 'levelup']}
NAMES = ['m_r_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_r']


def apron_mask(a):
    R, G, B, A = (a[..., i].astype(int) for i in range(4))
    cream = (R > 200) & (G > 178) & (B > 120) & (R - B < 110) & (A > 160)
    stripe = (R > 160) & (G < 120) & (B < 110) & (A > 160)
    return cream | stripe


def rest_hem(rest, ox):
    a = np.asarray(rest)
    m = apron_mask(a)
    ys = [np.where(m[850:1120, x])[0] for x in range(int(ox) - 40, int(ox) + 41)]
    return int(np.median([850 + y.max() for y in ys if len(y)]))


def leg_mask(a, hem0, sole):
    """the drawing's own legs: what is left below the apron once the apron and its ink outline are taken out, the
    parts of it that reach the boot soles (a hand at the hip is a separate piece and stays)"""
    H, W = a.shape[:2]
    A = a[..., 3] > 24
    lum = a[..., :3].astype(int).sum(-1) / 3
    yy = np.arange(H)[:, None]
    band = (yy > hem0 - 150) & (yy < hem0 + 70)
    apron = apron_mask(a) & band
    apron = binary_fill_holes(binary_closing(apron, np.ones((9, 9)), iterations=1))
    # the apron is one piece: the largest; the socks (the same cream) are not it
    lab, n = label(apron)
    if n:
        sizes = np.bincount(lab.ravel())[1:]
        apron = lab == (1 + int(np.argmax(sizes)))
    ink = (lum < 110) & A
    apron_full = apron | (binary_dilation(apron, disk(7)) & ink & band)
    below = A & ~apron_full & (yy > hem0 - 150)
    lab, n = label(below)
    foot_ids = np.unique(lab[sole - 60:sole + 5])
    # dropped: the legs (they reach the soles) and any loose piece starting below the apron's lower part (bits of the
    # drawn legs' outline cut off by the apron); a hand at the hip starts higher and stays
    tops = {i: y for i, y in enumerate([0] + [int(sl[0].start) for sl in find_objects(lab)])}
    drop_ids = [i for i in range(1, n + 1) if i in foot_ids or tops[i] > hem0 - 40]
    legs = np.isin(lab, drop_ids)
    return legs, apron_full


def disk(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def compose(drawn, legs_img, drop):
    a = np.asarray(drawn).astype(np.float32) / 255
    # the cut edge anti-aliased: a half-pixel soft step where a drawn pixel touches a dropped one
    keep = gaussian_filter((~drop).astype(np.float32), 0.6)
    keep = np.where(drop, 0, np.minimum(1, keep * 1.6))
    a = a.copy()
    a[..., 3] *= keep
    l = np.asarray(legs_img).astype(np.float32) / 255
    out_a = a[..., 3:4] + l[..., 3:4] * (1 - a[..., 3:4])
    out_rgb = (a[..., :3] * a[..., 3:4] + l[..., :3] * l[..., 3:4] * (1 - a[..., 3:4])) / np.maximum(out_a, 1e-6)
    return Image.fromarray((np.concatenate([out_rgb, out_a], -1).clip(0, 1) * 255).round().astype(np.uint8))


def main():
    for who, sheets in MOVES.items():
        R = json.load(open(os.path.join(FR, f'rest_{who}.json')))
        rest = Image.open(os.path.join(FR, f'rest_{who}.png')).convert('RGBA')
        legs = Image.open(os.path.join(FR, f'legs_{who}.png')).convert('RGBA')
        hem0 = rest_hem(rest, R['ox'])
        for sheet in sheets:
            os.makedirs(os.path.join(OUT, f'{who}-{sheet}'), exist_ok=True)
            report = {}
            for n in NAMES:
                d = tone(Image.open(os.path.join(FR, f'{who}-{sheet}', n + '.png')).convert('RGBA'), rest)
                arr = np.asarray(d)
                drop, apron = leg_mask(arr, hem0, int(R['sole']))
                compose(d, legs, drop).save(os.path.join(OUT, f'{who}-{sheet}', n + '.png'))
                ys = np.where(apron.any(1))[0]
                report[n] = {'apron_bottom': int(ys.max()) if len(ys) else -1, 'dropped_px': int(drop.sum()), 'rest_hem': hem0}
            json.dump(report, open(os.path.join(OUT, f'{who}-{sheet}', 'cut.json'), 'w'), indent=1)
            print(who, sheet, 'rest hem', hem0, {k: (v['apron_bottom'], v['dropped_px']) for k, v in report.items()})


if __name__ == '__main__':
    main()
