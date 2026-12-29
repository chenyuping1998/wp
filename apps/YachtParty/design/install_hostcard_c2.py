"""Install Starboard Sweetheart art batch C2 (2026-12-08): the host's emblem on his business card ypFlyHostCard.

    /Applications/anaconda3/bin/python3 -I design/install_hostcard_c2.py

The installed card was blank (sand paper, gold edge, navy contour), which read as unfinished on the reel-in hook
and in the thrown-card flight. Codex painted only the emblem (Panama hat over wayfarer sunglasses, coral band) and
two loose rule strokes on magenta (new-games/yacht-party/art/2026-12-08-batch-c2-hostcard/, keyed by
tools/key_batch.py); this script lays them onto the ORIGINAL blank card read from that folder's backup/ (never from
the installed file, so a re-run does not stamp twice). Nothing is redrawn: the parts are cut from the sheet and
scaled. Paint goes only inside the card's sand field; the card's alpha channel is copied through, except that 5
detached single pixels (alpha 1-6) left by the 12-04 key are dropped (outline xor 0.013%), so the outline, size and
canvas position are the same and no frontend coordinate changes.

Layout 'none' (the default; the emblem alone, 196 px wide, centred) was picked over 'under' (strokes below: they
read as a mouth) and 'side' (strokes to the right: the emblem too small at 30 px); review/layouts.png.
HOSTCARD_LAYOUT / HOSTCARD_PICK / HOSTCARD_OUT render previews without touching the game.

Run order: design/install_symbols_a.py copies every yp*.png from the 12-04 symbols A output, including the blank
ypFlyHostCard.png; if it is ever re-run, run this script after it.

Writes static/assets/yacht/ypFlyHostCard.png and design/art_batch_c2_hostcard_1208.json.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

APP = Path(__file__).resolve().parents[1]
ART = Path('/Users/stone/stake-engine/new-games/yacht-party/art/2026-12-08-batch-c2-hostcard')
BASE = ART / 'backup/ypFlyHostCard.png'
OUT = Path(os.environ.get('HOSTCARD_OUT', APP / 'static/assets/yacht/ypFlyHostCard.png'))  # preview override

PICK = os.environ.get('HOSTCARD_PICK', 'host-emblem-b')  # 收圖紀錄.md
# layout on the 256 canvas (card 5..250 x 51..204, sand field about 15..241 x 61..194)
LAYOUT = os.environ.get('HOSTCARD_LAYOUT', 'none')  # under | none | side (review/layouts.png compares them)
EMBLEM_W = {'under': 164, 'none': 196, 'side': 112}[LAYOUT]  # hat + glasses width in canvas px
EMBLEM_TOP = 66
LINES = LAYOUT != 'none'  # the two rule strokes (under the emblem, or right of it)
LINE_GAP = 6            # emblem bottom -> first stroke
LINE_STEP = 9           # first stroke top -> second stroke top
LINE_SCALE = 0.82       # strokes relative to the emblem's scale (thinner, quieter)


def parts(rgba: np.ndarray):
    al = rgba[..., 3] > 128
    lab, n = ndimage.label(ndimage.binary_closing(al, iterations=2))
    sizes = ndimage.sum(al, lab, range(1, n + 1))
    objs = [(sl, i + 1) for i, sl in enumerate(ndimage.find_objects(lab)) if sizes[i] >= 400]
    objs.sort(key=lambda o: o[0][0].start)
    return lab, objs


def cut(rgba: np.ndarray, lab: np.ndarray, ids: list[int]) -> Image.Image:
    """the named parts only (everything else cleared), cropped to their union box"""
    keep = np.isin(lab, ids)
    keep = ndimage.binary_dilation(keep, iterations=3)  # keep the anti-aliased rim
    img = rgba.copy()
    img[~keep] = 0
    ys, xs = np.where(img[..., 3] > 0)
    return Image.fromarray(img[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def scaled(im: Image.Image, s: float) -> Image.Image:
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def main() -> None:
    base = np.asarray(Image.open(BASE).convert('RGBA'))
    sheet = np.asarray(Image.open(ART / f'keyed/{PICK}.png').convert('RGBA'))
    lab, objs = parts(sheet)
    assert len(objs) == 4, f'expected hat, glasses, two strokes; got {len(objs)} parts'
    (hat, ih), (gls, ig), (l1, i1), (l2, i2) = objs
    emblem = cut(sheet, lab, [ih, ig])
    s = EMBLEM_W / emblem.width
    layer = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    em = scaled(emblem, s)
    ex = round(128 - em.width / 2)
    top = EMBLEM_TOP if LAYOUT == 'under' else round(128 - em.height / 2)
    if LAYOUT == 'side':
        ex = 22
    layer.alpha_composite(em, (ex, top))
    y = top + em.height + LINE_GAP
    if LAYOUT == 'side':
        ls = 100 / cut(sheet, lab, [i1]).width
        y = 120
        for pid in (i1, i2):
            ln = scaled(cut(sheet, lab, [pid]), ls)
            layer.alpha_composite(ln, (ex + em.width + 10, y))
            y += 12
    elif LINES:
        for pid in (i1, i2):
            ln = scaled(cut(sheet, lab, [pid]), s * LINE_SCALE)
            layer.alpha_composite(ln, (round(128 - ln.width / 2), y))
            y += LINE_STEP
    lay = np.asarray(layer).astype(np.float32) / 255
    # paint only inside the sand field: card fully opaque and at least 12 px from the card's outer edge
    field = ndimage.distance_transform_edt(base[..., 3] == 255) >= 12
    a = lay[..., 3] * field
    out = base.astype(np.float32).copy()
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + lay[..., :3] * 255 * a[..., None]
    out[..., 3] = base[..., 3]
    # the 12-04 card's outer rim carries leftovers of its own magenta key: 21 faint pixels (alpha 1-29) still
    # magenta-coloured, and 5 detached single pixels (alpha 1-6) off the corners. Despill the first to the nearest
    # opaque pixel's colour (alpha kept), drop the second (5 px of alpha; nothing visible changes).
    c = out[..., :3]
    mag = ((np.minimum(c[..., 0], c[..., 2]) - c[..., 1] > 60) & (np.abs(c[..., 0] - c[..., 2]) < 60)
           & (base[..., 3] > 0) & (base[..., 3] < 255))
    _, (iy, ix) = ndimage.distance_transform_edt(base[..., 3] < 255, return_indices=True)
    out[..., :3][mag] = out[..., :3][iy[mag], ix[mag]]
    lab, n = ndimage.label(base[..., 3] > 0)
    sizes = ndimage.sum(base[..., 3] > 0, lab, range(1, n + 1))
    specks = np.isin(lab, [i + 1 for i, sz in enumerate(sizes) if sz <= 4])
    out[specks] = 0
    res = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    clipped = float((lay[..., 3] * (~field)).sum())
    Image.fromarray(res).save(OUT, optimize=True)
    rec = {'source': str(ART / f'keyed/{PICK}.png'), 'base': str(BASE),
           'base_sha256': hashlib.sha256(BASE.read_bytes()).hexdigest(),
           'out': str(OUT), 'sha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
           'layout': LAYOUT, 'emblem_box': [ex, top, em.width, em.height], 'scale': round(s, 4), 'lines': LINES,
           
           'alpha_identical': bool((res[..., 3] == base[..., 3]).all()), 'magenta_despilled_px': int(mag.sum()), 'specks_dropped_px': int(specks.sum()),
           'paint_clipped_outside_field': round(clipped, 2)}
    if 'HOSTCARD_OUT' in os.environ:
        return
    (APP / 'design/art_batch_c2_hostcard_1208.json').write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec, indent=1))


if __name__ == '__main__':
    main()
