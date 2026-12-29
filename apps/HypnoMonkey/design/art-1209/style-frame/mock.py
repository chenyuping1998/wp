# -*- coding: utf-8 -*-
"""催眠猴 style frame 合成示意：新背景＋新盤框＋卡框（現有圖騰放在新卡上）＋新下注列底板與讀數牌，
和 v31 同尺寸（1440×900）並排。只用來給 Stone 選畫風，不是遊戲素材。

    /Applications/anaconda3/bin/python3 design/art-1209/style-frame/mock.py --bg a --high a --low a --frame a --console a --plate a
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DELIV = os.path.join(HERE, 'delivery')
SYM = os.path.join(APP, 'static/assets/sprites/hypnoSymbols')
FONT = os.path.join(APP, 'static/fonts/TitanOne.ttf')
V31 = os.path.join(APP, 'design/qa/1130-finalize/extra-built/layout-1440x900.png')

W, H = 1440, 900
CELL = 114
BX, BY = 378, 122           # board origin (same as v31 at 1440×900)
GRID = [  # the v31 screenshot's board, so both sides show the same spin
    ['h3', 'l2', 'h1', 'l3', 'l4', 'h4'],
    ['l4', 'h4', 'l1', 'h2', 'h5', 'l2'],
    ['l2', 'l1', 'h5', 'l4', 'l1', 'h2'],
    ['h1', 'l3', 'l4', 's', 'h4', 'l1'],
    ['l3', 'h2', 'l2', 'h1', 'l3', 'h3'],
]
LOW_FIELD = {'l1': (196, 140, 52), 'l2': (150, 40, 44), 'l3': (63, 127, 124), 'l4': (96, 62, 140)}
INK = (30, 22, 20)


def key(path):
    """magenta → alpha, with the magenta unmixed out of the edge pixels"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    m = np.array([255, 0, 255], np.float32)
    d = np.sqrt(((a - m) ** 2).sum(2))
    al = np.clip((d - 60) / (150 - 60), 0, 1)
    safe = np.maximum(al, 1e-3)[..., None]
    rgb = np.clip((a - (1 - al)[..., None] * m) / safe, 0, 255)
    out = np.dstack([rgb, al * 255]).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA')
    return im.crop(im.getbbox())


def nine(im, ins, size, scale=1.0):
    """nine-slice: ins=(l,t,r,b) source px; corners drawn at `scale`"""
    l, t, r, b = ins
    sw, sh = im.size
    tw, th = size
    L, T, R, B = [max(1, round(v * scale)) for v in ins]
    out = Image.new('RGBA', (tw, th))
    xs = [(0, l, 0, L), (l, sw - r, L, tw - R), (sw - r, sw, tw - R, tw)]
    ys = [(0, t, 0, T), (t, sh - b, T, th - B), (sh - b, sh, th - B, th)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
                continue
            piece = im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS)
            out.alpha_composite(piece, (dx0, dy0))
    return out


def runs(v):
    """[start, end) of the opaque runs along a 1-D alpha mask"""
    d = np.diff(np.concatenate([[0], v.astype(int), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def frame_geometry(im):
    """band inner edges (l,t,r,b) and corner slice sizes; corner rosettes sit centred on the rails"""
    al = np.asarray(im)[..., 3] > 128
    h, w = al.shape
    row, col = runs(al[h // 2]), runs(al[:, w // 2])
    (l0, l1), (r0, r1) = row[0], row[-1]
    (t0, t1), (b0, b1) = col[0], col[-1]
    edge = (l1, t1, w - r0, h - b0)
    # rosette centre = rail centreline at the corner; the corner piece spans twice that, plus 4 %
    cl, ct = (l0 + l1) / 2, (t0 + t1) / 2
    cr, cb = w - (r0 + r1) / 2, h - (b0 + b1) / 2
    k = 2.08
    slices = tuple(int(max(e, c * k)) for e, c in zip(edge, (cl, ct, cr, cb)))
    return edge, slices


def nine_at(im, slices, size, scale):
    return nine(im, slices, size, scale)


def recolour_field(card, rgb):
    """flood the flat field from the centre and tint it, keeping its light/dark steps"""
    a = np.asarray(card).astype(np.float32)
    h, w = a.shape[:2]
    c = a[h // 2, w // 2 - int(w * 0.36), :3]  # a field pixel left of a centred motif
    from collections import deque
    lum = a[..., :3].mean(2)
    ok = (np.abs(a[..., :3] - c).sum(2) < 120) & (a[..., 3] > 200)
    seen = np.zeros((h, w), bool)
    q = deque([(h // 2, w // 2 - int(w * 0.36))])
    while q:
        y, x = q.popleft()
        if y < 0 or x < 0 or y >= h or x >= w or seen[y, x] or not ok[y, x]:
            continue
        seen[y, x] = True
        q.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    ratio = (lum / max(c.mean(), 1))[..., None]
    tint = np.clip(np.array(rgb, np.float32) * ratio, 0, 255)
    a[..., :3] = np.where(seen[..., None], tint, a[..., :3])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def fit(im, box):
    w, h = im.size
    s = min(box[0] / w, box[1] / h)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)


def paste_c(dst, im, cx, cy):
    dst.alpha_composite(im, (round(cx - im.size[0] / 2), round(cy - im.size[1] / 2)))


def text_c(d, xy, s, size, fill, font=FONT):
    f = ImageFont.truetype(font, size)
    d.text(xy, s, font=f, fill=fill, anchor='mm')


def build(o):
    p = lambda stem, l: os.path.join(DELIV, f'{stem}-{l}.png')
    canvas = Image.new('RGBA', (W, H))
    # background: cover 1440×900
    bg = Image.open(p('bg-mg', o.bg)).convert('RGBA')
    s = max(W / bg.size[0], H / bg.size[1])
    bg = bg.resize((round(bg.size[0] * s), round(bg.size[1] * s)), Image.LANCZOS)
    canvas.alpha_composite(bg, (-(bg.size[0] - W) // 2, -(bg.size[1] - H) // 2))
    # board backing
    d = ImageDraw.Draw(canvas)
    d.rectangle([BX, BY, BX + 6 * CELL - 1, BY + 5 * CELL - 1], fill=o.backing)
    # cards + symbols
    high = key(p('card-high', o.high))
    low = key(p('card-low', o.low))
    redrawn = key(p('card-h1-redrawn', o.h1)) if o.h1 else None
    cs = round(CELL * 0.96)
    lowc = {k: fit(recolour_field(low, v), (cs, cs)) for k, v in LOW_FIELD.items()}
    highc = fit(high, (cs, cs))
    for r, row in enumerate(GRID):
        for c, n in enumerate(row):
            cx, cy = BX + c * CELL + CELL / 2, BY + r * CELL + CELL / 2
            if n == 's':
                paste_c(canvas, fit(Image.open(f'{SYM}/s.png').convert('RGBA'), (CELL * 1.1, CELL * 1.1)), cx, cy)
            elif n.startswith('l'):
                paste_c(canvas, lowc[n], cx, cy)
            elif n == 'h1' and redrawn is not None and o.h1_on_board:
                paste_c(canvas, fit(redrawn, (cs, cs)), cx, cy)
            else:
                paste_c(canvas, highc, cx, cy)
                sym = Image.open(f'{SYM}/{n}.png').convert('RGBA')
                sym = sym.crop(sym.getbbox())
                paste_c(canvas, fit(sym, (cs * 0.72, cs * 0.72)), cx, cy + 2)
    # frame: band ≈ 0.34 cell, opening = board
    fr = key(p('board-frame', o.frame))
    edge, slices = frame_geometry(fr)
    band = round(CELL * 0.34)
    sc = band / ((edge[0] + edge[2]) / 2)
    off = [round(e * sc) for e in edge]
    fw, fh = 6 * CELL + off[0] + off[2], 5 * CELL + off[1] + off[3]
    canvas.alpha_composite(nine(fr, slices, (fw, fh), sc), (BX - off[0], BY - off[1]))
    # logo (same place as v31)
    logo = Image.open(os.path.join(APP, 'static/assets/sprites/hypnoBrand/logo.png')).convert('RGBA')
    paste_c(canvas, fit(logo.crop(logo.getbbox()), (300, 120)), 720, 68)
    # cast (master pose, same height/place as v31)
    cast = Image.open(os.path.join(APP, 'design/cast_mg/master.png')).convert('RGBA')
    cast = cast.crop(cast.getbbox())
    cast = fit(cast, (400, 405))
    canvas.alpha_composite(cast, (1270 - cast.size[0] // 2, 724 - cast.size[1]))
    # bar: Hairpin v14 / Sumo arrangement
    con = key(p('bar-console', o.console))
    cw, ch = con.size
    cap = round(ch * 0.42)
    bar_y0, bar_h = 772, 104
    s_c = bar_h / ch
    canvas.alpha_composite(nine(con, (cap, cap, cap, cap), (1110, bar_h), s_c), (300, bar_y0))
    pl = key(p('readout-plate', o.plate))
    pw, ph = pl.size
    pins = round(ph * 0.3)
    dd = ImageDraw.Draw(canvas)

    def plate(x0, w, caption, value, cap_col):
        h = 70
        y0 = bar_y0 + (bar_h - h) // 2
        canvas.alpha_composite(nine(pl, (pins, pins, pins, pins), (w, h), h / ph * 0.9), (x0, y0))
        text_c(dd, (x0 + w / 2, y0 + 22), caption, 15, cap_col)
        text_c(dd, (x0 + w / 2, y0 + 47), value, 24, INK)

    def disc(cx, r, face=(245, 236, 214)):
        cy = bar_y0 + bar_h / 2
        dd.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill=INK)
        dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(226, 168, 60))
        dd.ellipse([cx - r + 7, cy - r + 7, cx + r - 7, cy + r - 7], fill=face)

    disc(352, 24)
    plate(392, 200, 'BALANCE', '$1,000.00', (122, 24, 32))
    plate(600, 150, 'WIN', '$0.00', (200, 30, 42))
    disc(790, 22)
    plate(822, 160, 'BET', '$1.00', (122, 24, 32))
    disc(1018, 22)
    disc(1150, 50, (200, 30, 42))
    disc(1262, 24)
    disc(1330, 24)
    # BUY BONUS placeholder sign from the high card
    sign = nine(highc, (cs // 3, cs // 3, cs // 3, cs // 3), (112, 128))
    canvas.alpha_composite(sign, (172, 760))
    text_c(dd, (228, 810), 'BUY', 22, INK)
    text_c(dd, (228, 838), 'BONUS', 20, INK)
    return canvas.convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    for k in ('bg', 'high', 'low', 'frame', 'console', 'plate'):
        ap.add_argument(f'--{k}', default='a')
    ap.add_argument('--h1', default='a', help='redrawn top-hat card candidate (empty to skip)')
    ap.add_argument('--h1-on-board', action='store_true')
    ap.add_argument('--backing', default='#2e1c2e')
    ap.add_argument('--out', default=None)
    o = ap.parse_args()
    o.backing = tuple(int(o.backing[i:i + 2], 16) for i in (1, 3, 5))
    m = build(o)
    tag = f"{o.bg}{o.high}{o.low}{o.frame}{o.console}{o.plate}"
    out = o.out or os.path.join(HERE, 'mock', f'mock_{tag}.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    m.save(out)
    print(out)


if __name__ == '__main__':
    main()
