"""KO Arcade 第 1 批：風格樣張收圖（12-18 使用者照 Claude 建議選定）→ 點網格 → 鎖 32 色 → 1920×1080 盤面合成。

來源  proposals/KOArcade像素擂台/cels/batch1/B1-<項>-<選>.png（1254 px 生圖）
流程  去背（透明／綠 #00ff00／洋紅）→ 裁到內容框 → 每塊取眾數色、對到 design/palette_koarcade.json 的 32 色（Lab 最近）
      → alpha 二值化 → design/source/batch1/<項>.png（1x）
合成  proposals/KOArcade像素擂台/cels/batch1_mock_1920.png：MG 背景 ×4 滿版、5×5 盤面（64×42 一格）×3、盤框四角、
      W 地磚整欄／整列、獎圖、右側血條。給使用者確認風格；點頭後色票就鎖定。
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve()
APP = HERE.parents[2]
ROOT = HERE.parents[5]
SRC = ROOT / 'proposals' / 'KOArcade像素擂台' / 'cels' / 'batch1'
OUT = APP / 'design' / 'source' / 'batch1'
B0 = APP / 'design' / 'source' / 'batch0'

PICKS = {  # 項目: (選定, 目標寬, 目標高；None = 照每點 block 原圖像素)
    'H1': ('c', 42, 42),
    'L1': ('c', 42, 42),
    'S': ('b', 42, 42),
    'W-master': ('c', 64, 42),
    'W-wrestler': ('a', 64, 42),
    'W-robot': ('a', 64, 42),
    'frame': ('c', None, 13.06),   # 整張 1254 = 96 點
    'hp': ('c', None, 12.0),
    'bg-mg': ('c', 512, 300),
}

RETUNE = False  # 12-18 已跑過金／紅色階重取樣，色票已寫回 palette_koarcade.json
PAL = json.loads((APP / 'design' / 'palette_koarcade.json').read_text(encoding='utf-8'))
NAMES = list(PAL)
COLS = np.array([[int(v[k:k + 2], 16) for k in (1, 3, 5)] for v in PAL.values()], float)


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = lab(COLS)


def nearest(rgb):
    return ((lab(rgb.astype(float))[..., None, :] - PAL_LAB) ** 2).sum(-1).argmin(-1)


def keyed(path):
    """透明、綠底或洋紅底變透明。

    只去掉圖框四邊看到的那一種底色（12-19）：以前綠、洋紅一律去，L3 綠按鈕的亮綠 #5ad65a 也符合「綠底」條件，
    整個按鈕蓋被挖空、透出後面的深色，看起來像黑按鈕。洋紅底的圖從此不再去綠色，反之亦然。
    """
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g > 180) & (r < 110) & (b < 110) & (g - np.maximum(r, b) > 90)
    magenta = (r > 180) & (b > 180) & (g < 90)
    edge = np.zeros(green.shape, bool)
    edge[:4], edge[-4:], edge[:, :4], edge[:, -4:] = True, True, True, True
    on_green, on_magenta = (green & edge).sum(), (magenta & edge).sum()
    if on_green or on_magenta:
        mask = green if on_green >= on_magenta else magenta
    else:
        mask = green | magenta
    a[..., 3] = np.where(mask, 0, a[..., 3])
    return a.astype(np.uint8)


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 128)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def grid(a, y0, y1, x0, x1, w, h, opaque=False):
    """區域 → w×h 點；每塊 alpha 過半才算有、顏色取對到色票後的眾數"""
    sy, sx = (y1 - y0) / h, (x1 - x0) / w
    idx = np.full((h, w), -1, int)
    for r in range(h):
        ya, yb = y0 + int(round(r * sy)), max(y0 + int(round(r * sy)) + 1, y0 + int(round((r + 1) * sy)))
        for c in range(w):
            xa, xb = x0 + int(round(c * sx)), max(x0 + int(round(c * sx)) + 1, x0 + int(round((c + 1) * sx)))
            blk = a[ya:yb, xa:xb].reshape(-1, 4)
            op = blk if opaque else blk[blk[:, 3] > 128]
            if len(op) == 0 or (not opaque and len(op) * 2 < len(blk)):
                continue
            idx[r, c] = np.bincount(nearest(op[:, :3]), minlength=len(COLS)).argmax()
    return idx


def to_rgba(idx):
    out = np.zeros(idx.shape + (4,), np.uint8)
    m = idx >= 0
    out[m, :3] = COLS[idx[m]].astype(np.uint8)
    out[m, 3] = 255
    return out


def cut(item):
    pick, w, h = PICKS[item]
    a = keyed(SRC / f'B1-{item}-{pick}.png')
    if item == 'bg-mg':
        H, W = a.shape[:2]
        # 1659×948（1.75）→ 512×300（1.707）：上下保留，左右各裁一點
        keep = H * 512 / 300
        x0 = int(round((W - keep) / 2))
        return grid(a, 0, H, x0, x0 + int(round(keep)), w, h, opaque=True)
    if w is None:  # 照原圖每點 h 像素
        y0, y1, x0, x1 = bbox(a)
        return grid(a, y0, y1, x0, x1, int(round((x1 - x0) / h)), int(round((y1 - y0) / h)))
    y0, y1, x0, x1 = bbox(a)
    if item.startswith('W-'):
        # 地磚實際 1.6～2.0:1，要 64:42：左右各裁一點，不壓扁
        keep = (y1 - y0) * w / h
        cx = (x0 + x1) / 2
        x0, x1 = int(round(cx - keep / 2)), int(round(cx + keep / 2))
        return grid(a, y0, y1, x0, x1, w, h, opaque=True)
    # 獎圖：長邊縮到 42，置中在 42×42
    bw, bh = x1 - x0, y1 - y0
    s = max(bw, bh) / 42
    gw, gh = max(1, round(bw / s)), max(1, round(bh / s))
    idx = grid(a, y0, y1, x0, x1, gw, gh)
    out = np.full((42, 42), -1, int)
    oy, ox = (42 - gh) // 2, (42 - gw) // 2
    out[oy:oy + gh, ox:ox + gw] = idx
    return out


def seam_report(idx):
    """地磚左右、上下邊的接縫：兩邊同一列（行）顏色不同的比例"""
    lr = (idx[:, 0] != idx[:, -1]).mean()
    tb = (idx[0, :] != idx[-1, :]).mean()
    return lr, tb


def hsv(rgb):
    r, g, b = (rgb[:, i] / 255.0 for i in range(3))
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = np.where(mx - mn == 0, 1e-6, mx - mn)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx == 0, 0, (mx - mn) / np.where(mx == 0, 1, mx))
    return h, s, mx


def retune_ramps():
    """12-18 合成樣張發現：金色階一點都沒用到（金腰帶全被對到橘）、紅色階 #eb4c1b 偏橘，H1／L1／S 三個都變橘。
    金色階改從 H1 金腰帶的金黃色取樣，紅色階改從 L1 按鈕的紅色取樣；其他色不動。
    回傳 {色名: (舊色, 新色)}，給第 0 批人物同步換色。"""
    global COLS, PAL_LAB
    changed = {}

    def sample(item, pick, hue_ok):
        a = keyed(SRC / f'B1-{item}-{pick}.png')
        px = a[a[..., 3] > 200][:, :3].astype(float)
        h, s, v = hsv(px)
        return px[hue_ok(h) & (s > 0.55) & (v > 0.25)], v[hue_ok(h) & (s > 0.55) & (v > 0.25)]

    gold, gv = sample('H1', 'c', lambda h: (h >= 38) & (h <= 56))
    red, rv = sample('L1', 'c', lambda h: (h <= 12) | (h >= 345))
    for name, px, v, qs in (('gold', gold, gv, (15, 50, 88)), ('red', red, rv, (20, 70))):
        cuts = np.percentile(v, qs)
        for k, q in enumerate(cuts):
            near = px[np.abs(v - q) <= 0.06]
            new = np.median(near, 0).round()
            key = f'{name}{k}'
            i = NAMES.index(key)
            old = PAL[key]
            PAL[key] = '#%02x%02x%02x' % tuple(int(x) for x in new)
            COLS[i] = new
            changed[key] = (old, PAL[key])
    PAL_LAB = lab(COLS)
    (APP / 'design' / 'palette_koarcade.json').write_text(json.dumps(PAL, indent=1), encoding='utf-8')
    return changed


def recolour_batch0(changed):
    """第 0 批人物：被換掉的色名，舊色像素直接換成新色（其他像素不動）"""
    swap = {tuple(int(o[k:k + 2], 16) for k in (1, 3, 5)): tuple(int(n[k:k + 2], 16) for k in (1, 3, 5))
            for o, n in changed.values()}
    hits = 0
    for f in sorted(B0.glob('*.png')):
        a = np.array(Image.open(f).convert('RGBA'))
        for o, n in swap.items():
            m = (a[..., 0] == o[0]) & (a[..., 1] == o[1]) & (a[..., 2] == o[2]) & (a[..., 3] > 0)
            a[m, :3] = n
            hits += int(m.sum())
        Image.fromarray(a).save(f)
    return hits


# 12-18 使用者：醉拳老伯維持橘色。紅色階改成正紅後，老伯背心和他的木地板地磚原本用的是 red1，改用 orange1（他的代表色）。
MASTER_ORANGE = {'red1': 'orange1'}


def master_orange(rgba):
    out = rgba.copy()
    for src, dst in MASTER_ORANGE.items():
        o = tuple(int(PAL[src][k:k + 2], 16) for k in (1, 3, 5))
        n = tuple(int(PAL[dst][k:k + 2], 16) for k in (1, 3, 5))
        m = (out[..., 0] == o[0]) & (out[..., 1] == o[1]) & (out[..., 2] == o[2]) & (out[..., 3] > 0)
        out[m, :3] = n
    return out


def paste(dst, src, x, y, z):
    im = Image.fromarray(src).resize((src.shape[1] * z, src.shape[0] * z), Image.NEAREST)
    dst.alpha_composite(im, (int(x), int(y)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cut_rgba, report = {}, []
    mp = B0 / 'drunken-master.png'
    Image.fromarray(master_orange(np.array(Image.open(mp).convert('RGBA')))).save(mp)
    if RETUNE:
        changed = retune_ramps()
        hits = recolour_batch0(changed)
        report.append('色票調整：' + '、'.join(f'{k} {o}→{n}' for k, (o, n) in changed.items()) + f'；第 0 批同步換色 {hits} 點')
    for item in PICKS:
        idx = cut(item)
        rgba = to_rgba(idx)
        if item == 'W-master':
            rgba = master_orange(rgba)
        Image.fromarray(rgba).save(OUT / f'{item}.png')
        cut_rgba[item] = rgba
        used = len({int(v) for v in np.unique(idx) if v >= 0})
        line = f'{item}（{PICKS[item][0].upper()}）：{idx.shape[1]}×{idx.shape[0]} 點、用 {used}/32 色'
        if item.startswith('W-'):
            lr, tb = seam_report(idx)
            line += f'、接縫不一致 左右 {lr:.0%} 上下 {tb:.0%}'
        report.append(line)

    # ── 1920×1080 合成 ──
    Z_BG, Z = 4, 3
    canvas = Image.new('RGBA', (1920, 1080), (0, 0, 0, 255))
    bg = cut_rgba['bg-mg']
    paste(canvas, bg, (1920 - bg.shape[1] * Z_BG) / 2, (1080 - bg.shape[0] * Z_BG) / 2, Z_BG)
    CW, CH = 64, 42
    bw, bh = 5 * CW * Z, 5 * CH * Z
    bx, by = (1920 - bw) // 2, 150
    # 盤面底色：深靛
    ink = COLS[NAMES.index('night0')].astype(int)
    under = Image.new('RGBA', (bw, bh), tuple(ink) + (235,))
    canvas.alpha_composite(under, (bx, by))
    symbols = ['H1', 'L1', 'S', 'L1', 'H1']
    # 第 2 欄醉拳整欄 W、第 4 列摔角整列 W、第 5 欄機器人 W（看三種地磚在盤面上的辨識度）
    for r in range(5):
        for c in range(5):
            x, y = bx + c * CW * Z, by + r * CH * Z
            if c == 1:
                tile = cut_rgba['W-master']
            elif r == 3:
                tile = cut_rgba['W-wrestler']
            elif c == 4:
                tile = cut_rgba['W-robot']
            else:
                tile = None
            if tile is not None:
                paste(canvas, tile, x, y, Z)
            else:
                sym = cut_rgba[symbols[(r + c) % 5]]
                paste(canvas, sym, x + (CW - 42) * Z // 2, y, Z)
    # 盤框：四角角柱（96 點裡的左上 48×48）＋繩段平鋪；其他三角鏡射
    fr = cut_rgba['frame']
    fh, fw = fr.shape[:2]
    post = fr[: fh // 2, : fw // 2]
    rope_h = fr[: fh // 2, fw - 8: fw]      # 右緣一段橫繩
    rope_v = fr[fh - 8: fh, : fw // 2]      # 下緣一段直繩
    ph, pw = post.shape[:2]
    # 繩子要剛好貼在盤面外：量出橫繩（直繩）在角柱圖裡佔的列（行），讓最靠盤面那一條離格子 GAP 畫面像素
    GAP = 6
    rows = np.nonzero(rope_h[..., 3].max(1) > 0)[0]
    cols = np.nonzero(rope_v[..., 3].max(0) > 0)[0]
    r_in, c_in = rows.max() + 1, cols.max() + 1          # 最內側那條繩的下緣（右緣）
    top_y = by - GAP - r_in * Z
    bot_y = by + bh + GAP - (ph - r_in) * Z               # 上下鏡射後的同一條繩
    left_x = bx - GAP - c_in * Z
    right_x = bx + bw + GAP - (pw - c_in) * Z
    x = left_x + pw * Z
    while x < right_x:
        paste(canvas, rope_h, x, top_y, Z)
        paste(canvas, rope_h[::-1], x, bot_y, Z)
        x += rope_h.shape[1] * Z
    y = top_y + ph * Z
    while y < bot_y:
        paste(canvas, rope_v, left_x, y, Z)
        paste(canvas, rope_v[:, ::-1], right_x, y, Z)
        y += rope_v.shape[0] * Z
    paste(canvas, post, left_x, top_y, Z)
    paste(canvas, post[:, ::-1], right_x, top_y, Z)
    paste(canvas, post[::-1], left_x, bot_y, Z)
    paste(canvas, post[::-1, ::-1], right_x, bot_y, Z)
    # 左：玩家格鬥家（第 0 批）；右：魔王＋血條
    for name, x, foot, zz, flip in (('drunken-master', 70, 960, 3, False), ('mecha-boss', 1440, 960, 2, False)):
        fig = np.array(Image.open(B0 / f'{name}.png'))
        if flip:
            fig = fig[:, ::-1]
        feet = 150 if fig.shape[0] == 160 else 230
        paste(canvas, fig, x, foot - feet * zz, zz)
    # 血條：零件表按透明空行切成 5 段（外框、綠、黃、紅、白）；樣張示範外框＋剩 60% 的綠條＋白色殘影
    hp = cut_rgba['hp']
    filled = hp[..., 3].max(1) > 0
    bands, start = [], None
    for i, f in enumerate(list(filled) + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            bands.append(hp[start:i])
            start = None
    frame_band, green, white = bands[0], bands[1], bands[4]
    fx, fy, ZH = 1920 - frame_band.shape[1] * 3 - 40, 70, 3
    fh_, fw_ = frame_band.shape[:2]

    def crop_x(b):
        xs = np.nonzero(b[..., 3].max(0) > 0)[0]
        return b[:, xs.min():xs.max() + 1]

    green, white = crop_x(green), crop_x(white)
    sx = fx + (fw_ - green.shape[1] - 3) * ZH
    sy = fy + (fh_ - green.shape[0]) // 2 * ZH
    keep_w = int(green.shape[1] * 0.75)
    paste(canvas, white[:, green.shape[1] - keep_w:], sx + (green.shape[1] - keep_w) * ZH, sy, ZH)
    keep_g = int(green.shape[1] * 0.6)
    paste(canvas, green[:, green.shape[1] - keep_g:], sx + (green.shape[1] - keep_g) * ZH, sy, ZH)
    paste(canvas, frame_band, fx, fy, ZH)
    report.append(f'血條零件：{len(bands)} 段，外框 {fw_}×{fh_} 點、填色條 {green.shape[1]}×{green.shape[0]} 點')
    out = SRC.parent / 'batch1_mock_1920.png'
    canvas.convert('RGB').save(out)
    (OUT / 'report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print('\n'.join(report))
    print(out)


if __name__ == '__main__':
    main()
