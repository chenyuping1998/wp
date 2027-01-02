"""Pixel Heist 第 2 批：關鍵格切格＋中間格編輯輸入（關鍵格和中間格同一輪做完）。

    python design/cels/build_heist_inputs.py                 # 已交的每一張
    python design/cels/build_heist_inputs.py HK-watch H2-still

1. 定稿、靜止圖（*-ref-v2、*-still）→ cut/<碼>.png（1x）
2. 逐格關鍵格（2 列 × 4 欄）→ 每格縮到點網格、鎖 34 色 → cut/keys/<代號>/k01.png…
   比例與位置由同一張的「靜止格」定，整張共用，所以格子裡的位移會保留。
3. 每一對要補的關鍵格 → inbetween/<代號>-<n>-input.png ＋ .txt（提示詞）＋ .json（裁切位置，收圖時貼回用）
   補 1 張：[關鍵 A | 空 | 關鍵 B]；補 2 張：2×2（關鍵 A、空、空、關鍵 B）
4. 眨眼（三人）與獎圖待機 12 格的編輯輸入
5. 重寫 proposals/PixelHeist像素金庫/PIXELHEIST_中間格生圖單.md（沒交關鍵格的標「待關鍵格」）
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import heist_batch1 as b1  # noqa: E402  定稿、圖示、整格牌的切法
import heist_common as hc  # noqa: E402
import heist_people_fix as pf  # noqa: E402  人物關鍵格修補
import heist_tile_fix as tf  # noqa: E402  整格牌對齊、獎圖修補
import write_heist_batch2_sheet as ws  # noqa: E402  姿勢表

SRC2, INB, KEYS = hc.SRC / 'batch2', hc.SRC / 'inbetween', hc.CUT / 'keys'
SHEET_MD = hc.PROP / 'PIXELHEIST_中間格生圖單.md'
MAG_CODES = {'L3-act', 'V1-open'}
MAX_SIDE = 2048
PAD = 16  # 中間格輸入四周墊的點數：矮的牌也能裁成正方，三欄不超過 3:1

ACT = {a[0]: a for a in ws.ACTS}
SPECIAL = {s[0]: s for s in ws.SPECIAL}


def singles(n):
    return [(i, i + 1, 1) for i in range(1, n)]


def spec(code):
    """代號 → dict(n 關鍵格數, total, pairs, canvas(寬, 高), foot, rest 靜止格, rest_w/h, poses, who)；不是逐格的回 None"""
    who, _, act = code.partition('-')
    if who in ws.PEOPLE and act in ACT:
        total = ACT[act][2]
        n = ws.NKEYS[total]
        pairs = singles(n) if total == 15 else singles(n - 1) + [(n - 1, n, 2)]
        return dict(n=n, total=total, pairs=pairs, canvas=(176, 196), foot=186, rest=1, rest_h=150, poses=ACT[act][5][who],
                    who=ws.PEOPLE[who]['who'], loose=ws.PEOPLE[who]['loose'])
    if act == 'act' and who in ws.SYM:
        tile = who == 'W'
        return dict(n=7, total=15, pairs=singles(7) + [(7, 1, 1)], canvas=(76, 60) if tile else (56, 56), rest=1, still=who,
                    poses=ws.sym_poses(who), who=f'Object: {ws.SYM[who][2]}.')
    if who in ws.VAULTS and act in ('lock', 'open'):
        return dict(n=8, total=8, pairs=[], canvas=(76, 60), rest=8 if act == 'lock' else 1, still=who,
                    poses=(ws.v_lock if act == 'lock' else ws.v_open)(who), who=f'Object: {ws.VAULTS[who][1]}.')
    if code in SPECIAL:
        s = SPECIAL[code]
        w, h = (int(v) for v in s[3].split('×'))
        rest = {'D-land': 5, 'K-land': 8, 'A-land': 8, 'K-collect': 1, 'A-spin': 3}.get(code)
        pairs = {'D-blast': singles(7) + [(7, 8, 2)], 'K-collect': singles(8) + [(8, 1, 1)], 'A-spin': singles(6) + [(6, 1, 1)]}.get(code, [])
        # 沒有靜止格的（爆炸、火浪）用最寬的一格定比例
        fill = {'D-blast': 84, 'D-wave': 58}.get(code)
        return dict(n=s[4], total=s[5], pairs=pairs, canvas=(w, h), rest=rest, still=who if rest else None, fill=fill, poses=s[10], who=f'Object: {s[7]}.')
    return None


CODES = [i[1] for i in ws.all_items()]
SPEC = {c: spec(c) for c in CODES}
SPEC = {c: s for c, s in SPEC.items() if s}
for _c, _s in SPEC.items():
    made = _s['n'] + sum(k for *_, k in _s['pairs']) + (1 if _c.endswith('-act') else 0)  # 獎圖最後一張是靜止圖
    assert made == _s['total'] and len(_s['poses']) == _s['n'], (_c, made, _s['total'])


def load(p):
    return np.array(Image.open(p).convert('RGBA'))


def span(a):
    t, b, l, r = hc.bbox(a)
    return b - t, r - l


def touch(sym, f, oy=0, ox=0):
    """縮小後斷掉或搶眼的地方：W 的白框線、L4 指針、焦黑格的外框。oy、ox＝牌在畫布裡的位置"""
    f = f.copy()
    c = {k: hc.rgb(k) + (255,) for k in hc.NAMES}
    at = lambda y, x, *names: any(tuple(f[y, x]) == c[n] for n in names)  # noqa: E731
    if sym == 'W':
        ring = [(2, x) for x in range(3, 57)] + [(42, x) for x in range(3, 57)] + [(y, x) for y in range(3, 42) for x in (2, 57)]
        for y, x in ring:
            if at(oy + y, ox + x, 'purple2', 'marble1') or (x in (2, 57) and y >= 30 and at(oy + y, ox + x, 'ink0')):
                f[oy + y, ox + x] = c['white']
    elif sym == 'L4':
        for y in (11, 12):
            for x in range(16, 26):
                if at(oy + y, ox + x, 'red1'):
                    f[oy + y, ox + x] = c['orange1']
    elif sym == 'D-spent':
        for y in range(44):
            for x in range(60):
                if min(y, x, 43 - y, 59 - x) < 4:
                    if at(oy + y, ox + x, 'orange2', 'gold0', 'skin0', 'skin1', 'orange1', 'gold1'):
                        f[oy + y, ox + x] = c['orange0']
                    elif at(oy + y, ox + x, 'red1', 'red2'):
                        f[oy + y, ox + x] = c['red0']
    return f


def cut_single(code):
    """定稿、靜止圖 → cut/<碼>.png"""
    p, stem = SRC2 / f'{code}.png', code.rsplit('-still', 1)[0].replace('-ref-v2', '')
    if code == 'HK-ref-v2':
        out = b1.figure(p, False)
    elif code in ('W-still', 'D-spent', 'HS-slot-empty'):
        out, _ = b1.tile(p)
    elif code.endswith('-still'):
        out = b1.icon(p, ban=() if code == 'L3-still' else hc.GREENS)
    elif code == 'HS-slot-lock':
        a = hc.keyed(p)
        H, W = a.shape[:2]
        # 照原圖比例一角佔 18×17 點，會壓到「1000×」；四角各自縮成 11×10，貼在 64×48 的四個角
        out = np.zeros((48, 64, 4), np.uint8)
        for v in (0, 1):
            for h in (0, 1):
                part = a[v * H // 2:(v + 1) * H // 2, h * W // 2:(h + 1) * W // 2]
                t, b, l, r = hc.bbox(part)
                c = hc.to_rgba(hc.grid(part, t, b, l, r, 11, 10, ban=hc.GREENS))
                out[v * 38:v * 38 + 10, h * 53:h * 53 + 11] = c
    elif code == 'HS-laser':
        a = hc.keyed(p)
        W = a.shape[1]
        for k, part in (('HS-laser-off', a[:, :W // 2]), ('HS-laser-on', a[:, W // 2:])):
            t, b, l, r = hc.bbox(part)
            s = max(b - t, r - l) / 16
            y, x = (t + b) / 2 - 8 * s, (l + r) / 2 - 8 * s
            hc.save(hc.to_rgba(hc.grid(part, round(y), round(y + 16 * s), round(x), round(x + 16 * s), 16, 16, ban=hc.GREENS)), hc.CUT / f'{k}.png')
        return 'HS-laser-off／on'
    else:
        return None
    # 動作圖已交的，靜止圖改用動作圖的靜止格（見 finish），這裡另存不覆蓋
    act = tf.REST[stem][0] if stem in tf.REST else f'{stem}-act'
    hc.save(touch(stem, out), hc.CUT / (f'{stem}-still.png' if (SRC2 / f'{act}.png').exists() else f'{stem}.png'))
    return stem


def cut_keys(code):
    s = SPEC[code]
    ban = hc.PERSON_BAN if s.get('rest_h') else () if code in MAG_CODES else hc.GREENS
    sym = s.get('still')
    if sym in tf.TILES:
        return finish(code, [hc.to_rgba(x) for x in tf.frames(code, ban)])
    a = hc.keyed(SRC2 / f'{code}.png')
    H, W = a.shape[:2]
    cells = []
    for i in range(s['n']):
        r, c = divmod(i, 4)
        cells.append(a[round(r * H / 2):round((r + 1) * H / 2), round(c * W / 4):round((c + 1) * W / 4)])
    cw, ch = s['canvas']
    ch0, cw0 = min(c.shape[0] for c in cells), min(c.shape[1] for c in cells)
    if s.get('rest'):
        t, b, l, r = hc.bbox(cells[s['rest'] - 1])
        if s.get('rest_h'):
            k = (b - t) / s['rest_h']
        else:
            k = max(b - t, r - l) / 42  # 獎圖最長邊 42 點
        cx, bottom, cy = (l + r) / 2, b, (t + b) / 2
    else:
        k = max(span(c)[1] for c in cells) / s['fill']
        cx, cy, bottom = cw0 / 2, ch0 / 2, None
    y0 = bottom - s['foot'] * k if s.get('foot') else cy - ch / 2 * k
    x0 = cx - cw / 2 * k
    P = int(max(cw, ch) * k) + 2
    raw = []
    for cell in cells:
        pad = np.pad(cell, ((P, P), (P, P), (0, 0)))
        raw.append(hc.to_rgba(hc.grid(pad, round(y0) + P, round(y0 + ch * k) + P, round(x0) + P, round(x0 + cw * k) + P, cw, ch, ban=ban)))
    if code == 'H1-act':  # 第 5–7 格落地低了 2 點，貼回地面
        raw = [np.roll(f, -2, 0) if i >= 4 else f for i, f in enumerate(raw)]
    if code == 'L3-act':  # 跳起的兩格原圖比地面還低，往上提
        raw = [np.roll(f, -2, 0) if i in (2, 3) else f for i, f in enumerate(raw)]
    if code == 'D-blast':
        raw = [hc.to_rgba(tf.smoke(i + 1, pf.index(f))) for i, f in enumerate(raw)]
    return finish(code, raw)


def finish(code, raw):
    """修補 → 檢查 → 存檔。獎圖和牌的靜止圖改成動作圖的靜止格，靜止、演出、待機才是同一張"""
    s, sym = SPEC[code], SPEC[code].get('still')
    cw, ch = s['canvas']
    frames, warn = [], []
    out = KEYS / code
    if sym in tf.TILES and (SRC2 / f'{tf.REST[sym][0]}.png').exists():
        rest = hc.to_rgba(tf.rest_tile(sym))
        if sym == 'W':
            rest = touch('W', rest, tf.M, tf.M)
        hc.save(rest[tf.M:-tf.M, tf.M:-tf.M], hc.CUT / f'{sym}.png')
        if s['rest'] and not code.startswith('W'):
            raw[s['rest'] - 1] = rest
        if code == 'A-spin':
            raw[2] = rest
    elif sym:
        hc.save(raw[0][7:-7, 7:-7], hc.CUT / f'{sym}.png')
    for i, f in enumerate(raw):
        if sym == 'W':
            f = touch('W', f, tf.M, tf.M)
        m = f[..., 3] > 0
        if s.get('rest_h') and m.any():
            f = pf.fix(code, i + 1, f, s['poses'][i], raw)
            m = f[..., 3] > 0
        if not m.any():
            warn.append(f'第 {i + 1} 格是空的')
        elif m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
            warn.append(f'第 {i + 1} 格碰到畫布邊')
        hc.save(f, out / f'k{i + 1:02d}.png')
        frames.append(f)
    return frames, warn


def bg_rgba(code):
    return (255, 0, 255, 255) if code in MAG_CODES or code == 'L3-idle-motion' else (0, 255, 0, 255)


def bg_name(code):
    return ws.MAGENTA if bg_rgba(code)[1] == 0 else ws.GREEN


def sheet(frames, cols, rows, bg, box):
    """frames（可含 None）排成 cols×rows，裁到 box，放大成整數倍"""
    y0, y1, x0, x1 = box
    h, w = y1 - y0, x1 - x0
    z = int(min(8, MAX_SIDE // (w * cols), MAX_SIDE // (h * rows)))
    assert z >= 3, (w, h, cols, rows)
    out = Image.new('RGBA', (w * cols * z, h * rows * z), bg)
    for i, f in enumerate(frames):
        if f is not None:
            im = Image.fromarray(f[y0:y1, x0:x1]).resize((w * z, h * z), Image.NEAREST)
            out.alpha_composite(im, ((i % cols) * w * z, (i // cols) * h * z))
    return out.convert('RGB'), z


def crop_box(frames, square=False, pad=6):
    """兩格的聯集外框＋留邊，取 8 的倍數；square＝高不小於寬（三欄並排才不會超過 3:1）"""
    H, W = frames[0].shape[:2]
    m = np.any([f[..., 3] > 0 for f in frames], 0)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min() - pad, ys.max() + 1 + pad, xs.min() - pad, xs.max() + 1 + pad
    w = min(W, -(-(x1 - x0) // 8) * 8)
    h = min(H, max(-(-(y1 - y0) // 8) * 8, w if square else 0))
    y0 = int(np.clip((y0 + y1 - h) // 2, 0, H - h))
    x0 = int(np.clip((x0 + x1 - w) // 2, 0, W - w))
    return y0, y0 + h, x0, x0 + w


def write(name, img, text, meta=None):
    INB.mkdir(parents=True, exist_ok=True)
    img.save(INB / f'{name}-input.png')
    (INB / f'{name}.txt').write_text(text + '\n', encoding='utf-8')
    if meta:
        (INB / f'{name}.json').write_text(json.dumps(meta), encoding='utf-8')


def plain(t):
    """關鍵格提示詞的一格 → 中間格用的一句：拿掉標記和只在關鍵格圖上有意義的說法"""
    t = re.sub(r'^(LOOP START|RELEASE|I0): ', '', t)
    t = re.sub(r' ?\((almost the pose of cell \d|final state)\)', '', t)
    return (t.replace('exactly the standing pose of the reference', 'the relaxed standing pose')
            .replace('resting, exactly the attached still', 'at rest').replace('at rest, exactly the attached still', 'at rest'))


def pair_inputs(code, frames):
    s = SPEC[code]
    for n, (a, b, count) in enumerate(s['pairs'], 1):
        A, B = (np.pad(frames[i - 1], ((PAD, PAD), (PAD, PAD), (0, 0))) for i in (a, b))
        box = crop_box([A, B], square=count == 1)
        cols, rows = (3, 1) if count == 1 else (2, 2)
        img, z = sheet([A] + [None] * count + [B], cols, rows, bg_rgba(code), box)
        if count == 1:
            layout = ('The image is three equal panels side by side. The left panel and the right panel are two key frames of one pixel-art animation; '
                      'do not change a single pixel of them. Draw ONLY the empty middle panel: the in-between pose exactly halfway from the left key to the right key.')
        else:
            layout = ('The image is four equal panels, 2 columns x 2 rows, read left to right, top row first. Panel 1 (top left) and panel 4 (bottom right) are two '
                      'key frames of one pixel-art animation; do not change a single pixel of them. Draw ONLY the two empty panels: panel 2 (top right) is the pose at '
                      'one third of the way from panel 1 to panel 4, panel 3 (bottom left) is the pose at two thirds of the way.')
        person = 'loose' in s
        who = s['who'].replace(' (match the attached reference exactly)', '')
        text = (f'IMAGE EDIT, keep the image size. {layout}\n\nFirst key: {plain(s["poses"][a - 1])}.\nLast key: {plain(s["poses"][b - 1])}.\n\n{who}\n\n'
                f'Same design, same scale, same pixel grid as the keys (every art pixel is a {z}x{z} block of image pixels), the same colours only, the same dark '
                'outline. The in-between must sit between the two keys, never beyond either of them. '
                + (f'Feet on the same ground line as the keys unless both keys leave the ground. Let the {s["loose"]} trail a little behind the body. The red rim light '
                   'stays only on the right-hand edges. ' if person else '')
                + f'No motion lines, no blur, no glow, no sparkles, no effects, no text. The background stays flat {bg_name(code)}.')
        write(f'{code}-{n}', img, text, dict(code=code, a=a, b=b, count=count, cols=cols, rows=rows, z=z, box=[int(v) for v in box], pad=PAD))


# ── 眨眼 ────────────────────────────────────────────────────────────────────────────────
EYES = {'HK': 'the eye behind the front lens of the glasses', 'LS': 'the eye in the opening of the mask', 'DM': 'the eye behind the goggles'}


def blink_input(who):
    f = load(hc.CUT / f'{who}.png')
    box = crop_box([np.pad(f, ((8, 8), (8, 8), (0, 0)))])
    f = np.pad(f, ((8, 8), (8, 8), (0, 0)))
    img, z = sheet([f, f, f], 3, 1, bg_rgba(''), box)
    text = (f'IMAGE EDIT, keep the image size. Three copies of the same resting pixel-art figure side by side. Change ONLY {EYES[who]}: the left copy stays exactly '
            'as it is, the middle copy has the eye half shut, the right copy has the eye fully shut (one dark curved line). Every other pixel stays exactly the same. '
            f'Every art pixel is a {z}x{z} block of image pixels; same colours only. No text, no effects. The background stays flat {ws.GREEN}.\n\n' + ws.PEOPLE[who]['who'].replace(' (match the attached reference exactly)', ''))
    write(f'{who}-idle-blink', img, text, dict(code=f'{who}-idle-blink', cols=3, rows=1, z=z, box=[int(v) for v in box], pad=8))


# ── 獎圖待機 12 格：每張各演各的，動 1–3 點 ────────────────────────────────────────────
R = 'unchanged, the resting image'
IDLE = {
    'H1': [R, 'the top bar tips 1 art pixel to the left', 'the top bar tips 2 pixels to the left, its right end lifted', 'the top bar rocks back level',
           'the top bar tips 1 pixel to the right', 'the top bar level again', 'the whole stack sinks 1 pixel', 'the whole stack hops 2 pixels up',
           'the stack lands, the two lower bars 1 pixel further apart', 'the lower bars slide back together', 'the cream top edges of the bars one shade lighter', R],
    'H2': [R, 'the diamond turns slightly: the middle facet line moves 1 pixel to the right', 'turned further: the facet lines moved 2 pixels to the right, the outline 1 pixel narrower',
           'turned further: 3 pixels, 2 pixels narrower', 'coming round: the next facet appears at the left', 'the next facet half way across', 'almost facing front again', 'facing front, floated 1 pixel up',
           'floated 2 pixels up', 'back down 1 pixel', 'the top facet drawn in white', R],
    'H3': [R, 'the long hand moved one step clockwise', 'the long hand moved two steps', 'the long hand moved three steps, pointing right', 'the long hand pointing lower right',
           'the long hand pointing down', 'the long hand pointing lower left', 'the long hand pointing left', 'the long hand pointing upper left', 'the long hand almost at the top, the crown out 1 pixel',
           'the long hand back home, the case hopped 1 pixel up', R],
    'H4': [R, 'the lid lowers 1 art pixel', 'the lid lowers 2 pixels', 'the lid lowers 3 pixels', 'the lid springs back up 1 pixel past its rest position', 'the lid at rest',
           'the hanging pearls swing 1 pixel to the left', 'the pearls swing 2 pixels to the left', 'the pearls swing back through the middle', 'the pearls swing 1 pixel to the right', 'the purple gem one shade lighter', R],
    'L1': [R, 'the knob turned a little clockwise: the pointer 1 art pixel to the right', 'the pointer 3 pixels to the right', 'the pointer at the upper right', 'holding at the upper right',
           'turning back, the pointer 3 pixels to the right', 'the pointer at the top', 'the pointer 3 pixels to the left', 'the pointer at the upper left', 'turning back, the pointer 2 pixels to the left', 'the knob pressed in 1 pixel', R],
    'L2': [R, 'the knob pushed in: 1 pixel smaller on each side', 'the knob pushed in further: 2 pixels smaller', 'holding pushed in', 'the knob pops out: 1 pixel bigger than at rest', 'the knob at its normal size',
           'the whole dial tilts, its left side 1 pixel lower', 'level again', 'tilts the other way, its right side 1 pixel lower', 'level again', 'the white pointer notch blinks off, the same colour as the knob', R],
    'L3': [R, 'the whole dial leans, its top point 1 pixel to the left', 'the top point 2 pixels to the left', 'back to the middle', 'the top point 1 pixel to the right', 'the top point 2 pixels to the right',
           'back to the middle', 'sinks 1 pixel, squashed', 'hops 2 pixels up', 'lands, squashed 1 pixel', 'the knob one shade lighter', R],
    'L4': [R, 'the star knob turned 6 degrees clockwise', 'turned 12 degrees', 'turned 18 degrees', 'turned 24 degrees', 'turned 36 degrees', 'turned 48 degrees', 'turned 60 degrees', 'turned 68 degrees',
           'turned 74 degrees, past its rest position by 2 degrees', 'turned back to the rest position', R],
    'W': [R, 'the yellow eyes half shut', 'the eyes shut: two dark curved lines', 'the eyes half open', 'the eyes open, both dark pupils looking left', 'still looking left, the head leaned 1 art pixel to the left',
          'the pupils in the middle, the head straight', 'the pupils looking right', 'still looking right, the head leaned 1 pixel to the right', 'the head sinks 2 pixels behind the plate', 'the head comes back up, the gloved fingers lifted 1 pixel', R],
    'V1': [R, 'the three-spoke handwheel turned 10 degrees clockwise', 'turned 20 degrees', 'turned 30 degrees', 'turned 40 degrees', 'holding at 40 degrees', 'turned back to 30 degrees', 'turned back to 20 degrees', 'turned back to 10 degrees',
           'the handwheel at rest, the whole door 1 pixel to the right', 'the door 1 pixel to the left', R],
    'V2': [R, 'the gold handwheel turned 9 degrees anticlockwise', 'turned 18 degrees', 'turned 27 degrees', 'turned 36 degrees', 'turned 54 degrees', 'turned 72 degrees (it looks the same as at rest)', 'one bolt slides out 1 art pixel from the right-hand edge',
           'the bolt out 2 pixels', 'the bolt back 1 pixel', 'the bolt in, the gold rim one shade lighter along the top', R],
    'V3': [R, 'the big diamond lifts 1 art pixel out of its claws', 'lifted 2 pixels', 'lifted 2 pixels, its facet lines moved 1 pixel to the right', 'its facet lines moved 2 pixels to the right', 'the facet lines back, still lifted 2 pixels',
           'lowered 1 pixel', 'back in the claws', 'the claws close 1 pixel', 'the claws open again', 'the small stones along the top edge one shade lighter', R],
    'K': [R, 'the key rises 1 art pixel off the tile', 'the key rises 2 pixels, its teeth tipped up 1 pixel', 'the teeth tipped up 2 pixels', 'the teeth level', 'the teeth tipped down 1 pixel', 'the teeth level, the key 1 pixel up', 'the key back on the tile',
          'the key slides 1 pixel to the left', 'the key slides 2 pixels to the right', 'the key back in the middle', R],
    'D': [R, 'the fuse bends 1 art pixel to the left', 'the fuse bends 2 pixels to the left', 'the fuse straight', 'the fuse bends 1 pixel to the right', 'the fuse bends 2 pixels to the right', 'the fuse straight',
          'the left stick jumps 1 pixel up in the strap', 'the middle stick jumps 1 pixel up, the left one down', 'the right stick jumps 1 pixel up, the middle one down', 'all sticks down, the strap squeezed 1 pixel', R],
}
IDLE_OBJ = {**{k: v[2] for k, v in ws.SYM.items()}, **{k: v[1] for k, v in ws.VAULTS.items()}, 'K': 'the teal tile with the cyan key', 'D': 'the dynamite tile'}
assert all(len(v) == 12 for v in IDLE.values()) and set(IDLE) == set(IDLE_OBJ)


def motion_input(sym):
    p = hc.CUT / f'{sym}.png'
    # W 重畫前 cut/W.png 還是第 1 批的面罩，不能拿來做
    if not p.exists() or (sym == 'W' and not (SRC2 / 'W-still.png').exists()):
        return False
    f = np.pad(load(p), ((8, 8), (8, 8), (0, 0)))
    h, w = f.shape[:2]
    cols, rows = (6, 2) if w == h else (4, 3)
    name = f'{sym}-idle-motion'
    img, z = sheet([f] * 12, cols, rows, bg_rgba(name), (0, h, 0, w))
    plate = ' The plain plate at the bottom stays completely blank and never moves.' if sym in ('W', 'V1', 'V2', 'V3', 'K') else ''
    states = ' '.join(f'Cell {i + 1}: {t}.' for i, t in enumerate(IDLE[sym]))
    write(name, img, 'IMAGE EDIT of the attached input sheet, keep the image size.\n\n'
          f'The sheet is a grid of {rows} rows x {cols} cells on a flat {bg_name(name)} background, read left to right, top row first. Every cell shows the same finished pixel-art game '
          f'symbol, the resting frame of a short looping idle, with empty room around it. Each art pixel is exactly {z}x{z} image pixels: keep that grid and the palette.\n'
          'Redraw each cell as one frame of the idle, like neighbouring frames of a hand-drawn pixel animation: the object MOVES as described, by whole art pixels. Same design in every '
          'cell: same parts, same size, same outline, same colours (only where a cell says lighter). Parts a cell does not mention stay exactly as in the input, pixel for pixel.'
          f'{plate}\n{states}\nNo new parts, no sparkles, stars, glow, rays, motion lines or trails, no text, borders or shadows. Nothing leaves its cell. The background stays one flat '
          f'colour everywhere.\n\nObject: {IDLE_OBJ[sym]}.', dict(code=name, cols=cols, rows=rows, z=z, box=[0, h, 0, w], pad=8))
    return True


def write_sheet():
    L = []
    w = L.append
    has = lambda n: (INB / f'{n}-input.png').exists()  # noqa: E731
    pairs = sum(len(s['pairs']) for s in SPEC.values())
    ready_pairs = sum(has(f'{c}-{n}') for c, s in SPEC.items() for n in range(1, len(s['pairs']) + 1))
    small = [f'{p}-idle-blink' for p in ws.PEOPLE] + [f'{s}-idle-motion' for s in IDLE]
    ready = [n for n in small if has(n)]
    w('# Pixel Heist 像素金庫 — 中間格生圖單（全部動作一次開）\n')
    w('由 `wp/apps/PixelHeist像素金庫/design/cels/build_heist_inputs.py` 產生，**不要手改**（改腳本再重跑）。關鍵格見[第 2 批生圖單](PIXELHEIST_第2批生圖單.md)，張數見[動畫需求單](PIXELHEIST_動畫需求單.md)。\n')
    w('**12-26 全部收齊，326 張全部採用，這份單不用再做。** 收圖結果見[第 2 批生圖單](PIXELHEIST_第2批生圖單.md)。\n')
    w('| 內容 | 編輯圖總數 | 現在就能做 |\n|---|---|---|')
    w(f'| 三人眨眼、獎圖待機 | {len(small)} | {len(ready)} |')
    w(f'| 動作的中間格 | {pairs} | {ready_pairs} |')
    w(f'| **合計** | **{len(small) + pairs}** | **{len(ready) + ready_pairs}** |\n')
    w('## 1. 怎麼做（每一張都一樣）\n')
    w('1. 每交一張關鍵格或靜止圖，就跑下面這行。它會切好關鍵格，做好輸入圖和提示詞，並更新這份單。\n')
    w('```powershell\npython "E:\\stake\\wp\\apps\\PixelHeist像素金庫\\design\\cels\\build_heist_inputs.py"\n```\n')
    w(f'2. 輸入圖在 `{ws.SRC}\\inbetween\\<名稱>-input.png`，提示詞是同名 `.txt`。')
    w('3. 用**圖片編輯**，不要重新生圖：把輸入圖當要編輯的圖，貼上 `.txt` 全文。')
    w('4. 關鍵格**一個點都不能動**，只畫空欄。補 1 張是三欄並排；補 2 張是 2×2，左上和右下是關鍵格。')
    w('5. 存成 `inbetween\\<名稱>-a.png`，尺寸比例和底色不變。每張只交一個版本，不滿意就重做覆蓋。')
    w('6. 先自己看一遍：手、腳、頭在兩個關鍵格中間，不能超前；臉和衣服一樣；腳底沒有浮起；沒有多出線條或文字。')
    w('7. 腳本印出「碰到畫布邊」或「是空的」時，那張關鍵格要重生。\n')
    w('## 2. 眨眼與獎圖待機\n')
    w('人物待機的呼吸由程式做，這裡只補眨眼。警報 A 的待機直接用 `A-spin`。待機每格都要真的動 1–3 點，不能只換色。\n')
    w('| 名稱 | 內容 | 狀態 |\n|---|---|---|')
    for n in small:
        need = 'HK-ref-v2' if n.startswith('HK') else f'{n.split("-")[0]}-still'
        w(f'| `{n}` | {"睜眼、半閉、閉眼 3 格" if "blink" in n else "待機 12 格，一次畫完"} | {"輸入圖已做好" if has(n) else f"等 `{need}`"} |')
    w('\n## 3. 每個動作要補的中間格\n')
    w('「K1→K2」是第 1 張和第 2 張關鍵格之間。名稱後面的數字就是檔名的編號，例如 `HK-watch-1`。\n')
    w('| 代號 | 總張數 | 關鍵 | 要補的中間格 | 狀態 |\n|---|---|---|---|---|')
    for c, s in SPEC.items():
        if not s['pairs']:
            continue
        desc = '、'.join(f'{n}：K{a}→K{b}' + ('（2 張）' if k == 2 else '') for n, (a, b, k) in enumerate(s['pairs'], 1))
        w(f'| `{c}` | {s["total"]} | {s["n"]} | {desc} | {"輸入圖已做好" if has(f"{c}-1") else "待關鍵格"} |')
    none = '、'.join(f'`{c}`' for c, s in SPEC.items() if not s['pairs'])
    w(f'\n不補中間格（8 張全畫）：{none}，以及第 2 批 D、E 段的逐格圖。')
    SHEET_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(SHEET_MD, f'小圖 {len(ready)}/{len(small)}、中間格 {ready_pairs}/{pairs}')


def main(argv):
    wanted = argv or [c for c in CODES if (SRC2 / f'{c}.png').exists()]
    # 定稿、靜止圖先切，後面的動作才有比例可用
    for code in sorted(wanted, key=lambda c: c in SPEC):
        if not (SRC2 / f'{code}.png').exists():
            print(f'{code}: 還沒交')
        elif code in SPEC:
            still = SPEC[code].get('still')
            if still and not (hc.CUT / f'{still}.png').exists():
                print(f'{code}: 先交 {still}-still')
                continue
            frames, warn = cut_keys(code)
            pair_inputs(code, frames)
            print(f'{code}: {len(frames)} 張關鍵格、{len(SPEC[code]["pairs"])} 張中間格輸入' + (f'　注意：{"；".join(warn)}' if warn else ''))
        else:
            stem = cut_single(code)
            print(f'{code}: ' + (f'→ cut/{stem}.png' if stem else '收圖時另外切'))
    for who in ws.PEOPLE:
        if who != 'HK' or (SRC2 / 'HK-ref-v2.png').exists():
            blink_input(who)
    for sym in IDLE:
        motion_input(sym)
    write_sheet()


if __name__ == '__main__':
    main(sys.argv[1:])
