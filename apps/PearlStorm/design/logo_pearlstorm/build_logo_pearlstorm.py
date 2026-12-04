"""Pearl Storm logo (Stake review 2026-11-18: the title "Dragon Tide" was flagged as
restricted / looking like an existing game; Stone picked the new name Pearl Storm).

Keeps the delivered Dragon Tide logo's dragon, crest waves, scrolls and bottom ribbon
exactly as painted, clears the baked-in "DRAGON TIDE" lettering (faces, gold bevel,
ink outline and the jade drop shadow), re-inks every edge the clearing cut, and sets
"PEARL STORM" in the same treatment: cream face, gold bevel heavier on the lower/right
side, warm dark ink outline, jade extrusion down-right with its own ink edge. The
first letter of each word is a drop cap, as the D and T were.

  /Applications/anaconda3/bin/python3 design/logo_pearlstorm/build_logo_pearlstorm.py [--font hoefler] [--install]

Writes logo_pearl_storm_2048.png (full size, beside this file) and a dark preview;
--install also writes the in-game sprite static/assets/sprites/dragonArt/logo.png the
same way design/art1109/build_final_art.py logo() did (crop, fit 1170x322 on a
1200x450 canvas at y=6, 256-colour octree palette).
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SRC = HERE / 'logo_dragon_tide_original.png'          # the 2048x768 delivery (art/gen-order-1109/logo.png)
OUT = HERE / 'logo_pearl_storm_2048.png'
PREVIEW = HERE / 'logo_pearl_storm_preview.png'
DST = APP / 'static/assets/sprites/dragonArt/logo.png'

FONTS = {
    'hoefler': ('/System/Library/Fonts/Supplemental/Hoefler Text.ttc', 'Black'),
    'iowan': ('/System/Library/Fonts/Supplemental/Iowan Old Style.ttc', 'Black'),
    'optima': ('/System/Library/Fonts/Optima.ttc', 'ExtraBlack'),
}

# the painting's own colours (k-means on the delivery)
CREAM = (252, 228, 190)
INK = (61, 41, 19)
JADE_DARK = (58, 87, 76)      # letter shadow
JADE = (81, 118, 104)         # wave / ribbon water
GOLD = (224, 173, 88)
GOLD_DEEP = (190, 138, 65)
CREAM_GOLD = (228, 193, 136)
BROWN = (121, 91, 51)
PALETTE = np.array([CREAM, INK, JADE_DARK, JADE, GOLD, GOLD_DEEP, CREAM_GOLD, BROWN])
L_CREAM, L_INK, L_SHADOW, L_JADE, L_GOLD, L_GOLDD, L_CREAMGOLD, L_BROWN = range(8)


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def shift(m, dx, dy):
    """m moved by (dx, dy); vacated pixels are False"""
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = m[ys, xs]
    return out


# ------------------------------------------------------------------ clear the old lettering
def clear_old_letters(src):
    rgb = src[..., :3].astype(np.int32)
    alpha = src[..., 3]
    h, w = alpha.shape
    lab = ((rgb[..., None, :] - PALETTE[None, None]) ** 2).sum(-1).argmin(-1)
    lab[alpha < 128] = -1
    Y = np.arange(h)[:, None] * np.ones((1, w), int)

    cream = np.isin(lab, [L_CREAM, L_CREAMGOLD]).astype(np.uint8)
    n, cc, st, cen = cv2.connectedComponentsWithStats(cream, 8)
    # the ten letter faces: big cream islands centred on the lettering band
    # (dragon parts sit above y 240, scrolls / rim / crests below y 425)
    faces_ids = [i for i in range(1, n) if st[i][4] > 5000 and 300 <= cen[i][1] <= 400]
    assert len(faces_ids) == 10, f'expected the 10 letters of DRAGON TIDE, found {len(faces_ids)}'
    keep_ids = [i for i in range(1, n) if st[i][4] > 400 and cen[i][1] > 425]   # scrolls, rim, crests
    faces = np.isin(cc, faces_ids)

    letterish = np.isin(lab, [L_CREAM, L_INK, L_SHADOW, L_GOLD, L_GOLDD, L_CREAMGOLD, L_BROWN])
    m = (cv2.dilate(faces.astype(np.uint8), disk(15)) > 0) & letterish
    # the jade drop shadows that touch a letter
    sh = (lab == L_SHADOW).astype(np.uint8)
    _, scc = cv2.connectedComponents(sh, connectivity=8)
    touch = np.unique(scc[(cv2.dilate(m.astype(np.uint8), disk(3)) > 0) & (sh > 0)])
    m |= np.isin(scc, touch[touch > 0])
    m = cv2.dilate(m.astype(np.uint8), disk(2)) > 0

    # never touch the bottom ribbon, its scrolls and crests, nor the D / E swash feet
    prot = cv2.dilate(np.isin(cc, keep_ids).astype(np.uint8), disk(13)) > 0
    prot |= (lab == L_JADE) & (Y >= 455)
    # the E's foot swash is the ribbon's cream top band on the right: keep it. The D's foot
    # swash only made sense under a D (kept, it left a cut sliver between P and E): clear it.
    swash = (np.isin(cc, [faces_ids[-1]]) & (Y >= 466)).astype(np.uint8)
    prot |= (cv2.dilate(swash, disk(13)) > 0) & (Y >= 458)
    hole = cv2.dilate((m & ~prot).astype(np.uint8), disk(1)) > 0

    out = src.copy()
    out[hole] = 0
    return out, hole


def reink_cut_edges(img, hole):
    """smooth every edge the clearing cut and give it the painting's ink line"""
    a = img[..., 3] >= 128                      # the painting's solid body (its faint haze stays as it was)
    near = cv2.dilate(hole.astype(np.uint8), disk(14)) > 0
    # open first (snaps off the slivers the old outlines left), then round the notches off
    opened = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, disk(5)) > 0
    smooth = cv2.GaussianBlur(np.where(near, opened, a).astype(np.float32), (0, 0), 6.0) > 0.5
    a2 = np.where(near, smooth, a)
    grown = a2 & ~a
    if grown.any():   # a few pixels filled while rounding off: take the neighbours' colour
        fill = cv2.inpaint(np.ascontiguousarray(img[..., :3]), grown.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)
        img[grown, :3] = fill[grown]
    edge_zone = cv2.dilate(hole.astype(np.uint8), disk(9)) > 0
    cut_edge = a2 & ~(cv2.erode(a2.astype(np.uint8), disk(5)) > 0) & edge_zone
    img[cut_edge, :3] = INK
    # only the cut zone gets new alpha, softened a touch (the painting's edges are antialiased)
    soft = np.clip(cv2.GaussianBlur(a2.astype(np.float32), (0, 0), 0.8) * 255, 0, 255)
    img[..., 3] = np.where(near, soft, img[..., 3]).astype(np.uint8)
    img[img[..., 3] == 0] = 0
    return img


def drop_specks(img, min_area=600):
    """remove the delivery's stray specks (build_final_art.py clean(min_comp=600) did the same)"""
    solid = (img[..., 3] > 24).astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(solid, 8)
    small = np.isin(cc, [i for i in range(1, n) if st[i][4] < min_area])
    faint = img[..., 3] <= 24
    img[small | faint] = 0
    return img


def bridge_left_swash(img, ss=4):
    """The old D's foot swash joined the left scroll to the gold rim; with it cleared the scroll
    stopped short of the rim under the P. Re-draw that stretch of rim: a tapered gold swash with
    the painting's ink edge from inside the scroll's tail to inside the rim, beneath both (they
    hide its ends) and beneath the letters (the P's shadow covers its top, as the old D did)."""
    h, w = img.shape[:2]
    p0, p1, p2 = np.array([132., 514.]), np.array([240., 513.]), np.array([362., 485.])   # both ends tucked inside the painting
    t = np.linspace(0, 1, 120)[:, None]
    pts = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    d = np.gradient(pts, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    half = 2.0 + 5.0 * t ** 0.8              # 2 px at the scroll tail -> 7 px where it meets the rim
    poly = np.concatenate([pts + nrm * half, (pts - nrm * half)[::-1]]) * ss
    gold = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(gold).polygon([tuple(q) for q in poly], fill=255)
    g = np.array(gold) > 127
    ink = cv2.dilate(g.astype(np.uint8), disk(4 * ss)) > 0
    lay = np.zeros((h * ss, w * ss, 4), np.float32)
    lay[ink] = (*INK, 255)
    lay[g] = (*GOLD, 255)
    hi = g & ~shift(g, 0, -3 * ss)            # a lighter top lip, as on the painted rim
    lay[hi] = (*CREAM_GOLD, 255)
    pre = lay.copy(); pre[..., :3] *= pre[..., 3:4] / 255
    sm = cv2.resize(pre, (w, h), interpolation=cv2.INTER_AREA)
    a = sm[..., 3:4] / 255
    rgb = np.where(a > 0, sm[..., :3] / np.maximum(a, 1e-6), 0)
    # the painting goes OVER the bridge: the scroll and the rim cover its two ends, no seam
    top = img.astype(np.float32)
    ta = top[..., 3:4] / 255
    out_a = ta + a * (1 - ta)
    out_rgb = (top[..., :3] * ta + rgb * a * (1 - ta)) / np.maximum(out_a, 1e-6)
    return np.concatenate([out_rgb, out_a * 255], -1).clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the new lettering
def find_face(path, style):
    for i in range(16):
        try:
            f = ImageFont.truetype(path, 100, index=i)
        except OSError:
            break
        if f.getname()[1] == style:
            return i
    raise SystemExit(f'{style} not found in {path}')


def glyph(font, ch, ss):
    """binary mask of one capital, tight to its ink; returns mask, left bearing offset"""
    l, t, r, b = font.getbbox(ch)
    im = Image.new('L', (r - l + 8 * ss, b - t + 8 * ss), 0)
    ImageDraw.Draw(im).text((-l + 4 * ss, -t + 4 * ss), ch, font=font, fill=255)
    arr = np.array(im)
    ys, xs = np.where(arr > 0)
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def letters_layer(size, text, font_path, font_index, ss=2):
    W, H = size[0] * ss, size[1] * ss
    cap_small, cap_big = 184, 252           # face heights at 2048 (old R/A/G/O/N ≈ 180, old D/T ≈ 255)
    base_small, base_big = 458, 482         # face bottoms (old letters sat ~455-470, D/T ran down to ~485)
    left, right = 150, 1900                 # first and last face edge (old D flag 112, old E body ~1900)

    def font_for(cap):
        probe = ImageFont.truetype(font_path, 400, index=font_index)
        hcap = probe.getbbox('H')[3] - probe.getbbox('H')[1]
        return ImageFont.truetype(font_path, round(400 * cap * ss / hcap), index=font_index)

    big, small = font_for(cap_big), font_for(cap_small)
    words = text.split(' ')
    glyphs = []   # (mask, is_big, word index)
    for wi, word in enumerate(words):
        for ci, ch in enumerate(word):
            g = glyph(big if ci == 0 else small, ch, ss)
            glyphs.append((g, ci == 0, wi))
    # spacing: tight like the delivery (strokes nearly touching), a word gap of ~0.42 small caps
    track, gap = 10 * ss, 78 * ss
    natural = sum(g.shape[1] for g, _, _ in glyphs) + track * (len(glyphs) - len(words)) + gap * (len(words) - 1)
    target = (right - left) * ss
    sx = target / natural                   # horizontal scale to fill the old lettering's width
    face = np.zeros((H, W), np.float32)
    x = left * ss
    prev_word = 0
    for g, is_big, wi in glyphs:
        if wi != prev_word:
            x += (gap - track) * sx
            prev_word = wi
        gw = max(1, round(g.shape[1] * sx))
        g2 = cv2.resize(g, (gw, g.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        bottom = (base_big if is_big else base_small) * ss
        y0 = round(bottom - g2.shape[0])
        x0 = round(x)
        face[y0:y0 + g2.shape[0], x0:x0 + gw] = np.maximum(face[y0:y0 + g2.shape[0], x0:x0 + gw], g2)
        x += gw + track * sx
    return face, sx


def paint_letters(base, face_f, ss=2):
    H, W = face_f.shape
    F = face_f > 0.5
    ink_w, ext, shadow_ink = 6 * ss, 13 * ss, 4 * ss
    O = cv2.dilate(F.astype(np.uint8), disk(ink_w)) > 0
    S = O.copy()
    for t in range(1, ext + 1):
        S |= shift(O, t, t)
    S_ink = cv2.dilate(S.astype(np.uint8), disk(shadow_ink)) > 0
    # gold bevel: the face's lower/right rim (heavy), left (light), top (hairline)
    core = F & shift(F, 0, -9 * ss) & shift(F, -6 * ss, 0) & shift(F, 3 * ss, 0) & shift(F, 0, 2 * ss) & shift(F, -4 * ss, -6 * ss)
    gold = F & ~core
    gold_deep = gold & ~(cv2.erode(F.astype(np.uint8), disk(2 * ss)) > 0)

    layer = np.zeros((H, W, 4), np.float32)

    def put(mask, colour, a=1.0):
        layer[mask, :3] = colour
        layer[mask, 3] = a

    put(S_ink, INK)
    put(S & ~O, JADE_DARK)
    put(O & ~F, INK)
    put(F, CREAM)
    put(gold, GOLD)
    put(gold_deep, GOLD_DEEP)
    # paper grain like the painted faces (± a few levels, soft)
    rng = np.random.default_rng(7)
    grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.4 * ss) * 9
    layer[F & ~gold, :3] += grain[F & ~gold, None]
    # antialias: the masks above are hard; supersampled, then box-down
    rgba = np.clip(layer, 0, 255)
    rgba[..., 3] *= 255
    premul = rgba.copy()
    premul[..., :3] *= rgba[..., 3:4] / 255
    small = cv2.resize(premul, (W // ss, H // ss), interpolation=cv2.INTER_AREA)
    a = small[..., 3:4]
    small[..., :3] = np.where(a > 0, small[..., :3] * 255 / np.maximum(a, 1e-6), 0)
    letters = Image.fromarray(np.clip(small, 0, 255).astype(np.uint8))
    out = Image.fromarray(base)
    out.alpha_composite(letters)
    return fill_ribbon_pockets(out)


def fill_ribbon_pockets(im, band=(430, 560)):
    """Clearing the old letters also took the ribbon's water wherever an old letter's shadow
    covered it, leaving closed pockets between the new letters' feet and the gold rim (a hollow
    ink loop under RM on the pale sky). Any transparent pocket in the ribbon band that the
    outside cannot reach is ribbon interior: give it the ribbon's jade."""
    arr = np.array(im)
    h, w = arr.shape[:2]
    clear = (arr[..., 3] < 128).astype(np.uint8)
    n, cc = cv2.connectedComponents(clear, connectivity=4)
    border = set(np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]])).tolist())
    y0, y1 = band
    pockets = np.zeros((h, w), bool)
    for i in range(1, n):
        if i in border:
            continue
        ys, xs = np.where(cc == i)
        if ys.min() >= y0 and ys.max() <= y1:
            pockets |= cc == i
    if pockets.any():
        grow = cv2.dilate(pockets.astype(np.uint8), disk(1)) > 0   # under the antialiased rim
        rng = np.random.default_rng(11)
        tex = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 2.0) * 6
        fill = grow & (arr[..., 3] < 250)
        a = arr[..., 3:4].astype(np.float32) / 255
        jade = np.clip(np.array(JADE, np.float32)[None, None] + tex[..., None], 0, 255)
        arr[..., :3] = np.where(fill[..., None], arr[..., :3] * a + jade * (1 - a), arr[..., :3]).astype(np.uint8)
        arr[fill, 3] = 255
        print(f'ribbon pockets filled: {int(pockets.sum())} px')
    return Image.fromarray(arr)


def install(full: Image.Image):
    l, t, r, b = full.getbbox()
    im = full.crop((max(0, l - 2), max(0, t - 2), min(full.width, r + 2), min(full.height, b + 2)))
    s = min(1170 / im.width, 322 / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    canvas = Image.new('RGBA', (1200, 450), (0, 0, 0, 0))
    canvas.paste(im, (round((1200 - im.width) / 2), 6))
    q = canvas.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    q.save(DST, optimize=True)
    print('installed', DST.relative_to(APP), canvas.size, f'{DST.stat().st_size // 1024} KB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', default='hoefler', choices=sorted(FONTS))
    ap.add_argument('--text', default='PEARL STORM')
    ap.add_argument('--install', action='store_true')
    args = ap.parse_args()

    src = np.array(Image.open(SRC).convert('RGBA'))
    cleared, hole = clear_old_letters(src)
    base = bridge_left_swash(drop_specks(reink_cut_edges(cleared, hole)))
    path, style = FONTS[args.font]
    face, sx = letters_layer(base.shape[1::-1], args.text, path, find_face(path, style))
    full = paint_letters(base, face)
    full.save(OUT, optimize=True)
    dark = Image.new('RGBA', full.size, (24, 30, 34, 255))
    dark.alpha_composite(full)
    dark.convert('RGB').save(PREVIEW)
    print('wrote', OUT.name, PREVIEW.name, f'horizontal scale {sx:.2f}')
    if args.install:
        install(full)


if __name__ == '__main__':
    main()
