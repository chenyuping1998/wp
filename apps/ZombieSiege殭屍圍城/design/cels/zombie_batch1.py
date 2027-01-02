"""Zombie Siege 第 0、1 批收圖 → 鎖色票 → 縮到點網格 → 1920×1080 盤面樣張。

    python zombie_batch1.py <預覽輸出資料夾> [--retune]

來源  design/source/zombie-siege/batch0、batch1（生圖原檔，不改）
輸出  design/palette_zombie.json（沒有檔案或加 --retune 才重抽）、source/zombie-siege/cut/<代號>.png（1x）
預覽只放暫存，不進專案。缺 B1-H1 時以 L1 代替並印出來。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import zombie_common as zc

B0, B1 = zc.SRC / 'batch0', zc.SRC / 'batch1'
FIG = {'SH': B1 / 'SH-ref-v2.png', 'CH': B1 / 'CH-ref-v2.png', 'CR': B1 / 'CR-ref-v2.png',
       'ZO': B1 / 'ZO-ref-v2.png', 'ZC': B0 / 'ZC-direction.png', 'ZJ': B1 / 'ZJ-ref-v2.png'}
CW, CH, Z = 64, 48, 3


def ban_of(path):
    return zc.PINKS if np.array(Image.open(path).convert('RGB'))[5, 5][1] < 60 else zc.GREENS


def sample():
    rng = np.random.default_rng(1)
    px = []
    for f in [*FIG.values(), *sorted(B1.glob('B1-*.png'))]:
        a = np.array(Image.open(f).convert('RGBA')) if 'bg' in f.stem else zc.keyed(f)
        s = a[a[..., 3] > 0][:, :3]
        px.append(s[rng.integers(0, len(s), 9000 if 'bg' in f.stem else 5000)])
    return np.concatenate(px).astype(float)


def fit(path, w, h, bottom=False):
    """等比縮進 w×h 點，置中（bottom＝貼底）"""
    a = zc.keyed(path)
    t, b, l, r = zc.bbox(a)
    s = max((b - t) / h, (r - l) / w)
    hh, ww = max(1, round((b - t) / s)), max(1, round((r - l) / s))
    out = np.full((h, w), -1, int)
    y, x = h - hh if bottom else (h - hh) // 2, (w - ww) // 2
    out[y:y + hh, x:x + ww] = zc.grid(a, t, b, l, r, ww, hh, ban=ban_of(path))
    return zc.to_rgba(out)


def stretch(path, w, h):
    a = zc.keyed(path)
    t, b, l, r = zc.bbox(a)
    return zc.to_rgba(zc.grid(a, t, b, l, r, w, h, ban=ban_of(path)))


def paste(cv, src, x, y, z=Z):
    im = Image.fromarray(src).resize((src.shape[1] * z, src.shape[0] * z), Image.NEAREST)
    cv.alpha_composite(im, (int(x), int(y)))


def card(base, edge):
    c = np.zeros((44, 60, 4), np.uint8)
    c[..., :3], c[..., 3] = zc.rgb(base), 255
    c[[0, -1]] = c[:, [0, -1]] = zc.rgb('ink0') + (255,)
    c[1, 1:-1] = c[1:-1, 1] = zc.rgb(edge) + (255,)
    return c


def on(c, sym):
    c = Image.fromarray(c)
    s = Image.fromarray(sym)
    c.alpha_composite(s, ((60 - s.width) // 2, 44 - s.height if s.width == 60 else 1))
    return np.array(c)


def glass(cv):
    """第五版下注列示意：只看白字和按鈕壓在背景上清不清楚"""
    ov = Image.new('RGBA', cv.size)
    d = ImageDraw.Draw(ov)
    f = lambda n: ImageFont.truetype('arialbd.ttf', n)
    for pts in ([(40, 880), (250, 895), (250, 1005), (40, 1020)], [(1590, 895), (1790, 880), (1790, 1020), (1590, 1005)],
                [(1805, 880), (1880, 880), (1880, 945), (1805, 945)], [(1805, 955), (1880, 955), (1880, 1020), (1805, 1020)]):
        d.polygon(pts, fill=(10, 6, 16, 95), outline=(255, 255, 255, 200))
    d.text((145, 950), 'BUY', font=f(44), fill='white', anchor='mm')
    d.ellipse((1655, 915, 1725, 985), outline='white', width=8)
    acc = zc.rgb('green2') + (255,)
    for x, a, b in ((40, 'BALANCE', '1,000.00'), (890, 'WIN', '0.00'), (1640, 'BET', '1.00')):
        d.text((x, 1045), a, font=f(20), fill=acc, anchor='lm')
        d.text((x + len(a) * 15 + 12, 1045), b, font=f(26), fill='white', anchor='lm', stroke_width=2, stroke_fill=(10, 6, 16, 160))
    cv.alpha_composite(ov)


def stage(cut, rows, tiles, who, out, fg=False):
    cv = Image.new('RGBA', (1920, 1080))
    paste(cv, cut['bg-mg'][15:285, 16:496], 0, 0, 4)
    # 背景壓一層夜色，人物和盤面才跳出來；FG 更深
    cv.alpha_composite(Image.new('RGBA', cv.size, zc.rgb('night0') + (150 if fg else 90,)))
    bw, bh = 5 * CW * Z, 4 * CH * Z
    bx, by = (1920 - bw) // 2, 200
    cv.alpha_composite(Image.new('RGBA', (bw, bh), zc.rgb('ink1') + (255,)), (bx, by))
    for r, row in enumerate(rows):
        for c, s in enumerate(row.split()):
            paste(cv, tiles[s], bx + (c * CW + 2) * Z, by + (r * CH + 2) * Z)
    corner, top, left = cut['frame']
    n = corner.shape[0]
    ty, lx = top.shape[0], left.shape[1]
    x0, y0, x1, y1 = bx - lx * Z, by - ty * Z, bx + bw + lx * Z, by + bh + ty * Z
    p = top.shape[1]
    for x in range(bx, bx + bw, p * Z):
        k = min(p, (bx + bw - x) // Z)
        paste(cv, top[:, :k], x, y0); paste(cv, top[::-1, :k], x, by + bh)
    p = left.shape[0]
    for y in range(by, by + bh, p * Z):
        k = min(p, (by + bh - y) // Z)
        paste(cv, left[:k], x0, y); paste(cv, left[:k, ::-1], bx + bw, y)
    o = 3 * Z
    for fx in (0, 1):
        for fy in (0, 1):
            paste(cv, corner[::-1 if fy else 1, ::-1 if fx else 1], x1 + o - n * Z if fx else x0 - o, y1 + o - n * Z if fy else y0 - o)
    if fg:
        for i in range(10):
            paste(cv, cut['dawn-on' if i < 6 else 'dawn-off'], 960 + (i - 5) * 78 + 9, 62)
    paste(cv, cut[who], 215 - 80 * Z, 875 - 150 * Z)
    glass(cv)
    cv.convert('RGB').save(out)


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    if '--retune' in sys.argv or not zc.PAL_FILE.exists():
        zc.tune(sample())
    cut = {}
    for k, p in FIG.items():
        cut[k] = fit(p, 160, 150, bottom=True)
    cut['Z'], cut['SV'] = fit(B1 / 'B1-Z.png', 60, 44, True), fit(B1 / 'B1-SV.png', 60, 44, True)
    cut['W'] = stretch(B1 / 'B1-W.png', 60, 44)
    for k in ('H1', 'L1', 'S'):
        p = B1 / f'B1-{k}.png'
        if not p.exists():
            print('缺', p.name); p = B1 / 'B1-L1.png'
        cut[k] = fit(p, 42, 42)
    a = zc.keyed(B1 / 'B1-dawn.png')
    third = a.shape[1] // 3
    for i, k in enumerate(('off', 'on', 'dawn')):
        part = a[:, i * third:(i + 1) * third]
        t, b, l, r = zc.bbox(part)
        h = 30
        cut[f'dawn-{k}'] = zc.to_rgba(zc.grid(part, t, b, l, r, round((r - l) * h / (b - t)), h, ban=zc.GREENS))
    a = zc.keyed(B1 / 'B1-frame.png')
    f = zc.to_rgba(zc.grid(a, 0, 1254, 0, 1254, 96, 96, ban=zc.GREENS))
    ys = np.nonzero(f[:, 50, 3])[0]; xs = np.nonzero(f[60, :, 3])[0]
    ct, cb, cl, cr = zc.bbox(np.where((np.indices(f.shape[:2]).max(0) < 26)[..., None], f, 0).astype(np.uint8))
    print('邊條厚（上／左）', len(ys), len(xs), '角塊', cb - ct, cr - cl)
    cut['frame'] = (f[ct:cb, cl:cr], f[ys[0]:ys[-1] + 1, 32:48], f[32:48, xs[0]:xs[-1] + 1])
    a = np.array(Image.open(B1 / 'B1-bg-mg.png').convert('RGBA'))
    H, W = a.shape[:2]
    keep = min(W, round(H * 512 / 300)); x0 = (W - keep) // 2
    cut['bg-mg'] = zc.to_rgba(zc.grid(a, 0, H, x0, x0 + keep, 512, 300, opaque=True))
    for k, v in cut.items():
        if k == 'frame':
            zc.save(f, zc.CUT / 'frame.png'); continue
        zc.save(v, zc.CUT / f'{k}.png')
        m = v[..., 3] > 0
        print(k, v.shape[1], v.shape[0], '亮度 %.0f' % (v[m][:, :3] @ [.299, .587, .114]).mean())
    t = {'H1': on(card('night1', 'night2'), cut['H1']), 'L1': on(card('ink1', 'steel0'), cut['L1']), 'S': on(card('night0', 'dusk2'), cut['S']),
         'Z': on(card('stone0', 'green2'), cut['Z']), 'SV': on(card('wood1', 'gold1'), cut['SV']), 'W': cut['W']}
    rows = ['SV Z L1 Z H1', 'L1 H1 Z L1 L1', 'H1 L1 S H1 Z', 'L1 Z L1 L1 H1']
    shot = ['SV W L1 W H1', 'L1 H1 Z L1 L1', 'H1 L1 S H1 Z', 'L1 Z L1 L1 H1']
    for who in ('SH', 'CH', 'CR'):
        stage(cut, rows, t, who, out / f'mg_{who}.png')
    stage(cut, shot, t, 'SH', out / 'fg_SH.png', fg=True)
    strip = Image.new('RGBA', (1500, 260), zc.rgb('ink1') + (255,))
    for i, k in enumerate(t):
        paste(strip, t[k], 20 + i * 245, 15, 4)
        strip.alpha_composite(Image.fromarray(t[k]).resize((70, 51), Image.BOX), (20 + i * 245, 202))
    strip.convert('RGB').save(out / 'tiles.png')
    print(len(zc.PAL), '色')


if __name__ == '__main__':
    main()
