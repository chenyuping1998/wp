# -*- coding: utf-8 -*-
"""Cut the 12-09 key sheets (four drawings each, delivery/<who>-<move>-{1to4,5to8}-a.png) into drawings registered on
the rig's own rest render (Pickle Panic, 2026-12-21; method: wp/.claude/skills/game-reskin/references/frame-animation.md
§3 and pitfalls 11, 24, 27; Tunnel Teller's cut_keys.py is the two-up original).

    /Applications/anaconda3/bin/python3 cut_keys.py [who-move ...]     (default: the four rare beats)

Rig canvas: the rig's idle t=0 render (qa-1209-sumo-ref/pickle/rest/<mg|fg>_rest.png, extracted at resolution 2) at
HALF size = 1 px per skeleton unit, extended by PAD on every side. Each drawing:
  - scale: one per sheet. Drawing 1 (sheet 1to4) and drawing 8 (sheet 5to8) are the rest pose, so their full height
    against the rig's rest height is the sheet's ruler; the boot span is printed as a cross-check (pitfall 27).
  - position: the middle of the lowest 6 % band (the two boots) on the rest render's boot middle, the lowest ink row
    on the rest render's sole row. The feet are planted in every drawing (the prompt said so; checked in the onion).
Writes frames/<who-move>/f<N>.png (RGBA) and frames/<who-move>/meta.json, plus frames/rest_<who>.png (the rig rest on
the same canvas: drawings 1 and 8 are replaced by it in the game, pitfall 11).
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from frame_anim import key  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REST = '/Users/stone/stake-engine/qa-1209-sumo-ref/pickle/rest'
PAD = 420
DEFAULT = ['cook-bigwin', 'cook-trigger', 'pepper-bigwin', 'pepper-levelup']


def bottom_band(alpha, height, frac=0.06):
    ys, xs = np.where(alpha > 128)
    y1 = ys.max()
    band = ys >= y1 - frac * height
    return xs[band].min(), xs[band].max() + 1, y1 + 1


def rest_ruler(who):
    src = os.path.join(REST, ('mg' if who == 'cook' else 'fg') + '_rest.png')
    im = Image.open(src).convert('RGBA')
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 128)
    h = ys.max() + 1 - ys.min()
    x0, x1, yb = bottom_band(a, h)
    canvas = Image.new('RGBA', (im.width + 2 * PAD, im.height + 2 * PAD), (0, 0, 0, 0))
    canvas.paste(im, (PAD, PAD))
    return dict(height=int(h), feet=int(x1 - x0), mid=float((x0 + x1) / 2 + PAD), sole=int(yb + PAD), top=int(ys.min()) + PAD,
                W=canvas.width, H=canvas.height, rest_w=im.width, rest_h=im.height), canvas


def columns(rgba, n=4):
    """n figures side by side: every blob (dilated 10 px) goes to the column its centre falls in; per column the
    biggest blob plus anything within 40 px of it (a raised fist, a hat brim that broke away)."""
    a = rgba[..., 3] > 40
    w = rgba.shape[1]
    # figures that touch (a fist reaching the neighbour) are cut on the emptiest pixel column near each boundary
    cuts = [0]
    colsum = a.sum(0)
    for k in range(1, n):
        c = int(w * k / n)
        lo, hi = c - 140, c + 140
        cuts.append(lo + int(np.argmin(colsum[lo:hi])))
    cuts.append(w)
    sep = a.copy()
    for c in cuts[1:-1]:
        sep[:, c] = False
    lab, nl = ndi.label(ndi.binary_dilation(sep, iterations=10) & ~np.isin(np.arange(w), cuts[1:-1])[None, :])
    objs = ndi.find_objects(lab)
    cols = [[] for _ in range(n)]
    for i, sl in enumerate(objs):
        if sl is None:
            continue
        m = (lab[sl] == i + 1) & a[sl]
        size = int(m.sum())
        if size < 400:
            continue
        cx = (sl[1].start + sl[1].stop) / 2
        k = max(j for j in range(n) if cuts[j] <= cx)
        cols[k].append((size, i + 1))
    out = []
    for c in cols:
        if not c:
            out.append(None)
            continue
        c.sort(reverse=True)
        keep = {c[0][1]}
        main = lab == c[0][1]
        near = ndi.binary_dilation(main, iterations=40)
        for size, idx in c[1:]:
            if (near & (lab == idx)).any():
                keep.add(idx)
        im = rgba.copy()
        im[..., 3] = np.where(np.isin(lab, list(keep)), rgba[..., 3], 0)
        out.append(im)
    return out


def measure(im):
    al = im[..., 3]
    ys, xs = np.where(al > 128)
    h = ys.max() + 1 - ys.min()
    x0, x1, yb = bottom_band(al, h)
    return h, x0, x1, yb


def register(im, scale, R):
    h, x0, x1, yb = measure(im)
    pil = Image.fromarray(im).convert('RGBa')
    pil = pil.resize((int(round(im.shape[1] * scale)), int(round(im.shape[0] * scale))), Image.LANCZOS)
    canvas = Image.new('RGBa', (R['W'], R['H']), (0, 0, 0, 0))
    dx = R['mid'] - (x0 + x1) / 2 * scale
    dy = R['sole'] - yb * scale
    canvas.paste(pil, (int(round(dx)), int(round(dy))))
    return canvas.convert('RGBA'), dict(height=int(h), feet=int(x1 - x0), dx=float(dx), dy=float(dy))


def main(moves):
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
    for who in sorted({m.split('-')[0] for m in moves}):
        R, rest = rest_ruler(who)
        rest.save(os.path.join(HERE, 'frames', f'rest_{who}.png'))
        json.dump(R, open(os.path.join(HERE, 'frames', f'rest_{who}.json'), 'w'), indent=1)
    for move in moves:
        who = move.split('-')[0]
        R = json.load(open(os.path.join(HERE, 'frames', f'rest_{who}.json')))
        od = os.path.join(HERE, 'frames', move)
        os.makedirs(od, exist_ok=True)
        meta = {}
        for a, rest_index in ((1, 0), (5, 3)):
            src = os.path.join(HERE, 'delivery', f'{move}-{a}to{a + 3}-a.png')
            rgba = np.asarray(key(src))
            cols = columns(rgba)
            assert all(c is not None for c in cols), f'{src}: a column is empty'
            h_rest, x0, x1, _ = measure(cols[rest_index])
            s = R['height'] / float(h_rest)
            s_feet = R['feet'] / float(x1 - x0)
            print(f'{move} sheet {a}to{a + 3}: scale by height {s:.3f}, by boots {s_feet:.3f} ({(s_feet / s - 1) * 100:+.1f}%)')
            for k, im in enumerate(cols):
                n = a + k
                out, m = register(im, s, R)
                out.save(os.path.join(od, f'f{n}.png'))
                m['scale'] = float(s)
                m['scale_by_boots'] = float(s_feet)
                meta[f'f{n}'] = m
        json.dump(meta, open(os.path.join(od, 'meta.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1:] or DEFAULT)
