"""The saloon's pictures for the game, from the Blender layers of saloon_front.py.
usage: python design/scarlet/build_saloon.py <folder with wall/porch/inside/leaf.png>
  scene/saloon_{sky,wall,porch,inside,leaf}.webp   the opening (SaloonEntry.svelte)
  scene/door_{l,r}.webp, door_room.webp            the same doors and room, fitted to the doorway of bg_main (WestScene.svelte)
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

from common import save, src

D = sys.argv[1]
get = lambda n: Image.open(f"{D}/{n}.png").convert("RGBA")  # noqa: E731


def punch(im):
    """the renders a little deeper in the shadows, as the painted street is"""
    a = np.asarray(im).astype(float)
    a[..., :3] = np.clip(((a[..., :3] / 255 - .5) * 1.16 + .47) * (1.03, .99, .9), 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8))


sky = src("C-bg-main").convert("RGB")
k = sky.width / 1672
sky = sky.crop([round(v * k) for v in (660, 0, 1290, 400)]).resize((1120, 711), Image.LANCZOS)


def boards(im, cx, eye, y0, more, half=None):
    """floor boards carried on toward us from row y0: they run out from the point straight ahead (cx) at eye level (eye)"""
    a = np.asarray(im).astype(float)
    a = np.vstack([a[:y0], np.zeros((more, a.shape[1], 4))]) if y0 + more > a.shape[0] else a
    grid = np.arange(a.shape[1])
    row = a[y0 - 7:y0 - 1].mean(0)
    grain = np.cumsum(np.random.default_rng(3).normal(0, 1.6, len(grid)))
    row[:, :3] += (grain - np.convolve(np.pad(grain, 15, "edge"), np.ones(31) / 31, "valid"))[:, None]
    for y in range(y0, y0 + more):
        xs = cx + (grid - cx) * (y0 - 4 - eye) / (y - eye)
        new = np.stack([np.interp(xs, grid, row[:, c]) for c in range(4)], 1)
        new[:, 3] = 255 * ((np.abs(grid - cx) < half) if half else 1)
        a[y] = new
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


save(sky, "scene/saloon_sky.webp", 90)
# the deck goes on to where the porch, which grows faster as we walk up, leaves it
save(boards(punch(get("wall")), 1120, 980, 1191, 260, 872), "scene/saloon_wall.webp", 92)
save(punch(get("porch")), "scene/saloon_porch.webp", 92)
room = get("inside")
W, H = room.size
room = room.crop((round(W * .28), round(H * .42), round(W * .72), round(H * .79)))     # what the doorway can show, all the way in
save(boards(room, room.width / 2, 363, room.height, 220), "scene/saloon_inside.webp", 92)
print("inside crop", W, H, room.size)
leaf = punch(get("leaf"))
save(leaf, "scene/saloon_leaf.webp", 92)

# ---- the doorway of the street picture: corners of its opening, in the picture's own pixels (1672 x 941)
L, R = 230.5, 369.5
top = lambda x: 497 + (x - L) * .055     # where the doors' high ends stand  # noqa: E731
foot = lambda x: 706 - (x - L) * .062    # noqa: E731
S = 4


def coeffs(dst, frm):
    A, b = [], []
    for (x, y), (u, v) in zip(dst, frm):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(b, float))


def fit(im, x0, x1):
    """the whole picture im into the strip x0..x1 of the doorway, S times as large"""
    y0 = min(top(x0), top(x1)) - 2
    w, h = round((x1 - x0) * S), round((max(foot(x0), foot(x1)) + 2 - y0) * S)
    dst = [(0, (top(x0) - y0) * S), (w, (top(x1) - y0) * S), (w, (foot(x1) - y0) * S), (0, (foot(x0) - y0) * S)]
    frm = [(0, 0), (im.width, 0), (im.width, im.height), (0, im.height)]
    out = im.transform((w, h), Image.PERSPECTIVE, coeffs(dst, frm), Image.BICUBIC)
    print("at", round(x0, 1), round(y0, 1), w / S, h / S)
    return out




def grade(im, r, g, b):
    """towards the golden light of the painted street"""
    a = np.asarray(im.convert("RGBA"), float).copy()
    a[..., :3] = np.clip(a[..., :3] * (r, g, b), 0, 255)
    return Image.fromarray(a.astype(np.uint8))


left = grade(leaf.crop(leaf.getbbox()), 1.13, 1.03, .68)
mid = (L + R) / 2 + 2.5                 # the near leaf is the wider one
save(fit(left, L, mid - .8), "scene/door_l.webp")
save(fit(left.transpose(Image.FLIP_LEFT_RIGHT), mid + .8, R), "scene/door_r.webp")

# the room behind them: only where the painting is dark inside the frame
plate = src("C-bg-main").convert("RGB")
plate = plate.resize((1672 * 2, round(plate.height * 1672 * 2 / plate.width)), Image.LANCZOS)
at = (226, 462, 378, 744)
hole = np.asarray(plate.crop([v * 2 for v in at]), float)
dark = ((hole[..., 0] < 62) & (hole[..., 1] < 22)).astype(np.uint8) * 255
m = Image.fromarray(dark).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(1.6))
behind = room.resize((round(m.height * 1.02 * room.width / room.height * .8), round(m.height * 1.02)), Image.LANCZOS)
pic = Image.new("RGBA", m.size, (30, 8, 4, 255))
pic.alpha_composite(behind, (max(0, (m.width - behind.width) // 2), 0))
pic = grade(pic, 1.25, .86, .5)
pic.putalpha(m)
save(pic, "scene/door_room.webp")
