"""KO Arcade 第 4 批（12-19）：Logo、14 張字標、FG 三塊牌、跑馬燈 8 格、大獎背景 3 張、選角游標、兩支 8 格特效。

來源 proposals/KOArcade像素擂台/cels/batch4/<檔名>.png（綠底；大獎背景滿版）
流程 去綠底（ko_batch1.keyed）→ 物件框（多格的取所有格的聯集框，動作位置不跑掉）→ 補成目標比例 → 每塊眾數色
     鎖 32 色（ko_batch1.grid）→ 清掉對到綠色的去背殘邊。尺寸照第 4 批生圖單（write_ko_batch4_sheet.py）。
輸出 static/assets/sprites/koArcade/
     hud/logo.png、hud/words/<字>.png、hud/fg_spins_counter.png、hud/fg_result_plate.png、hud/big_win_plate.png、
     hud/banner.{json,webp}（8 張）、hud/cursor_1p.png、scene/bigwin_bg_<1-3>.png、fx/ko_dust、fx/ko_burst（各 8 張）
     預覽：D:/stake-tmp/ko/batch4_preview.png

    python design/cels/build_ko_batch4_cels.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import ko_batch1 as kb  # noqa: E402
import build_ko_cels as bc  # noqa: E402
import write_ko_batch4_sheet as ws  # noqa: E402

SRC = kb.ROOT / 'proposals' / 'KOArcade像素擂台' / 'cels' / 'batch4'
ART = kb.APP / 'static/assets/sprites/koArcade'
GREENS = [np.array([int(kb.PAL[n][i:i + 2], 16) for i in (1, 3, 5)]) for n in kb.PAL if n.startswith('green')]


def clean(rgba):
    out = rgba.copy()
    for g in GREENS:
        out[np.all(out[..., :3] == g, axis=-1)] = 0
    return out


def cells(a, rows, cols):
    H, W = a.shape[:2]
    return [(int(round(r * H / rows)), int(round((r + 1) * H / rows)), int(round(c * W / cols)), int(round((c + 1) * W / cols)))
            for r in range(rows) for c in range(cols)]


def cut(name, w, h, rows=1, cols=1, pad=0):
    """一張圖（或 rows×cols 格）→ w×h 點的畫格；物件放大到剛好塞進 w-2pad × h-2pad、置中"""
    a = kb.keyed(SRC / f'{name}.png')
    boxes = cells(a, rows, cols)
    t = l = 10 ** 9
    b = r = 0
    for (y0, y1, x0, x1) in boxes:   # 格內座標的聯集框
        sub = a[y0:y1, x0:x1]
        ys, xs = np.nonzero(sub[..., 3] > 128)
        if len(ys):
            t, b, l, r = min(t, ys.min()), max(b, ys.max() + 1), min(l, xs.min()), max(r, xs.max() + 1)
    s = max((b - t) / (h - 2 * pad), (r - l) / (w - 2 * pad))
    cy, cx = (t + b) / 2, (l + r) / 2
    frames = []
    for (y0, y1, x0, x1) in boxes:
        sub = np.zeros((int(h * s) + 4 + (y1 - y0), int(w * s) + 4 + (x1 - x0), 4), np.uint8)
        # 把格子貼進一張夠大的透明畫布，框可以超出格子邊而不出錯
        oy, ox = int(h * s / 2) + 2, int(w * s / 2) + 2
        sub[oy:oy + y1 - y0, ox:ox + x1 - x0] = a[y0:y1, x0:x1]
        gy0, gx0 = oy + cy - h * s / 2, ox + cx - w * s / 2
        idx = kb.grid(sub, int(round(gy0)), int(round(gy0 + h * s)), int(round(gx0)), int(round(gx0 + w * s)), w, h)
        frames.append(clean(kb.to_rgba(idx)))
    return frames


def bg(name):
    a = kb.keyed(SRC / f'{name}.png')
    a[..., 3] = 255
    H, W = a.shape[:2]
    keep = H * 512 / 300
    x0 = int(round((W - keep) / 2))
    return kb.to_rgba(kb.grid(a, 0, H, x0, x0 + int(round(keep)), 512, 300, opaque=True))


def save(rel, img):
    p = ART / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(p, optimize=True)
    return Image.fromarray(img)


def main():
    shown = []
    shown.append(save('hud/logo.png', cut('logo', 200, 110)[0]))
    for name, _word, grid, *_ in ws.WORDS:
        w, h = map(int, grid.split('x'))
        shown.append(save(f'hud/words/{name[5:].replace("-", "_")}.png', cut(name, w, h)[0]))
    for name, w, h in (('fg-spins-counter', 92, 115), ('fg-result-plate', 128, 148), ('big-win-plate', 151, 108)):
        shown.append(save(f'hud/{name.replace("-", "_")}.png', cut(name, w, h)[0]))
    shown.append(save('hud/cursor_1p.png', cut('cursor-1p', 64, 72)[0]))
    for i in (1, 2, 3):
        shown.append(save(f'scene/bigwin_bg_{i}.png', bg(f'bigwin-bg-{i}')))
    seq = {}
    for name, sub, rel, w, h, rows, cols in (('banner', 'hud', 'banner.json', 186, 71, 4, 2),
                                             ('fx-dust', 'fx', 'ko_dust.json', 48, 32, 2, 4),
                                             ('fx-ko-burst', 'fx', 'ko_burst.json', 64, 64, 2, 4)):
        fr = cut(name, w, h, rows, cols)
        bc.OUT = ART / sub
        bc.sheet(rel, fr, 1.0 if name == 'fx-dust' else 0.5)
        seq[name] = fr
    # 預覽：每張 2 倍、暗底
    tiles = shown + [Image.fromarray(f) for fr in seq.values() for f in fr]
    W = 1600
    x = y = rowh = 0
    pos = []
    for t in tiles:
        if x + t.width * 2 > W:
            x, y, rowh = 0, y + rowh + 6, 0
        pos.append((x, y))
        x += t.width * 2 + 6
        rowh = max(rowh, t.height * 2)
    B = Image.new('RGBA', (W, y + rowh), (40, 34, 60, 255))
    for t, (px, py) in zip(tiles, pos):
        B.alpha_composite(t.resize((t.width * 2, t.height * 2), Image.NEAREST), (px, py))
    B.save('D:/stake-tmp/ko/batch4_preview.png')
    print('done', len(shown), 'stills +', {k: len(v) for k, v in seq.items()})


if __name__ == '__main__':
    main()
