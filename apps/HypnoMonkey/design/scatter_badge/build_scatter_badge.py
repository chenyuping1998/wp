#!/usr/bin/env python3
"""Scatter reads as THE special symbol (house-rules C6, from Dragon Tide 11-11 「sc 辨識度不足」).

Hypno Monkey's scatter is the spiral paddle with a SCATTER ribbon, but it sits on the board like
any other painted prop. Dragon Tide (live as Pearl Storm) solved the same thing with a radiant
burst plate behind the symbol. This wraps the shipped paddle (static/.../hypnoSymbols/s.png) in a
circus sunburst — red and cream rays, a gold rim, ink outline — centred on the spiral.

Default: writes a preview only (qa/qa-1118b/scatter_badge_preview.png) for Stone to pick.
--install: also writes static/assets/sprites/hypnoSymbols/s.png and the S hull in
design/hypno-symbols-manifest.json. The source paddle stays in design/scatter_badge/src/s.png.
Usage: /Applications/anaconda3/bin/python3 design/scatter_badge/build_scatter_badge.py [--install]
"""
import math, sys, shutil
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SYM = APP / 'static/assets/sprites/hypnoSymbols'
SRC = HERE / 'src/s.png'   # the delivered paddle as shipped up to front v19 (never overwritten)
K, N = 4, 512
INK = (42, 31, 36, 255)
RED, RED_DEEP = (196, 52, 44, 255), (150, 34, 32, 255)
CREAM = (250, 236, 206, 255)
GOLD, GOLD_LIGHT = (236, 186, 74, 255), (252, 226, 150, 255)
# the paddle moves 20 px left so a burst centred on its spiral fits the cell with the idle act
# (check_symbol_idle: painted hull inside +-0.505 cell at SPECIAL_SYMBOL_SIZE 1.1, with the calmer 11-18 act)
SHIFT_X = -20
CX, CY, R = 312 + SHIFT_X, 224, 170   # centred on the paddle's spiral (fitted disc centre 312, 224)


def burst() -> Image.Image:
    im = Image.new('RGBA', (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = CX * K, CY * K
    def star(r_out, r_in, fill, n=18, rot=0.0):
        pts = []
        for i in range(n * 2):
            r = r_out if i % 2 == 0 else r_in
            a = rot + math.pi * i / n - math.pi / 2
            pts.append((cx + r * K * math.cos(a), cy + r * K * math.sin(a)))
        d.polygon(pts, fill=fill)
    star(R, R * 0.86, INK)
    star(R - 7, R * 0.86 - 6, GOLD)
    # circus sunburst: alternating red / cream wedges inside the gold star
    n = 24
    for i in range(n):
        a0 = -math.pi / 2 + 2 * math.pi * i / n
        a1 = a0 + 2 * math.pi / n
        rr = (R * 0.84) * K
        d.polygon([(cx, cy), (cx + rr * math.cos(a0), cy + rr * math.sin(a0)), (cx + rr * math.cos(a1), cy + rr * math.sin(a1))],
                  fill=RED if i % 2 == 0 else CREAM)
    d.ellipse([cx - R * 0.84 * K, cy - R * 0.84 * K, cx + R * 0.84 * K, cy + R * 0.84 * K], outline=INK, width=5 * K)
    d.ellipse([cx - R * 0.87 * K, cy - R * 0.87 * K, cx + R * 0.87 * K, cy + R * 0.87 * K], outline=GOLD_LIGHT, width=3 * K)
    return im.resize((N, N), Image.LANCZOS)


def repair_cap(paddle: Image.Image) -> Image.Image:
    """The shipped paddle's spiral disc is cut flat at the top (y 95, a 128 px straight edge): the
    fitted circle tops out at y 83. Paint the missing cap — the ink rim and the outer violet band,
    sampled from the disc — supersampled so its edge matches the painted rim."""
    import numpy as np
    a = np.array(paddle).astype(float)
    alpha = a[..., 3]
    pts = []
    # fitted on the disc's upper rim only (rows 96-150), so the cap meets the cut without a ledge
    for y in range(96, 150):
        xs = np.nonzero(alpha[y, 180:] > 128)[0] + 180
        if len(xs): pts += [(xs[0], y), (xs[-1], y)]
    P = np.array(pts, float)
    M = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
    cx, cy, c = np.linalg.lstsq(M, (P ** 2).sum(1), rcond=None)[0]
    r = float(np.sqrt(c + cx * cx + cy * cy))
    top = int(np.nonzero(alpha.max(1) > 10)[0][0])          # first painted row (the flat cut)
    band = a[top + 1:top + 4, int(cx) - 30:int(cx) + 30, :3].reshape(-1, 3).mean(0)   # outer violet band
    ink = (20, 14, 16)
    rim = 8.0
    S = 4
    cap = Image.new('RGBA', (N * S, N * S), (0, 0, 0, 0)); d = ImageDraw.Draw(cap)
    # the cap: the disc above the cut line, ink rim outside, the violet band inside
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=ink + (255,))
    d.ellipse([(cx - r + rim) * S, (cy - r + rim) * S, (cx + r - rim) * S, (cy + r - rim) * S], fill=tuple(int(v) for v in band) + (255,))
    cap = cap.resize((N, N), Image.LANCZOS)
    cut = Image.new('L', (N, N), 0); ImageDraw.Draw(cut).rectangle([0, 0, N, top + 2], fill=255)
    capped = Image.new('RGBA', (N, N), (0, 0, 0, 0)); capped.paste(cap, (0, 0), cut)
    # the cap goes under the painted disc, so the original pixels win wherever they exist —
    # except on the cut line itself, whose half-transparent edge would show as light specks
    capped.alpha_composite(paddle)
    seam = Image.new('L', (N, N), 0); ImageDraw.Draw(seam).rectangle([0, top, N, top + 1], fill=255)
    over = Image.new('RGBA', (N, N), (0, 0, 0, 0)); over.paste(cap, (0, 0), seam)
    capped.alpha_composite(over)
    return capped


def build(with_burst: bool = True) -> Image.Image:
    paddle = repair_cap(Image.open(SRC).convert('RGBA'))
    if not with_burst: return paddle
    out = burst()
    out.alpha_composite(paddle, (SHIFT_X, 0))
    return out


if __name__ == '__main__':
    badge = build('--plain' not in sys.argv)
    qa = APP / 'qa/qa-1118b'; qa.mkdir(parents=True, exist_ok=True)
    before = Image.open(SRC).convert('RGBA')
    sheet = Image.new('RGBA', (N * 3 + 80, N + 40), (214, 214, 210, 255))
    sheet.alpha_composite(before, (20, 20)); sheet.alpha_composite(build(False), (N + 40, 20)); sheet.alpha_composite(build(True), (2 * N + 60, 20))
    sheet.convert('RGB').save(qa / 'scatter_badge_preview.png')
    print('preview ->', qa / 'scatter_badge_preview.png')
    if '--install' in sys.argv:
        badge.save(SYM / 's.png'); print('installed', SYM / 's.png')
        # the idle gate reads the painted hull from the manifest
        import json, hashlib, numpy as np, cv2
        mp = APP / 'design/hypno-symbols-manifest.json'
        meta = json.loads(mp.read_text())
        A = np.array(badge)[..., 3]; ys, xs = np.nonzero(A > 10)
        meta['S']['hull'] = [[int(x), int(y)] for x, y in cv2.convexHull(np.c_[xs, ys].astype(np.int32)).reshape(-1, 2)]
        meta['S']['sha256'] = hashlib.sha256((SYM / 's.png').read_bytes()).hexdigest()
        meta['S']['visibleBounds'] = list(badge.getbbox())
        mp.write_text(json.dumps(meta, indent=2) + '\n')
