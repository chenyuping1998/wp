"""12-20: the win fountain's coins become gold petal coins (was the Fang silver coin).

Ten spin frames of 128 px, same atlas layout as before (static/assets/sprites/fangUi/coins.png + coins.json), so the
particle config is untouched. Each coin: a warm gold disc with a raised rim, a five-petal bloom embossed in the
centre (petals in rose gold, a bright pistil), lit from the upper left like the rest of the game. The spin squashes
the face horizontally (|cos|) and shows the coin's darker edge when it turns side-on; the back face is plain gold
with a ring of small petals. Original kept in design/source/fang_fx/coins_silver.png.
"""
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
OUT = APP / "static/assets/sprites/fangUi/coins.png"
S, SS, N = 128, 4, 10
R = S * SS


def face(back=False):
    y, x = (np.mgrid[0:R, 0:R] + .5) / R * 2 - 1
    r = np.hypot(x, y); a = np.arctan2(y, x)
    rad = .9
    inside = r < rad
    # height field: dome + rim + embossed bloom
    h = .25 * np.sqrt(np.clip(1 - (r / rad) ** 2, 0, 1))
    rim = np.clip(1 - np.abs(r - .8 * rad) / (.07 * rad), 0, 1) ** .7
    h += .22 * rim
    if not back:
        k = 5
        petal_r = .62 * rad * (.55 + .45 * np.abs(np.cos(k / 2 * (a + np.pi / 2))) ** 1.3)
        petal = np.clip((petal_r - r) / (.06 * rad), 0, 1) * (r > .08)
        vein = np.clip(1 - np.abs(np.sin(k / 2 * (a + np.pi / 2))) / .12, 0, 1) * (r < petal_r) * .35
        h += .18 * petal - .05 * vein
        pist = np.clip(1 - r / (.13 * rad), 0, 1)
        h += .14 * pist ** .6
        tint_petal = petal
    else:
        ring = np.zeros_like(r)
        for i in range(10):
            t = i / 10 * 2 * np.pi
            cx, cy = .55 * rad * np.cos(t), .55 * rad * np.sin(t)
            ring = np.maximum(ring, np.clip(1 - np.hypot(x - cx, y - cy) / (.09 * rad), 0, 1))
        h += .12 * ring ** .7
        tint_petal = ring * 0
        pist = np.zeros_like(r)
    gy, gx = np.gradient(h)
    n = np.dstack([-gx * R * .5, -gy * R * .5, np.ones_like(h)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array([-.5, -.6, .62]); L /= np.linalg.norm(L)
    d = np.clip((n * L).sum(-1), 0, 1)
    spec = np.clip((n * np.array([-.25, -.35, .9])).sum(-1), 0, 1) ** 28
    gold = np.array([.98, .76, .32]); deep = np.array([.55, .33, .10]); rose = np.array([.98, .62, .55])
    base = deep + (gold - deep) * d[..., None]
    base = base * (1 - .55 * tint_petal[..., None]) + (rose * (.45 + .65 * d[..., None])) * .55 * tint_petal[..., None]
    base += pist[..., None] * np.array([.25, .22, .1]) + spec[..., None] * .85
    alpha = np.clip((rad - r) * R / 2, 0, 1)
    edge = np.clip(1 - (rad - r) / (.03 * rad), 0, 1) * inside
    base = base * (1 - .5 * edge[..., None])
    return np.dstack([np.clip(base, 0, 1), alpha])


def spin(img, t, edge_col=np.array([.62, .40, .14])):
    c = np.cos(t); w = max(abs(c), .07)
    out = np.zeros_like(img)
    xs = (np.arange(R) + .5) / R * 2 - 1
    src = xs / w
    for ch in range(4):
        out[..., ch] = np.array([np.interp(src, xs, row, left=0, right=0) for row in img[..., ch]])
    # the rim's thickness shows as a darker crescent on the side turning away
    thick = .09 * abs(np.sin(t))
    if thick > .005:
        shift = int(thick * R / 2) * (1 if c * np.sin(t) > 0 else -1)
        rim = np.roll(out[..., 3], shift, axis=1)
        add = np.clip(rim - out[..., 3], 0, 1)
        out[..., :3] = out[..., :3] * out[..., 3:4] + edge_col * add[..., None]
        out[..., 3] = np.maximum(out[..., 3], rim)
        out[..., :3] /= np.maximum(out[..., 3:4], 1e-4)
    return out


front, back = face(), face(back=True)
sheet = Image.new("RGBA", (S * N, S))
for i in range(N):
    t = i / N * 2 * np.pi
    img = spin(front if np.cos(t) >= 0 else back[:, ::-1], t)
    rgba = (np.dstack([img[..., :3] * img[..., 3:4], img[..., 3:4]]) * 255).astype(np.uint8)  # premultiply for clean downscale
    tile = Image.fromarray(rgba, "RGBA").resize((S, S), Image.LANCZOS)
    a = np.asarray(tile, np.float32); a[..., :3] /= np.maximum(a[..., 3:4] / 255, 1e-4)
    sheet.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (i * S, 0))
sheet.save(OUT, optimize=True)
print(OUT, sheet.size)
