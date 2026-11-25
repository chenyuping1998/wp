#!/usr/bin/env python3
"""Stage-B symbols → one framed set + the layers the game animates (2026-11-13).

Every card gets the SAME frame: premiums, the Pack and the Wild take the cream
frame of the picked H1, the lows take the indigo frame of the picked L3 (house
rule C3: framed premiums, one frame family). Each card's own interior is mapped
onto the master window, then the master frame is laid back on top.

For the settled-board idle the game draws a card in three layers so the frame
never moves (review 2026-11-13, "symbols not of satisfactory quality"):
  ground  flat colour of the card's field (drawn in code)
  subject the figure/object keyed off that ground, edge colour decontaminated,
          and continued under the frame band so a small move never bares an edge
  overlay the frame (Wild: + WILD ribbon; Scatter: SCATTER ribbon)
The full card the reels use while spinning IS ground + subject + overlay, so the
switch from spin to idle cannot pop.

Run: /Applications/anaconda3/bin/python3 收圖_B/build_game_B.py [--candidates]
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

H = Path(__file__).resolve().parents[1]
A = H / '收圖_A'
B = H / '收圖_B'
FINAL = B / 'final'; FINAL.mkdir(parents=True, exist_ok=True)
CAND = B / 'game'; CAND.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(A))
N = 512

PICKS = {  # Stone 2026-11-13: stage A 「照你推薦的」; stage B = Claude's recommendation until Stone answers
    'H1': H / '選定/H1.png', 'L3': H / '選定/L3.png', 'W': H / '選定/W.png',
    'H2': H / '生圖/B/B_H2_候選1.png', 'H3': H / '生圖/B/B_H3_候選1.png', 'H4': H / '生圖/B/B_H4_候選1.png',
    'P': H / '生圖/B/B_P_候選1.png', 'L1': H / '生圖/B/B_L1_候選2.png', 'L2': H / '生圖/B/B_L2_候選1.png',
    'L4': H / '生圖/B/B_L4_候選2.png', 'L5': H / '生圖/B/B_L5_候選1.png',
}
pick_file = B / 'picks.json'
if pick_file.exists():
    for k, v in json.loads(pick_file.read_text()).items():
        PICKS[k] = H / v
HI = ('H1', 'H2', 'H3', 'H4', 'P', 'W')


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def window(a):
    """Inner edge of the inner ink line per side (end of the 2nd dark run): l, t, r, b (exclusive)."""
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


class Master:
    def __init__(self, path):
        self.a = load(path); self.n = self.a.shape[0]
        self.w = window(self.a); self.g = ground_of(self.a, self.w)
        l, t, r, b = self.w; n = self.n
        yy, xx = np.mgrid[0:n, 0:n]
        outside = (xx < l) | (xx >= r) | (yy < t) | (yy >= b)
        # the master's own field colour where its inner line wobbles outward stays see-through
        self.ring = outside & (dist(self.a, self.g) > 40)
        self.ring_a = self.ring.astype(np.float32)  # 1254 → 512 downscale anti-aliases the cut


def reframe(src, m, pad=10):
    """Card interior mapped onto the master window (+pad under the ring), RGB float n×n, own ground."""
    a = load(src)
    if a.shape[0] != m.n:
        a = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((m.n, m.n), Image.LANCZOS)).astype(np.float32)
    w = window(a); g = ground_of(a, w)
    l, t, r, b = w; L, T, R, Bm = m.w
    sx = (R - L) / (r - l); sy = (Bm - T) / (b - t)
    crop = Image.fromarray(a[t - pad:b + pad, l - pad:r + pad].astype(np.uint8))
    cw = round((r - l + 2 * pad) * sx); ch = round((b - t + 2 * pad) * sy)
    crop = np.asarray(crop.resize((cw, ch), Image.LANCZOS)).astype(np.float32)
    out = m.a.copy()
    ox = L - round(pad * sx); oy = T - round(pad * sy)
    out[oy:oy + ch, ox:ox + cw] = crop
    return out, g


def key_subject(card, g, win, pad_px, extend=True):
    """Subject RGBA (straight alpha) keyed off ground g inside window, continued under the band."""
    n = card.shape[0]; l, t, r, b = win
    d = dist(card, g)
    inside = np.zeros((n, n), bool); inside[t:b, l:r] = True
    # The silhouette, not the colour, decides what is ground: the artist uses the
    # field colour as a mid-tone inside objects too (the mic stand), so keying by
    # colour alone punched holes in them. Non-ground pixels, closed over small
    # gaps in the ink line, holes filled -> silhouette. Enclosed real holes (the
    # mug handle) stay in the subject; they are field colour on a flat field.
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
    # slivers of the card's own inner ink line (where it wobbled into the window)
    # are not subject: a piece that never reaches 14 px inside the window goes
    sub = alpha > 0.05
    lab2, k2 = ndimage.label(sub)
    deep = np.zeros((n, n), bool); deep[t + 14:b - 14, l + 14:r - 14] = True
    live = np.unique(lab2[deep & sub])
    keep2 = np.zeros(k2 + 1, bool); keep2[live] = True; keep2[0] = False
    drop = sub & ~keep2[lab2]
    alpha[drop] = 0; rgb[drop] = g
    # the outermost 6 px of the window are the frame line's anti-aliased edge,
    # never subject (a sliver there rode along with the subject); a figure cut by
    # the frame is continued from just inside it below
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


def over_ring(m):
    rgba = np.dstack([m.a, m.ring_a * 255])
    return to512(rgba)


def flat(g, n):
    return np.dstack([np.broadcast_to(g, (n, n, 3)), np.full((n, n), 255.0)])


def comp(*layers):
    out = layers[0].copy()
    for im in layers[1:]:
        out.alpha_composite(im)
    return out


def lum512(im):
    a = np.asarray(im.convert('RGBA')).astype(float); w = a[..., 3] / 255
    return round(float((luma(a) * w).sum() / max(w.sum(), 1)), 1)


import build_game_A as GA  # ribbon(), star_plate(), down()  (writes stage-A outputs again; harmless)

MHI = Master(PICKS['H1']); MLO = Master(PICKS['L3'])
FR_HI = over_ring(MHI); FR_LO = over_ring(MLO)
PAD = 70  # px at 1254, a little over the band width
report = {'window_uv': {}, 'ground': {}, 'luma': {}}


def build(code, src):
    m = MHI if code in HI else MLO
    card, g = reframe(src, m)
    # busts and the mast are cut by the frame and get continued under it; the
    # lows, the Pack float inside the window and must not grow smears
    sub = key_subject(card, g, m.w, PAD, extend=code in ('H1', 'H2', 'H3', 'H4', 'W'))
    sub512 = to512(sub)
    ground512 = Image.new('RGBA', (N, N), tuple(int(v) for v in g) + (255,))
    over = FR_HI if m is MHI else FR_LO
    if code == 'W':
        over = comp(over, GA.ribbon('WILD', GA.INK, GA.INK, GA.YELLOW, GA.YELLOW, y0=388, y1=472, x0=40, x1=472, size0=74))
    full = comp(ground512, sub512, over)
    l, t, r, b = m.w
    return full, sub512, over, [int(v) for v in g], [l / m.n, t / m.n, r / m.n, b / m.n]


if '--candidates' in sys.argv:
    for c in ('H2', 'H3', 'H4', 'P', 'L1', 'L2', 'L4', 'L5'):
        for j in (1, 2):
            full, *_ = build(c, H / f'生圖/B/B_{c}_候選{j}.png')
            full.save(CAND / f'{c}_c{j}.png')
            report['luma'][f'{c}_c{j}'] = lum512(full)

for code, src in PICKS.items():
    full, sub, over, g, wuv = build(code, src)
    full.save(FINAL / f'{code.lower()}.png'); sub.save(FINAL / f'{code.lower()}_sub.png')
    report['ground'][code] = g; report['window_uv'][code] = [round(v, 4) for v in wuv]; report['luma'][code] = lum512(full)
FR_HI.save(FINAL / 'frame_hi.png'); FR_LO.save(FINAL / 'frame_lo.png')
build('W', PICKS['W'])[2].save(FINAL / 'w_over.png')

# Scatter: star plate (rigid) + deck (moves) + SCATTER ribbon (rigid), all at the 0.96 badge scale
deck = Image.open(A / 'game/S_raw_c2.png').convert('RGBA'); deck = deck.crop(deck.getbbox())
dw = 286; dh = round(deck.height * dw / deck.width)
deck = deck.convert('RGBa').resize((dw, dh), Image.LANCZOS).convert('RGBA')
def badge(im):
    small = GA.down(im, int(N * 0.96)); out = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    out.alpha_composite(small, ((N - small.width) // 2, (N - small.height) // 2 + 4)); return out
s_plate = badge(GA.star_plate())
dl = Image.new('RGBA', (N, N), (0, 0, 0, 0)); dl.alpha_composite(deck, ((N - dw) // 2, 230 - dh // 2)); s_sub = badge(dl)
s_over = badge(GA.ribbon('SCATTER', GA.RED, GA.RED_DEEP, GA.PAPER, GA.PAPER, tails=True))
s_full = comp(s_plate, s_sub, s_over)
s_plate.save(FINAL / 's_plate.png'); s_sub.save(FINAL / 's_sub.png'); s_over.save(FINAL / 's_over.png'); s_full.save(FINAL / 's.png')
comp(s_plate, s_sub).save(FINAL / 's_icon.png')  # Buy tile icon, no SCATTER word
report['luma']['S'] = lum512(s_full)
(B / 'layers.json').write_text(json.dumps(report, indent=1, ensure_ascii=False))
print(json.dumps(report['luma']))
