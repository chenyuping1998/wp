# -*- coding: utf-8 -*-
"""Static Shift low symbols (mug, headphones, mic, cassette, sneaker): Codex card sheets (drawings 2-4 / 5-7, three
cards per sheet) -> SUBJECT layers with exactly the shipped `l<N>_sub.png` geometry (512 x 512), which the game swaps on
the card's mesh (ground, window mask and frame overlay never change: src/game/symbolFrameAct.ts).

Why not box-to-box like the premium cards (圖騰逐格_20261119): the generator drew several of these cards taller or wider
than square (the mics, cassette sheets), and it drew the subject larger inside a taller card. So:

  key        each card's field colour = the most common colour of the card; the field = the largest connected
             region of that colour (holes filled), its box = the drawing's window; the subject is keyed out of the
             window with the premium pipeline's matte (d >= 22 opaque, (d - 14) / 32 edge, colour de-matted)
  scale      one per sheet = median over its rest-sized drawings of sqrt(shipped subject area / drawing subject area)
             (squash and stretch keep the area; the peak and the splash / flash drawings are left out)
  place      subject offset from its own window centre, times the scale, onto the game window's centre; then one
             per-sheet correction (median over the rest-sized drawings) that puts their feet and centre on the
             shipped subject's: a hop or a tilt inside a sheet is kept, the sheet as a whole sits where the reel art does
  colour     the drawing's big flat colours pulled onto the shipped subject's (k-means offsets)

Review: review/<SYM>_strip.jpg = ground + subject + frame, the way the game composes it (rest, 2..7, rest).
    /Applications/anaconda3/bin/python3 process_lows.py [L1 ...] [--write]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
import symbol_frames as sf

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SYMS = APP / 'static/assets/sprites/staticShiftSymbols1113'
OUT = SYMS / 'frames'
REVIEW = HERE / 'review'; REVIEW.mkdir(exist_ok=True)
N = 512
WIN = (0.0534, 0.0534, 0.9466, 0.9458)                    # symbolLayers.ts, the low cards
GROUND = {'L1': 0x272a3a, 'L2': 0x272a3d, 'L3': 0x262837, 'L4': 0x2b2d3c, 'L5': 0x282a39}
NOT_REST = {'L1': {3, 4}, 'L2': {4}, 'L3': {4}, 'L4': {3, 4}, 'L5': {4}}
PICK = {'L1': 'aa', 'L2': 'aa', 'L3': 'aa', 'L4': 'aa', 'L5': 'aa'}   # picked on review/<SYM>_strip.jpg (12-06): 2-4 sheet's candidate, 5-7 sheet's
WRITE = '--write' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]


def mode_colour(rgb, mask):
    px = rgb[mask].reshape(-1, 3)
    q = (px // 6).astype(int); key = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, cnt = np.unique(key, return_counts=True)
    return px[key == vals[cnt.argmax()]].mean(0)


def window_of(field, inside):
    """the picture field's box: scan in from each side of the card along many lines (8-92 % across) for the first run
    of field colour; a line that meets the subject first reads deeper, so take a low percentile, and a side that
    still reads far deeper than the others (the subject lies on it) takes the others' median inset"""
    ys, xs = np.nonzero(inside); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    H, W = y1 - y0, x1 - x0
    def first(line):
        run = 0
        for i, v in enumerate(line[: int(len(line) * 0.3)]):
            run = run + 1 if v else 0
            if run >= 4: return i - 3
        return None
    def side(lines):
        v = [f for f in (first(L) for L in lines) if f is not None]
        return float(np.percentile(v, 20)) if v else None
    rows = [int(y0 + H * q) for q in np.linspace(0.08, 0.92, 29)]
    cols = [int(x0 + W * q) for q in np.linspace(0.08, 0.92, 29)]
    ins = [side([field[y, x0:x1] for y in rows]), side([field[y0:y1, x] for x in cols]),
           side([field[y, x0:x1][::-1] for y in rows]), side([field[y0:y1, x][::-1] for x in cols])]
    good = [v for v in ins if v is not None]
    med = float(np.median(good))
    ins = [med if (v is None or v > 1.4 * med) else v for v in ins]
    return int(x0 + ins[0]), int(y0 + ins[1]), int(x1 - ins[2]), int(y1 - ins[3])


def subject_of(card):
    """card RGBA (opaque card on transparent) -> (subject RGBA in card px, window box, field colour)"""
    rgb = card[..., :3].astype(np.float32); inside = card[..., 3] > 200
    g = mode_colour(rgb, inside)
    d = np.sqrt(((rgb - g) ** 2).sum(-1))
    field = (d < 22) & inside
    l, t, r, b = window_of(field, inside)
    inwin = np.zeros_like(field); inwin[t:b, l:r] = True
    sub = (d >= 22) & inwin
    sub = ndi.binary_fill_holes(ndi.binary_closing(sub, np.ones((3, 3), bool), iterations=3, border_value=0)) & inwin
    labs, ks = ndi.label(sub)
    if ks:
        areas = ndi.sum(sub, labs, range(1, ks + 1)); small = np.zeros(ks + 1, bool); small[1:] = areas < 80
        sub &= ~small[labs]
    bg = inwin & ~sub
    near = ndi.binary_dilation(bg, iterations=3) & ~bg
    alpha = np.where(sub, 1.0, 0.0).astype(np.float32)
    alpha[near & inwin] = np.clip((d[near & inwin] - 14) / 32, 0, 1)
    alpha[bg] = 0; alpha[~inwin] = 0
    e = 5   # the frame's inner ink line is not subject
    strip = np.zeros_like(inwin); strip[t:b, l:r] = True; strip[t + e:b - e, l + e:r - e] = False
    alpha[strip] = 0
    out = rgb.copy(); m = (alpha > 0.02) & (alpha < 1)
    out[m] = np.clip((rgb[m] - (1 - alpha[m, None]) * g) / alpha[m, None], 0, 255)
    return np.dstack([out, alpha * 255]).round().astype(np.uint8), (l, t, r, b), g


def premul_resize(a, size):
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    P = np.stack([np.asarray(Image.fromarray(f[..., c]).resize(size, Image.LANCZOS)) for c in range(4)], -1)
    al = np.clip(P[..., 3], 0, 255)
    rgb = np.where(al[..., None] > 0.5, P[..., :3] / np.maximum(al[..., None], 1e-3) * 255, 0)
    return np.concatenate([np.clip(rgb, 0, 255), al[..., None]], -1).round().astype(np.uint8)


def match_main_colours(drawing, ref, k=6, near=40):
    from sklearn.cluster import KMeans
    def centres(img):
        a = img[..., 3] > 250; px = img[..., :3][a].reshape(-1, 3).astype(np.float32)
        return KMeans(k, n_init=4, random_state=0).fit(px[::3]).cluster_centers_
    cd, cr = centres(drawing), centres(ref)
    off = np.zeros((k, 3), np.float32)
    for i, c in enumerate(cd):
        dist = np.linalg.norm(cr - c, axis=1); j = int(np.argmin(dist))
        if dist[j] < near: off[i] = cr[j] - c
    fa = drawing[..., 3] > 0; fp = drawing[..., :3][fa].astype(np.float32)
    dd = np.linalg.norm(fp[:, None, :] - cd[None], axis=2) + 1e-3
    wts = 1 / dd ** 4; wts /= wts.sum(1, keepdims=True)
    out = drawing.copy(); out[..., :3][fa] = np.clip(fp + wts @ off, 0, 255).round().astype(np.uint8)
    return out


def foot_and_cx(a):
    m = a[..., 3] > 40
    lab, k = ndi.label(m)
    if not k: return None
    big = 1 + int(np.argmax(ndi.sum(m, lab, range(1, k + 1))))
    sl = ndi.find_objects(lab)[big - 1]
    ys, xs = np.nonzero(lab == big)
    return float(sl[0].stop), float(xs.mean())


def paste(canvas, img, x, y):
    H, W = canvas.shape[:2]; h, w = img.shape[:2]
    sx0, sy0 = max(0, -x), max(0, -y); dx0, dy0 = max(0, x), max(0, y)
    cw, ch = min(w - sx0, W - dx0), min(h - sy0, H - dy0)
    if cw <= 0 or ch <= 0: return canvas
    src = img[sy0:sy0 + ch, sx0:sx0 + cw].astype(np.float32); dst = canvas[dy0:dy0 + ch, dx0:dx0 + cw].astype(np.float32)
    a = src[..., 3:4] / 255; b = dst[..., 3:4] / 255; oa = a + b * (1 - a)
    rgb = np.where(oa > 0, (src[..., :3] * a + dst[..., :3] * b * (1 - a)) / np.maximum(oa, 1e-6), 0)
    canvas[dy0:dy0 + ch, dx0:dx0 + cw] = np.concatenate([rgb, oa * 255], -1).round().astype(np.uint8)
    return canvas


def compose(sub, sym):
    """ground + subject (masked to the window) + frame overlay, the way RadioSymbolArt draws the card"""
    g = GROUND[sym]; card = np.zeros((N, N, 4), np.uint8); card[..., 0], card[..., 1], card[..., 2] = g >> 16, (g >> 8) & 255, g & 255; card[..., 3] = 255
    l, t, r, b = [round(v * N) for v in WIN]
    s = sub.copy(); m = np.zeros((N, N), bool); m[t:b, l:r] = True; s[~m, 3] = 0
    card = paste(card, s, 0, 0)
    fr = np.asarray(Image.open(SYMS / 'frame_lo.png').convert('RGBA').resize((N, N), Image.LANCZOS))
    return paste(card, fr, 0, 0)


def main():
    report = json.load(open(REVIEW / 'report.json')) if (REVIEW / 'report.json').exists() else {}
    gl, gt, gr, gb = [v * N for v in WIN]; gcx, gcy = (gl + gr) / 2, (gt + gb) / 2
    for i in range(1, 6):
        sym = f'L{i}'
        if ONLY and sym not in ONLY: continue
        rest = np.asarray(Image.open(SYMS / f'l{i}_sub.png').convert('RGBA')).copy()
        area_rest = float((rest[..., 3] > 40).sum()); rf, rcx = foot_and_cx(rest)
        cands = {}
        for c in ['aa', 'bb'] + ([PICK[sym]] if PICK.get(sym) not in (None, 'aa', 'bb') else []):
            sheets = [HERE / 'delivery' / f'{sym}_2to4-{c[0]}.png', HERE / 'delivery' / f'{sym}_5to7-{c[1]}.png']
            if not all(p.exists() for p in sheets): continue
            frames, info = {}, {}
            for si, sh in enumerate(sheets):
                nums = [2, 3, 4] if si == 0 else [5, 6, 7]
                keyed = []
                for d in sf.split_columns(str(sh), 3, 'outer'):
                    sub, (l, t, r, b), g = subject_of(d)
                    keyed.append((sub, ((l + r) / 2, (t + b) / 2), (r - l, b - t)))
                own = {n: float(np.sqrt(area_rest / max(1.0, (k[0][..., 3] > 40).sum()))) for n, k in zip(nums, keyed)}
                rl = [n for n in nums if n not in NOT_REST[sym]] or [nums[0]]
                s = float(np.median([own[n] for n in rl]))
                placed = {}
                for n, (sub, (wcx, wcy), wsize) in zip(nums, keyed):
                    sub = match_main_colours(sub, rest)
                    h, w = sub.shape[:2]; nw, nh = max(1, round(w * s)), max(1, round(h * s))
                    ss = premul_resize(sub, (nw, nh))
                    x = gcx - wcx * s; y = gcy - wcy * s           # the drawing's window centre onto the game's
                    placed[n] = (ss, x, y)
                # one correction per sheet: the rest-sized drawings' feet and centre onto the shipped subject's
                dx, dy = [], []
                for n in rl:
                    ss, x, y = placed[n]; f = foot_and_cx(ss)
                    if f: dy.append(rf - (y + f[0])); dx.append(rcx - (x + f[1]))
                cx_, cy_ = (float(np.median(dx)), float(np.median(dy))) if dx else (0.0, 0.0)
                for n in nums:
                    ss, x, y = placed[n]
                    frames[n] = paste(np.zeros((N, N, 4), np.uint8), ss, int(round(x + cx_)), int(round(y + cy_)))
                    info[n] = dict(scale=round(s, 4), own=round(own[n], 4), win_wh=keyed[nums.index(n)][2], corr=(round(cx_, 1), round(cy_, 1)))
            cands[c] = dict(frames=frames, info=info)
        if not cands: continue
        rows = []
        for c, v in cands.items():
            seq = [rest] + [v['frames'][n] for n in range(2, 8)] + [rest]
            comp = [compose(f, sym) for f in seq]
            for cell in (140, 280):
                st = Image.new('RGB', (len(comp) * (cell + 6), cell), (60, 50, 70))
                for j, im in enumerate(comp): st.paste(Image.fromarray(im).convert('RGB').resize((cell, cell), Image.LANCZOS), (j * (cell + 6), 0))
                rows.append(st)
        W = max(r.width for r in rows); sheet = Image.new('RGB', (W, sum(r.height + 8 for r in rows)), (15, 15, 15)); y = 0
        for r in rows: sheet.paste(r, (0, y)); y += r.height + 8
        sheet.save(REVIEW / f'{sym}_strip.jpg', quality=88)
        report[sym] = {c: dict(info=v['info']) for c, v in cands.items()}
        print(sym, json.dumps(report[sym]))
        if WRITE and PICK.get(sym):
            v = cands[PICK[sym]]; OUT.mkdir(exist_ok=True)
            for n in range(2, 8):
                Image.fromarray(v['frames'][n]).save(OUT / f'l{i}_f{n}_sub.webp', 'WEBP', quality=92, alpha_quality=100, method=6)
            report[sym]['picked'] = PICK[sym]
    json.dump(report, open(REVIEW / 'report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
