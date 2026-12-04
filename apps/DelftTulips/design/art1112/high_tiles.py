"""
High-symbol tiles with their own colour (Stone 2026-11-17: 「不同大圖騰之間辨識度不足，小圖騰可以辨識度低，
但大圖騰要有辨識度」). The four highs used to share one carved frame AND one dark plate, so at cell size
they read as four dark squares; H1 (jade mask) and H2 (serpent) are both green on top of that.

Same layers as build_final_art.symbols() (keyed frame + keyed object), but each tile gets its own plate
colour (a soft radial light behind the object), and with --inlay the frame's turquoise inlay takes the
tile's colour too.

  python3 design/art1112/high_tiles.py --out <dir> [--inlay]      prototypes
  python3 design/art1112/high_tiles.py --final [--inlay]          writes static/assets/sprites/dragonSymbols/h1-h4.png
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_final_art as bfa  # noqa: E402

# plate light (centre, edge) and inlay hue per tier: hot to cool down the paytable, each far from its object
TIERS = {
    'h1': {'centre': (156, 34, 38), 'edge': (58, 10, 14), 'inlay': (214, 74, 64)},      # jade mask on cochineal red
    'h2': {'centre': (104, 56, 158), 'edge': (36, 16, 62), 'inlay': (150, 104, 214)},   # green serpent on purple
    'h3': {'centre': (38, 86, 168), 'edge': (10, 28, 68), 'inlay': (92, 150, 226)},     # gold jaguar on lapis blue
    'h4': {'centre': (184, 118, 32), 'edge': (74, 42, 8), 'inlay': (232, 170, 70)},     # black mirror on amber
}


def plate(size, box, centre, edge, radius=18):
    w, h = size
    l, t, r, b = box
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (l + r) / 2, (t + b) / 2
    d = np.sqrt(((xx - cx) / ((r - l) / 2)) ** 2 + ((yy - cy) / ((b - t) / 2)) ** 2)
    k = np.clip(d / 1.25, 0, 1) ** 1.4
    rgb = np.array(centre, np.float32) * (1 - k[..., None]) + np.array(edge, np.float32) * k[..., None]
    mask = Image.new('L', size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([l, t, r, b], radius=radius, fill=255)
    out = np.dstack([rgb, np.array(mask, np.float32)]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out)


def recolour_inlay(frame: Image.Image, colour) -> Image.Image:
    """The frame's turquoise tiles take `colour`, keeping their painted light and dark."""
    arr = np.array(frame)
    hsv = cv2.cvtColor(np.ascontiguousarray(arr[..., :3]), cv2.COLOR_RGB2HSV).astype(np.float32)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    # turquoise / teal: OpenCV hue 70-110 (140-220 deg), saturated
    w = np.clip((sat - 30) / 30, 0, 1) * np.clip(1 - np.abs(hue - 90) / 28, 0, 1) * (arr[..., 3] > 0)
    w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 0.7)
    th, ts, tv = cv2.cvtColor(np.uint8([[colour]]), cv2.COLOR_RGB2HSV)[0, 0].astype(np.float32)
    turq = w > 0.6
    ms, mv = (sat[turq].mean(), val[turq].mean()) if turq.any() else (1, 1)
    new = np.dstack([np.full_like(hue, th), (sat * ts / ms).clip(0, 255), (val * tv / mv).clip(0, 255)]).astype(np.uint8)
    rgb = cv2.cvtColor(new, cv2.COLOR_HSV2RGB).astype(np.float32)
    out = arr.astype(np.float32)
    out[..., :3] = out[..., :3] * (1 - w[..., None]) + rgb * w[..., None]
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def tiles(inlay: bool):
    frame, _ = bfa.crop_pad(bfa.clean(bfa.keyed('frame-high'), min_comp=400), pad=0)
    l, t, r, b = bfa.hole_edges(frame)
    objects = {'h1': Image.open(bfa.STYLE / 'h1.png').convert('RGBA'), 'h2': bfa.keyed('h2-serpent'),
               'h3': bfa.keyed('h3-jaguar'), 'h4': bfa.keyed('h4-mirror')}
    side = 452
    fs = side / max(frame.size)
    fr = bfa.scaled(frame, fs)
    hole = ((r - l) * fs, (b - t) * fs)
    out = {}
    for name, obj in objects.items():
        tier = TIERS[name]
        obj, _ = bfa.crop_pad(bfa.clean(obj, min_comp=400), pad=0)
        k = min(hole[0] * 0.86 / obj.width, hole[1] * 0.86 / obj.height)
        o = bfa.scaled(obj, k)
        tile = Image.new('RGBA', (512, 462), (0, 0, 0, 0))
        fx, fy = (512 - fr.width) / 2, (462 - fr.height) / 2
        box = (fx + l * fs - 2, fy + t * fs - 2, fx + r * fs + 2, fy + b * fs + 2)
        tile.alpha_composite(plate((512, 462), box, tier['centre'], tier['edge']))
        # a soft dark ring under the object so its edge stays crisp on the brighter plate
        shadow = Image.new('RGBA', (512, 462), (0, 0, 0, 0))
        sh = Image.new('RGBA', o.size, (0, 0, 0, 0))
        sh.putalpha(o.getchannel('A').point(lambda v: int(v * 0.55)))
        ox, oy = round(256 - o.width / 2), round(fy + (t + b) / 2 * fs - o.height / 2)
        shadow.alpha_composite(sh, (ox, oy + 5))
        tile.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(7)))
        tile.alpha_composite(recolour_inlay(fr, tier['inlay']) if inlay else fr, (round(fx), round(fy)))
        tile.alpha_composite(o, (ox, oy))
        out[name] = tile
    return out


if __name__ == '__main__':
    inlay = '--inlay' in sys.argv
    made = tiles(inlay)
    if '--final' in sys.argv:
        for name, im in made.items():
            bfa.save(im, bfa.SYM / f'{name}.png')
            print('wrote', bfa.SYM / f'{name}.png')
    else:
        out = Path(sys.argv[sys.argv.index('--out') + 1])
        out.mkdir(parents=True, exist_ok=True)
        for name, im in made.items():
            im.save(out / f'{name}.png')
        print('prototypes in', out)
