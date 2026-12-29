#!/usr/bin/env python3
"""The page behind the board must be a place, not an empty sheet (house-rules H1c; Here Be Snails front v2, 2026-12-27:
"Low quality assets" x2). Its main game stood on a blank double page of parchment with a sun and two clouds floating on it.

  python3 check_bg_blank.py <app dir | image ...> [--json]      exit 0 = nothing to look at, 1 = WARN, 2 = no plates found

Same plates as check_bg_rim.py. Each is brought to a 720 px short side and smoothed (paper grain is not a drawing), then cut
into 60 px tiles. A tile with less than 1.2 % edge pixels is blank. What counts is what a player sees beside the board: the
outer 20 % of the width at both sides of a landscape plate. Upright plates are reported, not judged (the board, the bar and the
cast cover nearly all of them).

Measured 2026-12-27, landscape: the rejected page 60 %; approved games 0 to 33 % (Delft Tulips 33, Sushi Monkey 15, the rest
under 6). Over 45 % = WARN, never FAIL: it cannot tell an empty page from a beach (Tan Lines 52 %, a real place drawn softly) or
from the far layer of a scene whose things are layers of their own (LakeThing 75 %). Look at the game, then either repaint or
declare it in <app>/design/bg_blank_overrides.json {"file.webp": "why"}.
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from check_bg_rim import plates

TILE, EDGE, FEW = 60, 90, .012
# stages of the big win, a page that turns, layers that lie on another plate: nobody plays in front of them
STAGE = re.compile(r'big|win|mega|epic|super|max|leaf|transition|loading|sky|near|front', re.I)


def blank(a):
    h, w = a.shape[:2]; k = 720 / min(w, h)
    g = ndimage.gaussian_filter(np.asarray(Image.fromarray(a).resize((round(w * k), round(h * k)), Image.LANCZOS)).astype(float), (2, 2, 0))
    e = np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1)).max(2) > EDGE
    rows, cols = e.shape[0] // TILE, e.shape[1] // TILE
    t = e[:rows * TILE, :cols * TILE].reshape(rows, TILE, cols, TILE).mean((1, 3))
    side = max(1, round(cols * .2))
    return float(((np.c_[t[:, :side], t[:, -side:]] if w > h else t) < FEW).mean())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+', type=Path); ap.add_argument('--json', action='store_true'); o = ap.parse_args()
    app = o.src[0] if o.src[0].is_dir() else None
    todo = plates(app) if app else ((p, np.asarray(Image.open(p).convert('RGB'))) for p in o.src)
    ov = app / 'design' / 'bg_blank_overrides.json' if app else None; ov = json.loads(ov.read_text()) if ov and ov.exists() else {}
    out = []
    for p, a in todo:
        b = blank(a); wide = a.shape[1] > a.shape[0]
        out.append(dict(file=p.name, size=[a.shape[1], a.shape[0]], blank=round(b, 2), why=ov.get(p.name, ''),
                        status='NOTE' if not wide or p.name in ov or (app and STAGE.search(str(p.relative_to(app / 'static' / 'assets')))) else 'WARN' if b > .45 else 'PASS'))
    if o.json: print(json.dumps(dict(plates=out), indent=1, ensure_ascii=False))
    else:
        for r in out: print(f"{r['status']:5}{r['blank']:4.0%} blank  {r['file']} {r['size'][0]}x{r['size'][1]}  {r['why']}")
    sys.exit(2 if not out else 1 if any(r['status'] == 'WARN' for r in out) else 0)


if __name__ == '__main__':
    main()
