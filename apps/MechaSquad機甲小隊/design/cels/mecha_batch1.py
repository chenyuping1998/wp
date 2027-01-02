"""Mecha Squad 第 0、1 批收圖：抽色票、縮到點網格，拼 1920x1080 真盤面樣張。

    python design/cels/mecha_batch1.py <預覽輸出資料夾> [--retune]

來源 source/mecha-squad/batch0、batch1（生圖原檔，不改）；輸出 design/palette_mecha.json、source/mecha-squad/cut/<代號>.png（1x）。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mecha_common as mc

B0, B1 = mc.SRC / 'batch0', mc.SRC / 'batch1'
CW, CH, Z = 64, 42, 3
PILOT = {k: B0 / f'{k}-direction.png' for k in ('P1', 'P2', 'P3')}
MECH = {'M1-1': (B0 / 'M1-small.png', 54, 38), 'M2-1': (B0 / 'M2-small.png', 54, 38), 'M3-1': (B0 / 'M3-small.png', 54, 38),
        'M1-2': (B0 / 'M1-direction.png', 116, 80), 'M2-2': (mc.SRC / 'batch2' / 'ref_M2-mid.png', 116, 80),
        'M3-2': (B0 / 'M3-direction-v2.png', 116, 80), 'M4-3': (mc.SRC / 'batch2' / 'ref_TI.png', 184, 118)}


def ban(path):
    key_is_pink = np.array(Image.open(path).convert('RGB'))[5, 5][1] < 60
    if 'CORE' in path.stem:
        return ()
    return mc.PINKS if key_is_pink or 'bg' not in path.stem else mc.PINKS + mc.GREENS


def newest(code):
    v2 = B1 / f'{code}-v2.png'
    return v2 if v2.exists() else B1 / f'{code}.png'


def sample():
    rng, px = np.random.default_rng(1), []
    for f in [*PILOT.values(), *(m[0] for m in MECH.values()), *sorted(B1.glob('S1-*.png'))]:
        a = np.array(Image.open(f).convert('RGBA')) if 'bg-main' in f.stem else mc.keyed(f)
        s = a[a[..., 3] > 0][:, :3]
        px.append(s[rng.integers(0, len(s), 9000 if 'bg-main' in f.stem else 5000)])
    return np.concatenate(px).astype(float)


def part(a, box, w=None, h=None, no=()):
    t, b, l, r = box
    s = max((b - t) / h if h else 0, (r - l) / w if w else 0)
    return mc.to_rgba(mc.grid(a, t, b, l, r, round((r - l) / s), round((b - t) / s), ban=no))


def fit(path, w, h):
    a = mc.keyed(path)
    return part(a, mc.bbox(a), w, h, ban(path))


def paste(cv, src, x, y, z=Z):
    im = Image.fromarray(src).resize((src.shape[1] * z, src.shape[0] * z), Image.NEAREST)
    cv.alpha_composite(im, (int(x), int(y)))


def card(base, edge):
    c = np.zeros((CH - 2, CW - 2, 4), np.uint8)
    c[..., :3], c[..., 3] = mc.rgb(base), 255
    c[[0, -1]] = c[:, [0, -1]] = mc.rgb('ink1') + (255,)
    c[1, 1:-1] = mc.rgb(edge) + (255,)
    return c


def glass(cv):
    """第五版下注列示意，只看字和按鈕壓在背景上清不清楚"""
    ov, f = Image.new('RGBA', cv.size), lambda n: ImageFont.truetype('arialbd.ttf', n)
    d = ImageDraw.Draw(ov)
    for pts in ([(40, 880), (250, 895), (250, 1005), (40, 1020)], [(1590, 895), (1790, 880), (1790, 1020), (1590, 1005)],
                [(1805, 880), (1880, 880), (1880, 945), (1805, 945)], [(1805, 955), (1880, 955), (1880, 1020), (1805, 1020)]):
        d.polygon(pts, fill=(10, 12, 16, 110), outline=(255, 255, 255, 200))
    d.text((145, 950), 'BUY', font=f(44), fill='white', anchor='mm')
    d.ellipse((1655, 915, 1725, 985), outline='white', width=8)
    for x, a, b in ((40, 'BALANCE', '1,000.00'), (890, 'WIN', '0.00'), (1640, 'BET', '1.00')):
        d.text((x, 1045), a, font=f(20), fill=mc.rgb('amber2') + (255,), anchor='lm')
        d.text((x + len(a) * 15 + 12, 1045), b, font=f(26), fill='white', anchor='lm', stroke_width=2, stroke_fill=(10, 12, 16, 160))
    cv.alpha_composite(ov)


def stage(cut, rows, mechs, who, out):
    cv = Image.new('RGBA', (1920, 1080))
    bg = Image.fromarray(cut['bg-main'][15:285, 16:496]).copy()
    for k, x, y in (('fan', 391, 5), ('lamp', 458, 1), ('arm', 8, 20), ('hook', 18, 41)):
        bg.alpha_composite(Image.fromarray(cut[k][:, ::-1] if k == 'arm' else cut[k]), (x, y))
    # 暫代碼頭：駕駛員不能踩在海上，正式的等 S1-bg-main-v2（圖裡已經有碼頭時這段不跑）
    if not (B1 / 'S1-bg-main-v2.png').exists():
        d = ImageDraw.Draw(bg)
        d.rectangle((393, 206, 480, 270), fill=mc.rgb('steel0') + (255,))
        d.rectangle((393, 206, 480, 209), fill=mc.rgb('ivory0') + (255,))
        d.rectangle((393, 210, 480, 211), fill=mc.rgb('ink1') + (255,))
    paste(cv, np.array(bg), 0, 0, 4)
    cv.alpha_composite(Image.new('RGBA', cv.size, mc.rgb('ink1') + (56,)))  # 背景壓暗一點，盤面和人物才是主角
    bw, bh = 5 * CW * Z, 5 * CH * Z
    bx, by = (1920 - bw) // 2, 150
    cv.alpha_composite(Image.new('RGBA', (bw, bh), mc.rgb('ink1') + (255,)), (bx, by))
    low, high, hot = card('bay0', 'bay1'), card('bay1', 'bay2'), card('tan0', 'tan1')
    for r, row in enumerate(rows):
        for c, s in enumerate(row.split()):
            x, y = bx + c * CW * Z, by + r * CH * Z
            if s == 'W':
                paste(cv, cut['W'], x, y)
                continue
            paste(cv, {'H1': high, 'S': hot}.get(s, low), x + Z, y + Z)
            if s in cut:
                v = cut[s]
                paste(cv, v, x + (CW - v.shape[1]) // 2 * Z, y + (CH - v.shape[0]) // 2 * Z)
    for k, r, c, n in mechs:
        v = cut[k]
        if n > 1:  # 機甲佔的格子是一塊空的停機坪，下面沒有獎圖
            pad = Image.new('RGBA', ((n * CW - 2) * Z, (n * CH - 2) * Z), mc.rgb('bay0') + (255,))
            ImageDraw.Draw(pad).rectangle((0, 0, pad.width - 1, pad.height - 1), outline=mc.rgb('amber1') + (255,), width=Z)
            cv.alpha_composite(pad, (bx + (c * CW + 1) * Z, by + (r * CH + 1) * Z))
        paste(cv, v, bx + (c * CW + (n * CW - v.shape[1]) // 2) * Z, by + ((r + n) * CH - v.shape[0] - 1) * Z)
    corner, top, left = cut['frame']
    n, ty, lx, p = corner.shape[0], top.shape[0], left.shape[1], top.shape[1]
    for x in range(bx, bx + bw, p * Z):
        k = min(p, (bx + bw - x) // Z)
        paste(cv, top[:, :k], x, by - ty * Z)
        paste(cv, top[::-1, :k], x, by + bh)
    p = left.shape[0]
    for y in range(by, by + bh, p * Z):
        k = min(p, (by + bh - y) // Z)
        paste(cv, left[:k], bx - lx * Z, y)
        paste(cv, left[:k, ::-1], bx + bw, y)
    o = 4
    for fx in (0, 1):
        for fy in (0, 1):
            paste(cv, corner[::-1 if fy else 1, ::-1 if fx else 1], bx + bw + (lx + o - n) * Z if fx else bx - (lx + o) * Z,
                  by + bh + (ty + o - n) * Z if fy else by - (ty + o) * Z)
    v = cut[who]
    paste(cv, v, 1695 - v.shape[1] * Z // 2, 866 - v.shape[0] * Z)
    glass(cv)
    cv.convert('RGB').save(out)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if '--retune' in sys.argv or not mc.PAL_FILE.exists():
        mc.tune(sample())
    cut = {k: fit(p, 999, 150) for k, p in PILOT.items()}
    cut.update({k: fit(*v) for k, v in MECH.items()})
    for k in ('H1', 'L2', 'S'):
        cut[k] = fit(B1 / f'S1-{k}.png', 40, 38)
    cut['CORE'] = fit(B1 / 'S1-CORE.png', 60, 38)
    a = mc.keyed(newest('S1-W'))
    t, b, l, r = mc.bbox(a)
    cut['W'] = mc.to_rgba(mc.grid(a, t, b, l, r, CW, CH, ban=mc.PINKS))
    a = mc.keyed(newest('S1-frame'))
    f = mc.to_rgba(mc.grid(a, 0, 1254, 0, 1254, 96, 96, ban=mc.PINKS))
    ys, xs = np.nonzero(f[:, 50, 3])[0], np.nonzero(f[60, :, 3])[0]
    c = f[:20, :20]
    ct, cb, cl, cr = mc.bbox(c)
    studs = np.abs(np.diff(f[ys].astype(int).sum((0, 2))))
    print('bars top/left', len(ys), len(xs), 'corner', cb - ct, cr - cl, 'col change', studs[20:60])
    cut['frame'] = (c[ct:cb, cl:cr], f[ys[0]:ys[-1] + 1, 32:62], f[32:60, xs[0]:xs[-1] + 1])
    a = np.array(Image.open(newest('S1-bg-main')).convert('RGBA'))
    H, W = a.shape[:2]
    keep = round(H * 512 / 300)
    cut['bg-main'] = mc.to_rgba(mc.grid(a, 0, H, (W - keep) // 2, (W + keep) // 2, 512, 300, opaque=True, ban=mc.PINKS))
    a = mc.keyed(B1 / 'S1-bg-parts.png')
    my, mx = int(H * .41), int(W * .55)
    for k, (y0, y1, x0, x1), size in (('arm', (0, my, 0, mx), (84, None)), ('hook', (my, H, 0, mx), (None, 70)),
                                     ('fan', (0, int(H * .5), mx, W), (40, None)), ('lamp', (int(H * .55), H, mx, W), (18, None))):
        q = np.zeros_like(a)
        q[y0:y1, x0:x1] = a[y0:y1, x0:x1]
        cut[k] = part(q, mc.bbox(q), *size, no=mc.PINKS)
    for k, v in cut.items():
        mc.save(f if k == 'frame' else v, mc.CUT / f'{k}.png')
        if k != 'frame':
            m = v[..., 3] > 0
            print(f'{k:8} {v.shape[1]}x{v.shape[0]}  luma {(v[m][:, :3] @ [.299, .587, .114]).mean():.0f}  colours {len(np.unique(v[m], axis=0))}')
    grid = ['H1 L2 L2 L2 H1', 'L2 H1 L2 CORE L2', 'L2 CORE W L2 S', 'H1 L2 L2 H1 L2', 'L2 H1 L2 L2 L2']
    stage(cut, grid, [('M1-1', 1, 2, 1)], 'P1', out / 'stage_1x1.png')
    stage(cut, ['H1 L2 L2 L2 H1', 'L2 H1 L2 CORE L2', 'W W W L2 S', 'H1 L2 L2 H1 L2', 'L2 H1 L2 L2 L2'], [('M2-2', 1, 1, 2)], 'P2', out / 'stage_2x2.png')
    stage(cut, ['H1 L2 L2 L2 H1', 'L2 H1 L2 CORE L2', 'L2 W W L2 S', 'H1 W W H1 L2', 'L2 H1 L2 L2 L2'], [('M4-3', 2, 1, 3)], 'P3', out / 'stage_3x3.png')
    print(len(mc.PAL), 'colours')


if __name__ == '__main__':
    main()
