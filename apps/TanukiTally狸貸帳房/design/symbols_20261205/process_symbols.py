# -*- coding: utf-8 -*-
"""Tanuki Tally: the eight symbols' rest art and drawn acts from the 2026-12-05 sheets (design/art-source-20261205).

    python process_symbols.py [H1 C ...]

Each sheet (1774 x 887, magenta) holds eight drawings, top row then bottom row, left to right; drawing 1 is the
rest pose (the shipped symbol from now on) and drawing 8 the same pose again. The game shows a symbol as one
512 x 512 sprite per drawing (src/game/symbolFrameAct.ts: `tt<SYM>` at both ends, `tt<SYM>f2..f7` between), so
every drawing goes onto the same 512 canvas:

  - placement: where it stands in its own cell (the generator drew each row on one grid), relative to that row's
    rest drawing (1 on the top row, 8 on the bottom); then, for symbols with a part that stays put (the mat, the
    chest's base, the cup, the book's spine, the pouch's bottom), a translation-only ECC on that part against
    drawing 1, kept only when it agrees (correlation > 0.75, shift < 24 px);
  - scale: drawing 1's longer side at REST_SIZE px, reduced if the act's union would leave the canvas; drawing 1 is
    centred, shifted only as far as the union needs to stay inside.

Out: static/assets/tunnel/tt<SYM>.png (rest) and static/assets/symbolFrames/tt<SYM>f2..f7.webp; a contact sheet on
the board's navy in D:/stake-tmp/tanuki/symbols/.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../../../../.claude/skills/frame-animation/scripts')))
from symbol_frames import load, bbox

APP = os.path.abspath(os.path.join(HERE, '../..'))
SRC = os.path.join(APP, 'design/art-source-20261205')
REST_OUT = os.path.join(APP, 'static/assets/tunnel')
FRAME_OUT = os.path.join(APP, 'static/assets/symbolFrames')
TMP = 'D:/stake-tmp/tanuki/symbols'
CANVAS, REST_SIZE, EDGE = 512, 430, 6
NAVY = (27, 42, 82)
# code: (sheet, fixed part as fractions of drawing 1's box (x0, y0, x1, y1) or None)
SYMS = {
    'H1': ('h1-mallet.png', None),
    'H2': ('h2-ledger.png', (0.0, 0.80, 1.0, 1.0)),
    'H3': ('h3-abacus.png', None),
    'H4': ('h4-sake.png', (0.62, 0.70, 1.0, 1.0)),
    'C': ('ore-gold-sand.png', (0.0, 0.62, 1.0, 1.0)),
    'W': ('wild-gold-pouch.png', (0.1, 0.78, 0.9, 1.0)),
    'POT': ('pot-chest.png', (0.0, 0.62, 1.0, 1.0)),
    'S': ('scatter-firework.png', None),
    # the low symbols (2026-12-05 low-pay sheets): pine, plum, chrysanthemum; the pot/vase base stays put
    'L1': ('low-pay/L1-pine-win-01-08-source.png', (0.0, 0.78, 1.0, 1.0)),
    'L2': ('low-pay/L2-plum-win-01-08-source.png', (0.0, 0.78, 1.0, 1.0)),
    'L3': ('low-pay/L3-chrysanthemum-win-01-08-source.png', (0.0, 0.78, 1.0, 1.0)),
}
os.makedirs(TMP, exist_ok=True)


def split_rows(a):
    vis = a[..., 3] > 20; h = vis.shape[0]
    cover = ndi.uniform_filter1d(vis.sum(1).astype(float), 9)
    r = int(h * 0.12); c = h // 2
    cut = c - r + int(np.argmin(cover[c - r:c + r]))
    return [(a[:cut], 0, cut), (a[cut:], cut, h)]


def split_cells(row, n=4):
    """[(rgba of the drawing, its box in the row, the cell's x0, cell width)]"""
    vis = row[..., 3] > 20; h, w = vis.shape
    cover = ndi.uniform_filter1d(vis.sum(0).astype(float), 7)
    cuts = [0]
    for i in range(1, n):
        c = int(w * i / n); r = int(w * 0.08)
        cuts.append(c - r + int(np.argmin(cover[c - r:c + r])))
    cuts.append(w)
    out = []
    for i in range(n):
        part = row[:, cuts[i]:cuts[i + 1]].copy(); m = part[..., 3] > 20
        lab, k = ndi.label(m)
        if k > 1:   # specks of gold sand are real: drop only the tiny keying crumbs
            sizes = ndi.sum(m, lab, range(1, k + 1)); part[~np.isin(lab, [j + 1 for j, z in enumerate(sizes) if z >= 25])] = 0
        full = np.zeros_like(row); full[:, cuts[i]:cuts[i + 1]] = part
        out.append((full, bbox(full[..., 3] > 20), i * w / n, w / n))
    return out


def warp(img, M, size):
    f = img.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    o = cv2.warpAffine(f, M, size, flags=cv2.INTER_AREA if M[0, 0] < 1 else cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = o[..., 3:4]
    rgb = np.where(a > 0, o[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], 2).round().clip(0, 255).astype(np.uint8)


def process(code):
    sheet, fixed = SYMS[code]
    a = load(os.path.join(SRC, sheet), 'key')
    rows = split_rows(a)
    draws = {}           # n -> (rgba row-local, box, cell x0, row index)
    for ri, (row, y0, y1) in enumerate(rows):
        for j, (img, box, cx0, cw) in enumerate(split_cells(row)):
            draws[ri * 4 + j + 1] = (img, box, cx0, cw, ri)
    # sheet px -> canvas px: s, and per row an offset from that row's rest drawing
    r1 = draws[1][1]
    s = REST_SIZE / max(r1[2] - r1[0], r1[3] - r1[1])
    for _ in range(3):
        placed = {}
        for n, (img, box, cx0, cw, ri) in draws.items():
            rn = 1 if ri == 0 else 8
            rbox, rcx0 = draws[rn][1], draws[rn][2]
            # the rest drawing's own box maps onto drawing 1's place; this drawing keeps its offset from it in-cell
            dx = (box[0] - cx0) - (rbox[0] - rcx0); dy = box[1] - rbox[1]
            tx, ty = r1[0] + dx - box[0], r1[1] + dy - box[1]    # sheet px shift for this drawing, in row coords
            placed[n] = (img, tx, ty)
        # union, at scale s, relative to drawing 1's centre
        c1x, c1y = (r1[0] + r1[2]) / 2, (r1[1] + r1[3]) / 2
        ux0 = min(draws[n][1][0] + placed[n][1] for n in draws) - c1x; ux1 = max(draws[n][1][2] + placed[n][1] for n in draws) - c1x
        uy0 = min(draws[n][1][1] + placed[n][2] for n in draws) - c1y; uy1 = max(draws[n][1][3] + placed[n][2] for n in draws) - c1y
        need = max((ux1 - ux0) * s / (CANVAS - 2 * EDGE), (uy1 - uy0) * s / (CANVAS - 2 * EDGE))
        if need <= 1: break
        s /= need * 1.01
    # drawing 1's centre on the canvas: 256, shifted only as far as the union needs
    cx = CANVAS / 2; cy = CANVAS / 2
    cx = min(max(cx, EDGE - ux0 * s), CANVAS - EDGE - ux1 * s)
    cy = min(max(cy, EDGE - uy0 * s), CANVAS - EDGE - uy1 * s)
    out = {}
    for n, (img, tx, ty) in placed.items():
        M = np.array([[s, 0, cx + (tx - c1x) * s], [0, s, cy + (ty - c1y) * s]], np.float32)
        out[n] = warp(img, M, (CANVAS, CANVAS))
    # fixed part: a translation-only ECC against drawing 1 where something stays put
    notes = {}
    if fixed:
        b = bbox(out[1][..., 3] > 40)
        mask = np.zeros((CANVAS, CANVAS), np.uint8)
        mask[int(b[1] + (b[3] - b[1]) * fixed[1]):int(b[1] + (b[3] - b[1]) * fixed[3]), int(b[0] + (b[2] - b[0]) * fixed[0]):int(b[0] + (b[2] - b[0]) * fixed[2])] = 1
        ref = cv2.GaussianBlur(cv2.cvtColor(out[1][..., :3], cv2.COLOR_RGB2GRAY).astype(np.float32) * (out[1][..., 3] / 255), (0, 0), 1.5)
        for n in range(2, 8):
            img = cv2.GaussianBlur(cv2.cvtColor(out[n][..., :3], cv2.COLOR_RGB2GRAY).astype(np.float32) * (out[n][..., 3] / 255), (0, 0), 1.5)
            W = np.eye(2, 3, dtype=np.float32)
            try:
                cc, W = cv2.findTransformECC(ref, img, W, cv2.MOTION_TRANSLATION, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5), mask, 3)
            except cv2.error:
                notes[n] = 'ecc failed'; continue
            sh = float(np.hypot(W[0, 2], W[1, 2]))
            if cc > 0.75 and sh < 24:
                out[n] = warp(out[n], np.array([[1, 0, -W[0, 2]], [0, 1, -W[1, 2]]], np.float32), (CANVAS, CANVAS))
                notes[n] = f'ecc {cc:.2f} {sh:.1f}px'
            else:
                notes[n] = f'kept (ecc {cc:.2f} {sh:.1f}px)'
    edge = max(int(out[n][[0, -1], :, 3].max()) for n in out) + max(int(out[n][:, [0, -1], 3].max()) for n in out)
    Image.fromarray(out[1], 'RGBA').save(os.path.join(REST_OUT, f'tt{code}.png'), optimize=True)
    for n in range(2, 8):
        Image.fromarray(out[n], 'RGBA').save(os.path.join(FRAME_OUT, f'tt{code}f{n}.webp'), 'WEBP', quality=85, method=6, alpha_quality=90)
    tiles = []
    for n in range(1, 9):
        t = out[1] if n == 8 else out[n]
        bg = Image.new('RGBA', (CANVAS, CANVAS), NAVY + (255,)); bg.alpha_composite(Image.fromarray(t, 'RGBA'))
        tiles.append(np.array(bg.convert('RGB')))
    strip = np.hstack(tiles)
    Image.fromarray(strip).resize((strip.shape[1] // 3, strip.shape[0] // 3), Image.LANCZOS).save(os.path.join(TMP, f'{code}.jpg'), quality=86)
    print(code, 'scale', round(s, 3), 'rest centre', (round(cx), round(cy)), 'edge alpha', edge, notes, flush=True)


for code in (sys.argv[1:] or SYMS):
    process(code.upper())
