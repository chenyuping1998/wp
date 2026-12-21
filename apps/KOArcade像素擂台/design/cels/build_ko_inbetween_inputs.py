"""KO Arcade 第 2 批：關鍵格切格＋中間格編輯輸入（12-18，關鍵格和中間格同一輪做完）。

    python design/cels/build_ko_inbetween_inputs.py              # 已交的每一張（cels/batch2/*.png）＋三人待機
    python design/cels/build_ko_inbetween_inputs.py MA-jab RB-cutin

做的事：
1. 關鍵格：cels/batch2/<代號>.png（2 列 × 4 欄、綠底）→ 每格切出來 → 縮到點網格（160×160、腳底 y=150；cut-in 200×96；
   少女奔跑 56×56）→ 鎖 palette_koarcade.json → design/source/batch2/<代號>/k01.png…
   比例與位置用第 1 格（I0 站姿）定，同一張的每一格共用，所以格子裡的位移會保留。
2. 中間格輸入：每一對要補的關鍵格做一張 [關鍵 A | 空 | 關鍵 B]（補 2、3 張就多留空欄），點網格放大 4 倍、綠底，
   附同名 .txt 提示詞 → proposals/KOArcade像素擂台/cels/inbetween/<代號>-<n>-input.png
3. 待機（不生關鍵格）：用第 0 批定稿做布料擺動 6 格、眨眼 3 格的編輯輸入。
4. 重寫 proposals/KOArcade像素擂台/KOARCADE_中間格生圖單.md（列出全部動作；還沒交關鍵格的也列，標「待關鍵格」）。
停格位置照動畫需求單 §5-0。
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import ko_batch1 as kb  # noqa: E402  色票、去背、點網格
import write_ko_batch2_sheet as ws  # noqa: E402  姿勢描述

PROP = kb.ROOT / 'proposals' / 'KOArcade像素擂台'
SRC = PROP / 'cels' / 'batch2'
INB = PROP / 'cels' / 'inbetween'
KEYS = kb.APP / 'design' / 'source' / 'batch2'
B0 = kb.APP / 'design' / 'source' / 'batch0'
SHEET_MD = PROP / 'KOARCADE_中間格生圖單.md'
Z = 4
GREEN = (0, 255, 0, 255)
S, D, T = 1, 2, 3

REST_FILE = {'MA': 'drunken-master', 'WR': 'wrestler', 'RB': 'boxing-robot'}
WHO = {f['code']: (name, f) for name, f in ws.FIGHTERS.items()}


def consecutive(n):
    return [(i, i + 1, S) for i in range(1, n)]


# (總張數, [(關鍵 a, 關鍵 b, 中間幾張)]) — 動畫需求單 §5-0
PLAN = {
    'watch': (12, consecutive(5) + [(5, 6, D)]),
    'jab': (16, [(1, 2, S), (2, 3, S), (4, 5, S), (5, 6, D), (6, 7, S), (7, 8, D)]),
    'super-col': (16, [(1, 2, S), (2, 3, S), (3, 4, S), (5, 6, S), (6, 7, D), (7, 8, D)]),
    'super-row': (16, [(1, 2, S), (2, 3, S), (3, 4, S), (5, 6, S), (6, 7, D), (7, 8, D)]),
    'finisher': (16, [(1, 2, S), (2, 3, S), (3, 4, S), (6, 7, D), (7, 8, T)]),
    'win-small': (15, consecutive(8)),
    'win-big': (16, consecutive(7) + [(7, 8, D)]),
    'sigh': (15, consecutive(8)),
    'win-big-low': (15, consecutive(8)),
    'cutin': (12, consecutive(5) + [(5, 6, D)]),
    'run': (12, consecutive(6) + [(6, 1, S)]),
}
for act, (total, pairs) in PLAN.items():
    keys = {'watch': 6, 'cutin': 6, 'run': 6}.get(act, 8)
    assert keys + sum(c for *_, c in pairs) == total, act
CANVAS = {'cutin': ((200, 96), None), 'run': ((56, 56), 54)}  # (寬, 高), 腳底列（None＝胸口切在底邊）
NO_INB = {'pick', 'parts'}


def act_of(code):
    return code.split('-', 1)[1]


def poses(code):
    who, act = code.split('-', 1)
    name = WHO[who][0]
    if act == 'cutin':
        return ws.BUST[4]
    if act == 'run':
        return ['contact: front foot down', 'down: body lowest', 'passing', 'up: body highest', 'contact: other foot', 'passing']
    for c, _zh, _n, _w, table in ws.ACTS:
        if c == act:
            return table[name]
    return []


def cut_keys(code):
    """2×4 格的生圖 → 每格縮到點網格；比例、位置用第 1 格定"""
    act = act_of(code)
    a = kb.keyed(SRC / f'{code}.png')
    H, W = a.shape[:2]
    ch, cw = H / 2, W / 4
    n = len(poses(code))
    (cv_w, cv_h), foot = CANVAS.get(act, ((160, 160), 150))
    cells = []
    for i in range(n):
        r, c = divmod(i, 4)
        y0, x0 = int(round(r * ch)), int(round(c * cw))
        cells.append((a[y0:int(round(y0 + ch)), x0:int(round(x0 + cw))]))
    # 第 1 格定比例：站姿 150 點（奔跑 50、胸像 90）
    ys, xs = np.nonzero(cells[0][..., 3] > 128)
    ref_h = {'cutin': 90, 'run': 50}.get(act, 150)
    s = (ys.max() + 1 - ys.min()) / ref_h
    cx = (xs.min() + xs.max() + 1) / 2
    ground = ys.max() + 1 if foot is not None else cells[0].shape[0] * 0.9
    out_dir = KEYS / code
    out_dir.mkdir(parents=True, exist_ok=True)
    bottom = foot if foot is not None else cv_h
    P = int(max(cv_w, cv_h) * s) + 2  # 四周墊透明，讓點網格可以超出格子
    y0 = int(round(ground - bottom * s)) + P
    x0 = int(round(cx - cv_w / 2 * s)) + P
    y1, x1 = y0 + int(round(cv_h * s)), x0 + int(round(cv_w * s))
    frames = []
    for i, cell in enumerate(cells):
        padded = np.pad(cell, ((P, P), (P, P), (0, 0)))
        rgba = kb.to_rgba(kb.grid(padded, y0, y1, x0, x1, cv_w, cv_h))
        if code.startswith('MA-'):
            rgba = kb.master_orange(rgba)  # 12-18 老伯維持橘色
        Image.fromarray(rgba).save(out_dir / f'k{i + 1:02d}.png')
        frames.append(rgba)
    return frames


def panel(frames_or_none, z=Z):
    """[關鍵 A | 空…| 關鍵 B] 放大 z 倍、綠底"""
    h, w = next(f for f in frames_or_none if f is not None).shape[:2]
    out = Image.new('RGBA', (w * z * len(frames_or_none), h * z), GREEN)
    for i, f in enumerate(frames_or_none):
        if f is not None:
            im = Image.fromarray(f).resize((w * z, h * z), Image.NEAREST)
            out.alpha_composite(im, (i * w * z, 0))
    return out


def edit_prompt(code, a, b, count, pa, pb):
    who = WHO[code.split('-')[0]][1]
    where = {1: 'exactly halfway between the left key and the right key',
             2: 'at one third and at two thirds of the way from the left key to the right key',
             3: 'at one quarter, one half and three quarters of the way from the left key to the right key'}[count]
    empties = 'the empty middle panel' if count == 1 else f'the {count} empty middle panels, left to right'
    return (f'IMAGE EDIT, keep the image size. The left panel and the right panel are two key frames of one pixel-art '
            f'animation; do not change a single pixel of them. Draw ONLY {empties}: the in-between pose {where}.\n\n'
            f'Left key (K{a}): {pa}.\nRight key (K{b}): {pb}.\n\n'
            f'{who["who"]}\n\n'
            'Same character, same scale, same pixel grid as the keys (every art pixel is a 4x4 block of image pixels), '
            'the same colours only, the same dark outline. Feet on the same ground line as the keys unless both keys '
            'leave the ground. The in-between must sit between the two keys, never beyond either of them. '
            f'The {who["sec"]} lag a little behind the body. No motion lines, no blur, no glow, no effects, no text. '
            'The background stays flat pure green #00ff00.')


def idle_inputs(code):
    """待機：第 0 批定稿 → 布料擺動 6 格（3×2）、眨眼 3 格"""
    rest = np.array(Image.open(B0 / f'{REST_FILE[code]}.png').convert('RGBA'))
    if code == 'MA':
        rest = kb.master_orange(rest)
    who = WHO[code][1]
    INB.mkdir(parents=True, exist_ok=True)
    h, w = rest.shape[:2]
    sway = Image.new('RGBA', (w * Z * 3, h * Z * 2), GREEN)
    big = Image.fromarray(rest).resize((w * Z, h * Z), Image.NEAREST)
    for i in range(6):
        sway.alpha_composite(big, ((i % 3) * w * Z, (i // 3) * h * Z))
    sway.convert('RGB').save(INB / f'{code}-idle-sway-input.png')
    (INB / f'{code}-idle-sway.txt').write_text(
        'IMAGE EDIT, keep the image size. The six cells (3 columns x 2 rows, read left to right, top row first) all show '
        f'the same resting pixel-art fighter. Make a 12-frame breathing idle loop out of them: change ONLY the {who["sec"]} '
        'and the chest. Cell 1 stays exactly as it is. Cell 2: breathing in, chest 1 art pixel higher, loose parts start to '
        'lift. Cell 3: top of the breath, chest 2 art pixels higher, loose parts lifted furthest. Cell 4: breathing out, '
        'back to the cell 1 height, loose parts still settling. Cell 5: bottom of the breath, shoulders 1 art pixel lower. '
        'Cell 6: loose parts swinging back toward cell 1. Every other pixel (face, legs, feet, fists, outline) stays '
        'exactly the same as cell 1. Every art pixel is a 4x4 block of image pixels; same colours only. The background '
        'stays flat pure green #00ff00.\n\n' + who['who'] + '\n', encoding='utf-8')
    blink = Image.new('RGBA', (w * Z * 3, h * Z), GREEN)
    for i in range(3):
        blink.alpha_composite(big, (i * w * Z, 0))
    blink.convert('RGB').save(INB / f'{code}-idle-blink-input.png')
    eyes = 'the screen face\'s eyes' if code == 'RB' else 'the eyes'
    (INB / f'{code}-idle-blink.txt').write_text(
        f'IMAGE EDIT, keep the image size. Three copies of the same resting pixel-art fighter. Change ONLY {eyes}: the '
        'left copy stays exactly as it is, the middle copy has the eyes half shut, the right copy has the eyes fully shut '
        '(one dark line). Every other pixel stays exactly the same. Every art pixel is a 4x4 block of image pixels; same '
        'colours only. The background stays flat pure green #00ff00.\n\n' + who['who'] + '\n', encoding='utf-8')
    return [f'{code}-idle-sway', f'{code}-idle-blink']


def pair_inputs(code, frames):
    act = act_of(code)
    total, pairs = PLAN[act]
    ps = poses(code)
    made = []
    for n, (a, b, count) in enumerate(pairs, 1):
        row = [frames[a - 1]] + [None] * count + [frames[b - 1]]
        name = f'{code}-{n}'
        panel(row).convert('RGB').save(INB / f'{name}-input.png')
        (INB / f'{name}.txt').write_text(edit_prompt(code, a, b, count, ps[a - 1], ps[b - 1]) + '\n', encoding='utf-8')
        made.append((name, a, b, count))
    return made


def all_codes():
    codes = []
    for f in ws.FIGHTERS.values():
        codes += [f'{f["code"]}-{c}' for c, *_ in ws.ACTS] + [f'{f["code"]}-cutin', f'{f["code"]}-pick']
    return codes + ['WR-run', 'RB-parts']


def write_sheet(done, idle):
    L = []
    w = L.append
    w('# KO Arcade 像素擂台 — 中間格生圖單（全部動作一次開）\n')
    w('> 由 `wp/apps/KOArcade像素擂台/design/cels/build_ko_inbetween_inputs.py` 產生（改腳本重跑，不要手改）。')
    w('> 依據：[動畫需求單 §5-0](KOARCADE_動畫需求單.md) 的關鍵格位置與最多張數規則；關鍵格見 [第 2 批生圖單](KOARCADE_第2批生圖單.md)。\n')
    ready = sum(len(v) for v in done.values())
    w(f'- 現在可以直接做：**{len(idle)} 張待機編輯圖**（用第 0 批定稿）＋**{ready} 張中間格編輯圖**（已交關鍵格的動作）。')
    w('- 還沒交關鍵格的動作，提示詞會在跑腳本時自動產生，跟關鍵格**同一輪**做完（§2）。')
    w('- 不補中間格的：選角卡立繪、機器人伸縮拳零件。\n')
    w('## 1. 怎麼做（每一張都一樣）\n')
    w('1. 輸入圖在 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\inbetween\\<名稱>-input.png`，提示詞是同名 `.txt`。')
    w('2. 用**圖片編輯**（不是重新生圖）：把 input 圖當要編輯的圖，貼上 `.txt` 全文。')
    w('3. 左右兩欄是遊戲裡的關鍵格，**一個點都不能動**；只畫中間的空欄（1 張＝一半；2 張＝1/3、2/3；3 張＝1/4、1/2、3/4）。')
    w('4. 存成 `cels\\inbetween\\<名稱>-a.png`（同尺寸、同綠底）。每張只交一個版本，不滿意就重做覆蓋。')
    w('5. 自己先看一遍：中間格的拳、腳、頭在兩個關鍵格中間（不能超前）、臉和衣服一樣、腳底沒有浮起、沒有多出線條或字。')
    w('6. 待機 `*-idle-sway`、`*-idle-blink`：每格都是同一張站姿，只改提示詞說的部位（布料、胸口或眼睛）。\n')
    w('## 2. 還沒交關鍵格的動作：同一輪做完\n')
    w('1. 照第 2 批生圖單生關鍵格，存成 `cels\\batch2\\<代號>.png`。')
    w('2. 跑 `python E:\\stake\\wp\\apps\\KOArcade像素擂台\\design\\cels\\build_ko_inbetween_inputs.py <代號>`：會切出遊戲用的關鍵格，做好這個動作的 input 圖和提示詞，並更新這份單。')
    w('3. 照 §1 補中間格。關鍵格和中間格一起交給 Claude。\n')
    w('## 3. 待機（三人，現在就能做）\n')
    w('| 名稱 | 內容 |\n|---|---|')
    for name in idle:
        w(f'| `{name}` | ' + ('站姿 6 格，只動布料與胸口（呼吸循環）' if 'sway' in name else '站姿 3 格：睜眼、半閉、閉眼') + ' |')
    w('\n## 4. 每個動作要補的中間格\n')
    w('| 代號 | 總張數 | 關鍵 | 要補的中間格 | 狀態 |\n|---|---|---|---|---|')
    for code in all_codes():
        act = act_of(code)
        if act in NO_INB:
            w(f'| `{code}` | {3 if act == "parts" else 1} | {3 if act == "parts" else 1} | 不補 | {"已交" if (SRC / f"{code}.png").exists() else "待關鍵格"} |')
            continue
        total, pairs = PLAN[act]
        desc = '<br>'.join(f'`{code}-{n}`：K{a}→K{b}，{c} 張' for n, (a, b, c) in enumerate(pairs, 1))
        state = '輸入圖已做好' if code in done else '待關鍵格'
        w(f'| `{code}` | {total} | {total - sum(c for *_, c in pairs)} | {desc} | {state} |')
    SHEET_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')


def main(argv):
    INB.mkdir(parents=True, exist_ok=True)
    idle = sum((idle_inputs(c) for c in REST_FILE), [])
    wanted = argv or [p.stem for p in sorted(SRC.glob('*.png')) if p.stem in all_codes()]
    done = {}
    for code in wanted:
        if not (SRC / f'{code}.png').exists():
            print(f'{code}: 還沒交（{SRC / (code + ".png")}）')
            continue
        if act_of(code) in NO_INB:
            print(f'{code}: 選角卡／零件，收圖時另外切，不補中間格')
            continue
        frames = cut_keys(code)
        done[code] = pair_inputs(code, frames)
        print(f'{code}: {len(frames)} 張關鍵格、{len(done[code])} 張中間格輸入')
    # 之前跑過的動作：輸入圖還在就算已做好
    for code in all_codes():
        if code not in done and act_of(code) in PLAN and (INB / f'{code}-1-input.png').exists():
            done[code] = PLAN[act_of(code)][1]
    write_sheet(done, idle)
    print(SHEET_MD, f'待機 {len(idle)} 張、動作 {len(done)} 個已有輸入圖')


if __name__ == '__main__':
    main(sys.argv[1:])
