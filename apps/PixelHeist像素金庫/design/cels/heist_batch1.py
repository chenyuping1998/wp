"""Pixel Heist 第 0、1 批收圖（12-24）→ 鎖 34 色 → 縮到點網格 → 1920×1080 盤面樣張。

    python design/cels/heist_batch1.py

來源  design/source/pixel-heist/batch0、batch1（生圖原檔，不改）
輸出  design/palette_heist.json（只在沒有檔案時抽色）
      design/source/pixel-heist/cut/<代號>.png（1x）、cut/report.txt
      proposals/PixelHeist像素金庫/樣張/（主遊戲 1920×1080、Hold & Spin 1920×1080、三人並排）
"""
import numpy as np
from PIL import Image, ImageDraw

import heist_common as hc

B0, B1 = hc.SRC / 'batch0', hc.SRC / 'batch1'
OUT = hc.PROP / '樣張'
HK2 = hc.SRC / 'batch2' / 'HK-ref-v2.png'  # 小修版交了就用它
FIG = {'HK': (HK2, False) if HK2.exists() else (B0 / 'hacker-direction-v1.png', True), 'LS': (B1 / 'LS-ref-v2.png', False), 'DM': (B1 / 'DM-ref-v2.png', False)}
ICONS = ['H1', 'L1', 'W']
TILES = ['V1', 'V2', 'V3', 'K', 'D', 'A']
CW, CH = 64, 48


def sample():
    rng = np.random.default_rng(1)
    px = []
    for code, (p, flat) in FIG.items():
        a = hc.keyed(p, flat)
        s = a[a[..., 3] > 0][:, :3]
        px.append(s[rng.integers(0, len(s), 7000)])
    for f in sorted(B1.glob('B1-*.png')):
        a = np.array(Image.open(f).convert('RGBA')) if 'bg' in f.stem else hc.keyed(f)
        s = a[a[..., 3] > 0][:, :3]
        px.append(s[rng.integers(0, len(s), 9000 if 'bg' in f.stem else 3000)])
    return np.concatenate(px).astype(float)


def figure(path, flat):
    a = hc.keyed(path, flat)
    t, b, l, r = hc.bbox(a)
    s = (b - t) / 150
    x0 = int(round((l + r) / 2 - 80 * s))
    return hc.to_rgba(hc.grid(a, t, b, x0, x0 + int(round(160 * s)), 160, 150, ban=hc.PERSON_BAN))


def icon(path, ban=hc.GREENS):
    a = hc.keyed(path)
    t, b, l, r = hc.bbox(a)
    s = max(b - t, r - l) / 42
    h, w = max(1, round((b - t) / s)), max(1, round((r - l) / s))
    out = np.full((42, 42), -1, int)
    out[(42 - h) // 2:(42 - h) // 2 + h, (42 - w) // 2:(42 - w) // 2 + w] = hc.grid(a, t, b, l, r, w, h, ban=ban)
    return hc.to_rgba(out)


def tile(path):
    """寬 60 點；高度不足 44 的重複最平的一列補滿，超過的直接照 44 列取樣（差 2 列以內）"""
    a = hc.keyed(path)
    t, b, l, r = hc.bbox(a)
    h = round((b - t) / ((r - l) / 60))
    idx = hc.grid(a, t, b, l, r, 60, min(h, 44), ban=hc.GREENS)
    while idx.shape[0] < 44:
        n = idx.shape[0]
        # 相鄰兩列最像的地方插一列；上下各避開 3 點外框
        diff = [(idx[i] != idx[i + 1]).sum() for i in range(3, n - 4)]
        lo = min(diff)
        spots = [i + 3 for i, d in enumerate(diff) if d == lo]
        k = spots[len(spots) // 2] if len(spots) > 1 else spots[0]
        # 交替上下插，免得集中在同一處
        k = spots[0] if (44 - n) % 2 else spots[-1]
        idx = np.insert(idx, k + 1, idx[k], 0)
    return hc.to_rgba(idx), h


def paste(cv, src, x, y, z):
    im = Image.fromarray(src).resize((src.shape[1] * z, src.shape[0] * z), Image.NEAREST)
    cv.alpha_composite(im, (int(x), int(y)))


def card(base, edge):
    c = np.zeros((44, 60, 4), np.uint8)
    c[..., :3], c[..., 3] = hc.rgb(base), 255
    c[[0, -1]], c[:, [0, -1]] = hc.rgb('ink0') + (255,), hc.rgb('ink0') + (255,)
    c[1, 1:-1], c[1:-1, 1] = hc.rgb(edge) + (255,), hc.rgb(edge) + (255,)
    return c


DIGITS = {'0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111', '5': '111100111001111',
          '8': '111101111101111', 'x': '000101010101000'}


def amount(rgba, text, colour):
    """暫代數字：只用來看牌面夠不夠寬"""
    out = rgba.copy()
    w = len(text) * 8 - 2
    x0 = (60 - w) // 2
    for i, ch in enumerate(text):
        for k, v in enumerate(DIGITS[ch]):
            if v == '1':
                r, c = divmod(k, 3)
                y, x = 32 + r * 2, x0 + i * 8 + c * 2
                out[y:y + 2, x:x + 2] = hc.rgb(colour) + (255,)
    return out


def frame_parts(rgba):
    corner = rgba[:26, :26]
    # 鉚釘間距約 19 點：取一個週期重複
    return corner, rgba[:26, 36:55], rgba[36:55, :26]


def stage(cut, board, who, name, dim=False):
    Z = 3
    cv = Image.new('RGBA', (1920, 1080), (0, 0, 0, 255))
    bg = cut['bg-mg']
    paste(cv, bg[15:285, 16:496], 0, 0, 4)
    if dim:
        cv.alpha_composite(Image.new('RGBA', cv.size, hc.rgb('night0') + (150,)))
    bw, bh = 5 * CW * Z, 4 * CH * Z
    bx, by = (1920 - bw) // 2, 190
    cv.alpha_composite(Image.new('RGBA', (bw, bh), hc.rgb('ink1') + (255,)), (bx, by))
    for (c, r), t in board.items():
        paste(cv, t, bx + (c * CW + 2) * Z, by + (r * CH + 2) * Z, Z)
    fr = cut['frame']
    corner, top, left = frame_parts(fr)
    ys = np.nonzero(top[..., 3].max(1))[0]; xs = np.nonzero(left[..., 3].max(0))[0]
    inner_y, inner_x = ys.max() + 1, xs.max() + 1
    x0, y0 = bx - inner_x * Z, by - inner_y * Z
    x1, y1 = bx + bw + inner_x * Z, by + bh + inner_y * Z
    for x in range(bx, bx + bw, 19 * Z):
        n = min(19, (bx + bw - x) // Z)
        paste(cv, top[:, :n], x, y0, Z); paste(cv, top[::-1, :n], x, y1 - 26 * Z, Z)
    for y in range(by, by + bh, 19 * Z):
        n = min(19, (by + bh - y) // Z)
        paste(cv, left[:n], x0, y, Z); paste(cv, left[:n, ::-1], x1 - 26 * Z, y, Z)
    for fx in (0, 1):
        for fy in (0, 1):
            p = corner[::-1 if fy else 1, ::-1 if fx else 1]
            paste(cv, p, x1 - 26 * Z if fx else x0, y1 - 26 * Z if fy else y0, Z)
    if dim:
        for i, k in enumerate(('lamp-on', 'lamp-on', 'lamp-off')):
            paste(cv, cut[k], 960 + (i - 1) * 90 - 30, 50, Z)
    paste(cv, cut[who], 215 - 80 * Z, 985 - 150 * Z, Z)
    cv.convert('RGB').save(OUT / name)
    return cv


def main():
    if not hc.PAL_FILE.exists():
        hc.tune(sample())
    OUT.mkdir(parents=True, exist_ok=True)
    cut, rep = {}, []
    for code, (p, flat) in FIG.items():
        cut[code] = figure(p, flat)
    for code in ICONS:
        cut[code] = icon(B1 / f'B1-{code}.png')
    for code in TILES:
        cut[code], h = tile(B1 / f'B1-{code}.png')
        rep.append(f'{code}: 原圖換算高 {h} 點 → 44')
    a = hc.keyed(B1 / 'B1-frame.png')
    cut['frame'] = hc.to_rgba(hc.grid(a, *hc.bbox(a)[:1], 1254, hc.bbox(a)[2], 1254, 93, 93))
    a = hc.keyed(B1 / 'B1-lamp.png')
    t, b, l, r = hc.bbox(a)
    third = (a.shape[1]) // 3
    for i, k in enumerate(('lamp-off', 'lamp-on', 'lamp-alarm')):
        part = a[:, i * third:(i + 1) * third]
        cut[k] = hc.to_rgba(hc.grid(part, *hc.bbox(part), 20, 20))
    a = np.array(Image.open(B1 / 'B1-bg-mg.png').convert('RGBA'))
    H, W = a.shape[:2]
    keep = round(H * 512 / 300); x0 = (W - keep) // 2
    cut['bg-mg'] = hc.to_rgba(hc.grid(a, 0, H, x0, x0 + keep, 512, 300, opaque=True))
    for k, v in cut.items():
        # 第 1 批的面罩已由 W-still 取代，別蓋掉 cut/W.png
        hc.save(v, hc.CUT / (f'{k}-batch1.png' if k in ('W', 'H1', 'L1', 'V1', 'V2', 'V3', 'K', 'D', 'A') else f'{k}.png'))
        m = v[..., 3] > 0
        lum = (v[m][:, :3] @ [.299, .587, .114]).mean()
        rep.append(f'{k}: {v.shape[1]}×{v.shape[0]} 點、{len(np.unique(v[m][:, :3], axis=0))} 色、平均亮度 {lum:.0f}')

    def on(base, edge, sym):
        c = Image.fromarray(card(base, edge)); c.alpha_composite(Image.fromarray(cut[sym]), (9, 1)); return np.array(c)
    H1, L1, W = on('purple0', 'purple1', 'H1'), on('steel0', 'steel1', 'L1'), on('purple2', 'white', 'W')
    V1, V2, V3 = amount(cut['V1'], '5x', 'ink0'), amount(cut['V2'], '25x', 'ink0'), amount(cut['V3'], '500x', 'ink0')
    mg = ['H1 L1 V1 L1 H1', 'L1 W H1 V2 L1', 'V1 H1 L1 H1 V3', 'L1 L1 W L1 H1']
    t = {'H1': H1, 'L1': L1, 'W': W, 'V1': V1, 'V2': V2, 'V3': V3}
    for i, who in enumerate(('HK', 'LS', 'DM')):
        stage(cut, {(c, r): t[s] for r, row in enumerate(mg) for c, s in enumerate(row.split())}, who, f'第1批_主遊戲_{who}.png')
    K = amount(cut['K'], '1000x', 'cyan2')
    hs = ['V1 . K . V2', '. D V1 V2 .', 'V3 . A . V1', '. V1 . . V2']
    t.update({'K': K, 'D': cut['D'], 'A': cut['A'], '.': card('steel0', 'steel1')})
    stage(cut, {(c, r): t[s] for r, row in enumerate(hs) for c, s in enumerate(row.split())}, 'LS', '第1批_HoldSpin.png', dim=True)
    line = Image.new('RGBA', (1500, 700), hc.rgb('night1') + (255,))
    for i, who in enumerate(('HK', 'LS', 'DM')):
        paste(line, cut[who], i * 450 - 20, 30, 4)
        sm = Image.fromarray(cut[who]).resize((75, 70), Image.BOX); line.alpha_composite(sm, (1400, 40 + i * 90))
    for i, s in enumerate((H1, L1, W, V1, V2, V3, K, cut['D'], cut['A'])):
        line.alpha_composite(Image.fromarray(s).resize((90, 66), Image.BOX), (20 + i * 100, 635 - 5))
    line.convert('RGB').save(OUT / '第1批_三人並排.png')
    (hc.CUT / 'report.txt').write_text('\n'.join(rep) + '\n', encoding='utf-8')
    print('\n'.join(rep)); print(hc.PAL)


if __name__ == '__main__':
    main()
