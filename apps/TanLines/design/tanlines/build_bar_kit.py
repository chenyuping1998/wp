"""Tan Lines bet bar kit (12-17; the bar is Fishnet Fatale's painted-kit port of Sumo Monkey / Hairpin v14's arrangement).

    /Applications/anaconda3/bin/python3 design/tanlines/build_bar_kit.py

Sources (picks in new-games/tan-lines/art/2026-12-17-batch1/生圖單.md):
  · batch C, already exported to static/assets/sprites/tanLinesHud/: button_disc.png (round), spin_plate.png (Spin)
  · batch C2, keyed_C2/: c2-readout-plates-b (rest | lit), c2-option-controls-b (tiles rest/hover/selected, toggles,
    slider track/fill/knob), c2-cta-divider-a (START rest, rod, START lit), c2-ui-icons-a (17 icons)
Writes static/assets/sprites/tanLinesUi/bar_kit/*.png and kit_numbers.json (nine-slice margins, text fields, face
ratios), every number measured off the pictures.

Lit drawings: the readout plate, tiles and START were painted lit. The round button and Spin came without one:
lit = the same painting with its face lifted (same pixels, same size: the plate lights itself, never a white box);
turbo ON = the round button's face sunk dark.
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
K = Path('/Users/stone/stake-engine/new-games/tan-lines/art/2026-12-17-batch1/keyed_C2')
HUD = APP / 'static/assets/sprites/tanLinesHud'
OUT = APP / 'static/assets/sprites/tanLinesUi/bar_kit'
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
    """the painted field: navy #1d2b4a / slate #3a4d75 (plates, tiles, Spin centre), teal #2fb3a8 (round button,
    selected tile), coral #f0604d (START)"""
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
    """the painted corner, measured both ways: rows from the top and columns from the left until the silhouette is
    99.5 % of its full extent (Fishnet's 92 % rows-only read 8 px on this plate's 55 px corner, and a stretched plate
    came out chamfered)"""
    a = np.array(im)[..., 3] > 128
    out = 0
    for ext in (a.sum(1), a.sum(0)):
        first = np.where(ext > 0)[0][0]
        out = max(out, int(np.where(ext >= 0.995 * ext.max())[0][0] - first))
    return out


def slice_of(im, field, extra=4):
    r = corner_r(im)
    out = {k: int(max(field[k], r) + extra) for k in 'lrtb'}
    for a, b, n in (('l', 'r', im.width), ('t', 'b', im.height)):
        assert out[a] + out[b] < n, (out, im.size)
    return out


def save(im, name):
    im.save(OUT / f'{name}.png', optimize=True)


def lift(im, kind, k=1.42):
    """the lit drawing: the enamel face brightened (hue kept), the rim a touch brighter"""
    a = np.array(im).astype(np.float32)
    m = enamel(np.array(im), kind)
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)[..., None]
    face = np.clip(a[..., :3] * k, 0, 255)
    rest = np.clip(a[..., :3] * 1.06, 0, 255)
    a[..., :3] = face * m + rest * (1 - m)
    return Image.fromarray(a.astype(np.uint8))


def face_ratio(im, kind):
    a = np.array(im); h, w = a.shape[:2]
    f = enamel(a, kind)
    x0, x1 = longest(f[h // 2]); y0, y1 = longest(f[:, w // 2])
    return round(min(x1 - x0, y1 - y0) / w, 3)


# ---------------------------------------------------------------- readout plate (rest | lit)
def plates():
    (_, rest), (_, litp) = parts('c2-readout-plates-b')
    rest, litp = same_size(rest, litp)
    rest, litp = fit_h(rest, 240), fit_h(litp, 240)
    f = field_of(rest, 'navy'); sl = slice_of(rest, f)
    save(rest, 'readout_plate'); save(litp, 'readout_plate_lit')
    NUM['plate'] = {'size': list(rest.size), 'slice': sl, 'field': f}


# ---------------------------------------------------------------- Spin + round button
def discs():
    rnd = Image.open(HUD / 'button_disc.png').convert('RGBA')
    save(rnd, 'round'); save(lift(rnd, 'turq', 1.18), 'round_lit')
    # turbo ON: the same disc with its teal face sunk dark (the bolt then reads lit on it), and that lifted for hover
    save(lift(rnd, 'turq', 0.42), 'round_on'); save(lift(rnd, 'turq', 0.6), 'round_on_lit')
    sp = Image.open(HUD / 'spin_plate.png').convert('RGBA')
    save(sp, 'spin'); save(lift(sp, 'navy', 1.55), 'spin_lit')
    NUM['round'] = {'size': list(rnd.size), 'face': face_ratio(rnd, 'turq')}
    NUM['spin'] = {'size': list(sp.size), 'face': face_ratio(sp, 'navy')}


# ---------------------------------------------------------------- icons
ICON_NAMES = ['menu', 'close', 'info', 'paytable', 'auto', 'turbo', 'sound_on', 'sound_off', 'settings', 'plus',
              'minus', 'spin', 'exit', 'stop', 'infinity', 'play', 'music']


def square(mark, size=256, fill=0.78):
    s = fill * size / max(mark.size)
    m = mark.resize((max(1, round(mark.width * s)), max(1, round(mark.height * s))), Image.LANCZOS)
    sq = Image.new('RGBA', (size, size)); sq.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
    return sq


def icons():
    ps = parts('c2-ui-icons-a', dilate=12)
    assert len(ps) == len(ICON_NAMES), (len(ps), [p[0] for p in ps])
    got = {}
    for nm, (_, im) in zip(ICON_NAMES, ps):
        got[nm] = im
        save(square(im), f'icon_{nm}')
    # replay: the same circular arrows as Spin
    save(square(got['spin']), 'icon_replay')
    # turbo 2: two bolts, the second behind and offset (the bar shows it on the turbo-on face)
    b = got['turbo']
    two = Image.new('RGBA', (int(b.width * 1.75), b.height))
    two.alpha_composite(b, (int(b.width * 0.75), 0)); two.alpha_composite(b, (0, 0))
    save(square(two), 'icon_turbo2')
    NUM['icons'] = ICON_NAMES + ['replay', 'turbo2']


# ---------------------------------------------------------------- pop-up kit (menu / autoplay panels)
def popups():
    ps = parts('c2-option-controls-b', dilate=8)
    assert len(ps) == 8, len(ps)
    t_rest, t_hov, t_sel = same_size(*[p[1] for p in ps[:3]])
    t_rest, t_hov, t_sel = fit_w(t_rest, 240), fit_w(t_hov, 240), fit_w(t_sel, 240)
    f = field_of(t_rest, 'navy'); sl = slice_of(t_rest, f, 4)
    save(t_rest, 'tile'); save(t_hov, 'tile_hover'); save(t_sel, 'tile_sel')
    NUM['popTile'] = {'size': list(t_rest.size), 'slice': sl, 'field': f}
    tog_off, tog_on = same_size(ps[3][1], ps[4][1])
    save(fit_h(tog_off, 96), 'toggle_off'); save(fit_h(tog_on, 96), 'toggle_on')
    NUM['toggle'] = list(fit_h(tog_off, 96).size)
    track, fill, knob = ps[5][1], ps[6][1], ps[7][1]
    save(fit_h(track, 40), 'slider_track'); save(fit_h(fill, 40), 'slider_fill')
    save(knob.resize((72, 72), Image.LANCZOS), 'slider_knob')
    NUM['slider'] = {'track': list(fit_h(track, 40).size), 'fill': list(fit_h(fill, 40).size), 'knob': [72, 72]}
    ps = parts('c2-cta-divider-a', dilate=8)
    assert len(ps) == 3, len(ps)
    b_rest, rod, b_lit = ps[0][1], ps[1][1], ps[2][1]
    b_rest, b_lit = same_size(b_rest, b_lit)
    b_rest, b_lit = fit_w(b_rest, 320), fit_w(b_lit, 320)
    f = field_of(b_rest, 'coral'); sl = slice_of(b_rest, f, 4)
    save(b_rest, 'cta'); save(b_lit, 'cta_lit')
    NUM['popCta'] = {'size': list(b_rest.size), 'slice': sl, 'field': f}
    rod = fit_w(rod, 421)
    save(rod, 'divider'); NUM['divider'] = list(rod.size)


STEPS = {'plates': plates, 'discs': discs, 'icons': icons, 'popups': popups}

if __name__ == '__main__':
    for n in sys.argv[1:] or list(STEPS):
        STEPS[n]()
    print(json.dumps(NUM, indent=1))
    old = json.loads((OUT / 'kit_numbers.json').read_text()) if sys.argv[1:] and (OUT / 'kit_numbers.json').exists() else {}
    (OUT / 'kit_numbers.json').write_text(json.dumps({**old, **NUM}, indent=1) + '\n')
