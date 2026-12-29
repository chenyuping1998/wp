#!/usr/bin/env python3
"""Background plates must run off all four edges (house-rules H1c, Tunnel Teller v40, 2026-12-24): a generated plate often
comes back as a print on paper - a 10-15 px blank rim with rounded corners - and at 16:9 the game shows that rim.

  python3 check_bg_rim.py <app dir | image ...> [--json]      exit 0 = PASS, 1 = FAIL, 2 = no plates found

A plate: an image in static/assets whose long side is >= 1500 px, short side >= 800, opaque, with bg / background / plate / scene
in its path. For each side the outer 5 px strip is compared with the strip 24-60 px further in. A side is a blank rim when at least
88 % of the outer strip is one flat colour (within 26 of its median, r+g+b) while less than 70 % of the inner strip is that colour.
Only a light rim counts (a dark border is a drawn frame or a desk). A plate whose margin is the design (a manuscript page) is
declared in <app>/design/bg_rim_overrides.json {"file.webp": "why"} after looking at it in the game.
Two or more blank sides = FAIL; one is reported as a note (a plain sky or floor can fill one side). Fix: stretch the outer ~200 px
outward over the rim (new-games/tunnel-teller/art/2026-12-24-life/bleed_plates.py) or have it repainted "runs off all four edges".
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image


def sides(a):
    h, w = a.shape[:2]
    out = {}
    for name, outer, inner in (('top', a[:5], a[24:60]), ('bottom', a[-5:], a[-60:-24]), ('left', a[:, :5], a[:, 24:60]), ('right', a[:, -5:], a[:, -60:-24])):
        med = np.median(outer.reshape(-1, 3), 0)
        flat = lambda s: float((np.abs(s.reshape(-1, 3).astype(int) - med).sum(1) < 26).mean())
        o, i = flat(outer), flat(inner)
        out[name] = dict(outer=round(o, 2), inner=round(i, 2), rim=bool(o >= .88 and i < .70 and med.sum() > 540))   # paper is light; a dark border is a frame
    return out


def plates(app):
    for p in sorted((app / 'static' / 'assets').rglob('*')):
        if p.suffix.lower() not in ('.webp', '.png', '.jpg', '.jpeg') or not re.search(r'bg|background|plate|scene', str(p.relative_to(app / 'static')), re.I):
            continue
        try:
            with Image.open(p) as im:
                if max(im.size) < 1500 or min(im.size) < 800:
                    continue
                a = np.asarray(im.convert('RGBA'))
        except OSError:
            continue
        if (a[..., 3] < 250).mean() > .002:
            continue
        yield p, a[..., :3]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+', type=Path); ap.add_argument('--json', action='store_true'); o = ap.parse_args()
    todo = plates(o.src[0]) if o.src[0].is_dir() else ((p, np.asarray(Image.open(p).convert('RGB'))) for p in o.src)
    ov = o.src[0] / 'design' / 'bg_rim_overrides.json'; ov = json.loads(ov.read_text()) if o.src[0].is_dir() and ov.exists() else {}
    rows = []
    for p, a in todo:
        s = sides(a); n = [k for k, v in s.items() if v['rim']]
        rows.append(dict(file=p.name, size=[a.shape[1], a.shape[0]], rim=n, status='NOTE' if n and (p.name in ov or len(n) < 2) else 'FAIL' if n else 'PASS', why=ov.get(p.name, ''), sides=s))
    if o.json: print(json.dumps(dict(plates=rows), indent=1))
    else:
        for r in rows: print(f"{r['status']:5}{r['file']} {r['size'][0]}x{r['size'][1]}" + (f"  blank rim: {', '.join(r['rim'])}" if r['rim'] else ''))
    sys.exit(2 if not rows else 1 if any(r['status'] == 'FAIL' for r in rows) else 0)


if __name__ == '__main__':
    main()
