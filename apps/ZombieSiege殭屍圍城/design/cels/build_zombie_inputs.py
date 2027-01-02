"""Zombie Siege 第 2 批：關鍵格切格＋中間格編輯輸入（關鍵格和中間格同一輪做完）。

    python design/cels/build_zombie_inputs.py                 # 已交的每一張
    python design/cels/build_zombie_inputs.py SH-shoot H2-still

1. 靜止圖（*-still，加上第 1 批採用的 B1-SV、B1-L1）→ cut/<碼>.png（1x）
2. 逐格關鍵格（2 列 × 4 欄）→ 縮到點網格、鎖色票 → cut/keys/<代號>/k01.png…
   比例與位置由同一張的靜止格定，整張共用，所以格子裡的位移會保留。
3. 每一對要補的關鍵格 → inbetween/<代號>-<n>-input.png ＋ .txt（提示詞）＋ .json（裁切位置，收圖時貼回用）
4. 眨眼（三人）與盤面圖待機 12 格的編輯輸入
5. 重寫 proposals/ZombieSiege殭屍圍城/ZOMBIESIEGE_中間格生圖單.md
做法同 Pixel Heist 的 build_heist_inputs.py；逐張修補等收圖看到問題再加。
"""
import json
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import write_zombie_batch2_sheet as ws  # noqa: E402  姿勢表
import zombie_common as zc  # noqa: E402
import zombie_tile as zt  # noqa: E402

SRC2, INB, KEYS, KEYS34, CUT = zc.SRC / 'batch2', zc.SRC / 'inbetween', zc.CUT / 'keys', zc.CUT / 'keys34', zc.CUT
SHEET_MD = zc.PROP / 'ZOMBIESIEGE_中間格生圖單.md'
MAX_SIDE, PAD = 2048, 16

ACT = {a[0]: a for a in ws.ACTS}
BOARD = {b[0]: b for b in ws.BOARD}
# 盤面靜止圖：碼 → (來源, 中文, 是否整格 60×44)
STILL = {
    'SVSH': (zc.SRC / 'batch1' / 'B1-SV.png', True), 'SVCH': (SRC2 / 'CH-still.png', True), 'SVCR': (SRC2 / 'CR-still.png', True),
    **{z: (SRC2 / f'{z}-still.png', True) for z in ws.ZOMBIES}, 'W': (SRC2 / 'W-still.png', True),
    **{s: (SRC2 / f'{s}-still.png', False) for s in ('H1', 'H2', 'H3', 'H4', 'L2', 'L3', 'L4', 'S')}, 'L1': (zc.SRC / 'batch1' / 'B1-L1.png', False),
}
MAG = {*ws.ZOMBIES, 'W'}


def singles(n):
    return [(i, i + 1, 1) for i in range(1, n)]


def spec(code):
    who, _, act = code.partition('-')
    if who in ws.PEOPLE and act in ACT:
        total = ACT[act][2]
        n = ws.NKEYS[total]
        return dict(n=n, total=total, pairs=singles(n) if total == 15 else singles(n - 1) + [(n - 1, n, 2)], canvas=(184, 196), foot=186, rest=1, rest_h=150,
                    poses=ACT[act][5][who], who=ws.PEOPLE[who]['who'], loose=ws.PEOPLE[who]['loose'])
    if code in BOARD:
        _, _, _, size, _, total, _, what, poses, rest = BOARD[code]
        n = len(poses)
        back = n == 7  # 最後回到靜止圖
        pairs = [] if n == total else singles(7) + [(7, 1, 1)] if back else singles(8) if total == 15 else singles(7) + [(7, 8, 2)]
        return dict(n=n, total=total, pairs=pairs, back=back, canvas=tuple(int(v) for v in size.split('×')), rest=rest, still=who, poses=poses, who=f'Object: {what}.')
    return None


SPEC = {i[1]: s for i in ws.all_items() if (s := spec(i[1]))}
for _c, _s in SPEC.items():
    assert _s['n'] + sum(k for *_, k in _s['pairs']) + bool(_s.get('back')) == _s['total'] and len(_s['poses']) == _s['n'], _c


def is_mag(code):
    return code.split('-')[0] in MAG


def bg_rgba(code):
    return (255, 0, 255, 255) if is_mag(code) else (0, 255, 0, 255)


def bg_name(code):
    return ws.MAGENTA if is_mag(code) else ws.GREEN


def load(p):
    return np.array(Image.open(p).convert('RGBA'))


def cut_still(sym):
    p, _ = STILL[sym]
    if sym == 'W':
        if not p.exists():
            return False
        out = zc.to_rgba(zt.wild(grid, p))
    else:  # 靜止圖一律用動作圖的靜止格
        code, k = zt.REST[sym]
        p = KEYS / code / f'k{k:02d}.png'
        if not p.exists():
            return False
        out = zt.rest_crop(load(p), sym)
    zc.save(out, CUT / f'{sym}.png')
    return True


def grid(near, solid, y0, x0, k, w, h, ban):
    """zc.grid 的快速版（整格一次算完）：一點 k×k px，實心過半才算有，顏色取眾數，禁用色不投票"""
    ye, xe = (np.round(o + np.arange(n + 1) * k).astype(int) for o, n in ((y0, h), (x0, w)))
    P = max(0, -ye[0], -xe[0], ye[-1] - near.shape[0], xe[-1] - near.shape[1]) + 1
    n = np.pad(np.where(solid, near, -1), P, constant_values=-1)[ye[0] + P:ye[-1] + P, xe[0] + P:xe[-1] + P]

    def total(m):
        return np.add.reduceat(np.add.reduceat(m.astype(int), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1)
    no = [zc.NAMES.index(b) for b in ban]
    ids = [i for i in np.unique(n) if i >= 0 and i not in no] or [0]
    cnt = np.stack([total(n == i) for i in ids])
    col = np.where(cnt.max(0) > 0, np.array(ids)[cnt.argmax(0)], zc.NAMES.index('ink0'))
    return np.where(total(n >= 0) * 2 >= np.diff(ye)[:, None] * np.diff(xe)[None], col, -1)


def cut_keys(code, out=None):
    s = SPEC[code]
    a = zc.keyed(SRC2 / f'{code}.png')
    H, W = a.shape[:2]
    cells = [a[round(r * H / 2):round((r + 1) * H / 2), round(c * W / 4):round((c + 1) * W / 4)] for r, c in (divmod(i, 4) for i in range(s['n']))]
    cw, ch = s['canvas']
    t, b, l, r = zc.bbox(cells[s['rest'] - 1])
    if s.get('rest_h'):
        k = (b - t) / s['rest_h']
        y0 = b - s['foot'] * k
    elif STILL[s['still']][1]:
        k = max((b - t) / 44, (r - l) / 60)
        y0 = b - (ch - (ch - 44) / 2) * k  # 整格圖貼底：腰線在格子下緣
    else:
        k = max(b - t, r - l) / 42
        y0 = (t + b) / 2 - ch / 2 * k
    x0 = (l + r) / 2 - cw / 2 * k
    ban = zc.PINKS if is_mag(code) else zc.GREENS
    frames, warn = [], []
    for i, cell in enumerate(cells):
        f = zc.to_rgba(grid(zc.nearest(cell[..., :3]), cell[..., 3] > 128, y0, x0, k, cw, ch, ban))
        m = f[..., 3] > 0
        if not m.any():
            warn.append(f'第 {i + 1} 格是空的')
        elif m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
            warn.append(f'第 {i + 1} 格碰到畫布邊')
        c = cell[..., 3] > 0
        if c.any() and (c[:2].any() or c[-2:].any() or c[:, :2].any() or c[:, -2:].any()):
            warn.append(f'第 {i + 1} 格碰到原圖格子邊')
        zc.save(f, (out or KEYS) / code / f'k{i + 1:02d}.png')
        frames.append(f)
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


def crop_box(frames, square=False, pad=6):
    H, W = frames[0].shape[:2]
    ys, xs = np.nonzero(np.any([f[..., 3] > 0 for f in frames], 0))
    y0, y1, x0, x1 = ys.min() - pad, ys.max() + 1 + pad, xs.min() - pad, xs.max() + 1 + pad
    w = min(W, -(-(x1 - x0) // 8) * 8)
    h = min(H, max(-(-(y1 - y0) // 8) * 8, w if square else 0))
    y0 = int(np.clip((y0 + y1 - h) // 2, 0, H - h))
    x0 = int(np.clip((x0 + x1 - w) // 2, 0, W - w))
    return y0, y0 + h, x0, x0 + w


def write(name, img, text, meta):
    if (INB / f'{name}-a.png').exists():
        return  # 已收圖：輸入圖留著和成品對得起來
    INB.mkdir(parents=True, exist_ok=True)
    img.save(INB / f'{name}-input.png')
    (INB / f'{name}.txt').write_text(text + '\n', encoding='utf-8')
    (INB / f'{name}.json').write_text(json.dumps(meta), encoding='utf-8')


def plain(t):
    t = re.sub(r'^(RELEASE|I0|peak|final state): ', '', t)
    return t.replace('exactly the standing pose of the reference', 'the relaxed standing pose').replace('at rest, exactly the attached still', 'at rest')


def pair_inputs(code, frames):
    s = SPEC[code]
    for n, (a, b, count) in enumerate(s['pairs'], 1):
        A, B = (np.pad(frames[i - 1], ((PAD, PAD), (PAD, PAD), (0, 0))) for i in (a, b))
        box = crop_box([A, B], square=count == 1)
        cols, rows = (3, 1) if count == 1 else (2, 2)
        img, z = sheet([A] + [None] * count + [B], cols, rows, bg_rgba(code), box)
        if count == 1:
            layout = ('The image is three equal panels side by side. The left panel and the right panel are two key frames of one pixel-art animation; do not change a single '
                      'pixel of them. Draw ONLY the empty middle panel: the in-between pose exactly halfway from the left key to the right key.')
        else:
            layout = ('The image is four equal panels, 2 columns x 2 rows, read left to right, top row first. Panel 1 (top left) and panel 4 (bottom right) are two key frames of '
                      'one pixel-art animation; do not change a single pixel of them. Draw ONLY the two empty panels: panel 2 (top right) is the pose at one third of the way from '
                      'panel 1 to panel 4, panel 3 (bottom left) is the pose at two thirds of the way.')
        person = 'loose' in s
        body = (f'Feet on the same ground line as the keys unless both keys leave the ground. Let the {s["loose"]} trail a little behind the body. ' if person else '')
        rim = 'The orange rim light stays only on the right-hand edges. ' if person or STILL[s['still']][1] and s['still'] != 'W' else ''
        text = (f'IMAGE EDIT, keep the image size. {layout}\n\nFirst key: {plain(s["poses"][a - 1])}.\nLast key: {plain(s["poses"][b - 1])}.\n\n'
                f'{s["who"].replace(" (match the attached reference exactly)", "")}\n\nSame design, same scale, same pixel grid as the keys (every art pixel is a {z}x{z} block of image '
                'pixels), the same colours only, the same dark outline. The in-between must sit between the two keys, never beyond either of them. Every prop that is in both keys is '
                f'also in the in-between, exactly once. {body}{rim}No motion lines, no blur, no glow, no sparkles, no muzzle flash, no effects, no text. The background stays flat '
                f'{bg_name(code)}.')
        write(f'{code}-{n}', img, text, dict(code=code, a=a, b=b, count=count, cols=cols, rows=rows, z=z, box=[int(v) for v in box], pad=PAD))


# 標準站姿：警長、外送員的第 1 批定稿比動作圖寬，改用動作圖的站姿（啦啦隊長差不多，沿用定稿）
MASTER = {'SH': 'SH-win-big', 'CR': 'CR-dawn'}
BLINK = {'SH': 'SH-idle-blink-v2', 'CH': 'CH-idle-blink', 'CR': 'CR-idle-blink-v2'}


def master(who):
    f = load(KEYS / MASTER[who] / 'k01.png')
    t, b, l, r = zc.bbox(f)
    out = np.zeros((150, 160, 4), np.uint8)
    x = (160 - (r - l)) // 2
    out[150 - (b - t):, x:x + r - l] = f[t:b, l:r]
    zc.save(out, CUT / f'{who}.png')


# ── 眨眼 ─────────────────────────────────────────────────────────────────────────────────
def blink_input(who):
    f = np.pad(load(CUT / f'{who}.png'), ((8, 8), (8, 8), (0, 0)))
    box = crop_box([f])
    img, z = sheet([f, f, f], 3, 1, bg_rgba(''), box)
    text = ('IMAGE EDIT, keep the image size. Three copies of the same resting pixel-art figure side by side. Change ONLY the visible eye or eyes: the left copy stays exactly as it is, the '
            'middle copy has the eyes half shut, the right copy has the eyes fully shut (one dark line each). Every other pixel stays exactly the same. Every art pixel is a '
            f'{z}x{z} block of image pixels; same colours only. No text, no effects. The background stays flat {ws.GREEN}.\n\n' + ws.PEOPLE[who]['who'].replace(' (match the attached reference exactly)', ''))
    write(BLINK[who], img, text, dict(code=BLINK[who], cols=3, rows=1, z=z, box=[int(v) for v in box], pad=8))


# ── 盤面圖待機 12 格：每張各演各的，動 1–3 點 ─────────────────────────────────────────────
R = 'unchanged, the resting image'
IDLE = {
    'SVSH': [R, 'the chest and hat 1 art pixel lower', '2 pixels lower', 'the eye half shut', 'the eye shut', 'the eye open, back up 1 pixel', 'the hat brim 1 pixel up', 'the revolver tipped 1 pixel up', 'the revolver tipped 2 pixels up', 'the revolver 1 pixel up', 'the moustache twitches 1 pixel', R],
    'SVCH': [R, 'the shoulders 1 art pixel lower, the ponytail 1 pixel left', 'the shoulders 2 pixels lower, the ponytail 2 pixels left', 'the shoulders 1 pixel lower', 'the eye shut', 'the eye open, the head 1 pixel right', 'the head 2 pixels right, the ponytail 1 pixel right',
             'the cannon 1 pixel up', 'the cannon 2 pixels up', 'the cannon 1 pixel up, the ponytail 1 pixel left', 'the cannon at rest', R],
    'SVCR': [R, 'the pizza box 1 art pixel lower', 'the pizza box 2 pixels lower, tilting right', 'the pizza box pushed up level', 'both pupils looking left', 'both pupils looking right', 'the eyes shut', 'the eyes open', 'the shoulders 2 pixels up, nervous', 'the shoulders 1 pixel up', 'the helmet visor drops 1 pixel', R],
    'ZO': [R, 'the head leans 1 art pixel to the left', 'the head leans 2 pixels to the left, the hands 1 pixel lower', 'the hands 2 pixels lower', 'the mouth 1 pixel wider open', 'the head back in the middle', 'the head 1 pixel to the right, the left hand 2 pixels up', 'the head 2 pixels right, the fingers curl', 'the pupils roll up',
           'the pupils roll down in different directions', 'the hair tuft bends 2 pixels', R],
    'ZC': [R, 'the head sinks 1 art pixel', 'the head sinks 2 pixels, the curls 1 pixel wider', 'the head back up', 'one hand opens and closes', 'the other hand opens and closes', 'the visor slips down 1 pixel', 'the visor slips down 2 pixels over one eye', 'the head jerks up, the visor back', 'the mouth shut',
           'the mouth open again, the pupils swapped', R],
    'ZJ': [R, 'the head nods 1 art pixel down', 'the head nods 2 pixels down', 'the head up, the hair 1 pixel higher', 'the head nods 2 pixels down', 'the head up, the hair 1 pixel higher', 'the left hand 2 pixels up', 'the left hand down, the right hand 2 pixels up', 'the right hand down', 'the pupils cross',
           'the headband slips 1 pixel', R],
    'W': [R, 'the head tilts 1 art pixel to the left', 'the head tilts 2 pixels to the left, the tongue hanging left', 'the head back in the middle', 'the head tilts 2 pixels to the right, the tongue swinging right', 'the head back in the middle', 'the golden ring turned 5 degrees', 'the ring turned 10 degrees', 'the ring turned 5 degrees',
          'the tongue 2 pixels longer', 'the tongue 1 pixel longer', R],
    'H1': [R, 'the whole blaster sinks 1 art pixel', 'the pump handle slides back 1 pixel', 'the pump handle back 3 pixels', 'held back', 'the pump handle snaps forward, the barrel 1 pixel up', 'the barrel 2 pixels up', 'the barrel 1 pixel up', 'level', 'tilted 2 degrees left', 'tilted 1 degree left', R],
    'H2': [R, 'the heart 1 art pixel bigger', 'the heart 2 pixels bigger', 'the heart back to its size', 'the heart 1 pixel bigger', 'the heart back to its size', 'the left latch pops open', 'the lid lifts 2 pixels', 'the lid lifts 1 pixel', 'the lid shut, the case 1 pixel lower', 'the left latch shut', R],
    'H3': [R, 'the top tin slides 1 art pixel left', 'the top tin slides 2 pixels left, tipping', 'the top tin back', 'the top tin 1 pixel right', 'the top tin 2 pixels right, tipping', 'the top tin back', 'the curled lid lifts 1 pixel', 'the curled lid lifts 3 pixels', 'the curled lid falls back', 'all tins 1 pixel lower', R],
    'H4': [R, 'the red lamp bright', 'the lamp dark', 'the lamp bright, the body shaken 1 art pixel left', 'shaken 1 pixel right', 'shaken 1 pixel left', 'still, the lamp dark', 'the antenna bends 1 pixel left', 'the antenna bends 2 pixels right', 'the antenna bends 1 pixel left', 'the knob turned a little', R],
    'L1': [R, 'the can leans 2 degrees left', 'the can leans 4 degrees left', 'the can upright', 'the can leans 4 degrees right', 'the can upright', 'the tab lifts 1 art pixel', 'the tab lifts 2 pixels', 'one small cream bubble on the lid', 'the bubble 1 pixel bigger, the tab down', 'the can squashed 1 pixel', R],
    'L2': [R, 'the torn flap lifts 1 art pixel', 'the flap lifts 3 pixels', 'the flap falls back', 'the box leans 3 degrees right', 'one cereal ring hops 2 pixels', 'the ring hops 4 pixels, the box upright', 'the ring lands', 'the box sinks 1 pixel', 'the box 1 pixel up', 'the flap trembles 1 pixel', R],
    'L3': [R, 'the left battery 1 art pixel up', 'the left battery 2 pixels up', 'the left battery down, the right one 1 pixel up', 'the right battery 2 pixels up', 'both down', 'both 1 pixel apart', 'both 2 pixels apart', 'both snap together', 'both squashed 1 pixel', 'both 1 pixel taller', R],
    'L4': [R, 'the loose strip lifts 1 art pixel', 'the loose strip lifts 3 pixels', 'the strip curls inward', 'the roll turns 5 degrees left', 'the roll turns 10 degrees left', 'the roll turns back', 'the roll turns 5 degrees right', 'the roll at rest, the strip 1 pixel longer', 'the strip 2 pixels longer', 'the strip snaps back', R],
    'S': [R, 'the round burst turned 4 degrees', 'the burst turned 8 degrees', 'the burst turned 12 degrees, 1 art pixel bigger', 'the burst turned 15 degrees, 2 pixels bigger', 'the burst 1 pixel bigger', 'the burst at its size, the rocket 1 pixel up', 'the rocket 2 pixels up, the smoke puff 1 pixel wider', 'the rocket 3 pixels up',
          'the rocket 1 pixel up, the smoke 2 pixels wider', 'the smoke back to its size', R],
}
OBJ = {**{k: v[2] for k, v in ws.SYM.items()}, **{k: v['what'] for k, v in ws.ZOMBIES.items()}, 'W': 'the bright lime wild tile with the knocked-out zombie face', 'SVSH': 'the sheriff portrait',
       'SVCH': 'the cheer captain portrait', 'SVCR': 'the courier portrait'}
assert set(IDLE) == set(OBJ) == set(STILL) and all(len(v) == 12 for v in IDLE.values())


def motion_input(sym):
    p = CUT / f'{sym}.png'
    if not STILL[sym][0].exists() or not p.exists():
        return
    f = np.pad(load(p), ((8, 8), (8, 8), (0, 0)))
    h, w = f.shape[:2]
    cols, rows = (6, 2) if w == h else (4, 3)
    name = f'{sym}-idle-v2'
    img, z = sheet([f] * 12, cols, rows, bg_rgba(name), (0, h, 0, w))
    extra = ' The plain plate at the bottom stays completely blank and never moves.' if sym == 'W' else ' The flat cut at the bottom edge never moves up or down.' if STILL[sym][1] else ''
    write(name, img, 'IMAGE EDIT of the attached input sheet, keep the image size.\n\n'
          f'The sheet is a grid of {rows} rows x {cols} cells on a flat {bg_name(name)} background, read left to right, top row first. Every cell shows the same finished pixel-art game symbol, the resting '
          f'frame of a short looping idle, with empty room around it. Each art pixel is exactly {z}x{z} image pixels: keep that grid and the palette.\nRedraw each cell as one frame of the idle, like '
          'neighbouring frames of a hand-drawn pixel animation: the object MOVES as described, by whole art pixels. Same design in every cell: same parts, same size, same outline, same colours. Parts a '
          f'cell does not mention stay exactly as in the input, pixel for pixel.{extra}\n{ws.cells_text(IDLE[sym])}\nNo new parts, no sparkles, stars, glow, rays, motion lines or trails, no text, borders or '
          f'shadows. Nothing leaves its cell. The background stays one flat colour everywhere.\n\nObject: {OBJ[sym]}.', dict(code=name, cols=cols, rows=rows, z=z, box=[0, h, 0, w], pad=8))


def write_sheet():
    L = []
    w = L.append
    has = lambda n: (INB / f'{n}-input.png').exists()  # noqa: E731
    pairs = sum(len(s['pairs']) for s in SPEC.values())
    ready_pairs = sum(has(f'{c}-{n}') for c, s in SPEC.items() for n in range(1, len(s['pairs']) + 1))
    small = list(BLINK.values()) + [f'{s}-idle-v2' for s in IDLE]
    ready = sum(has(n) for n in small)
    cmd = str(HERE / 'build_zombie_inputs.py')
    w('# Zombie Siege 殭屍圍城 — 中間格生圖單（全部動作一次開）\n')
    w('由 `wp/apps/ZombieSiege殭屍圍城/design/cels/build_zombie_inputs.py` 產生，**不要手改**（改腳本再重跑）。關鍵格見[第 2 批生圖單](ZOMBIESIEGE_第2批生圖單.md)。\n')
    w('| 內容 | 編輯圖總數 | 現在就能做 |\n|---|---|---|')
    w(f'| 三人眨眼、盤面圖待機 | {len(small)} | {ready} |')
    w(f'| 動作的中間格 | {pairs} | {ready_pairs} |')
    w(f'| **合計** | **{len(small) + pairs}** | **{ready + ready_pairs}** |\n')
    w('## 1. 怎麼做（每一張都一樣）\n')
    w('1. 每交一張關鍵格或靜止圖，就跑下面這行。它會切好關鍵格，做好輸入圖和提示詞，並更新這份單。\n')
    w(f'```powershell\n& "E:\\stake\\math-sdk\\env\\Scripts\\python.exe" "{cmd}"\n```\n')
    w(f'2. 輸入圖在 `{INB}\\<名稱>-input.png`，提示詞是同名 `.txt`。')
    w('3. 用**圖片編輯**，不要重新生圖：把輸入圖當要編輯的圖，貼上 `.txt` 全文。')
    w('4. 關鍵格**一個點都不能動**，只畫空欄。補 1 張是三欄並排；補 2 張是 2×2，左上和右下是關鍵格。')
    w('5. 存成 `inbetween\\<名稱>-a.png`，尺寸比例和底色不變。每張只交一個版本，不滿意就重做覆蓋。')
    w('6. 先自己看一遍：手、腳、頭在兩個關鍵格中間，不能超前；臉和衣服一樣；**道具不能多一個或少一個**（槍、彩球砲、披薩盒、帽子）；腳底沒有浮起。')
    w('7. 腳本印出「碰到畫布邊」「碰到原圖格子邊」或「是空的」時，那張關鍵格要重生，不要接著做它的中間格。\n')
    w('## 2. 眨眼與待機\n')
    w('倖存者待機的呼吸由程式做，這裡只補眨眼。盤面圖的待機每格都要真的動 1–3 點，不能只換色。\n')
    w('| 名稱 | 內容 | 狀態 |\n|---|---|---|')
    for n in small:
        k = n.split('-')[0]
        w(f'| `{n}` | {"睜眼、半閉、閉眼 3 格" if "blink" in n else "待機 12 格，一次畫完"} | {"輸入圖已做好" if has(n) else "等關鍵格"} |')
    w('\n## 3. 每個動作要補的中間格\n')
    w('「K1→K2」是第 1 張和第 2 張關鍵格之間。名稱後面的數字就是檔名的編號，例如 `SH-watch-1`。\n')
    w('| 代號 | 總張數 | 關鍵 | 要補的中間格 | 狀態 |\n|---|---|---|---|---|')
    for c, s in SPEC.items():
        if s['pairs']:
            desc = '、'.join(f'{n}：K{a}→K{b}' + ('（2 張）' if k == 2 else '') for n, (a, b, k) in enumerate(s['pairs'], 1))
            w(f'| `{c}` | {s["total"]} | {s["n"]} | {desc} | {"輸入圖已做好" if has(f"{c}-1") else "待關鍵格"} |')
    w('\n不補中間格（全部畫好）：' + '、'.join(f'`{c}`' for c, s in SPEC.items() if not s['pairs']) + '，以及第 2 批 D、E 段的逐格圖。')
    SHEET_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(SHEET_MD.name, f'眨眼待機 {ready}/{len(small)}、中間格 {ready_pairs}/{pairs}')


def job(t):
    """一件工作：('still', 碼)、('old', 代號)、('key', 代號)"""
    kind, c = t
    if kind == 'still':
        cut_still(c)
        motion_input(c)
    elif kind == 'old':  # 舊色關鍵格：中間格是照它畫的
        with zc.first34():
            cut_keys(c, KEYS34)
    else:
        frames, warn = cut_keys(c)
        pair_inputs(c, frames)
        return f'{c}: {len(frames)} 張關鍵格、{len(SPEC[c]["pairs"])} 張中間格輸入' + (f'　注意：{"；".join(warn)}' if warn else '')
    return ''


def main(argv):
    bad = [c for c in argv if not (SRC2 / f'{c}.png').exists()]
    if bad:
        print('還沒交：', '、'.join(bad))
    codes = [c for c in SPEC if (SRC2 / f'{c}.png').exists() and (not argv or c in argv)]
    todo = [('old', c) for c in codes] + [('key', c) for c in codes]
    with Pool(6) as p:
        for line in p.imap(job, todo, 2):
            if line:
                print(line)
        p.map(job, [('still', c) for c in STILL])  # 靜止圖要等關鍵格
    for who in MASTER:
        master(who)
    for who in ws.PEOPLE:
        blink_input(who)
    write_sheet()


if __name__ == '__main__':
    main(sys.argv[1:])
