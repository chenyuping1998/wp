"""Brick Hogs 第 2 批：關鍵格切格＋中間格編輯輸入（關鍵格和中間格同一輪做完）。

    python design/cels/build_pig_inputs.py                 # 已交的每一張
    python design/cels/build_pig_inputs.py P1-command W1-blow

1. 靜止圖 → cut/<碼>.png（1x）
2. 逐格關鍵格 → 鎖色票 → cut/keys/<代號>/k01.png…；比例和位置由同一張的靜止格定，整張共用，格子裡的位移會保留
3. 中間格輸入 → inbetween/<名稱>-input.png ＋ .txt（提示詞）＋ .json（裁切位置）
   小豬、狼：一對關鍵格一張。房子和獎圖很小：整個動作一張（關鍵格鎖住，只畫空格）
4. 眨眼（三隻豬）與待機 12 格（狼、獎圖）的輸入
5. 重寫 proposals/BrickHogs三隻小豬/BRICKHOGS_中間格生圖單.md

測試用：環境變數 PIGS_SRC 可以把來源和輸出整個換到別的資料夾。做法從機甲小隊複製。
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import pig_common as mc  # noqa: E402
import pig_poses as mp  # noqa: E402
import write_batch2_sheet as ws  # noqa: E402

TEST = os.environ.get('PIGS_SRC')
ROOT = Path(TEST) if TEST else mc.SRC
SRC2, INB, CUT = ROOT / 'batch-02', ROOT / 'inbetween', ROOT / 'cut'
KEYS = CUT / 'keys'
MD = (ROOT if TEST else mc.PROP) / 'BRICKHOGS_中間格生圖單.md'
MAX_SIDE = 2048

# 靜止圖：碼 → (來源, 寬上限, 高上限)
STILL = {**{p: (mc.SRC / 'batch-00' / f, 999, 112) for p, f in (('P1', 'P1-dozy.png'), ('P2', 'P2-quill.png'), ('P3', 'P3-mason.png'))}, 'W1': (mc.SRC / 'batch-00' / 'W1-wolf-idle.png', 999, 132),
         'B1': (mc.SRC / 'batch-00' / 'B1-straw-house.png', 62, 40), 'B2': (mc.SRC / 'batch-02' / 'ref_B2.png', 62, 40), 'B3': (mc.SRC / 'batch-02' / 'ref_B3.png', 62, 40),
         **{c: (mc.SRC / 'batch-01' / f'S1-{c}.png', 42, 40) for c in ('H1', 'L1', 'S')}, **{c: (SRC2 / f'{c}-still.png', 42, 40) for c in ('H2', 'H3', 'H4', 'H5', 'L2', 'L3', 'L4')}}


def who(code):
    return code.split('-')[0]


def canvas(s):
    """(寬, 高, 腳底線)；房子和獎圖以靜止圖的下緣對齊"""
    if s in mp.PIGS:
        return 144, 150, 142
    if s == 'W1':
        return 196, 164, 156
    return (84, 72, 58) if s[0] == 'B' else (68, 72, 56)


def seq(n, total, kind):
    """播放順序：關鍵格編號，0＝要補的中間格"""
    if kind == 'back':                                           # 獎圖、房子中獎：最後補一張再回到靜止圖
        out = [x for k in range(1, n + 1) for x in (k, 0)] + [1]
    else:                                                        # 位置照動畫需求單 §8
        out = [0] * total
        for k, i in enumerate(mp.KEYPOS[total], 1):
            out[i] = k
    assert len(out) == total and max(out) == n, (n, total, kind)
    return out


def build_spec():
    S = {}

    def add(code, poses, total, kind='', rest=1, desc='', loose=''):
        S[code] = dict(poses=poses, n=len(poses), total=total, seq=list(range(1, total + 1)) if total == 8 else seq(len(poses), total, kind), kind=kind, rest=rest, desc=desc, loose=loose)
    for p, d in mp.PIGS.items():
        for act, _zh, total, _w, poses in mp.PIG_ACTS:
            add(f'{p}-{act}', poses[p], total, desc=f'Character: {d["who"]}. Three-quarter side view facing RIGHT', loose=d['loose'])
    for act, _zh, total, _w, poses in mp.WOLF_ACTS:
        add(f'W1-{act}', poses, total, rest=8 if act == 'blow' else 1, desc=f'Character: {mp.WOLF_WHO}. Three-quarter side view facing LEFT', loose='ears, neck fur and tail')
    for h, d in mp.HOUSES.items():
        add(f'{h}-build', mp.BUILD, 12, rest=6, desc=f'Object: {d["who"]}')
        add(f'{h}-shake', mp.SHAKE[h], 8, desc=f'Object: {d["who"]}')
        add(f'{h}-win', mp.WIN[h], 15, 'back', desc=f'Object: {d["who"]}')
        if h in mp.FALL:
            add(f'{h}-fall', mp.FALL[h], 14, desc=f'Object: {d["who"]}')
    add('B3-chimney', mp.CHIMNEY, 12, desc=f'Object: {mp.HOUSES["B3"]["who"]}')
    for s, (_zh, _r, what, act, land, _i) in mp.SYM.items():
        add(f'{s}-act', act, 15, 'back', desc=f'Object: {what}')
        add(f'{s}-land', land, 8, rest=8, desc=f'Object: {what}')
    return S


SPEC = build_spec()
assert ws.SHEETS == {c: s['n'] for c, s in SPEC.items()}
SMALL = {c for c, s in SPEC.items() if s['total'] != 8 and canvas(who(c))[0] <= 96}   # 整個動作一張


def files(code):
    return [SRC2 / f'{code}.png']


def runs(code):
    """[(前一張關鍵, 後一張關鍵, 幾張)]"""
    q, out, i = SPEC[code]['seq'], [], 0
    while i < len(q):
        if q[i]:
            i += 1
            continue
        j = i
        while j < len(q) and not q[j]:
            j += 1
        out.append((q[i - 1], q[j] if j < len(q) else 1, j - i))
        i = j
    return out


def names(code):
    if SPEC[code]['total'] == 8:
        return []
    return [f'{code}-mid'] if code in SMALL else [f'{code}-{i}' for i in range(1, len(runs(code)) + 1)]


def key_rgba(code):
    return (255, 0, 255, 255) if ws.key_of(code) == ws.MAGENTA else (0, 255, 0, 255)


def load(p):
    return np.array(Image.open(p).convert('RGBA'))


def cut_still(s):
    p, w, h = STILL[s]
    if not p.exists():
        return False
    done = CUT / f'{s}.png'
    if done.exists() and done.stat().st_mtime > p.stat().st_mtime:
        return True  # 已切好；灰底的圖要 scipy，math-sdk 的 python 沒有，所以先切好留著
    a = mc.keyed(p, flat_bg=s in mp.PIGS or s in mp.HOUSES or s == 'W1')
    t, b, l, r = mc.bbox(a)
    k = max((b - t) / h, (r - l) / w)
    gw, gh = round((r - l) / k), round((b - t) / k)
    out = mc.to_rgba(fast(mc.nearest(a[..., :3]), a[..., 3] > 128, t, l, k, gw, gh))
    mc.save(out, CUT / f'{s}.png')
    return True


def fast(near, solid, y0, x0, k, w, h):
    """mc.grid 的快速版：一點 k×k px，實心過半才算有，顏色取眾數"""
    ye, xe = (np.round(o + np.arange(n + 1) * k).astype(int) for o, n in ((y0, h), (x0, w)))
    P = max(0, -ye[0], -xe[0], ye[-1] - near.shape[0], xe[-1] - near.shape[1]) + 1
    n = np.pad(np.where(solid, near, -1), P, constant_values=-1)[ye[0] + P:ye[-1] + P, xe[0] + P:xe[-1] + P]

    def total(m):
        return np.add.reduceat(np.add.reduceat(m.astype(int), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1)
    ids = [i for i in np.unique(n) if i >= 0] or [0]
    cnt = np.stack([total(n == i) for i in ids])
    col = np.where(cnt.max(0) > 0, np.array(ids)[cnt.argmax(0)], 0)
    return np.where(total(n >= 0) * 2 >= np.diff(ye)[:, None] * np.diff(xe)[None], col, -1)


def raw_cells(code):
    a = mc.keyed(files(code)[0])
    H, W = a.shape[:2]
    return [a[round(r * H / 2):round((r + 1) * H / 2), round(c * W / 4):round((c + 1) * W / 4)] for r, c in (divmod(i, 4) for i in range(SPEC[code]['n']))]


def cut_keys(code):
    s, still = SPEC[code], load(CUT / f'{who(code)}.png')
    cs, warn = raw_cells(code), []
    cw, ch, foot = canvas(who(code))
    boxes = [mc.bbox(c) if (c[..., 3] > 128).any() else None for c in cs]
    t, b, l, r = boxes[s['rest'] - 1]
    k = (b - t) / still.shape[0]
    y0, x0 = b - foot * k, (l + r) / 2 - cw / 2 * k
    frames = []
    for i, c in enumerate(cs):
        f = mc.to_rgba(fast(mc.nearest(c[..., :3]), c[..., 3] > 128, y0, x0, k, cw, ch))
        m = f[..., 3] > 0
        if not m.any():
            warn.append(f'第 {i + 1} 格是空的')
        elif m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
            warn.append(f'第 {i + 1} 格碰到畫布邊')
        q = c[..., 3] > 0
        if q[:2].any() or q[-2:].any() or q[:, :2].any() or q[:, -2:].any():
            warn.append(f'第 {i + 1} 格碰到原圖格子邊')
        mc.save(f, KEYS / code / f'k{i + 1:02d}.png')
        frames.append(f)
    if who(code) in mp.PIGS:  # 頭尾都是站姿：比例差太多就是重畫時跑掉了
        h = [q[1] - q[0] for q in (boxes[0], boxes[-1]) if q]
        if SPEC[code]['poses'][-1] == mp.I0 and abs(h[0] - h[-1]) > .05 * h[0]:
            warn.append('第一格和最後一格的身高差超過 5%')
    return frames, warn


def sheet(frames, cols, rows, bg, box):
    y0, y1, x0, x1 = box
    h, w = y1 - y0, x1 - x0
    z = int(min(8, MAX_SIDE // (w * cols), MAX_SIDE // (h * rows)))
    assert z >= 3, (w, h, cols, rows)
    out = Image.new('RGBA', (w * cols * z, h * rows * z), bg)
    for i, f in enumerate(frames):
        if f is not None:
            out.alpha_composite(Image.fromarray(f[y0:y1, x0:x1]).resize((w * z, h * z), Image.NEAREST), ((i % cols) * w * z, (i // cols) * h * z))
    return out.convert('RGB'), z


def crop_box(frames, pad=10):
    H, W = frames[0].shape[:2]
    ys, xs = np.nonzero(np.any([f[..., 3] > 0 for f in frames], 0))
    w = min(W, -(-(xs.max() - xs.min() + 1 + 2 * pad) // 8) * 8)
    h = min(H, -(-(ys.max() - ys.min() + 1 + 2 * pad) // 8) * 8)
    y0 = int(np.clip((ys.min() + ys.max() + 1 - h) // 2, 0, H - h))
    x0 = int(np.clip((xs.min() + xs.max() + 1 - w) // 2, 0, W - w))
    return y0, y0 + h, x0, x0 + w


def write(name, img, text, meta):
    if (INB / f'{name}-a.png').exists():
        return  # 已收圖：輸入圖留著和成品對得起來
    INB.mkdir(parents=True, exist_ok=True)
    img.save(INB / f'{name}-input.png')
    (INB / f'{name}.txt').write_text(text + '\n', encoding='utf-8')
    (INB / f'{name}.json').write_text(json.dumps(meta), encoding='utf-8')


def plain(t):
    return t.replace('RELEASE: ', '').replace('peak: ', '').replace(mp.I0, 'the relaxed standing pose').replace(mp.REST, 'at rest')


def tail(code, z):
    s = SPEC[code]
    loose = f'Let the {s["loose"]} trail a little behind the body. ' if s['loose'] else ''
    feet = 'Feet on the same ground line as the keys unless the keys leave the ground. ' if s['loose'] else ''
    return (f'{s["desc"]}.\n\nSame design, same scale, same pixel grid as the keys (every art pixel is a {z}x{z} block of image pixels), the same colours only, the same dark outline. An in-between sits between its two '
            f'neighbouring keys, never beyond either of them. Every part and prop that is in both keys is also in the in-between, exactly once. {feet}{loose}' + ('The patch of grass never moves or changes. ' if who(code)[0] == 'B' else '')
            + f'No motion lines, no blur, no glow, no sparkles, no effects, no text. The background stays flat pure {ws.key_of(code)}.')


def mid_inputs(code, frames):
    s, bg = SPEC[code], key_rgba(code)
    if code in SMALL:
        q = s['seq']
        n = len(q)
        cols, rows = (4, 3) if n <= 12 else (4, 4)
        box = crop_box(frames)
        img, z = sheet([frames[k - 1] if k else None for k in q], cols, rows, bg, box)
        say = []
        for i, k in enumerate(q):
            if k:
                continue
            a = i - 1
            while not q[a]:
                a -= 1
            b = i + 1
            while b < n and not q[b]:
                b += 1
            nxt = f'cell {b + 1}' if b < n else 'cell 1, because the action loops'
            part = 'halfway' if b - a == 2 else ('one third of the way' if i == a + 1 else 'two thirds of the way')
            say.append(f'Cell {i + 1}: {part} from cell {a + 1} to {nxt}.')
        locked = ', '.join(str(i + 1) for i, k in enumerate(q) if k)
        rest = f' Cells after {n} stay empty background.' if n < cols * rows else ''
        desc = ' '.join(f'Cell {i + 1}: {plain(s["poses"][k - 1])}.' for i, k in enumerate(q) if k)
        write(names(code)[0], img, f'IMAGE EDIT of the attached input sheet, keep the image size.\n\nThe sheet is a grid of {rows} rows x {cols} columns of equal cells, read left to right, top row first: neighbouring frames of one '
              f'pixel-art animation. Cells {locked} are finished key frames: do not change a single pixel of them. Draw ONLY the empty cells, one new drawing in each, in the same place in the cell as its neighbours.{rest}\n\n'
              + ' '.join(say) + f'\n\nThe key frames show: {desc}\n\n' + tail(code, z), dict(code=code, mode='all', seq=q, cols=cols, rows=rows, z=z, box=[int(v) for v in box]))
        return
    for name, (a, b, count) in zip(names(code), runs(code)):
        A, B = frames[a - 1], frames[b - 1]
        box = crop_box([A, B])
        if count == 1:
            center = 'left and right'
            arrangement = 'side by side'
            cols, rows = 3, 1
            if (box[3] - box[2]) * cols * 3 > MAX_SIDE:
                center = 'top and bottom'
                arrangement = 'stacked vertically'
                cols, rows = 1, 3
            lay = (f'The image is three equal panels {arrangement}. The {center} panels are the two key frames of one pixel-art animation; do not change a single pixel of them. '
                   'Draw ONLY the empty middle panel: the in-between pose exactly halfway from the first key to the last key.')
        else:
            cols, rows = 2, 2
            lay = ('The image is four equal panels, 2 columns x 2 rows, read left to right, top row first. Panel 1 (top left) and panel 4 (bottom right) are two key frames of one pixel-art animation; do not change a single pixel '
                   'of them. Draw ONLY the two empty panels: panel 2 (top right) is one third of the way from panel 1 to panel 4, panel 3 (bottom left) is two thirds of the way.')
        img, z = sheet([A] + [None] * count + [B], cols, rows, bg, box)
        write(name, img, f'IMAGE EDIT, keep the image size. {lay}\n\nFirst key: {plain(s["poses"][a - 1])}.\nLast key: {plain(s["poses"][b - 1])}.\n\n' + tail(code, z),
              dict(code=code, mode='pair', a=a, b=b, count=count, cols=cols, rows=rows, z=z, box=[int(v) for v in box]))


IDLE = {'W1': mp.WOLF_IDLE, **{s: v[5] for s, v in mp.SYM.items()}}
OBJ = {'W1': mp.WOLF_WHO, **{s: v[2] for s, v in mp.SYM.items()}}


def idle_input(s):
    p = CUT / f'{s}.png'
    if not STILL[s][0].exists() or not p.exists():
        return
    f = np.pad(load(p), ((8, 8), (8, 8), (0, 0)))
    h, w = f.shape[:2]
    cols, rows = max(((6, 2), (4, 3), (3, 4)), key=lambda q: min(8, MAX_SIDE // (w * q[0]), MAX_SIDE // (h * q[1])))
    name = f'{s}-idle'
    img, z = sheet([f] * 12, cols, rows, key_rgba(name), (0, h, 0, w))
    feet = ' Both feet stay exactly where they are.' if s == 'W1' else ''
    write(name, img, 'IMAGE EDIT of the attached input sheet, keep the image size.\n\n'
          f'The sheet is a grid of {rows} rows x {cols} columns on a flat background, read left to right, top row first. Every cell shows the same finished pixel-art drawing, the resting frame of a short looping idle, with empty room around '
          f'it. Each art pixel is exactly {z}x{z} image pixels: keep that grid and the palette.\nRedraw each cell as one frame of the idle, like neighbouring frames of a hand-drawn pixel animation: the drawing MOVES as described, by whole art '
          f'pixels. Same design in every cell: same parts, same size, same outline, same colours. Parts a cell does not mention stay exactly as in the input, pixel for pixel.{feet}\n{ws.cells(IDLE[s])}\nNo new parts, no sparkles, stars, '
          f'glow, rays, motion lines or trails, no text, borders or shadows. Nothing leaves its cell. The background stays flat pure {ws.key_of(name)}.\n\nObject: {OBJ[s]}.', dict(code=name, mode='idle', cols=cols, rows=rows, z=z, box=[0, h, 0, w], pad=8))


def blink_input(p):
    f = np.pad(load(CUT / f'{p}.png'), ((8, 8), (8, 8), (0, 0)))
    h, w = f.shape[:2]
    img, z = sheet([f] * 3, 3, 1, key_rgba(p), (0, h, 0, w))
    write(f'{p}-blink', img, 'IMAGE EDIT, keep the image size. Three copies of the same resting pixel-art figure side by side. Change ONLY the two visible eyes: the left copy stays exactly as it is, the middle copy has both eyes half shut, the right '
          f'copy has both eyes fully shut (one dark line each); glasses stay as they are. Every other pixel stays exactly the same. Every art pixel is a {z}x{z} block of image pixels; same colours only. No text, no effects. The background stays flat pure {ws.key_of(p)}.\n\n'
          f'Character: {mp.PIGS[p]["who"]}.', dict(code=f'{p}-blink', mode='idle', cols=3, rows=1, z=z, box=[0, h, 0, w], pad=8))


def write_md():
    has = lambda n: (INB / f'{n}-input.png').exists()  # noqa: E731
    done = lambda n: (INB / f'{n}-a.png').exists()  # noqa: E731
    small = [f'{p}-blink' for p in mp.PIGS] + [f'{s}-idle' for s in IDLE]
    mids = {c: names(c) for c in SPEC if names(c)}
    whole = [n for c in mids if c in SMALL for n in mids[c]]
    pairs = [n for c in mids if c not in SMALL for n in mids[c]]
    def state(ns):
        received = sum(map(done, ns))
        if received == len(ns):
            return '已收圖'
        if all(map(has, ns)):
            return f'已收 {received}/{len(ns)} 張' if received else '輸入圖已做好'
        return '等關鍵格'

    L = ['# Brick Hogs 三隻小豬 — 中間格生圖單（全部動作一次開）', '', '由 `wp/apps/BrickHogs三隻小豬/design/cels/build_pig_inputs.py` 產生，**不要手改**。關鍵格見[第 2 批生圖單](BRICKHOGS_第2批生圖單.md)。', '',
         '| 內容 | 編輯圖總數 | 輸入圖已做好 | 已收圖 |', '|---|---|---|---|']
    for t, ns in (('眨眼、待機 12 格', small), ('房子、獎圖：整個動作一張', whole), ('小豬、大野狼：一對關鍵格一張', pairs), ('**合計**', small + whole + pairs)):
        L.append(f'| {t} | {len(ns)} | {sum(map(has, ns))} | {sum(map(done, ns))} |')
    L += ['', '## 1. 怎麼做（每一張都一樣）', '', '1. 每交幾張關鍵格就跑下面這行。它會切好關鍵格，做好輸入圖和提示詞，並更新這份單。', '', '```powershell', ws.PY, '```', '',
          f'2. 輸入圖在 `{ws.WIN}\\source\\inbetween\\<名稱>-input.png`，提示詞是同名 `.txt`。', '3. 用**圖片編輯**，不要重新生圖：把輸入圖當要編輯的圖，貼上 `.txt` 全文。',
          '4. 生圖時只畫空格。將原始輸出存成 `inbetween\\<名稱>-raw.png`。', '5. 用 `design/cels/receive_pig_inbetweens.py <名稱>` 取回新增畫格，與原關鍵格合成 `inbetween\\<名稱>-a.png`。收圖腳本核對原畫布尺寸和關鍵格像素。',
          '6. 先自己看一遍：手、腳、頭在兩張關鍵格中間，不能超前；臉、衣服和房子零件一樣；**道具不能多一個或少一個**；腳底沒有浮起。',
          '7. 腳本印出「碰到畫布邊」「碰到原圖格子邊」「是空的」或「身高差」時，那張關鍵格要重生，不要接著做它的中間格。', '', '## 2. 眨眼與待機', '',
          '小豬待機的呼吸由程式做，這裡只補眨眼。狼和獎圖的待機每格都要真的動 1–3 點，不能只換色。', '', '| 名稱 | 內容 | 狀態 |', '|---|---|---|']
    L += [f'| `{n}` | {"睜眼、半閉、閉眼 3 格" if "blink" in n else "待機 12 格，一次畫完"} | {state([n])} |' for n in small]
    L += ['', '## 3. 每個動作的中間格', '', '| 代號 | 總張數 | 關鍵 | 編輯圖 | 狀態 |', '|---|---|---|---|---|']
    L += [f'| `{c}` | {SPEC[c]["total"]} | {SPEC[c]["n"]} | `{ns[0]}`' + (f' … `{ns[-1]}`，共 {len(ns)} 張' if len(ns) > 1 else '（整個動作一張）') + f' | {state(ns)} |' for c, ns in mids.items()]
    L += ['', '不補中間格（8 張全畫好）：' + '、'.join(f'`{c}`' for c in SPEC if not names(c)) + '。']
    L += ['', '## 4. 待收圖清單', '']
    for code, group in [('眨眼與待機', small), *mids.items()]:
        pending = [n for n in group if not done(n)]
        if pending:
            labels = [f'`{n}`' + ('（已有原圖，待檢查）' if (INB / f'{n}-raw.png').exists() else '') for n in pending]
            L.append(f'- {code}（{len(pending)} 張）' + '、'.join(labels))
    MD.write_text('\n'.join(L) + '\n', encoding='utf-8', newline='\n')
    print(MD.name, f'輸入圖 {sum(map(has, small + whole + pairs))}/{len(small + whole + pairs)}', f'（待機 {len(small)}、整張 {len(whole)}、成對 {len(pairs)}）')


def job(code):
    frames, warn = cut_keys(code)
    if names(code):
        mid_inputs(code, frames)
    return f'{code}: {len(frames)} 張關鍵格、{len(names(code))} 張中間格輸入' + (f'　注意：{"；".join(warn)}' if warn else '')


def main(argv):
    codes = [c for c in SPEC if all(p.exists() for p in files(c)) and STILL[who(c)][0].exists() and (not argv or c in argv)]
    bad = [c for c in argv if c not in codes]
    if bad:
        print('還沒交、少一張或缺靜止圖：', '、'.join(bad))
    with Pool(3) as p:
        p.map(cut_still, STILL)
        for line in p.imap(job, codes, 2):
            print(line)
        p.map(idle_input, IDLE)
    for p in mp.PIGS:
        blink_input(p)
    write_md()


if __name__ == '__main__':
    main(sys.argv[1:])
