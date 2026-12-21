"""KO Arcade 第 3 批：關鍵格切格＋中間格編輯輸入（12-18，關鍵格和中間格同一輪做完）。

    python design/cels/build_ko_batch3_inputs.py              # cels/batch3/ 裡已交的每一張
    python design/cels/build_ko_batch3_inputs.py TH-enter H2-act

做的事：
1. 定稿與靜止圖：OP-<對手>-ref.png → design/source/batch3/ref/<對手>.png（160×160、站姿 150、腳底 150）；
   <碼>-still.png → design/source/batch3/still/<碼>.png（42×42）。H1、L1、S 的靜止圖沿用第 1 批。
2. 關鍵格：2 列 × 4 欄的生圖 → 每格縮到點網格 → 鎖 palette_koarcade.json → design/source/batch3/<代號>/k01.png…
   比例與位置用「站姿那一格」定（待機、KO 第 1 格；進場、被打最後一格），同一張的每一格共用。
   獎圖用第 1 格對靜止圖量比例，第 1 格直接換成遊戲靜止圖。
3. 中間格輸入：[關鍵 A | 空… | 關鍵 B]，點網格放大 4 倍、綠底，附同名 .txt → proposals/.../cels/inbetween3/
4. 獎圖待機 <碼>-idle-motion：遊戲靜止圖 2 排 × 6 格、四周留空間，一次畫 12 張（不另生待機關鍵格）。
5. 重寫 proposals/KOArcade像素擂台/KOARCADE_第3批中間格生圖單.md（還沒交的標「待關鍵格」）。
停格位置照動畫需求單 §5-0。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import ko_batch1 as kb  # noqa: E402  色票、去背、點網格
import write_ko_batch3_sheet as ws  # noqa: E402  姿勢描述

PROP = kb.ROOT / 'proposals' / 'KOArcade像素擂台'
SRC = PROP / 'cels' / 'batch3'
INB = PROP / 'cels' / 'inbetween3'
OUTD = kb.APP / 'design' / 'source' / 'batch3'
B0 = kb.APP / 'design' / 'source' / 'batch0'
B1 = kb.APP / 'design' / 'source' / 'batch1'
SHEET_MD = PROP / 'KOARCADE_第3批中間格生圖單.md'
Z = 4
GREEN = (0, 255, 0, 255)
MAGENTA = (255, 0, 255, 255)
# 12-19：綠色物件放在綠底上，生圖會把它畫成黑的（L3 第一次交件就是這樣）→ 綠色的獎圖輸入圖改用洋紅底
MAGENTA_BG = {'L3'}


# 換底色之外再寫明顏色：L3 第一次交件中間格全畫成黑按鈕
KEEP_COLOUR = {'L3': 'The button cap stays BRIGHT GREEN in every drawing, the same green as the input; never dark, '
                     'black or grey.'}


def bg_of(code):
    return MAGENTA if code.split('-')[0] in MAGENTA_BG else GREEN


def bg_text(code):
    return 'flat pure magenta #ff00ff' if bg_of(code) == MAGENTA else 'flat pure green #00ff00'
S, D = 1, 2


def consecutive(n):
    return [(i, i + 1, S) for i in range(1, n)]


LOOP6 = consecutive(6) + [(6, 1, S)]
# 動作: (總張數, 中間格配對, 關鍵格數, 站姿在第幾格)
PLAN = {
    'enter': (15, consecutive(8), 8, 8),
    'idle': (12, LOOP6, 6, 1),
    'hit-small': (15, consecutive(8), 8, 8),
    'hit-big': (16, consecutive(7) + [(7, 8, D)], 8, 8),
    'ko': (16, consecutive(7) + [(7, 8, D)], 8, 1),
    'act': (15, consecutive(7) + [(7, 1, S)], 7, 1),      # 第 15 張＝靜止圖（K1）
    'fist': (8, consecutive(4) + [(4, 1, S)], 4, 1),      # 一般／含 W 各一列
    'crowd': (12, LOOP6, 6, 1),
}
for act, (total, pairs, keys, _) in PLAN.items():
    extra = 1 if act == 'act' else 0
    assert keys + sum(c for *_, c in pairs) + extra == total, act
OPPS = list(ws.OPP)
SYMS = list(ws.ACT)


def opp_canvas(code):
    return ((240, 240), 230, 225) if code == 'BS' else ((160, 160), 150, 150)


def codes():
    out = [f'OP-{c}-ref' for c in OPPS if c != 'BS'] + [f'{c}-still' for c in ws.SYM_STILL] + \
          [f'{c}-still' for c in ws.L_SHAPE]
    out += [f'{c}-{a}' for c in OPPS for a in ('enter', 'idle', 'hit-small', 'hit-big', 'ko')]
    out += [f'{c}-act' for c in SYMS] + [f'{c}-fist' for c in ws.FIST] + ['BG-fg-obj-crowd_a', 'BG-fg-obj-crowd_b']
    return out


def act_of(code):
    if code.endswith('-act'):
        return 'act'
    if code.endswith('-fist'):
        return 'fist'
    if 'crowd' in code:
        return 'crowd'
    return code.split('-', 1)[1]


def cells(path, n):
    a = kb.keyed(path)
    H, W = a.shape[:2]
    ch, cw = H / 2, W / 4
    return [a[int(round(r * ch)):int(round((r + 1) * ch)), int(round(c * cw)):int(round((c + 1) * cw))]
            for r, c in (divmod(i, 4) for i in range(n))]


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 128)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def regrid(cell, s, y0, x0, w, h):
    """cell 裡從 (y0, x0) 起每 s 像素一點，取 w×h 點；四周墊透明讓點網格可以超出格子"""
    P = int(max(w, h) * s) + 2
    padded = np.pad(cell, ((P, P), (P, P), (0, 0)))
    yy, xx = int(round(y0)) + P, int(round(x0)) + P
    return kb.to_rgba(kb.grid(padded, yy, yy + int(round(h * s)), xx, xx + int(round(w * s)), w, h))


def still_of(sym):
    p = (B1 / f'{sym}.png') if sym in ('H1', 'L1', 'S') else (OUTD / 'still' / f'{sym}.png')
    return np.array(Image.open(p).convert('RGBA')) if p.exists() else None


def cut_single(code):
    """定稿站姿／獎圖靜止圖（一張一個物件）"""
    a = kb.keyed(SRC / f'{code}.png')
    t, b, l, r = bbox(a)
    if code.startswith('OP-'):
        (w, h), foot, tall = opp_canvas(code.split('-')[1])
        s = (b - t) / tall
        out = regrid(a, s, b - foot * s, (l + r) / 2 - w / 2 * s, w, h)
        dst = OUTD / 'ref' / f'{code.split("-")[1]}.png'
    else:
        s = max(b - t, r - l) / 40   # 物件佔 42 點裡的 40
        out = regrid(a, s, (t + b) / 2 - 21 * s, (l + r) / 2 - 21 * s, 42, 42)
        dst = OUTD / 'still' / f'{code.split("-")[0]}.png'
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(dst)
    return dst


def cut_keys(code):
    act = act_of(code)
    total, pairs, n, stance = PLAN[act]
    cs = cells(SRC / f'{code}.png', 8 if act == 'fist' else n)
    t, b, l, r = bbox(cs[stance - 1])
    if act == 'act':
        sym = code.split('-')[0]
        st = still_of(sym)
        if st is None:
            raise SystemExit(f'{code}: 先交 {sym}-still.png 並重跑')
        st_t, st_b, st_l, st_r = bbox(st)
        s = max(b - t, r - l) / max(st_b - st_t, st_r - st_l)
        w = h = 56   # 42 點的獎圖放在 56 點畫布中間，跳起、拉長有空間
        y0, x0 = t - (st_t + 7) * s, l - (st_l + 7) * s
    elif act == 'fist':
        w, h = 40, 28
        s = (r - l) / 22
        y0, x0 = (t + b) / 2 - h / 2 * s, (l + r) / 2 - w / 2 * s
    elif act == 'crowd':
        w, h = 128, 80
        s = (r - l) / (96 if code.endswith('a') else 116)
        y0, x0 = b - h * s, (l + r) / 2 - w / 2 * s
    else:
        (w, h), foot, tall = opp_canvas(code.split('-')[0])
        s = (b - t) / tall
        y0, x0 = b - foot * s, (l + r) / 2 - w / 2 * s
    out_dir = OUTD / code
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, cell in enumerate(cs):
        rgba = regrid(cell, s, y0, x0, w, h)
        if act == 'act' and i == 0:
            rgba = np.zeros((h, w, 4), np.uint8)
            rgba[7:49, 7:49] = still_of(code.split('-')[0])
        Image.fromarray(rgba).save(out_dir / f'k{i + 1:02d}.png')
        frames.append(rgba)
    return frames


def panel(frames, bg=GREEN):
    h, w = next(f for f in frames if f is not None).shape[:2]
    out = Image.new('RGBA', (w * Z * len(frames), h * Z), bg)
    for i, f in enumerate(frames):
        if f is not None:
            out.alpha_composite(Image.fromarray(f).resize((w * Z, h * Z), Image.NEAREST), (i * w * Z, 0))
    return out


def subject(code):
    head = code.split('-')[0]
    if head in ws.OPP:
        o = ws.OPP[head]
        return o['who'], f'The {o["sec"]} lag a little behind the body. Feet on the same ground line as the keys unless both keys leave the ground.'
    if head in ws.ACT:
        return f'Object: {ws.ACT[head][1]}.', 'The object keeps exactly the same design, size and outline.'
    if head in ws.FIST:
        return f'Object: {ws.FIST[head][1]}.', 'Every pixel fully opaque.'
    return 'Object: a group of dark crowd silhouettes behind a chain-link fence, pink and cyan rim light only.', ''


def poses(code):
    head, act = code.split('-')[0], act_of(code)
    if head in ws.OPP:
        return next(p for a, _, p, _ in ws.opp_acts(head) if a == act)
    if act == 'act':
        return ws.ACT[head][2] or ws.L_ACT
    if act == 'fist':
        return ['normal frame 1', 'normal frame 2', 'normal frame 3', 'normal frame 4',
                'heavy frame 1', 'heavy frame 2', 'heavy frame 3', 'heavy frame 4']
    import re
    text = next(b[3] for b in ws.BGS if b[0] == code)
    return [t.strip().rstrip('.') for t in re.split(r'Cell \d+: ', text.split('Cell 1: ', 1)[1].join(['Cell 1: ', '']))[1:]]


def edit_prompt(code, a, b, count, pa, pb):
    who, lag = subject(code)
    where = {1: 'exactly halfway between the left key and the right key',
             2: 'at one third and at two thirds of the way from the left key to the right key'}[count]
    empties = 'the empty middle panel' if count == 1 else f'the {count} empty middle panels, left to right'
    return (f'IMAGE EDIT, keep the image size. The left panel and the right panel are two key frames of one pixel-art '
            f'animation; do not change a single pixel of them. Draw ONLY {empties}: the in-between {where}.\n\n'
            f'Left key (K{a}): {pa}.\nRight key (K{b}): {pb}.\n\n{who}\n\n'
            'Same subject, same scale, same pixel grid as the keys (every art pixel is a 4x4 block of image pixels), the '
            'same colours only, the same dark outline. The in-between must sit between the two keys, never beyond either '
            f'of them. {lag} No motion lines, no blur, no glow, no effects, no text. The background stays {bg_text(code)}.'
            + (f' {KEEP_COLOUR[code.split("-")[0]]}' if code.split('-')[0] in KEEP_COLOUR else ''))


def pair_inputs(code, frames):
    total, pairs, n, _ = PLAN[act_of(code)]
    ps = poses(code)
    rows = [('', frames, ps)] if act_of(code) != 'fist' else [('n', frames[:4], ps[:4]), ('h', frames[4:], ps[4:])]
    made = []
    k = 0
    for tag, fr, pp in rows:
        for a, b, count in pairs:
            k += 1
            name = f'{code}-{k}'
            panel([fr[a - 1]] + [None] * count + [fr[b - 1]], bg_of(code)).convert('RGB').save(INB / f'{name}-input.png')
            (INB / f'{name}.txt').write_text(edit_prompt(code, a, b, count, pp[a - 1], pp[b - 1]) + '\n', encoding='utf-8')
            made.append(name)
    return made


# 獎圖待機 12 格：第 1 格不動；預備 → 動作 → 過頭 → 回穩，每次 1–3 點，演完程式停在第 1 格 3–5 秒
def _hop(part, light):
    return ['unchanged, the resting icon',
            f'the {part} sinks 1 art pixel and squashes 1 pixel wider (getting ready)',
            f'the {part} hops 1 pixel up, back to its normal shape',
            f'the {part} 2 pixels up and tilted slightly left, {light} one shade lighter on the left',
            f'the {part} 3 pixels up and level (top of the hop), {light} one shade lighter in the middle',
            f'the {part} 2 pixels up and tilted slightly right, {light} one shade lighter on the right',
            f'the {part} 1 pixel up, falling, colours back to normal',
            f'the {part} lands, squashed 1 pixel shorter and wider',
            f'the {part} rebounds 1 pixel up',
            f'the {part} back down, normal shape',
            f'resting, one tiny cream highlight pixel on the top edge of the {part}',
            'the resting icon again']


def _press(shape):
    return ['unchanged, the resting icon',
            f'the cap one shade lighter (the light inside starts to breathe)',
            f'the cap and the {shape} two shades lighter',
            f'the cap at its brightest, the {shape} drawn in its lightest tone',
            f'the cap two shades lighter', 'the cap one shade lighter', 'unchanged, the resting icon',
            'the cap pressed down 1 art pixel, as if tapped', 'the cap springs back up 1 pixel above rest',
            'the cap back in place', f'the {shape} one shade lighter', 'the resting icon again']


IDLE_MOTION = {
    'H1': _hop('belt', 'the gem'),
    'H2': _hop('trophy', 'the cup rim'),
    'H3': ['unchanged, the resting icon', 'the laces swing 1 art pixel to the right', 'the laces swing 2 pixels right, '
           'the right glove turns slightly', 'the laces swing back', 'the laces swing 2 pixels left, the left glove turns '
           'slightly', 'the laces back to rest', 'the gloves sink 1 pixel (getting ready)', 'the gloves bob 2 pixels up',
           'the gloves come down and tap together, squashed 1 pixel', 'the gloves part 1 pixel', 'the knuckle '
           'highlights one shade lighter', 'the resting icon again'],
    'H4': ['unchanged, the resting icon', 'the bottom right corner lifts 1 art pixel', 'the corner lifts 2 pixels, the '
           'pale back of the paper just showing', 'the corner drops back 1 pixel', 'the corner flat again',
           'the bottom left corner lifts 1 pixel', 'the bottom left corner flat again', 'the whole poster ripples: the '
           'bottom edge 1 pixel lower in the middle', 'the ripple settles', 'the burst shape behind the silhouettes one '
           'shade lighter', 'the burst back to normal', 'the resting icon again'],
    'H5': ['unchanged, the resting icon', 'a water drop at the top of the can slides 1 art pixel down',
           'the drop slides 2 more pixels down', 'the drop near the bottom', 'the drop gone off the bottom edge',
           'the can sinks 1 pixel and squashes 1 pixel wider (getting ready)', 'the can jumps 2 pixels up',
           'the can 3 pixels up, the lightning bolt one shade lighter', 'the can lands, squashed 1 pixel',
           'the can rebounds 1 pixel', 'the can at rest, a new drop at the top', 'the resting icon again'],
    'L1': _press('star'), 'L2': _press('dot'), 'L3': _press('triangle'), 'L4': _press('square'),
    'S': ['unchanged, the resting icon', 'the striker hammer lifts 1 art pixel', 'the hammer lifts 2 pixels',
          'the hammer swings back down, almost touching', 'the hammer taps the bell, the dome one shade lighter',
          'the dome 1 pixel to the left (vibrating)', 'the dome 1 pixel to the right', 'the dome back in place, '
          'normal colour', 'the hammer settles 1 pixel up', 'the hammer at rest', 'one tiny cream highlight pixel on '
          'the dome', 'the resting icon again'],
}


def motion_inputs(sym):
    st = still_of(sym)
    if st is None:
        return None
    pad = 8
    big = np.zeros((42 + pad * 2, 42 + pad * 2, 4), np.uint8)
    big[pad:pad + 42, pad:pad + 42] = st
    h, w = big.shape[:2]
    sheet = Image.new('RGBA', (w * Z * 6, h * Z * 2), bg_of(sym))
    im = Image.fromarray(big).resize((w * Z, h * Z), Image.NEAREST)
    for i in range(12):
        sheet.alpha_composite(im, ((i % 6) * w * Z, (i // 6) * h * Z))
    name = f'{sym}-idle-motion'
    sheet.convert('RGB').save(INB / f'{name}-input.png')
    states = ' '.join(f'Cell {i + 1}: {t}.' for i, t in enumerate(IDLE_MOTION[sym]))
    (INB / f'{name}.txt').write_text(
        'IMAGE EDIT of the attached input sheet, keep the image size.\n\nThe sheet is a grid of 2 rows x 6 cells on a '
        f'{bg_text(sym)} background, read left to right, top row first. Every cell shows the same finished pixel-art '
        'game icon, the resting frame of a short looping idle, with empty room around it for the motion. Each art pixel '
        'is exactly 4x4 image pixels: keep that grid and the palette.\nRedraw each cell as one frame of the idle, like '
        'neighbouring frames of a hand-drawn pixel animation: the object MOVES as described, by whole art pixels. The '
        'object stays the same design in every cell: same parts, same size, same outline, same colours (only where a '
        'cell says lighter). Parts a cell does not mention stay exactly as in the input, pixel for pixel.\n'
        f'{states}\nNo new parts, no sparkles, stars, glow, rays, motion lines or trails, no text, borders or shadows. '
        'Nothing leaves its cell. The background stays one flat colour everywhere.\n\n'
        f'Object: {ws.ACT[sym][1].replace(" (match the attached still exactly)", "")}.'
        + (f' {KEEP_COLOUR[sym]}' if sym in KEEP_COLOUR else '') + '\n', encoding='utf-8')
    return name


def write_sheet(done, motion):
    L = []
    w = L.append
    w('# KO Arcade 像素擂台 — 第 3 批中間格生圖單（對手、獎圖、拳影、觀眾）\n')
    w('> 由 `wp/apps/KOArcade像素擂台/design/cels/build_ko_batch3_inputs.py` 產生（改腳本重跑，不要手改）。')
    w('> 依據：[動畫需求單 §5-0](KOARCADE_動畫需求單.md)；關鍵格見 [第 3 批生圖單](KOARCADE_第3批生圖單.md)。\n')
    w('## 1. 怎麼做（每一張都一樣）\n')
    w('1. 每交一張逐格關鍵格（或靜止圖）就跑 `python E:\\stake\\wp\\apps\\KOArcade像素擂台\\design\\cels\\build_ko_batch3_inputs.py <代號>`，'
      '輸入圖出現在 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\inbetween3\\<名稱>-input.png`，提示詞是同名 `.txt`。')
    w('2. 用**圖片編輯**（不是重新生圖）：把 input 圖當要編輯的圖，貼上 `.txt` 全文。左右兩欄是遊戲裡的關鍵格，一個點都不能動；只畫中間空欄（1 張＝一半；2 張＝1/3、2/3）。')
    w('3. 存成 `cels\\inbetween3\\<名稱>-a.png`（同尺寸、同綠底）。每張只交一個版本。')
    w('4. **獎圖待機 `<碼>-idle-motion`**：要等那個獎圖的靜止圖切好（H1、L1、S 現在就有）。12 格一次畫，每格照提示詞動 1–3 點，物件設計、大小、外框不能變。')
    w('5. 不補中間格的：對手定稿、獎圖靜止圖、地磚落地、KO 計數、名牌、倍率牌、背景遠景與燈籠／貓／吊燈／警示燈。\n')
    w('## 2. 獎圖待機（12 格，一次畫）\n')
    w('| 名稱 | 狀態 |\n|---|---|')
    for sym in SYMS:
        w(f'| `{sym}-idle-motion` | {"輸入圖已做好" if sym in motion else "待靜止圖"} |')
    w('\n## 3. 每個動作要補的中間格\n')
    w('| 代號 | 總張數 | 關鍵 | 要補的中間格 | 狀態 |\n|---|---|---|---|---|')
    for code in codes():
        if code.endswith(('-ref', '-still')):
            continue
        total, pairs, n, _ = PLAN[act_of(code)]
        rows = 2 if act_of(code) == 'fist' else 1
        k = 0
        desc = []
        for row in range(rows):
            for a, b, c in pairs:
                k += 1
                desc.append(f'`{code}-{k}`：{"含 W " if row else ""}K{a}→K{b}，{c} 張')
        state = '輸入圖已做好' if code in done else '待關鍵格'
        w(f'| `{code}` | {total * rows} | {n * rows} | {"<br>".join(desc)} | {state} |')
    SHEET_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')


def main(argv):
    INB.mkdir(parents=True, exist_ok=True)
    wanted = argv or [p.stem for p in sorted(SRC.glob('*.png')) if p.stem in codes()]
    done = set()
    # 先切定稿與靜止圖，後面的動作才有比例可用
    for code in sorted(wanted, key=lambda c: not c.endswith(('-ref', '-still'))):
        if not (SRC / f'{code}.png').exists():
            print(f'{code}: 還沒交（{SRC / (code + ".png")}）')
            continue
        if code.endswith(('-ref', '-still')):
            print(f'{code}: → {cut_single(code)}')
            continue
        frames = cut_keys(code)
        made = pair_inputs(code, frames)
        done.add(code)
        print(f'{code}: {len(frames)} 張關鍵格、{len(made)} 張中間格輸入')
    for code in codes():
        if code not in done and (INB / f'{code}-1-input.png').exists():
            done.add(code)
    motion = {s for s in SYMS if motion_inputs(s)}
    write_sheet(done, motion)
    print(SHEET_MD, f'獎圖待機 {len(motion)} 個、動作 {len(done)} 個已有輸入圖')


if __name__ == '__main__':
    main(sys.argv[1:])
