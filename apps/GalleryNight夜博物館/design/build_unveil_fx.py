"""The WILD conversion's light and gold leaf (2026-12-25, user: strengthen the conversion with the effects library).

Built from Effekseer's CC0 sample textures (wp/library/Effekseer/Release/Sample, see design/CREDITS_EFFEKSEER.md), which are
soft photographic light; Gallery Night is drawn in flat tones with an edge, so everything here is cut into three tones
(cream / gold / amber) with a clean, anti-aliased step between them.

  light_shafts.webp  4 shafts, 64 x 256, side by side: light breaking out from behind a card, one sprite a shaft. Pierre01
                     Burst_1 and Burst_2.
  gn_caustic.webp    2 pictures, 256 px: what a turning sheet of gold (or the lamp's glass) throws on the wall. Pierre02 Line3, Line4 and Line5.
  gn_beam.webp       128 x 512, repeats along its length: the light inside the lamp's beam. NextSoft LazerMain01 + Pierre02 Line4.
  gold_curls.webp    16 pictures, 64 px, 4 columns: curls of gold leaf. Pierre02 Feather, quills taken off, lit from above.

  python design/build_unveil_fx.py [--preview DIR]     (DIR: contact sheets on the board's dark ground; default none)
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

APP = Path(__file__).resolve().parents[1]
LIB = APP.parents[1] / 'library' / 'Effekseer' / 'Release' / 'Sample'
OUT = APP / 'static' / 'assets' / 'sprites' / 'wildAlchemyFx'
SS = 2  # drawn this much larger, then reduced

CREAM, GOLD, AMBER = (np.array(c) / 255 for c in ((255, 250, 226), (255, 222, 112), (244, 160, 36)))


def light(path):
    """how bright a sample texture is: luminance x alpha (some keep the picture in one, some in the other)"""
    a = np.asarray(Image.open(LIB / path).convert('RGBA')).astype(np.float32) / 255
    return a[..., :3].max(-1) * a[..., 3]


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def toned(v, steps, soft, weights=(0.34, 0.74, 1.0)):
    """light level -> three flat tones, drawn additively; steps: where amber, gold and cream begin; premultiplied rgb + alpha"""
    amber, gold, cream = (smooth(v, s - soft, s + soft) for s in steps)
    wa, wg, wc = weights
    rgb = AMBER * ((amber - gold) * wa)[..., None] + GOLD * ((gold - cream) * wg)[..., None] + CREAM * (cream * wc)[..., None]
    return np.dstack([rgb, (amber - gold) * wa + (gold - cream) * wg + cream * wc])


def reduce(pm):
    h, w = pm.shape[:2]
    return pm.reshape(h // SS, SS, w // SS, SS, 4).mean((1, 3))


def image(pm):
    a = pm[..., 3:4]
    rgb = np.where(a > 1e-4, pm[..., :3] / np.maximum(a, 1e-4), 1)
    return Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def atlas(frames, cols):
    w, h = frames[0].size
    sheet = Image.new('RGBA', (cols * w, -(-len(frames) // cols) * h))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * w, (i // cols) * h))
    return sheet


# ── light from behind the card ─────────────────────────────────────────────────────────────────────────────────
def fan(path, cx, cy, rho0, rho1, spread):
    """a sample's fan of light unrolled: rows = distance out from its foot (0..1), columns = angle across the fan (0..1)"""
    src = light(path)
    n = src.shape[0]
    t = (np.linspace(0, 1, 720) - 0.5) * spread
    d = np.linspace(0, 1, 256)[:, None]
    rho = (rho0 + (rho1 - rho0) * d) * n
    p = nd.map_coordinates(src, [cy * n - np.cos(t) * rho, cx * n + np.sin(t) * rho], order=1)
    return p / np.percentile(p, 99.5)


def shafts():
    """four single shafts, foot at the bottom: straight clean sides, brightest at the foot, the sample's own streaks inside"""
    w, h = 64 * SS, 256 * SS
    y, x = (np.mgrid[0:h, 0:w] + 0.5) / [[[h]], [[w]]]
    up = 1 - y
    big = fan('01_Pierre01/Texture/Burst_1.png', 0.505, 0.83, 0.1, 0.86, np.pi * 1.1)
    fine = fan('01_Pierre01/Texture/Burst_2.png', 0.5, 1.06, 0.2, 1.0, np.pi * 0.7)
    out = []
    # (columns of the big fan, of the fine fan, width at the foot, at the far end, how it leans)
    for (b0, b1), (f0, f1), foot, tip, lean in (
        ((214, 312), (318, 408), 0.2, 0.86, 0.0), ((312, 404), (408, 318), 0.16, 0.6, 0.05),
        ((404, 498), (268, 330), 0.2, 0.74, -0.04), ((360, 312), (330, 372), 0.12, 0.42, 0.0)):
        half = (foot + (tip - foot) * up) / 2
        side = (x - 0.5 - lean * up) / half  # -1 .. 1 across the shaft
        streak = nd.map_coordinates(fine, [np.clip(0.3 + 0.62 * up, 0, 1) * 255, f0 + (f1 - f0) * (side + 1) / 2], order=1)
        broad = nd.map_coordinates(big, [np.clip(0.1 + 0.55 * up, 0, 1) * 255, b0 + (b1 - b0) * (side + 1) / 2], order=1)
        v = 0.42 + 0.4 * broad / broad.max() + 0.5 * streak / streak.max()
        v = 0.42 + 0.26 * smooth(v, 0.7, 0.78) + 0.32 * smooth(v, 0.98, 1.06)  # three flat tones side by side
        v = v * (1 - smooth(np.abs(side), 0.9, 1.0)) * (1 - up) ** 1.25 * smooth(up, -0.02, 0.015)
        warm = GOLD * (1 - smooth(v, 0.5, 0.8))[..., None] + CREAM * smooth(v, 0.5, 0.8)[..., None]
        out.append(image(reduce(np.dstack([warm * v[..., None], v]))))
    return out


# ── thrown light ───────────────────────────────────────────────────────────────────────────────────────────────
def caustics():
    n = 256 * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r = np.hypot(x, y)

    def fold(stem, turn, zoom, dx, dy, bend, flip=1):
        """a sheet of folds turned, bent and laid over the picture: (all of its light, only its bright creases)"""
        c, s = np.cos(turn), np.sin(turn)
        u, w = (c * x - s * y) * flip + dx, s * x + c * y + dy
        q = nd.map_coordinates(light(f'01_Pierre02/Texture/{stem}.png'),
                               [(w * zoom + 0.5) * 511, ((u + bend * np.sin(2 * w)) * zoom + 0.5) * 511], order=1)
        crease = np.clip(q - nd.gaussian_filter(q, 8 * SS), 0, None)
        return q / q.max(), np.clip(crease / np.percentile(crease, 99.3), 0, 1.1)

    out = []
    for lay in ((('Line4', 0.25, 0.44, -0.18, 0, 0.12), ('Line3', 1.75, 0.42, 0.15, 0.1, 0.14)),
                (('Line5', -0.3, 0.42, 0, 0, 0.16), ('Line4', 2.2, 0.42, -0.1, 0, 0.12, -1))):
        body, crease = (np.maximum(*k) for k in zip(*(fold(*f) for f in lay)))
        v = (0.95 * crease ** 1.1 + 0.2 * body) * (1 - smooth(r, 0.45, 1.0))
        out.append(image(reduce(toned(v, (0.17, 0.40, 0.72), 0.05, (0.2, 0.55, 0.95)))))
    return out


# ── the light inside the beam ──────────────────────────────────────────────────────────────────────────────────
def beam():
    w, h = 128 * SS, 512 * SS
    y, x = (np.mgrid[0:h, 0:w] + 0.5) / [[[h]], [[w]]]
    folds = light('01_Pierre02/Texture/Line4.png')
    lines = light('01_NextSoft01/Texture/LazerMain01.png')
    there = 0.5 - 0.44 * np.cos(2 * np.pi * y)  # there and back again, so that it repeats

    def layer(x0, zoom, flip):
        q = nd.map_coordinates(folds, [(there if not flip else 1 - there) * 511, (x0 + zoom * x) * 511], order=1)
        return np.clip(q - nd.gaussian_filter(q, (0, 9 * SS)), 0, None)

    crease = layer(0.0, 0.62, False) + 0.8 * layer(0.62, -0.6, True)
    crease = crease / np.percentile(crease, 99)
    stripe = nd.map_coordinates(lines, [y * 255, np.clip(18 + 28 * (x + 0.02 * np.sin(2 * np.pi * y)), 0, 63)], order=1, mode='wrap')
    stripe = stripe / stripe.max()
    side = 1 - np.abs(2 * x - 1)
    v = (0.18 + 0.2 * stripe + 0.8 * np.clip(crease, 0, 1)) * smooth(side, 0.0, 0.6)
    return image(reduce(toned(np.clip(v, 0, 1), (0.13, 0.42, 0.76), 0.06, (0.22, 0.5, 0.9))))


# ── curls of leaf ──────────────────────────────────────────────────────────────────────────────────────────────
def curls():
    src = np.asarray(Image.open(LIB / '01_Pierre02/Texture/Feather.png').convert('RGBA')).astype(np.float32) / 255
    a = src[..., 3]
    HI, MID, LOW, INK = (np.array(c) / 255 for c in ((255, 249, 214), (255, 212, 84), (226, 152, 34), (120, 66, 14)))
    out = []
    for i in range(16):
        q = a[(i // 4) * 128:(i // 4 + 1) * 128, (i % 4) * 128:(i % 4 + 1) * 128] > 0.5
        # the quill and the loose barbs go: only the curved sheet is left
        body = nd.binary_opening(q, nd.generate_binary_structure(2, 1), iterations=4)
        lab, k = nd.label(body)
        if k > 1:
            body = lab == 1 + np.argmax(nd.sum(body, lab, range(1, k + 1)))
        big = np.asarray(Image.fromarray((body * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)).astype(np.float32) / 255
        # the barbs along its edge are smoothed off: a clean sheet
        big = smooth(nd.gaussian_filter(big, 15), 0.4, 0.5)
        # centred and grown to the cell
        ys, xs = np.nonzero(big > 0.5)
        cy, cx, size = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, max(np.ptp(ys), np.ptp(xs)) + 1
        n = 64 * 6
        yy, xx = np.mgrid[0:n, 0:n]
        k = size / (n * 0.86)
        m = nd.map_coordinates(big, [cy + (yy - n / 2) * k, cx + (xx - n / 2) * k], order=1)
        # a bent sheet, lit from above: bright on its upper side, its own colour, dark where it turns under
        depth = nd.distance_transform_edt(m > 0.5)
        dome = np.sqrt(np.clip(depth / max(1, depth.max()), 0, 1))
        gy, gx = np.gradient(nd.gaussian_filter(dome, 5))
        shade = np.clip(0.5 - (gy * 0.86 + gx * 0.5) * 16, 0, 1)
        t = smooth(shade, 0.54, 0.62)[..., None]
        d = smooth(1 - shade, 0.7, 0.78)[..., None]
        rgb = MID * (1 - t) + HI * t
        rgb = rgb * (1 - d) + LOW * d
        rim = smooth(nd.gaussian_filter((nd.binary_dilation(m > 0.5, iterations=7)).astype(np.float32), 2), 0.35, 0.65)
        pm = np.dstack([INK * rim[..., None] * 0.9, rim * 0.9]) * (1 - m[..., None]) + np.dstack([rgb * m[..., None], m])
        out.append(image(pm.reshape(64, 6, 64, 6, 4).mean((1, 3))))
    return out


def preview(folder, sheets):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for stem, im in sheets.items():
        a = np.asarray(im).astype(np.float32) / 255
        ground = np.array((38, 30, 28)) / 255
        flat = ground * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:] if stem == 'gold_curls' else ground + a[..., :3] * a[..., 3:]
        Image.fromarray((np.clip(flat, 0, 1) * 255).astype(np.uint8)).save(folder / f'{stem}.png')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview')
    ap.add_argument('--dry', action='store_true', help='previews only, nothing written to the game')
    args = ap.parse_args()
    sheets = {'light_shafts': atlas(shafts(), 4), 'gn_caustic': atlas(caustics(), 2), 'gn_beam': beam(), 'gold_curls': atlas(curls(), 4)}
    if args.preview:
        preview(args.preview, sheets)
    for stem, im in sheets.items():
        if not args.dry:
            im.save(OUT / f'{stem}.webp', quality=90, method=6)
        print(stem, im.size, '' if args.dry else f'{(OUT / f"{stem}.webp").stat().st_size / 1024:.0f} KB')
