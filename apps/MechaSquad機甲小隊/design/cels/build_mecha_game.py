"""Mecha Squad：cut/ 的定稿 → 遊戲圖集（1 倍點）＋ src/game/assetsMecha.ts、symbolMotion.ts、mechSheets.ts。

    python design/cels/build_mecha_inputs.py && python design/cels/build_mecha_game.py

有正式逐格就用；還沒交的動作用靜止圖推出同張數的暫代格（跑完會列出哪些是暫代）。收到新圖重跑這兩行就換掉，程式不用改。
寫  static/assets/sprites/mechaSquad/  symbols/ cards/ mech/ cast/ scene/ ui/
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build_mecha_inputs as bi  # noqa: E402
import mecha_batch1 as b1  # noqa: E402
import mecha_common as mc  # noqa: E402
import mecha_seq as ms  # noqa: E402
import mecha_symbol_motion as mm  # noqa: E402

CUT = mc.CUT
APP = HERE.parents[1]
OUT = APP / 'static/assets/sprites/mechaSquad'
CW, CH = 64, 42
OBJECTS = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'CORE', 'W']
KEYS, INTERIM = [], []


def load(rel):
    return np.array(Image.open(CUT / f'{rel}.png').convert('RGBA'))


def save(rel, a, key=None, preload=False):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(a)
    if p.suffix == '.webp':
        im.save(p, lossless=True, exact=True, method=4)
    else:
        n = im.getcolors(256)
        if n and a[..., 3].min() == 255:
            im.convert('RGB').quantize(len(n), dither=0).save(p, optimize=True)
        else:
            im.save(p, optimize=True)
    if key:
        KEYS.append((key, 'sprite', rel, preload))


def atlas(rel, frames, key, stem=None, width=1024, preload=False):
    """frames: [(名字, 圖, 錨點)]。同一張圖（暫代、停格）只放一次"""
    first, of = [], {}
    for i, (_, a, _an) in enumerate(frames):
        sig = (a.shape, a.tobytes())
        if sig not in of:
            of[sig] = i
            first.append(i)
    order = sorted(first, key=lambda i: -frames[i][1].shape[0])
    place, x, y, row = {}, 0, 0, 0
    for i in order:
        h, w = frames[i][1].shape[:2]
        if x and x + w > width:
            x, y, row = 0, y + row + 2, 0
        place[i] = (x, y)
        x += w + 2
        row = max(row, h)
    W = max(place[i][0] + frames[i][1].shape[1] for i in place)
    H = max(place[i][1] + frames[i][1].shape[0] for i in place)
    assert W <= 2048 and H <= 2048, (rel, W, H)
    img, data = np.zeros((H, W, 4), np.uint8), {}
    for i in order:
        (px, py), a = place[i], frames[i][1]
        img[py:py + a.shape[0], px:px + a.shape[1]] = a
    for name, a, anchor in frames:
        (px, py), (h, w) = place[of[(a.shape, a.tobytes())]], a.shape[:2]
        ax, ay = anchor or (w / 2, h / 2)
        data[name] = {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h},
                      'sourceSize': {'w': w, 'h': h}, 'anchor': {'x': ax / w, 'y': ay / h}}
    save(rel + '.webp', img)
    doc = {'frames': data, 'meta': {'image': Path(rel).name + '.webp', 'size': {'w': W, 'h': H}, 'scale': '1'}}
    if stem:
        doc['animations'] = {stem: list(data)}
    (OUT / f'{rel}.json').write_text(json.dumps(doc, separators=(',', ':')), encoding='utf-8')
    KEYS.append((key, 'spriteSheet' if stem else 'sprites', rel + '.json', preload))
    return W, H


# ── 一個動作的全部畫格，畫布同 build_mecha_inputs.canvas()（腳底線、中心固定） ─────────────────────────
def on_canvas(code, still, dy=0, squash=0):
    """靜止圖放上畫布；squash > 0 抽掉幾列變矮，< 0 重複幾列變高（不縮放）"""
    w, h, foot = bi.canvas(code)
    a = still
    if squash:
        n = a.shape[0]
        rows = list(range(n))
        for i in range(abs(squash)):
            at = int(n * (.35 + .5 * i / max(1, abs(squash))))
            rows.remove(at) if squash > 0 and at in rows else rows.insert(min(at, len(rows) - 1), rows[min(at, len(rows) - 1)])
        a = a[rows]
    out = np.zeros((h, w, 4), np.uint8)
    y, x = foot - a.shape[0] + dy, (w - a.shape[1]) // 2
    y0 = max(0, y)
    b = a[y0 - y:][:h - y0]
    out[y0:y0 + b.shape[0], x:x + b.shape[1]] = b
    return out


def stand_in(code, n):
    """暫代：預備壓低 → 伸長離地 → 落下壓扁 → 回穩。走路是每步一沉"""
    who, act = bi.who(code), code.split('-', 1)[1]
    still = load(who)
    big = still.shape[0] // 38
    if act == 'walk':
        path = [(0, 0), (0, 1), (-1, 0), (-1, 0), (0, 0), (0, 0)] * 2
    elif act in ('hop', 'land'):
        path = [(0, 0), (0, 3), (-2, -2), (-6, -2), (-10, -1), (-12, 0), (-10, 0), (-5, -2), (0, 4), (0, 2), (-1, 0), (0, 0)]
    elif act == 'merge':
        path = [(0, 0), (-4, 0), (0, 3), (0, 0), (-3, 0), (0, 2)] * 3 + [(0, 4), (-4, -4), (-8, -4), (0, 6), (0, 2), (0, 0)]
    else:
        path = [(0, 0), (0, 1), (0, 3), (0, 4), (-2, -2), (-4, -3), (-3, -2), (0, 1), (0, 3), (-2, -2), (-3, -2), (0, 1), (0, 2), (0, 1), (0, 0), (0, 0)]
    path = [path[min(len(path) - 1, i * len(path) // n)] for i in range(n)]
    return [on_canvas(who, still, dy * big, sq * big) for dy, sq in path]


def frames(code):
    got = ms.compose(code)
    if got:
        if not all(ok for _, ok in got):
            INTERIM.append(f'{code}（等中間格 {sum(not ok for _, ok in got)}）')
        return [f for f, _ in got]
    INTERIM.append(f'{code}（等關鍵格）')
    if code.endswith('-grow'):  # 小台蹲三下 → 大台
        small, big = bi.who(code)[0] + '1', bi.who(code)
        s, b = load(small), load(big)
        return [on_canvas(big, s, 0, q) for q in (0, 1, 2, 3, 3, 1, -1)] + [on_canvas(big, b, dy, q) for dy, q in ((-6, -4), (-9, -5), (-4, -2), (0, 6), (0, 8), (0, 4), (-2, 0), (0, 1), (0, 0))]
    return stand_in(code, bi.SPEC[code]['total'])


def idle_frames(code):
    """待機 12 格 → 同一個畫布"""
    got = ms.idle(code)
    w, h, foot = bi.canvas(code)
    if not got:
        INTERIM.append(f'{code} 待機')
        return None
    out = []
    for f in got:
        c = np.zeros((h, w, 4), np.uint8)
        fh, fw = f.shape[:2]
        y, x = foot + 8 - fh, (w - fw) // 2
        y0, x0, y1, x1 = max(0, y), max(0, x), min(h, y + fh), min(w, x + fw)
        c[y0:y1, x0:x1] = f[y0 - y:y1 - y, x0 - x:x1 - x]
        out.append(c)
    return out


def trim(a):
    ys, xs = np.nonzero(a[..., 3])
    return (a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min())) if len(ys) else (a[:1, :1], 0, 0)


# ── 獎圖 ───────────────────────────────────────────────────────────────────────────
def cell_art(still, bottom=False):
    """整格 64×42 的靜止圖：置中（機甲踩在格子底）"""
    out = Image.new('RGBA', (CW, CH))
    im = Image.fromarray(still)
    out.alpha_composite(im, ((CW - im.width) // 2, CH - 1 - im.height if bottom else (CH - im.height) // 2))
    return np.array(out)


LAND_HOLD = [2, 3, 3, 3, 3, 3, 3, 3]  # W 的停輪


def symbols():
    for s in OBJECTS:
        save(f'symbols/{s}.png', cell_art(load(s)), f'ms{s}')
    for m in 'RFT':
        save(f'symbols/{m}1.png', cell_art(load(f'{m}1'), True), f'ms{m}1')
    cards = {'high': b1.card('bay1', 'bay2'), 'low': b1.card('bay0', 'bay1'), 'scatter': b1.card('tan0', 'tan1'), 'core': b1.card('night0', 'night1')}
    for name, a in cards.items():
        save(f'cards/{name}.png', a, f'msCard{name.capitalize()}')
    fr, table, seen = [], {}, {}
    moves = mm.build(load, frames)  # 停輪、中獎、待機（mecha_symbol_motion.py）；手繪格只剩 W 的停輪
    for s in OBJECTS:
        still = load(s)
        w, h, foot = bi.canvas(s)
        cx, cy = w / 2, foot - still.shape[0] / 2
        for (name, tag), poses in moves.items():
            if name != s:
                continue
            rows = []
            for a, ax, ay, dx, dy in poses:
                sig = (s, a.shape, a.tobytes())
                if sig not in seen:
                    seen[sig] = f'{s}m{len(seen)}'
                    fr.append((f'ms{seen[sig]}', a, None))
                rows.append([seen[sig], a.shape[1], a.shape[0], ax, ay, dx, dy])
            table[f'{s}_{tag}'] = rows
        land = frames('W-land') if s == 'W' else []
        for f, n in zip(land, LAND_HOLD):
            a, x, y = trim(f)
            sig = (s, a.shape, a.tobytes())
            if sig not in seen:
                seen[sig] = f'{s}m{len(seen)}'
                fr.append((f'ms{seen[sig]}', a, None))
            table.setdefault('W_d', []).extend([[seen[sig], a.shape[1], a.shape[0], cx - x, cy - y, 0, 0]] * n)
        if s == 'CORE':  # 被吸走的畫格由機甲圖層直接播，錨點＝格子中心
            for i, f in enumerate(frames('CORE-act')):
                a, x, y = trim(f)
                fr.append((f'msCOREact{i}', a, (cx - x, cy - y)))
        if s == 'W':  # 鋼板壓下、裂開、亮起
            for i, f in enumerate(land):
                a, x, y = trim(f)
                fr.append((f'msWstep{i}', a, (cx - x, cy - y)))
    print('symbols', len(fr), atlas('symbols/motion', fr, 'msMotion', width=2040))
    rows = ['\t%s: [%s],' % (k, ', '.join("['%s', %s]" % (r[0], ', '.join(f'{v:g}' for v in r[1:])) for r in v)) for k, v in table.items()]
    (APP / 'src/game/symbolMotion.ts').write_text(
        '/** Written by design/cels/build_mecha_game.py: do not edit.\n'
        ' *  <symbol>_<w win | d reel stop | j idle>: one row per 1/30 s: key without "ms", width, height, anchor x, anchor y, offset x, offset y (art px). */\n'
        'export type MotionRow = readonly [string, number, number, number, number, number, number];\n'
        'export const SYMBOL_MOTION: Record<string, readonly MotionRow[]> = {\n' + '\n'.join(rows) + '\n};\n', encoding='utf-8', newline='\n')


# ── 機甲：每隻一張圖集，錨點＝腳底中心 ──────────────────────────────────────────────────────
MECH_ACTS = ['walk', 'hop', 'absorb', 'land', 'win']


def mech():
    count, chest = {}, {}
    for body in [f'{m}{s}' for m in 'RFT' for s in '12'] + ['TI']:
        w, h, foot = bi.canvas(body)
        still = on_canvas(body, load(body))
        acts = {'still': [still], 'idle': idle_frames(body) or [still, on_canvas(body, load(body), 0, 1)]}
        for act in MECH_ACTS + (['power', 'merge'] if body == 'TI' else ['grow'] if body[1] == '2' else []):
            acts[act] = frames(f'{body}-{act}')
        fr = []
        for act, fs in acts.items():
            count[f'{body}_{act}'] = len(fs)
            for i, f in enumerate(fs):
                a, x, y = trim(f)
                fr.append((f'msMech{body}_{act}{i}', a, (w / 2 - x, foot - y)))
        glass = np.isin(mc.nearest(still[..., :3]), [mc.NAMES.index(c) for c in ('glass', 'steel2', 'white')]) & (still[..., 3] > 0)
        mid = glass[:, w // 2 - 14:w // 2 + 14]
        ys = np.nonzero(mid[foot - int(load(body).shape[0] * .7):foot - 4].sum(1) > 2)[0]
        chest[body] = [int(foot - int(load(body).shape[0] * .7) + np.median(ys) - foot) if len(ys) else -int(load(body).shape[0] * .42), load(body).shape[1], load(body).shape[0]]
        print(body, atlas(f'mech/{body}', fr, f'msMechSheet{body}', width=1400), '胸口', chest[body])
    (APP / 'src/game/mechSheets.ts').write_text(
        '/** Written by design/cels/build_mecha_game.py: do not edit. Drawings per action (textures msMech<body>_<action><n>, anchored between the feet). */\n'
        f'export const MECH_FRAMES: Record<string, number> = {json.dumps(count)};\n'
        '/** [chest window above the feet, width, height] of the standing robot, art px */\n'
        f'export const MECH_BODY: Record<string, readonly [number, number, number]> = {json.dumps(chest)};\n', encoding='utf-8', newline='\n')


# ── 駕駛員 ────────────────────────────────────────────────────────────────────────
def cast():
    for who in bi.mp.PILOTS:
        w, h, foot = bi.canvas(who)
        still = on_canvas(who, load(who))
        clips = {'idle_blink': idle_frames(who) or [still] * 3}
        for act, *_ in bi.mp.PILOT_ACTS:
            clips[act.replace('-', '_')] = frames(f'{who}-{act}')
        for clip, fs in clips.items():
            ys, xs = np.nonzero(np.stack(fs)[..., 3].max(0))
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            stem = f'{who.lower()}_{clip}'
            atlas(f'cast/{stem}', [(f'{stem}_{i:02d}', f[y0:y1, x0:x1], (w / 2 - x0, foot - y0)) for i, f in enumerate(fs)],
                  f'ms{who}' + ''.join(p.capitalize() for p in clip.split('_')), stem=stem, width=1024)
        save(f'cast/{who.lower()}_still.png', load(who), f'ms{who}Still')


# ── 場景（免費遊戲的底圖還沒畫：同一張圖換光，等第 3 批） ───────────────────────────────────────────
def relit(a, mul, add):
    rgb = a[..., :3].astype(float) * np.array(mul) + np.array(add)
    return mc.to_rgba(mc.nearest(rgb))


def framed():
    """第 1 批的框零件 → 整個盤框，中間 320×210 透明"""
    f = load('frame')
    ys, xs = np.nonzero(f[:, 50, 3])[0], np.nonzero(f[60, :, 3])[0]
    c = f[:20, :20]
    ct, cb, cl, cr = mc.bbox(c)
    corner, top, left = c[ct:cb, cl:cr], f[ys[0]:ys[-1] + 1, 32:62], f[32:60, xs[0]:xs[-1] + 1]
    ty, lx, o = top.shape[0], left.shape[1], 4
    bw, bh = 5 * CW, 5 * CH
    cv = Image.new('RGBA', (bw + 2 * (lx + o), bh + 2 * (ty + o)))
    put = lambda a, x, y: cv.alpha_composite(Image.fromarray(a.copy()), (int(x), int(y)))  # noqa: E731
    ix, iy = lx + o, ty + o
    for x in range(0, bw, top.shape[1]):
        k = min(top.shape[1], bw - x)
        put(top[:, :k], ix + x, o)
        put(top[::-1, :k], ix + x, iy + bh)
    for y in range(0, bh, left.shape[0]):
        k = min(left.shape[0], bh - y)
        put(left[:k], o, iy + y)
        put(left[:k, ::-1], ix + bw, iy + y)
    n, m = corner.shape[:2]
    for fx in (0, 1):
        for fy in (0, 1):
            put(corner[::-1 if fy else 1, ::-1 if fx else 1], cv.width - m if fx else 0, cv.height - n if fy else 0)
    print('盤框', cv.size, '框內緣', (ix, iy))
    return np.array(cv)


def scene():
    bg = load('bg-main')
    looks = {'mg': None, 'fg': ((.62, .7, 1.0), (4, 2, 22)), 'sfg': ((1.06, .74, .6), (20, 2, 0)), 'mfg': ((.72, .62, .98), (28, 2, 30))}
    for n, look in looks.items():
        a = bg if look is None else relit(bg, *look)
        save(f'scene/{n}.png', a, f'msScene{n.capitalize()}')
        big = np.repeat(np.repeat(a[:, 300:471], 2, 0), 2, 1)[:512, :292]  # 直式：右邊的機庫門
        port = np.zeros((512, 292, 4), np.uint8)
        port[:] = a[290, 256]
        port[:big.shape[0], :big.shape[1]] = big
        save(f'scene/{n}_port.png', port, f'msScene{n.capitalize()}Port')
    save('scene/load.png', bg, 'msSceneLoad', True)
    save('scene/load_port.png', np.array(Image.open(OUT / 'scene/mg_port.png').convert('RGBA')), 'msSceneLoadPort', True)
    INTERIM.append('場景 fg/sfg/mfg、讀取頁、直式底圖')
    fan = Image.fromarray(load('fan'))
    c = mc.rgb('ink1')
    turns = []
    for deg in range(0, 90, 15):  # 四片葉，轉 90 度接回
        r = np.array(fan.resize((fan.width * 4, fan.height * 4), 0).rotate(-deg, resample=0).resize(fan.size, 0))
        turns.append(r)
    atlas('scene/fan', [(f'msFan{i}', f, None) for i, f in enumerate(turns)], 'msFanSheet')
    for k in ('arm', 'hook', 'lamp'):
        save(f'scene/{k}.png', load(k)[:, ::-1].copy() if k == 'arm' else load(k), f'msScene{k.capitalize()}')
    return c


# ── 介面 ─────────────────────────────────────────────────────────────────────────
FONT = APP / 'static/fonts/MechaSquadPixels.ttf'


def word(text, size, fill, lo, pad=3, plate=None):
    """像素字：上亮下暗兩層，墨色描邊，可加鋼板底"""
    f = ImageFont.truetype(str(FONT), size)
    lines = text.split('\n')
    boxes = [f.getbbox(t) for t in lines]
    w, lh = max(b[2] - b[0] for b in boxes), max(b[3] - b[1] for b in boxes)
    W, H = w + 2 * pad + 4, (lh + 5) * len(lines) + 2 * pad
    m = Image.new('L', (W, H))
    d = ImageDraw.Draw(m)
    d.fontmode = '1'
    for i, (t, b) in enumerate(zip(lines, boxes)):
        d.text(((W - (b[2] - b[0])) // 2 - b[0], pad + 1 + i * (lh + 5) - b[1]), t, font=f, fill=255)
    k = np.array(m) > 127
    grow = lambda q, n: np.max([np.roll(np.roll(q, y, 0), x, 1) for y in range(-n, n + 1) for x in range(-n, n + 1)], 0)  # noqa: E731
    out = np.zeros((H, W, 4), np.uint8)
    out[grow(k, 2)] = (*mc.rgb('ink0'), 255)
    out[np.roll(grow(k, 1), 1, 0)] = (*mc.rgb(lo), 255)
    for i in range(len(lines)):
        y0 = pad + 1 + i * (lh + 5)
        band = np.zeros_like(k)
        band[y0:y0 + lh + 1] = True
        out[k & band] = (*mc.rgb(fill), 255)
        band[y0 + lh // 2:] = False
        out[k & band] = (*mc.rgb('ivory2' if fill != 'ivory2' else 'white'), 255)
    a, *_ = trim(out)
    if not plate:
        return a
    p = panel(a.shape[1] + 20, a.shape[0] + 14, plate)
    im = Image.fromarray(p)
    im.alpha_composite(Image.fromarray(a), (10, 7))
    return np.array(im)


def panel(w, h, fill='bay0', rim=('steel2', 'steel1', 'steel0'), bolts=True):
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    C = lambda n: (*mc.rgb(n), 255)  # noqa: E731
    d.rectangle((0, 0, w - 1, h - 1), fill=C('ink0'))
    d.rectangle((1, 1, w - 2, h - 2), fill=C(rim[1]))
    d.line((1, 1, w - 2, 1), fill=C(rim[0]))
    d.line((1, 1, 1, h - 2), fill=C(rim[0]))
    d.line((1, h - 2, w - 2, h - 2), fill=C(rim[2]))
    d.line((w - 2, 2, w - 2, h - 2), fill=C(rim[2]))
    d.rectangle((4, 4, w - 5, h - 5), fill=C('ink0'))
    d.rectangle((5, 5, w - 6, h - 6), fill=C(fill))
    if bolts:
        for x in (2, w - 6):
            for y in (2, h - 6):
                d.rectangle((x, y, x + 3, y + 3), fill=C('ink0'))
                d.rectangle((x, y, x + 2, y + 2), fill=C('ivory1'))
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        im.putpixel((x, y), (0, 0, 0, 0))
    return np.array(im)


def ui():
    save('ui/frame.png', framed(), 'msFrame')
    save('ui/logo.png', word('MECHA\nSQUAD', 32, 'amber2', 'red1', plate='bay0'), 'msLogo', True)
    save('ui/result.png', panel(190, 120), 'msResult')
    save('ui/win_plate.png', panel(207, 60), 'msWinPlate')
    save('ui/spins.png', panel(56, 64), 'msSpins')
    for t, lo, fill in (('BIG WIN', 'teal1', 'ivory1'), ('SUPER WIN', 'amber0', 'amber2'), ('MEGA WIN', 'red1', 'amber2'), ('MAX WIN', 'core1', 'amber2'), ('CORE RUSH', 'core1', 'ivory1'), ('TITAN PROTOCOL', 'red1', 'amber2'), ('FINAL FORM', 'red0', 'amber2')):
        k = t.lower().replace(' ', '_')
        save(f'ui/word_{k}.png', word(t if len(t) < 12 else t.replace(' ', '\n'), 32, fill, lo), 'msWord' + ''.join(p.capitalize() for p in t.split()))

    def pair(*parts):
        W = max(x + p.shape[1] for p, x, y in parts)
        H = max(y + p.shape[0] for p, x, y in parts)
        im = Image.new('RGBA', (W, H))
        for p, x, y in parts:
            im.alpha_composite(Image.fromarray(p.copy()), (x, y))
        return np.array(im)
    s, core = load('S'), load('CORE')
    titan = load('TI')[:72, 46:138]
    save('ui/buy_scramble.png', pair((s, 0, 14), (s, 46, 14), (s, 23, 32)), 'msBuyScramble')
    save('ui/buy_hangar.png', pair((load('hook'), 20, 0), (load('R1'), 4, 34)), 'msBuyHangar')
    save('ui/buy_bonus.png', pair((load('F1'), 12, 0), (core, 4, 42)), 'msBuyBonus')
    save('ui/buy_super.png', load('R2')[:76], 'msBuySuper')
    save('ui/buy_mega.png', titan, 'msBuyMega')
    INTERIM.append('LOGO、大獎字、模式插圖、面板')


def main():
    if '--skip-mid' not in sys.argv:
        ms.main()
    symbols()
    mech()
    cast()
    scene()
    ui()
    for k, t, r, p in (('msFxSheet', 'sprites', 'scene/fx.json', False),):  # design/build_mecha_fx.mjs
        KEYS.append((k, t, r, p))
    for k, f in (('FramePanel', 'frame_panel'), ('FrameCard', 'frame_card'), ('FrameCardTop', 'frame_card_top'), ('FrameCardLit', 'frame_card_lit'), ('BtnMain', 'btn_main'), ('BtnMainLit', 'btn_main_lit'),
                 ('BtnSteel', 'btn_steel'), ('BtnSteelLit', 'btn_steel_lit'), ('Message', 'message')):  # build_mecha_ui.py
        KEYS.append((f'ms{k}', 'sprite', f'ui/kit/{f}.png', False))
    lines = [f"\t{k}: {{ type: '{t}', src: new URL('../../assets/sprites/mechaSquad/{r}', import.meta.url).href, preload: {str(p).lower()} }}," for k, t, r, p in KEYS]
    (APP / 'src/game/assetsMecha.ts').write_text('/** Written by design/cels/build_mecha_game.py: do not edit. 1 art px = 1 texel, drawn at whole multiples. */\nexport default {\n' + '\n'.join(lines) + '\n} as const;\n', encoding='utf-8', newline='\n')
    print(len(KEYS), '鍵；檔案合計', round(sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) / 1e6, 2), 'MB')
    (CUT / 'interim.txt').write_text('\n'.join(INTERIM), encoding='utf-8')
    print('暫代', len(INTERIM), '項，清單在 cut/interim.txt')


if __name__ == '__main__':
    main()
