"""Install Starboard Sweetheart art batch B (2026-12-06) into the game, replacing the source app's grey tt* art.

    /Applications/anaconda3/bin/python3 -I design/install_batch_b.py [ui ...]

Source: new-games/yacht-party/art/2026-12-06-batch-b/keyed/ (the Codex deliveries keyed off their magenta by
tools/key_batch.py; Claude's picks, one of each pair, recorded in that folder's 收圖紀錄.md). Nothing is redrawn:
each part is cut out of its sheet, scaled, and for the stretchable plates rebuilt at the size the tt* texture it
replaces had. Nothing in a plate is stretched: it is scaled so its short side is the old one's (a brass cap keeps
its drawn shape), then its long side is brought to length by cutting out, or duplicating, a stretch of its plain
run whose two ends match (refit(); the rope's twist and the paper's grain carry on across the cut). The ticket,
which CSS slices at fixed numbers, is scaled so its ends fit those instead and refit on both sides. The report says,
per plate, how far its drawn ends reach and the insets that needs (uiParts.ts; the HTML panels' border-image
99 / 52 / 81 110 / 72 73); a plate whose ends outgrow its listed insets is printed, to be copied there.

Button states the delivery has one drawing for are derived from it (hover lights its own face and rope, pressed is
darker, disabled is faded), never a white box over it (house-rules: hover never greys out).

Writes design/art_batch_b_1206.json (sha256 of every file written, its source and its numbers).
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

APP = Path(__file__).resolve().parents[1]
ART = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-06-batch-b')
KEYED = ART / 'keyed'
OUT = APP / 'static/assets/yacht'
REC: dict = {}


def load(name: str) -> np.ndarray:
    return np.asarray(Image.open(KEYED / f'{name}.png').convert('RGBA'))


def parts(a: np.ndarray, min_area: int = 400) -> list[tuple[int, int, int, int]]:
    """the separate parts of a sheet, top-to-bottom then left-to-right: (x, y, w, h)"""
    m = a[..., 3] > 40
    lab, _ = ndimage.label(ndimage.binary_closing(m, iterations=3))
    out = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        if (lab[s] == i + 1).sum() < min_area:
            continue
        out.append((s[1].start, s[0].start, s[1].stop - s[1].start, s[0].stop - s[0].start))
    rows: list[list] = []
    for b in sorted(out, key=lambda b: b[1]):
        if rows and b[1] < rows[-1][0][1] + rows[-1][0][3] * 0.5:
            rows[-1].append(b)
        else:
            rows.append([b])
    return [b for r in rows for b in sorted(r)]


def crop(a: np.ndarray, box, pad: int = 2) -> np.ndarray:
    """the part in `box` with `pad` px around; pieces of other parts reaching into the box are cleared"""
    x, y, w, h = box
    sub = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    y0, x0 = max(0, y - pad), max(0, x - pad)
    y1, x1 = min(a.shape[0], y + h + pad), min(a.shape[1], x + w + pad)
    piece = a[y0:y1, x0:x1].copy()
    lab, n = ndimage.label(ndimage.binary_closing(piece[..., 3] > 8, iterations=3))
    inside = np.zeros(lab.shape, bool)
    inside[y - y0:y - y0 + h, x - x0:x - x0 + w] = True
    for i in range(1, n + 1):
        m = lab == i
        if (m & inside).sum() < 0.5 * m.sum():
            piece[m] = 0
    sub[y0 - (y - pad):y0 - (y - pad) + piece.shape[0], x0 - (x - pad):x0 - (x - pad) + piece.shape[1]] = piece
    return sub


def resize(a: np.ndarray, w: int, h: int) -> np.ndarray:
    """premultiplied resize, so transparent pixels' colour never bleeds into an edge"""
    f = a.astype(np.float32) / 255.0
    pm = np.dstack([f[..., :3] * f[..., 3:4], f[..., 3:4]])
    chans = [np.asarray(Image.fromarray(pm[..., i]).resize((w, h), Image.LANCZOS)) for i in range(4)]
    r = np.dstack(chans)
    al = np.clip(r[..., 3:4], 0, 1)
    rgb = np.where(al > 1e-4, r[..., :3] / np.maximum(al, 1e-4), 0)
    return (np.dstack([np.clip(rgb, 0, 1), al]) * 255 + 0.5).astype(np.uint8)


def reach(a: np.ndarray) -> list[int]:
    """how far the drawn ends reach in from each side [left, top, right, bottom]: a column (row) is plain when, after
    averaging over 40 px along the run (a rope's twist averages out), it matches the middle column (row)."""
    f = a.astype(np.float32)
    f = np.dstack([f[..., :3] * (f[..., 3:4] / 255.0), f[..., 3:4]])
    out = []
    for axis in (1, 0):
        sm = ndimage.uniform_filter1d(f, size=41, axis=axis, mode='nearest')
        n = a.shape[axis]
        mid = np.take(sm, n // 2, axis=axis)
        diff = np.abs(sm - np.expand_dims(mid, axis)).mean(axis=tuple(i for i in range(3) if i != axis))
        plain = diff < 6.0
        half = n // 2
        busy = np.where(~plain[:half])[0]
        lo = int(busy.max()) + 1 if len(busy) else 0
        busy = np.where(~plain[n - half:][::-1])[0]
        hi = int(busy.max()) + 1 if len(busy) else 0
        out.append((lo, hi))
    (l, r), (t, b) = out
    return [int(l), int(t), int(r), int(b)]


def bands(n: int, lo: int, hi: int) -> list[tuple[int, int]]:
    """the bands across a run that each get their own cut: the far edge's decoration, the middle, the near edge's"""
    a, b = min(n, lo + 2), max(0, n - hi - 2)
    return [(0, a), (a, b), (b, n)] if 0 < a < b < n else [(0, n)]


def refit(img: np.ndarray, axis: int, target: int, lo: int, hi: int, cross: tuple[int, int], log: list,
          m: int = 6, win: int = 5) -> np.ndarray:
    """change the length of `img` along `axis` (0: rows, 1: columns) to `target` without stretching anything: cut
    out (or duplicate) a stretch of its plain run [lo, n - hi) whose two ends look alike, so the cut does not show.
    Each band across the run (bands(), from the decoration's reach `cross` on the other axis) gets its own cut,
    matched on its own pattern (the rope's twist, the paper's grain, the bubbles). A difference under 3% is resized."""
    t = img.transpose(1, 0, 2) if axis == 1 else img
    bs = bands(t.shape[1], *cross)
    while abs(target - t.shape[0]) > 0.03 * t.shape[0]:  # a 3% stretch of a rope's twist does not show; a cut of 2 px would
        need = target - t.shape[0]
        n = t.shape[0]
        s0, s1 = lo + m + win, n - hi - m - win
        span = s1 - s0
        if span < 8:
            raise SystemExit(f'refit: no plain run to cut along axis {axis} ({n} px, ends {lo}/{hi})')
        f = t.astype(np.float32)
        lum = f[..., :3].mean(-1) * (f[..., 3] / 255.0)
        d_max = min(abs(need), span)
        best = None
        for d in range(max(2, d_max - 24), d_max + 1):
            cuts, err = [], 0.0
            for c0, c1 in bs:
                # row k against row k + d, averaged over the band and over a window around the cut
                e = np.abs(lum[d:, c0:c1] - lum[:-d, c0:c1]).mean(1)
                ew = ndimage.uniform_filter1d(e, size=2 * win, mode='nearest')
                lo_s, hi_s = s0, s1 - d
                k = lo_s + int(np.argmin(ew[lo_s:hi_s + 1]))
                cuts.append((k, float(ew[k])))
                err += float(ew[k]) * (c1 - c0)
            err /= t.shape[1]
            score = err + 0.15 * (d_max - d)
            if best is None or score < best[0]:
                best = (score, d, cuts)
        _, d, cuts = best
        pieces = []
        for (c0, c1), (k, _) in zip(bs, cuts):
            q = t[:, c0:c1]
            pieces.append(np.concatenate([q[:k], q[k + d:]], 0) if need < 0 else np.concatenate([q[:k + d], q[k:]], 0))
        t = np.concatenate(pieces, 1)
        log.append({'axis': 'rows' if axis == 0 else 'cols', 'd': -d if need < 0 else d, 'cuts': [[k, round(e, 2)] for k, e in cuts]})
    if t.shape[0] != target:
        t = resize(t, t.shape[1], target)
    return t.transpose(1, 0, 2) if axis == 1 else t


def plate(a: np.ndarray, W: int, H: int, ins, fit_to: str = 'short', margin: float = 0.94, like: dict | None = None):
    """the plate `a` at W x H, nothing in it stretched. fit_to 'short': scaled so its short side is the target's
    (a brass cap or a knob on that side keeps its drawn shape); 'ends': scaled so its drawn ends fit inside `ins`
    (the old texture's insets, when CSS slices it). Then each side is brought to length by refit(). A state of a
    button (`like`: its rest plate's numbers) takes the rest plate's scale and plain runs, so its rope and rim do
    not change between states. Returns the image and its numbers; 'insets' are the ones the image needs (raised
    over `ins` where the ends reach further, to be copied into uiParts.ts)."""
    h, w = a.shape[:2]
    rc = like['reach_src'] if like else reach(a)
    if like:
        s = like['scale']
    elif fit_to == 'short':
        s = H / h if w >= h else W / w
    else:
        s = min(ins[i] * margin / rc[i] for i in range(4) if ins[i] > 0 and rc[i] > 0)
    sw, sh = max(2, round(w * s)), max(2, round(h * s))
    r = [round(v * s) for v in rc]
    img = resize(a, sw, sh)
    log: list = []
    img = refit(img, 1, W, r[0], r[2], (r[1], r[3]), log)
    img = refit(img, 0, H, r[1], r[3], (r[0], r[2]), log)
    need = [max(ins[i], int(np.ceil(r[i] / margin))) if ins[i] > 0 else 0 for i in range(4)]
    return img, {'reach_src': rc, 'scale': round(s, 6), 'reach_scaled': r, 'insets': need, 'insets_were': list(ins),
                 'size': [W, H], 'fit_to': 'like' if like else fit_to, 'cuts': log}


def save(img: np.ndarray, rel: str, src: str, info: dict | None = None) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(img)
    if p.suffix == '.webp':
        im.save(p, 'WEBP', quality=90, method=6)
    else:
        im.save(p, optimize=True)
    REC[rel] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': src, 'size': list(im.size), **(info or {})}


def fit(a: np.ndarray, box: int) -> np.ndarray:
    """trim to the part and scale to fit a box x box square (centred, transparent around)"""
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape[:2]
    s = (box * 0.98) / max(w, h)
    r = resize(a, max(1, round(w * s)), max(1, round(h * s)))
    out = np.zeros((box, box, 4), np.uint8)
    y0, x0 = (box - r.shape[0]) // 2, (box - r.shape[1]) // 2
    out[y0:y0 + r.shape[0], x0:x0 + r.shape[1]] = r
    return out


# ── button states ────────────────────────────────────────────────────────────────────────────────────────────
SAND = np.array([242, 220, 176], np.float32)
SUN = np.array([244, 192, 74], np.float32)
PRESS = (0.94, 0.89, 0.80)  # pressed: a warm shade of the plate (a neutral one turns the white face grey)


def masks(a: np.ndarray):
    c = a[..., :3].astype(np.float32)
    mx, mn = c.max(-1), c.min(-1)
    face = (mn > 205) & (mx - mn < 40) & (a[..., 3] > 200)
    # only the face's connected interior (the rope's white highlights are not the face)
    lab, _ = ndimage.label(face)
    h, w = face.shape
    face = lab == lab[h // 2, w // 2] if lab[h // 2, w // 2] else face
    rope = (c[..., 0] > 190) & (c[..., 1] > 140) & (c[..., 2] < 130) & (a[..., 3] > 100)
    return c, face, rope


def recolour(a: np.ndarray, face_to=None, face_k=0.0, rope_gain=1.0, gain=1.0, desat=0.0, lift=0.0) -> np.ndarray:
    c, face, rope = masks(a)
    out = c.copy()
    if face_to is not None:
        # keep the paper grain: shift the face by the difference of its mean and the target
        out[face] = out[face] + (face_to - out[face].mean(0)) * face_k
    if rope_gain != 1.0:
        out[rope] = np.clip(out[rope] * rope_gain, 0, 255)
    out *= np.asarray(gain, np.float32)  # a number, or per channel (pressed: warm, never grey)
    if desat:
        g = out.mean(-1, keepdims=True)
        out = out * (1 - desat) + g * desat
    if lift:
        out = out + (255 - out) * lift
    return np.dstack([np.clip(out, 0, 255), a[..., 3]]).astype(np.uint8)


# ── the UI kit ───────────────────────────────────────────────────────────────────────────────────────────────
def ui() -> None:
    # stretchable plates: (new key, sheet, part index, old size, insets as in uiParts.ts / the CSS)
    PLATES = [
        # the console's brass end caps are wider than the timber's were: uiParts.ts insets 131 / 128 (were 82)
        ('ypUiConsole', 'bar-console-a', 0, (1160, 171), (131, 66, 128, 66)),
        ('ypUiFrame', 'modal-frame-a', 0, (745, 540), (99, 88, 99, 88)),
        ('ypUiBetBox', 'bet-box-a', 0, (400, 123), (69, 30, 69, 30)),
        ('ypUiBetBoxLit', 'bet-box-a', 1, (400, 123), (69, 30, 69, 30)),
        ('ypUiBuy', 'buy-button-a', 0, (392, 391), (88, 88, 88, 88)),
        ('ypUiBuyHover', 'buy-button-a', 1, (392, 391), (88, 88, 88, 88)),
        ('ypUiHeader', 'header-strip-a', 0, (912, 127), (99, 0, 99, 0)),
        ('ypUiShelf', 'header-strip-a', 1, (663, 73), (77, 0, 77, 0)),
        ('ypUiBonusBack', 'bonus-back-a', 0, (658, 488), (99, 99, 99, 139)),
        ('ypUiTrough', 'progress-bar-a', 0, (906, 120), (82, 0, 82, 0)),
        ('ypUiTroughFill', 'progress-bar-a', 1, (906, 120), (82, 0, 82, 0)),
        ('ypUiPromptTag', 'prompt-tag-a', 0, (1174, 344), (144, 181, 142, 66)),
        # scaled to fit 72 (its scale was set by the old 72 66): the HTML ticket slices it 72 73, uiParts.ts 73 / 66
        ('ypUiTicket', 'ticket-a', 0, (1147, 272), (72, 66, 72, 66), 'ends'),
        ('ypUiOpt', 'option-buttons-a', 0, (277, 147), (52, 52, 52, 52)),
        ('ypUiOptHover', 'option-buttons-a', 1, (277, 147), (52, 52, 52, 52)),
        ('ypUiOptOn', 'option-buttons-a', 2, (277, 147), (52, 52, 52, 52)),
        # the panel's two pills: the HTML buttons nine-slice them 81 (top, bottom) / 110 (sides)
        ('ypPanelButton', 'panel-a', 1, (720, 240), (110, 81, 110, 81)),
        ('ypPanelButtonHover', 'panel-a', 2, (720, 240), (110, 81, 110, 81)),
    ]
    # states drawn at their rest plate's scale
    LIKE = {'ypUiBetBoxLit': 'ypUiBetBox', 'ypUiBuyHover': 'ypUiBuy', 'ypUiOptHover': 'ypUiOpt', 'ypUiOptOn': 'ypUiOpt', 'ypPanelButtonHover': 'ypPanelButton', 'ypUiTroughFill': 'ypUiTrough'}
    scales: dict = {}
    sheets: dict = {}
    for key, sheet, i, (W, H), ins, *mode in PLATES:
        a = sheets.setdefault(sheet, load(sheet))
        box = parts(a)[i]
        img, info = plate(crop(a, box), W, H, ins, fit_to=mode[0] if mode else 'short', like=scales.get(LIKE.get(key, '')))
        scales[key] = info
        if info['insets'] != info['insets_were']:
            print(f'{key}: insets {info["insets_were"]} -> {info["insets"]} (copy into uiParts.ts)')
        rel = f'ui/{key}.webp' if key.startswith('ypUi') else f'{key}.png'
        save(img, rel, f'{sheet}#{i}', info)
    # the porthole lamp, lit
    a = load('lamps-a')
    save(fit(crop(a, parts(a)[0]), 97), 'ui/ypUiLampOn.webp', 'lamps-a#0')
    # the announcement board (BonusPanel, LoadingScreen): the drawing at its own proportions
    a = load('panel-a')
    save(crop(a, parts(a)[0], pad=0), 'ypPanel.png', 'panel-a#0')
    # round buttons: the bar's plate and spin disc, the twelve icons (each a whole button, as the tt* ones were)
    a = load('ui-icons-a')
    p = parts(a)
    spin, disc = crop(a, p[0]), crop(a, p[1])
    spin = fit(spin, 384)
    disc = fit(disc, 384)
    save(spin, 'ypUiSpin.png', 'ui-icons-a#0')
    save(spin, 'ypIconSpin.png', 'ui-icons-a#0')
    save(recolour(spin, SAND, 0.45, rope_gain=1.08), 'ypUiSpinHover.png', 'ui-icons-a#0 face warmed, rope lit')
    save(recolour(spin, gain=PRESS), 'ypUiSpinPress.png', 'ui-icons-a#0 darker, warm')
    save(recolour(spin, desat=0.75, lift=0.25), 'ypUiSpinDisabled.png', 'ui-icons-a#0 faded')
    save(disc, 'ypUiButton.png', 'ui-icons-a#1')
    save(recolour(disc, SAND, 0.8, rope_gain=1.08), 'ypUiButtonHover.png', 'ui-icons-a#1 face sand, rope lit')
    save(recolour(disc, SUN, 0.9), 'ypUiButtonOn.png', 'ui-icons-a#1 face sun yellow')
    save(recolour(disc, gain=PRESS), 'ypUiButtonPress.png', 'ui-icons-a#1 darker, warm')
    ICONS = ['Menu', 'Info', 'PayTable', 'AutoSpin', 'Turbo', 'SoundOn', 'SoundOff', 'Settings', 'Increase', 'Decrease', 'Replay', 'MenuExit']
    for k, box in zip(ICONS, p[2:14]):
        save(fit(crop(a, box), 232), f'ypIcon{k}.png', f'ui-icons-a {k}')
    # the buy-bonus emblem on the buy plate: the crown ticket and the invitation
    a = load('buy-icon-b')
    save(fit(crop(a, parts(a)[0]), 512), 'ypS.png', 'buy-icon-b#0')


# ── the base game's harbour ──────────────────────────────────────────────────────────────────────────────────
PORTRAIT_X0 = 96  # delivery px (1672 wide)
BG_OBJECTS = ['Gull1', 'Gull2', 'Gull3', 'Bunting', 'Bulb', 'Cloud1', 'Cloud2', 'Sail', 'Glimmer', 'Flash']


def bg() -> None:
    """the harbour plate (bg-mg-land-a, picked over b: the same picture, a's wave strokes read better at the left
    edge) and its ten moving things (bg-mg-objects-a: three gull wing beats, pennants, a lit bulb, two clouds, a
    sailing boat, a wave glint, the lighthouse flash). Writes the things' aspects to design/bg_objects.json for
    src/game/backgroundScene.ts."""
    land = Image.open(ART / 'delivery/bg-mg-land-a.png').convert('RGB')
    plate = land.resize((1920, 1080), Image.LANCZOS)
    p = OUT / 'ypBgBase.webp'
    plate.save(p, 'WEBP', quality=90, method=6)
    REC['ypBgBase.webp'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': 'delivery/bg-mg-land-a.png', 'size': [1920, 1080]}
    # portrait, PROVISIONAL until run 2 draws one: the plate's left side (sun, town, lighthouse, open sea) at
    # 1080 x 1920 from the delivery's own pixels (INTERIM.md); from x 96 so the lighthouse stands left of the host
    w, x0 = round(land.height * 1080 / 1920), PORTRAIT_X0
    port = land.crop((x0, 0, x0 + w, land.height)).resize((1080, 1920), Image.LANCZOS)
    p = OUT / 'ypBgBasePortrait.webp'
    port.save(p, 'WEBP', quality=90, method=6)
    REC['ypBgBasePortrait.webp'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': f'delivery/bg-mg-land-a.png x {x0}..{x0 + w} (provisional)', 'size': [1080, 1920]}
    a = load('bg-mg-objects-a')
    boxes = parts(a)
    # the flash is eight loose rays: one part, the box round all of them (the diagonal ones are under parts()'
    # minimum and come in with crop(), being inside the box)
    rays = [b for b in boxes if b[0] >= 1560]
    if rays:
        x0, y0 = min(b[0] for b in rays), min(b[1] for b in rays)
        x1, y1 = max(b[0] + b[2] for b in rays), max(b[1] + b[3] for b in rays)
        boxes = [b for b in boxes if b[0] < 1560] + [(x0, y0, x1 - x0, y1 - y0)]
    if len(boxes) != len(BG_OBJECTS):
        raise SystemExit(f'bg-mg-objects-a: {len(boxes)} parts, expected {len(BG_OBJECTS)}')
    aspects = {}
    for name, box in zip(BG_OBJECTS, boxes):
        c = crop(a, box)
        save(c, f'ypBg{name}.png', f'bg-mg-objects-a {name}')
        aspects[f'ypBg{name}'] = round(c.shape[0] / c.shape[1], 4)
    # registration: a gull's three wing beats are drawn with the body in different places, so each is hung by its
    # eye (the small dark spot ringed by the white head); the bulb's glass by its yellow disc
    for k in ('Gull1', 'Gull2', 'Gull3'):
        g = np.asarray(Image.open(OUT / f'ypBg{k}.png').convert('RGBA')).astype(np.float32)
        dark = (g[..., :3].mean(-1) < 110) & (g[..., 3] > 200)
        white = (g[..., :3].min(-1) > 200) & (g[..., 3] > 200)
        lab, n = ndimage.label(dark)
        best = None
        for i in range(1, n + 1):
            m = lab == i
            if not 6 <= m.sum() <= 120:
                continue
            ring = ndimage.binary_dilation(m, iterations=3) & ~m
            ys, xs = np.where(m)
            cand = (float(white[ring].mean()), xs.mean() / g.shape[1], ys.mean() / g.shape[0])
            best = cand if best is None or cand[0] > best[0] else best
        aspects[f'ypBg{k}Eye'] = [round(best[1], 4), round(best[2], 4)]
        aspects[f'ypBg{k}Width'] = int(g.shape[1])
    b = np.asarray(Image.open(OUT / 'ypBgBulb.png').convert('RGBA')).astype(np.float32)
    glass = (b[..., 0] > 200) & (b[..., 1] > 150) & (b[..., 2] < 140) & (b[..., 3] > 200)
    glass = ndimage.binary_fill_holes(ndimage.binary_closing(glass, iterations=2))
    lab, n = ndimage.label(glass)
    big = lab == (1 + int(np.argmax(ndimage.sum(glass, lab, range(1, n + 1)))))
    ys, xs = np.where(big)
    aspects['ypBgBulbGlass'] = [round(xs.mean() / b.shape[1], 4), round(ys.mean() / b.shape[0], 4), round((xs.max() - xs.min() + 1) / b.shape[1], 4)]
    (APP / 'design/bg_objects.json').write_text(json.dumps(aspects, indent=1) + '\n')
    print(aspects)


PICK_X0 = 568  # delivery px (1672 wide): the portrait crops' left edge, the middle of the plate (as on the mock Stone saw)


def picks() -> None:
    """Stone's picks of 2026-12-06 (art/2026-12-06-batch-b/收圖紀錄.md 「Stone 選定」, chosen on game-size mocks):
    logo b, FREE GAME plate bg-fg-land-b, BONUS plate bg-bonus-land-c. (The provisional portrait crops this step
    used to write are gone: run 2's own portrait plates are installed by `portraits`.) The logo is the
    keyed delivery trimmed to its ink and centred in the 1200 x 450 canvas the game draws at 0.375 (LogoSprite,
    LoadingScreen, logoBand); the favicon is its lifebuoy."""
    for key, name in (('ypBgFg', 'bg-fg-land-b'), ('ypBgBonus', 'bg-bonus-land-c')):
        land = Image.open(ART / f'delivery/{name}.png').convert('RGB')
        p = OUT / f'{key}.webp'
        land.resize((1920, 1080), Image.LANCZOS).save(p, 'WEBP', quality=90, method=6)
        REC[f'{key}.webp'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': f'delivery/{name}.png', 'size': [1920, 1080]}
    logo = Image.open(KEYED / 'logo-b.png').convert('RGBA')
    logo = logo.crop(logo.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
    s = min(1180 / logo.width, 440 / logo.height)
    logo = logo.resize((round(logo.width * s), round(logo.height * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (1200, 450), (0, 0, 0, 0))
    canvas.alpha_composite(logo, ((1200 - logo.width) // 2, (450 - logo.height) // 2))
    p = OUT / 'ypLogo.png'
    canvas.save(p, optimize=True)
    REC['ypLogo.png'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': 'keyed/logo-b.png', 'size': [1200, 450]}
    # favicon: the lifebuoy, the last thing on the pennant's right after the words: its red quarters are the
    # right-most red, and the buoy is about 170 px across, so the red within 175 px of the right-most red is all buoy
    # (the letters' coral shadows stop further left). Checked by eye on the 64 px result.
    a = np.asarray(canvas).astype(np.int32)
    red = (a[..., 0] > 170) & (a[..., 1] < 120) & (a[..., 2] < 120) & (a[..., 3] > 200)
    ys, xs = np.where(red)
    keep = xs > xs.max() - 175
    x0, x1, y0, y1 = xs[keep].min(), xs[keep].max(), ys[keep].min(), ys[keep].max()
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r = max(x1 - x0, y1 - y0) // 2 + 8
    icon = canvas.crop((cx - r, cy - r, cx + r, cy + r)).resize((64, 64), Image.LANCZOS)
    p = APP / 'static/favicon.png'
    icon.save(p, optimize=True)
    REC['favicon.png'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': f'ypLogo.png lifebuoy ({cx}, {cy}) r {r}', 'size': [64, 64]}


# ── run 2: the portrait plates (art/2026-12-06-batch-b-run2, recomposed from the picked landscapes) ─────────
RUN2 = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-06-batch-b-run2')
PORTRAITS = [('ypBgBasePortrait', 'bg-mg-portrait-a'), ('ypBgFgPortrait', 'bg-fg-portrait-a'), ('ypBgBonusPortrait', 'bg-bonus-portrait-a')]


def portraits() -> None:
    """Each pick scaled to 1080 wide; a taller delivery (the BONUS one, 916 x 1717) loses the excess from the
    bottom (its carpet), never the ceiling lamps at the top."""
    for key, name in PORTRAITS:
        im = Image.open(RUN2 / f'delivery/{name}.png').convert('RGB')
        h = round(im.height * 1080 / im.width)
        im = im.resize((1080, h), Image.LANCZOS)
        if h > 1920:
            im = im.crop((0, 0, 1080, 1920))
        elif h < 1920:
            im = im.resize((1080, 1920), Image.LANCZOS)        # under 1 % taller: no visible stretch
        p = OUT / f'{key}.webp'
        im.save(p, 'WEBP', quality=90, method=6)
        REC[f'{key}.webp'] = {'sha': hashlib.sha256(p.read_bytes()).hexdigest()[:16], 'from': f'batch-b-run2/delivery/{name}.png', 'size': [1080, 1920], 'scaled_h': h}


# ── the big-win plates ───────────────────────────────────────────────────────────────────────────────────────
# BIG a, SUPER a, MEGA a (b's ribbon tails run off its canvas), EPIC a: each the whole drawing, fitted into the
# 2000 x 720 plate BigWin.svelte draws at 1000 x 360, centred. The plain board each one leaves for the words is
# measured here (plate px from the centre) and printed for BigWin's TIER_LAYOUT.
WINS = [('ypWinTier2', 'win-big-a'), ('ypWinTier3', 'win-super-a'), ('ypWinTier4', 'win-mega-a'), ('ypWinTier5', 'win-epic-a')]


def board_of(a: np.ndarray) -> dict:
    """the plain middle of a plate: the pixels near the centre's colour, connected to it; its height at the
    centre line and its width at each tenth of that height (1000 x 360 plate px, from the centre)"""
    h, w = a.shape[:2]
    c = a[..., :3].astype(np.float32)
    ref = np.median(c[h // 2 - 6:h // 2 + 7, w // 2 - 40:w // 2 + 41].reshape(-1, 3), axis=0)
    near = (np.abs(c - ref).max(-1) < 34) & (a[..., 3] > 220)
    lab, _ = ndimage.label(near)
    m = lab == lab[h // 2, w // 2]
    col = np.where(m[:, w // 2])[0]
    k = 1000 / w
    out = {'colour': [int(v) for v in ref], 'top': round((col.min() - h / 2) * k), 'bottom': round((col.max() - h / 2) * k), 'rows': []}
    for y in np.linspace(col.min(), col.max(), 11).astype(int):
        xs = np.where(m[y])[0]
        left = xs[xs <= w // 2]
        right = xs[xs >= w // 2]
        # the run through the centre
        lo = w // 2 - np.argmin(m[y, :w // 2][::-1]) if not m[y, :w // 2].all() else 0
        hi = w // 2 + np.argmin(m[y, w // 2:]) if not m[y, w // 2:].all() else w
        out['rows'].append([round((y - h / 2) * k), round((lo - w / 2) * k), round((hi - w / 2) * k)])
    return out


def wins() -> None:
    W, H, M = 2000, 720, 8
    for key, sheet in WINS:
        a = load(sheet)
        bs = parts(a, min_area=30)
        x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
        x1, y1 = max(b[0] + b[2] for b in bs), max(b[1] + b[3] for b in bs)
        piece = a[max(0, y0 - 2):y1 + 2, max(0, x0 - 2):x1 + 2]
        h, w = piece.shape[:2]
        s = min((W - 2 * M) / w, (H - 2 * M) / h)
        r = resize(piece, round(w * s), round(h * s))
        out = np.zeros((H, W, 4), np.uint8)
        oy, ox = (H - r.shape[0]) // 2, (W - r.shape[1]) // 2
        out[oy:oy + r.shape[0], ox:ox + r.shape[1]] = r
        save(out, f'{key}.png', sheet, {'board': board_of(out)})
        b = REC[f'{key}.png']['board']
        print(key, sheet, 'board', b['colour'], 'y', b['top'], '..', b['bottom'])
        for row in b['rows']:
            print('   y %4d  x %5d .. %4d' % tuple(row))


# ── effects and the celebration's pieces ─────────────────────────────────────────────────────────────────────
# fx-sheet: the retake (art/2026-12-06-batch-b-retake1; the first round drew each one inside a teal rope box), b
# (its ray burst is fuller); celebration-sheet a (its coin is gold); cell-frames a; feature-props b (its rope is the
# longer one). Each piece is cut out and fitted into a square (centred, transparent round it) at about the size of
# the tt* texture it replaces.
RETAKE = ART.parent / '2026-12-06-batch-b-retake1/keyed'
FX = [  # fx-sheet-b, row by row
    ('ypCork', 256), ('ypSplash', 384), ('ypBubbles', 256), ('ypBurst', 512),
    ('ypSparkle', 128), ('ypFirework', 512), ('ypPuff', 416), ('ypRing', 512),
]
CELEBRATION = ['ypCoinFace', 'ypCoinEdge', 'ypRose', 'ypCoupe', 'ypConfetti', 'ypRibbon', 'ypStar', 'ypLifeRing', 'ypWheel']


def tile_strip(a: np.ndarray, lo: float = 0.12, hi: float = 0.88, span=(0.55, 0.75)) -> tuple[np.ndarray, int, int, float]:
    """a horizontal strip cut so it repeats seamlessly: the stretch [x0, x1) of its middle whose two end columns
    match best (the rope's twist carries on across the join)"""
    h, w = a.shape[:2]
    f = a.astype(np.float32)
    best = (1e18, 0, 0)
    for x0 in range(int(w * lo), int(w * (hi - span[0]))):
        for x1 in range(x0 + int(w * span[0]), min(int(w * hi), x0 + int(w * span[1]))):
            e = np.abs(f[:, x0] - f[:, x1]).sum() + 0.5 * np.abs(f[:, x0 + 1] - f[:, x1 + 1]).sum()
            if e < best[0]:
                best = (e, x0, x1)
    e, x0, x1 = best
    return a[:, x0:x1], x0, x1, e / (h * 4)


def grid_cells(a: np.ndarray, rows: int, cols: int) -> list[tuple[int, int, int, int]]:
    """a sheet drawn as a rows x cols grid whose pieces are loose bits (drops, bubbles, rays): every bit goes to
    the cell its centre is in (the cells split at the widest gaps between the bits' centres), one box per cell"""
    m = a[..., 3] > 40
    lab, n = ndimage.label(m)
    boxes = [(s[1].start, s[0].start, s[1].stop, s[0].stop) for s in ndimage.find_objects(lab)]
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    bits = [b for b, z in zip(boxes, sizes) if z >= 12]
    cy = np.array([(b[1] + b[3]) / 2 for b in bits])
    cx = np.array([(b[0] + b[2]) / 2 for b in bits])

    def splits(v: np.ndarray, k: int) -> list[float]:
        u = np.sort(v)
        gaps = np.argsort(np.diff(u))[::-1][:k - 1]
        return sorted((u[g] + u[g + 1]) / 2 for g in gaps)
    ys, xs = splits(cy, rows), splits(cx, cols)
    cells: dict = {}
    for b, y, x in zip(bits, cy, cx):
        key = (int(np.searchsorted(ys, y)), int(np.searchsorted(xs, x)))
        c = cells.get(key)
        cells[key] = b if c is None else (min(c[0], b[0]), min(c[1], b[1]), max(c[2], b[2]), max(c[3], b[3]))
    return [(c[0], c[1], c[2] - c[0], c[3] - c[1]) for _, c in sorted(cells.items())]


def fxparts() -> None:
    a = np.asarray(Image.open(RETAKE / 'fx-sheet-b.png').convert('RGBA'))
    for (key, box), part in zip(FX, grid_cells(a, 2, 4)):
        save(fit(crop(a, part), box), f'{key}.png', 'retake1 fx-sheet-b ' + key)
    a = load('celebration-sheet-a')
    for key, part in zip(CELEBRATION, parts(a)):
        save(fit(crop(a, part), 512 if key == 'ypWheel' else 128), f'{key}.png', 'celebration-sheet-a ' + key)
    # the reel's tease frame: the striped one, at one reel's proportions (TeaseColumns draws it 156 x 476)
    a = load('cell-frames-a')
    img, info = plate(crop(a, parts(a)[1]), 512, 1562, (90, 90, 90, 90))
    save(img, 'ypTeaseFrame.webp', 'cell-frames-a#1', info)
    print('ypTeaseFrame insets', info['insets'], 'cuts', len(info['cuts']))
    # the paying lines' rope: a seamless stretch of the delivered rope, 64 px thick (WinRope repeats it)
    a = load('feature-props-b')
    rope = crop(a, parts(a)[2], pad=0)
    m = rope[..., 3] > 8
    ys = np.where(m.any(1))[0]
    rope = rope[ys.min():ys.max() + 1]
    strip, x0, x1, err = tile_strip(rope)
    h = 64
    strip = resize(strip, round(strip.shape[1] * h / strip.shape[0]), h)
    save(strip, 'ypRope.webp', f'feature-props-b#2 x {x0}..{x1}', {'seam_error': round(float(err), 2)})
    # the firework rocket (Transition: the host's rocket into the sky) and the angle its nose points, from the body's
    # long axis (degrees, screen y down; the transition turns it onto its path by this)
    a = load('feature-props-b')
    rk = fit(crop(a, parts(a)[1]), 256)
    m = rk[..., 3] > 128
    lab, n = ndimage.label(m)
    body = lab == (1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1)))))
    ys, xs = np.nonzero(body)
    cov = np.cov(np.vstack([xs - xs.mean(), ys - ys.mean()]))
    w, v = np.linalg.eigh(cov)
    ax = v[:, int(np.argmax(w))]
    # the nose is the end of the axis away from the trail dots (the lower left)
    if ax[0] < 0:
        ax = -ax
    nose = float(np.degrees(np.arctan2(ax[1], ax[0])))
    save(rk, 'ypRocket.png', 'feature-props-b#1', {'nose_deg': round(nose, 1)})
    print('ypRocket nose', round(nose, 1), 'deg')
    # the spotlight (YachtFx SPOTLIGHT): the lamp and its beam apart, so the beam can be laid translucent over the
    # board while the lamp stays solid; cut where the lens ends (the lamp's columns reach down to its stand, the
    # beam's are a widening cone); each keeps only its own largest piece
    sp = crop(a, parts(a)[0], pad=0)

    def largest(x: np.ndarray) -> np.ndarray:
        m = x[..., 3] > 8
        lab, n = ndimage.label(ndimage.binary_closing(m, iterations=2))
        if n > 1:
            keep = 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
            x = x.copy()
            x[lab != keep] = 0
        return x
    LENS, BEAM = 338, 352
    lamp, beam = largest(sp[:, :LENS]), largest(sp[:, BEAM:])
    save(fit(lamp, 256), 'ypSpotLamp.png', f'feature-props-b#0 x 0..{LENS}')
    ys = np.where((beam[..., 3] > 8).any(1))[0]
    beam = beam[ys.min():ys.max() + 1]
    save(resize(beam, beam.shape[1] // 2, beam.shape[0] // 2), 'ypSpotBeam.png', f'feature-props-b#0 x {BEAM}..')
    # the balloons (the FREE GAME's pick): six, and the pop's burst (its loose bits, one box round them)
    a = load('balloons-b')
    bs = parts(a, min_area=30)
    balloons = sorted([b for b in bs if b[3] > 300], key=lambda b: b[0])[:6]
    for i, b in enumerate(balloons):
        save(fit(crop(a, b), 300), f'ypBalloon{i + 1}.png', f'balloons-b#{i}')
    rest = [b for b in bs if b not in balloons]
    x0, y0 = min(b[0] for b in rest), min(b[1] for b in rest)
    x1, y1 = max(b[0] + b[2] for b in rest), max(b[1] + b[3] for b in rest)
    save(fit(crop(a, (x0, y0, x1 - x0, y1 - y0)), 256), 'ypBalloonPop.png', 'balloons-b pop')
    print('ypRope', strip.shape[1], 'x', h, 'from x', x0, '..', x1, 'seam error', round(float(err), 2))


def main() -> None:
    which = set(sys.argv[1:]) or {'ui'}
    if 'ui' in which:
        ui()
    if 'bg' in which:
        bg()
    if 'picks' in which:
        picks()
    if 'portraits' in which:
        portraits()
    if 'wins' in which:
        wins()
    if 'fx' in which:
        fxparts()
    rec = APP / 'design/art_batch_b_1206.json'
    old = json.loads(rec.read_text()) if rec.exists() else {'source': str(KEYED), 'files': {}}
    old['files'].update(REC)
    rec.write_text(json.dumps(old, indent=1, ensure_ascii=False))
    for k, v in REC.items():
        if 'reach_scaled' in v:
            over = [i for i in range(4) if v['insets'][i] and v['reach_scaled'][i] > v['insets'][i]]
            print(f"{k:28s} {v['size']} scale {v['scale']:<7} reach {v['reach_scaled']} insets {v['insets']}{'  OVER ' + str(over) if over else ''}")
        else:
            print(f"{k:28s} {v['size']}")


if __name__ == '__main__':
    main()
