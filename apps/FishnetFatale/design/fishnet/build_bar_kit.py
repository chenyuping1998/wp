"""Fishnet Fatale bet bar kit (12-13; the bar is Hypno 12-09's port of Sumo Monkey / Hairpin v14's arrangement).

    /Applications/anaconda3/bin/python3 design/fishnet/build_bar_kit.py

Source: new-games/fishnet-fatale/art/2026-12-13-batch1/keyed/ (batch C, picks in 收圖紀錄.md):
bar-console-a, cell-plates-a (rest | lit), spin-and-plate-a (Spin | round), buy-tag-b (rest | hover),
ui-icons-b, option-controls-a, modal-frame-a, panel-a (its two coral buttons).
Writes static/assets/sprites/fishnetUi/bar_kit/*.png and prints the numbers src/game/barKit.ts needs (nine-slice
margins, text fields, face ratios, the buy label band), every one measured off the pictures.

Lit drawings: the plate and the buy tag were painted lit (right of each pair), cut to the rest drawing's size.
The round button and Spin came without one: lit = the same painting with its enamel face lifted (same pixels,
same size: house-rules hover, the plate lights itself, never a white box).
Spin's two white arrows are lifted off its face into their own icon (the bar turns the arrows while the board
moves and shows the autoplay count on the bare face); the face under them is inpainted from the enamel around.
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
K = Path('/Users/stone/stake-engine/new-games/fishnet-fatale/art/2026-12-13-batch1/keyed')
OUT = APP / 'static/assets/sprites/fishnetUi/bar_kit'
OUT.mkdir(parents=True, exist_ok=True)
NUM = {}


def parts(name, dilate=14, min_px=400):
    """the sheet's separate items, reading order (rows by y, then x), each cropped tight (RGBA)"""
    im = Image.open(K / f'{name}.png').convert('RGBA')
    a = np.array(im)
    m = a[..., 3] > 24
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=dilate))
    boxes = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if (lab[sl] == i).sum() < min_px:
            continue
        sub = a[sl].copy()
        sub[..., 3] = np.where(lab[sl] == i, sub[..., 3], 0)
        crop = Image.fromarray(sub)
        bb = crop.getbbox()
        boxes.append(((sl[0].start + bb[1], sl[1].start + bb[0]), crop.crop(bb)))
    # rows: items whose tops are within 40 % of the first item's height share a row
    boxes.sort(key=lambda t: t[0][0])
    rows, cur = [], []
    for b in boxes:
        if cur and b[0][0] > cur[0][0][0] + 0.4 * cur[0][1].height:
            rows.append(cur); cur = []
        cur.append(b)
    if cur:
        rows.append(cur)
    return [p for r in rows for p in sorted(r, key=lambda t: t[0][1])]


def same_size(*ims):
    """centre each drawing on one canvas the size of the largest (lit and rest are drawn texel for texel)"""
    W = max(i.width for i in ims); H = max(i.height for i in ims)
    out = []
    for i in ims:
        c = Image.new('RGBA', (W, H)); c.alpha_composite(i, ((W - i.width) // 2, (H - i.height) // 2)); out.append(c)
    return out


def fit_h(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def fit_w(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def enamel(a, kind):
    """the painted field: navy (plates, round face) or turquoise (Spin face, selected tile) or coral (buy, CTA)"""
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    if kind == 'navy':
        m = (b > r + 25) & (b > g + 8) & (b < 170) & (r < 90)
    elif kind == 'turq':
        m = (g > r + 50) & (b > r + 40) & (g > 110)
    else:
        m = (r > 170) & (r > g + 45) & (r > b + 60)
    return m & (al > 200)


def longest(mask):
    d = np.diff(np.concatenate([[0], mask.astype(int), [0]]))
    runs = list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
    return max(runs, key=lambda t: t[1] - t[0]) if runs else (0, 0)


def field_of(im, kind):
    a = np.array(im); h, w = a.shape[:2]
    f = enamel(a, kind)
    x0, x1 = longest(f[h // 2]); y0, y1 = longest(f[:, w // 2])
    return {'l': int(x0), 'r': int(w - x1), 't': int(y0), 'b': int(h - y1)}


def corner_r(im):
    """outer corner radius: rows from the top until the silhouette is 92 % of its full width (a stray highlight
    pixel on the top row read as a 174 px radius on the option tile)"""
    a = np.array(im)[..., 3] > 128
    width = a.sum(1)
    top = np.where(width > 0)[0][0]
    full = np.where(width >= 0.92 * width.max())[0][0]
    return int(full - top)


def slice_of(im, field, extra=6):
    r = corner_r(im)
    out = {k: int(max(field[k], r) + extra) for k in 'lrtb'}
    for a, b, n in (('l', 'r', im.width), ('t', 'b', im.height)):
        assert out[a] + out[b] < n, (out, im.size)
    return out


def save(im, name):
    im.save(OUT / f'{name}.png', optimize=True)


def lift(im, kind, k=1.42, sat=1.0):
    """the lit drawing: the enamel face brightened (hue kept), the chrome a touch brighter"""
    a = np.array(im).astype(np.float32)
    m = enamel(np.array(im), kind)
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)[..., None]
    face = np.clip(a[..., :3] * k, 0, 255)
    rest = np.clip(a[..., :3] * 1.06, 0, 255)
    a[..., :3] = face * m + rest * (1 - m)
    return Image.fromarray(a.astype(np.uint8))


# ---------------------------------------------------------------- console
def console():
    (_, im), = parts('bar-console-a')
    im = fit_h(im, 200)
    f = field_of(im, 'navy')
    sl = {k: f[k] + 4 for k in 'lrtb'}
    sl['l'] = sl['r'] = max(sl['l'], sl['r'], 100)   # the round end caps stay whole (radius = half the height)
    save(im, 'console')
    NUM['console'] = {'size': list(im.size), 'slice': sl, 'field': f}


# ---------------------------------------------------------------- readout plate (rest | lit)
def plates():
    (_, rest), (_, litp) = parts('cell-plates-a')
    rest, litp = same_size(rest, litp)
    rest, litp = fit_h(rest, 320), fit_h(litp, 320)
    f = field_of(rest, 'navy')
    sl = slice_of(rest, f)
    save(rest, 'readout_plate'); save(litp, 'readout_plate_lit')
    NUM['plate'] = {'size': list(rest.size), 'slice': sl, 'field': f}


def face_radius(a, kind, run=8):
    """the enamel face's radius, walked in from the silhouette's edge along the two axes and two diagonals: the
    face starts at the first `run` enamel pixels in a row. (A pixel count read the chrome rim's turquoise
    reflections as face, 0.99; walking out from the centre stopped at Spin's white arrows, 0.51.)"""
    m = enamel(a, kind); al = a[..., 3] > 128; n = a.shape[0]; c = (n - 1) / 2
    rs = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7071, .7071), (-.7071, .7071), (.7071, -.7071), (-.7071, -.7071)):
        pts = [(int(round(c + dx * r)), int(round(c + dy * r))) for r in range(n // 2)]
        edge = max(r for r, (x, y) in enumerate(pts) if al[y, x])
        streak = 0
        for r in range(edge, 0, -1):
            x, y = pts[r]
            streak = streak + 1 if m[y, x] else 0
            if streak >= run:
                rs.append(r + run - 1)
                break
    return float(np.median(rs))


# ---------------------------------------------------------------- Spin + round button
def discs():
    ps = parts('spin-and-plate-a')
    ps.sort(key=lambda t: -t[1].width)
    spin, rnd = ps[0][1], ps[1][1]
    # Spin: lift the white arrows off the turquoise face
    spin = Image.fromarray(np.array(spin)).resize((320, 320), Image.LANCZOS)
    a = np.array(spin)
    rgb = a[..., :3].astype(int)
    yy, xx = np.mgrid[:320, :320]
    rr = np.hypot(xx - 159.5, yy - 159.5)
    face_r = face_radius(a, 'turq')
    white = (rgb.min(-1) > 175) & (rgb.max(-1) - rgb.min(-1) < 60) & (rr < face_r - 2)
    white = ndi.binary_closing(white, iterations=2)
    arrows = ndi.binary_dilation(white, iterations=3) & (rr < face_r)
    icon = np.zeros_like(a)
    soft = cv2.GaussianBlur(ndi.binary_dilation(white, iterations=1).astype(np.float32), (0, 0), 0.8)
    icon[..., :3] = a[..., :3]; icon[..., 3] = (np.clip(soft, 0, 1) * 255).astype(np.uint8)
    bare = cv2.inpaint(np.ascontiguousarray(a[..., :3]), arrows.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
    a2 = a.copy(); a2[..., :3] = bare
    spin_bare = Image.fromarray(a2)
    # the arrows as a square icon, the mark across 0.78 of it (BarIcon / faceIcon draw it across the face)
    ic = Image.fromarray(icon); ic = ic.crop(ic.getbbox())
    s = 0.78 * 256 / max(ic.size); ic = ic.resize((round(ic.width * s), round(ic.height * s)), Image.LANCZOS)
    sq = Image.new('RGBA', (256, 256)); sq.alpha_composite(ic, ((256 - ic.width) // 2, (256 - ic.height) // 2))
    save(sq, 'icon_spin')
    save(spin_bare, 'spin'); save(lift(spin_bare, 'turq', 1.18), 'spin_lit')
    NUM['spin'] = {'size': [320, 320], 'face': round(2 * face_r / 320, 3)}
    # round button: navy face
    rnd = rnd.resize((256, 256), Image.LANCZOS)
    face_r = face_radius(np.array(rnd), 'navy')
    save(rnd, 'round'); save(lift(rnd, 'navy', 1.55), 'round_lit')
    NUM['round'] = {'size': [256, 256], 'face': round(2 * face_r / 256, 3)}


# ---------------------------------------------------------------- the BUY BONUS tag (rest | hover)
def buy():
    (_, rest), (_, hov) = parts('buy-tag-b', dilate=6)
    rest, hov = same_size(rest, hov)
    rest, hov = fit_h(rest, 640), fit_h(hov, 640)
    a = np.array(rest); h, w = a.shape[:2]
    coral = enamel(a, 'coral')
    ys, xs = np.where(coral)
    fx0, fx1, fy0, fy1 = xs.min(), xs.max(), ys.min(), ys.max()
    # the starburst hangs over the face's top: the words go in the lower 60 % of the face
    lab = {'x': round((fx0 + 0.08 * (fx1 - fx0)) / w, 4), 'w': round(0.84 * (fx1 - fx0) / w, 4),
           'y': round((fy0 + 0.36 * (fy1 - fy0)) / h, 4), 'h': round(0.52 * (fy1 - fy0) / h, 4)}
    save(rest, 'buy_tag'); save(hov, 'buy_tag_lit')
    NUM['buy'] = {'size': [w, h], 'label': lab}


# ---------------------------------------------------------------- icons
ICON_NAMES = ['menu', 'close', 'info', 'paytable', 'auto', 'turbo', 'sound_on', 'sound_off', 'settings', 'plus',
              'minus', 'replay', 'exit', 'stop', 'infinity', 'play', 'music', 'divider']


def square(mark, size=256, fill=0.78):
    s = fill * size / max(mark.size)
    m = mark.resize((max(1, round(mark.width * s)), max(1, round(mark.height * s))), Image.LANCZOS)
    sq = Image.new('RGBA', (size, size)); sq.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
    return sq


def icons():
    ps = parts('ui-icons-b', dilate=10)
    assert len(ps) == len(ICON_NAMES), (len(ps), [p[0] for p in ps])
    got = {}
    for nm, (_, im) in zip(ICON_NAMES, ps):
        got[nm] = im
        if nm != 'divider':
            save(square(im), f'icon_{nm}')
    # turbo 2: two bolts, the second behind and offset (the bar shows it on the turbo-on face)
    b = got['turbo']
    two = Image.new('RGBA', (int(b.width * 1.75), b.height))
    two.alpha_composite(b, (int(b.width * 0.75), 0)); two.alpha_composite(b, (0, 0))
    save(square(two), 'icon_turbo2')
    save(got['divider'], 'divider')
    NUM['icons'] = ICON_NAMES + ['turbo2']


# ---------------------------------------------------------------- pop-up kit (menu / autoplay panels)
def popups():
    (_, frame), = parts('modal-frame-a')
    frame = fit_w(frame, 640)
    f = field_of(frame, 'navy')
    # the corner starbursts stand inside the slice
    sl = {k: max(f[k] + 6, 92) for k in 'lrtb'}
    save(frame, 'popup')
    NUM['popPanel'] = {'size': list(frame.size), 'slice': sl, 'field': f}
    ps = parts('option-controls-a', dilate=8)
    tiles = [p[1] for p in ps[:3]]          # rest, hover, selected
    t_rest, t_hov, t_sel = same_size(*tiles)
    t_rest, t_hov, t_sel = fit_w(t_rest, 240), fit_w(t_hov, 240), fit_w(t_sel, 240)
    f = field_of(t_rest, 'navy'); sl = slice_of(t_rest, f, 4)
    save(t_rest, 'tile'); save(t_hov, 'tile_hover'); save(t_sel, 'tile_sel')
    NUM['popTile'] = {'size': list(t_rest.size), 'slice': sl, 'field': f}
    rest = [p for p in ps[3:]]
    (_, tog_off), (_, tog_on) = rest[0], rest[1]
    tog_off, tog_on = same_size(tog_off, tog_on)
    save(fit_h(tog_off, 96), 'toggle_off'); save(fit_h(tog_on, 96), 'toggle_on')
    track, fill, knob = rest[2][1], rest[3][1], rest[4][1]
    save(fit_h(track, 40), 'slider_track'); save(fit_h(fill, 40), 'slider_fill'); save(knob.resize((72, 72), Image.LANCZOS), 'slider_knob')
    NUM['slider'] = {'track': list(fit_h(track, 40).size), 'fill': list(fit_h(fill, 40).size), 'knob': [72, 72]}
    ps = parts('panel-a', dilate=8)
    ps.sort(key=lambda t: (t[1].height < 300, t[0][1]))
    board = ps[0][1]; b_rest, b_hov = same_size(ps[1][1], ps[2][1])
    b_rest, b_hov = fit_w(b_rest, 320), fit_w(b_hov, 320)
    f = field_of(b_rest, 'coral'); sl = slice_of(b_rest, f, 4)
    save(b_rest, 'cta'); save(b_hov, 'cta_lit')
    NUM['popCta'] = {'size': list(b_rest.size), 'slice': sl, 'field': f}
    save(fit_w(board, 1024), 'board_panel')


STEPS = {'console': console, 'plates': plates, 'discs': discs, 'buy': buy, 'icons': icons, 'popups': popups}
# ---------------------------------------------------------------- turbo ON (12-13; was a code-filled dark circle)
def round_on():
    """Turbo ON: the round button's own painting with its navy enamel face sunk dark (the bolt then reads lit on it),
    and the same lifted a little for hover. Same pixels and size as round.png, so it swaps in where the disc is."""
    rnd = Image.open(OUT / 'round.png').convert('RGBA')
    save(lift(rnd, 'navy', 0.34), 'round_on'); save(lift(rnd, 'navy', 0.55), 'round_on_lit')


STEPS['round_on'] = round_on


if __name__ == '__main__':
    for n in sys.argv[1:] or list(STEPS):
        STEPS[n]()
    print(json.dumps(NUM, indent=1))
    # a subset run keeps the other steps' numbers (12-13)
    old = json.loads((OUT / 'kit_numbers.json').read_text()) if sys.argv[1:] and (OUT / 'kit_numbers.json').exists() else {}
    (OUT / 'kit_numbers.json').write_text(json.dumps({**old, **NUM}, indent=1) + '\n')
