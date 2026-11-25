# -*- coding: utf-8 -*-
"""Static Shift: the seven frame acts (work/final_<SYM>.npz) -> subject layers the game can swap in.

The game draws a premium/feature card as ground + SUBJECT + frame overlay (src/game/symbolLayers.ts), and the
idle/win act swaps only the SUBJECT. So every drawing f2..f7 has to become a layer with EXACTLY the geometry of
the shipped `<sym>_sub.png` (512 x 512). This replays the chain of
design/審核修正_20261113/收圖_B/build_game_B.py (window -> reframe onto the master window -> key_subject -> to512;
the Scatter deck: crop to the deck's box -> 286 px wide at y 230 -> 0.96 badge). That file cannot be imported (it
rebuilds and rewrites its outputs at import time, and that folder is read-only for this job), so the functions
it uses are copied below verbatim; the only change is that the window and ground colour are measured ONCE on the
picked 1254 px card and reused for every drawing, so all eight drawings key against the same field.

Proof of geometry: the same chain run on `orig` (the resting card inside the npz) is diffed against the shipped
`<sym>_sub.png`; numbers go to frames/export_report.json and stdout.

    /Applications/anaconda3/bin/python3 export_game_frames.py [--dry]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
HB = APP / 'design/審核修正_20261113'
SHIPPED = APP / 'static/assets/sprites/staticShiftSymbols1113'
OUT = SHIPPED / 'frames'
QA = HERE / 'work/export'  # proof images + report (not shipped)
N = 512
PAD = 70
CODES = ('H1', 'H2', 'H3', 'H4', 'W', 'P', 'S')
EXTEND = ('H1', 'H2', 'H3', 'H4', 'W')  # build_game_B: busts and the mast are continued under the frame band
DRY = '--dry' in sys.argv


# ---- copied from build_game_B.py (2026-11-13), unchanged ------------------------------------------------------
def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def window(a):
    n = a.shape[0]; L = luma(a)
    def band(line):
        dark = line < 36; runs = 0; i = 0; lim = int(n * 0.12)
        while i < lim:
            if dark[i]:
                j = i
                while j < lim and dark[j]: j += 1
                runs += 1
                if runs == 2: return j
                i = j
            else: i += 1
        return -1
    cols = range(n // 3, 2 * n // 3, 7)
    top = int(np.median([band(L[:, c]) for c in cols]))
    bot = int(np.median([band(L[::-1, c]) for c in cols]))
    lef = int(np.median([band(L[r, :]) for r in cols]))
    rig = int(np.median([band(L[r, ::-1]) for r in cols]))
    assert min(top, bot, lef, rig) > 0, 'frame not found'
    return lef, top, n - rig, n - bot


def ground_of(a, w):
    l, t, r, b = w
    ring = np.concatenate([a[t:t + 10, l:r].reshape(-1, 3), a[b - 10:b, l:r].reshape(-1, 3),
                           a[t:b, l:l + 10].reshape(-1, 3), a[t:b, r - 10:r].reshape(-1, 3)])
    q = (ring // 6).astype(int); key = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, cnt = np.unique(key, return_counts=True)
    sel = key == vals[cnt.argmax()]
    return ring[sel].mean(0)


def dist(a, g):
    return np.sqrt(((a - g) ** 2).sum(-1))


def key_subject(card, g, win, pad_px, extend=True):
    n = card.shape[0]; l, t, r, b = win
    d = dist(card, g)
    inside = np.zeros((n, n), bool); inside[t:b, l:r] = True
    win_ng = (d >= 22)[t:b, l:r]
    closed = ndimage.binary_closing(win_ng, structure=np.ones((3, 3), bool), iterations=3, border_value=0)
    sil = ndimage.binary_fill_holes(closed)
    labs, ks = ndimage.label(sil)
    if ks:
        areas = ndimage.sum(np.ones_like(labs), labs, index=np.arange(1, ks + 1))
        small = np.zeros(ks + 1, bool); small[1:] = areas < 80
        sil &= ~small[labs]
    bg = np.zeros((n, n), bool); bg[t:b, l:r] = ~sil
    near = ndimage.binary_dilation(bg, iterations=3) & ~bg
    alpha = np.ones((n, n), np.float32)
    alpha[bg] = 0
    alpha[near] = np.clip((d[near] - 14) / 32, 0, 1)
    alpha[~inside] = 0
    rgb = card.copy()
    m = (alpha > 0.02) & (alpha < 1)
    rgb[m] = np.clip((card[m] - (1 - alpha[m, None]) * g) / alpha[m, None], 0, 255)
    sub = alpha > 0.05
    lab2, k2 = ndimage.label(sub)
    deep = np.zeros((n, n), bool); deep[t + 14:b - 14, l + 14:r - 14] = True
    live = np.unique(lab2[deep & sub])
    keep2 = np.zeros(k2 + 1, bool); keep2[live] = True; keep2[0] = False
    drop = sub & ~keep2[lab2]
    alpha[drop] = 0; rgb[drop] = g
    e = 7
    strip = np.zeros((n, n), bool); strip[t:b, l:r] = True; strip[t + e - 1:b - e + 1, l + e - 1:r - e + 1] = False
    alpha[strip] = 0; rgb[strip] = g
    rgba = np.dstack([rgb, alpha * 255])
    if not extend:
        return rgba
    for side in ('b', 'l', 'r', 't'):
        if side == 'b':
            src = rgba[b - e - 1]; hit = src[:, 3] > 128
            for y in range(b - e, min(n, b + pad_px)): rgba[y, hit] = src[hit]
        if side == 't':
            src = rgba[t + e]; hit = src[:, 3] > 128
            for y in range(max(0, t - pad_px), t + e): rgba[y, hit] = src[hit]
        if side == 'l':
            src = rgba[:, l + e]; hit = src[:, 3] > 128
            for x in range(max(0, l - pad_px), l + e): rgba[hit, x] = src[hit]
        if side == 'r':
            src = rgba[:, r - e - 1]; hit = src[:, 3] > 128
            for x in range(r - e, min(n, r + pad_px)): rgba[hit, x] = src[hit]
    return rgba


def to512(rgba):
    im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8))
    return im.convert('RGBa').resize((N, N), Image.LANCZOS).convert('RGBA')


def down(im, size):  # build_game_A.down
    return im.convert('RGBa').resize((size, size) if isinstance(size, int) else size, Image.LANCZOS).convert('RGBA')
# ----------------------------------------------------------------------------------------------------------------


class MasterHi:
    """build_game_B.Master for the cream premium frame (picked H1); only .a, .n, .w are needed here."""
    def __init__(self):
        self.a = load(HB / '選定/H1.png'); self.n = self.a.shape[0]; self.w = window(self.a)


MHI = MasterHi()


def reframe_with(a, w, m, pad=10):
    """build_game_B.reframe, with the card's window measured once on the picked card (same numbers for every drawing)."""
    if a.shape[0] != m.n:
        a = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((m.n, m.n), Image.LANCZOS)).astype(np.float32)
    l, t, r, b = w; L, T, R, Bm = m.w
    sx = (R - L) / (r - l); sy = (Bm - T) / (b - t)
    crop = Image.fromarray(a[t - pad:b + pad, l - pad:r + pad].astype(np.uint8))
    cw = round((r - l + 2 * pad) * sx); ch = round((b - t + 2 * pad) * sy)
    crop = np.asarray(crop.resize((cw, ch), Image.LANCZOS)).astype(np.float32)
    out = m.a.copy()
    ox = L - round(pad * sx); oy = T - round(pad * sy)
    out[oy:oy + ch, ox:ox + cw] = crop
    return out


def flatten(rgba, under):
    """A drawing's few see-through pixels (only in the frame band, outside the window) over the resting card."""
    a = rgba[..., 3:4].astype(np.float32) / 255
    return rgba[..., :3].astype(np.float32) * a + under[..., :3].astype(np.float32) * (1 - a)


def card_layer(code, rgba768, orig768):
    ref = load(HB / f'選定/{code}.png')
    w = window(ref); g = ground_of(ref, w)  # exactly what build_game_B measured on the 1254 card
    card = reframe_with(flatten(rgba768, orig768), w, MHI)
    return to512(key_subject(card, g, MHI.w, PAD, extend=code in EXTEND))


# Scatter: the shipped deck is 收圖_A/game/S_raw_c2.png cropped to its alpha box, 286 px wide, centred at y 230 on
# 512, then the 0.96 badge. A drawing may reach a little past the resting deck's box (the lid lifts), so the crop is
# widened by 43 source px a side, which is exactly 11 px at the deck's 286/1118 = 11/43 scale; vertically the same
# scale is kept with a float box. The resting layer comes out identical either way (the extra margin is empty).
S_RAW = HB / '收圖_A/game/S_raw_c2.png'


def s_layer(rgba768):
    raw = Image.open(S_RAW).convert('RGBA')
    x0, y0, x1, y1 = raw.getbbox()
    bw, bh = x1 - x0, y1 - y0
    dw = 286; dh = round(bh * dw / bw)
    sxk, syk = bw / dw, bh / dh  # source px per target px
    M = 11
    big = Image.fromarray(rgba768).convert('RGBa').resize((raw.width, raw.height), Image.LANCZOS)
    box = (x0 - M * sxk, y0 - M * syk, x1 + M * sxk, y1 + M * syk)
    assert box[0] >= 0 and box[1] >= 0 and box[2] <= raw.width and box[3] <= raw.height, box
    deck = big.resize((dw + 2 * M, dh + 2 * M), Image.LANCZOS, box=box).convert('RGBA')
    dl = Image.new('RGBA', (N, N), (0, 0, 0, 0)); dl.alpha_composite(deck, ((N - dw) // 2 - M, 230 - dh // 2 - M))
    small = down(dl, int(N * 0.96)); out = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    out.alpha_composite(small, ((N - small.width) // 2, (N - small.height) // 2 + 4))
    return out


def premul(im):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    return np.dstack([a[..., :3] * a[..., 3:4] / 255, a[..., 3]])


def diff(a, b):
    d = np.abs(premul(a) - premul(b))
    return {'mean': round(float(d.mean()), 3), 'max': int(d.max()), 'px_over_16': int((d.max(-1) > 16).sum()),
            'px_over_48': int((d.max(-1) > 48).sum()), 'alpha_mean': round(float(d[..., 3].mean()), 3)}


def export(code):
    npz = np.load(HERE / f'work/final_{code}.npz')
    orig = npz['orig']
    make = s_layer if code == 'S' else (lambda x: card_layer(code, x, orig))
    rest = make(orig)
    shipped = Image.open(SHIPPED / f'{code.lower()}_sub.png').convert('RGBA')
    rep = {'orig_vs_shipped': diff(rest, shipped)}
    files = []
    for n in range(2, 8):
        layer = make(npz[f'f{n}'])
        rep[f'f{n}_vs_rest'] = diff(layer, rest)
        if not DRY:
            OUT.mkdir(parents=True, exist_ok=True)
            p = OUT / f'{code.lower()}_f{n}_sub.webp'
            layer.save(p, 'WEBP', quality=90, alpha_quality=100, method=6, exact=False)
            files.append(p)
            back = Image.open(p).convert('RGBA')
            rep[f'f{n}_webp_vs_png'] = diff(back, layer)
    QA.mkdir(parents=True, exist_ok=True)
    rest.save(QA / f'{code.lower()}_rest_from_orig.png')
    rep['bytes'] = sum(p.stat().st_size for p in files)
    return rep


if __name__ == '__main__':
    report = {}
    for c in CODES:
        report[c] = export(c)
        r = report[c]
        print(c, 'orig->layer vs shipped', r['orig_vs_shipped'], 'bytes', r['bytes'])
    total = sum(r['bytes'] for r in report.values())
    report['total_bytes'] = total
    print('total webp bytes', total)
    (QA / 'export_report.json').write_text(json.dumps(report, indent=1))
