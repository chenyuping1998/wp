"""The canvas on the washing line in the base game's scene, blown by the wind: a cloth simulation drawn in art px.

A sheet of points joined by threads hangs from its two pegs; it has weight, and the wind presses on whatever faces it, so
it fills, a wave runs down it and the hem whips. The wind repeats every LOOP seconds; after a few rounds the cloth does
too, and that round is the loop. Each drawing is the cloth's own silhouette with the scene's ink line, shaded in four
flat tones by how it is folded. The pegs are the drawn ones (the first drawing of the sheet that came with the scene,
design/cels/scene_sheet_0.png).

Writes static/.../scene/sheet.{json,webp}. Position in the scene: x 404, y 152 (Background.svelte).
PYTHONUTF8=1 python design/build_scene_cloth.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

APP = Path(__file__).resolve().parents[1]
DIR = APP / 'static/assets/sprites/zombieSiege/scene'
PEGS = APP / 'design/cels/scene_sheet_0.png'
FRAMES, FPS, COLS = 60, 15, 9
LOOP = FRAMES / FPS
MARGIN, W, H = 12, 108, 88
NX, NY = 25, 23
X0, X1, Y0, Y1 = 14.5, 73.5, 9.5, 67.0
PEG_X = (21.5, 67.0)
TAU = 2 * np.pi
INK = (0x1c, 0x06, 0x18)
TONES = np.array([(0xa8, 0x7e, 0x6e), (0xd7, 0xb3, 0x91), (0xf0, 0xd0, 0xa4), (0xfd, 0xe5, 0xb9)], float)


def wind(t, x, y):
    """px/s2 at a place on the sheet: across (to the right, as the smoke goes) and towards us"""
    a = TAU * t / LOOP
    gust = 0.66 + 0.34 * np.sin(a - 0.5) + 0.14 * np.sin(2 * a + 1.1)
    # waves that run down the sheet and off to the right
    run = np.sin(3 * a - y * 0.07 - x * 0.075) * 0.5 + np.sin(5 * a - y * 0.06 - x * 0.12 + 1.3) * 0.22
    return 210 * gust + 150 * run, 150 * gust + 520 * run * (0.45 + 0.55 * gust)


def simulate():
    u, v = np.meshgrid(np.linspace(0, 1, NX), np.linspace(0, 1, NY))
    p = np.dstack([X0 + (X1 - X0) * u, Y0 + (Y1 - Y0) * v, 0.6 * np.sin(u * 9)])
    rest = p.copy()
    old = p.copy()
    pins = [int(round((x - X0) / (X1 - X0) * (NX - 1))) for x in PEG_X]
    hold = rest[0, pins].copy()
    dx, dy = (X1 - X0) / (NX - 1), (Y1 - Y0) / (NY - 1)
    links = [((0, 1), dx, 1.0), ((1, 0), dy, 1.0), ((1, 1), np.hypot(dx, dy), 0.05), ((1, -1), np.hypot(dx, dy), 0.05), ((0, 2), 2 * dx, 0.3), ((2, 0), 2 * dy, 0.12)]
    steps = 16
    dt = 1 / (FPS * steps)
    out = []
    rounds = 5
    for n in range(rounds * FRAMES * steps):
        t = n * dt
        along, down = np.gradient(p, axis=1), np.gradient(p, axis=0)
        normal = np.cross(along, down)
        normal /= np.linalg.norm(normal, axis=2, keepdims=True) + 1e-9
        wx, wz = wind(t, rest[..., 0], rest[..., 1])
        push = (0.35 * wx * normal[..., 0] + wz * normal[..., 2])[..., None] * normal
        force = push + np.array([0, 240.0, 0])
        force[..., 0] += wx * 1.25 * (0.25 + 0.75 * v)
        force[..., 2] -= p[..., 2] * 9
        new = p + (p - old) * 0.992 + force * dt * dt
        old, p = p, new
        for _ in range(7):
            for (i, j), length, stiff in links:
                a = (slice(0, NY - i), slice(0, NX - j)) if j >= 0 else (slice(0, NY - i), slice(-j, NX))
                b = (slice(i, NY), slice(j, NX)) if j >= 0 else (slice(i, NY), slice(0, NX + j))
                d = p[b] - p[a]
                far = np.linalg.norm(d, axis=2, keepdims=True) + 1e-9
                move = d * (1 - length / far) * 0.25 * stiff
                shift = np.zeros_like(p)
                shift[a] += move
                shift[b] -= move
                p = p + shift
            p[0, pins] = hold
        if n % steps == 0 and n >= (rounds - 1) * FRAMES * steps:
            out.append(p.copy())
    # what is left of the difference between one round and the next is spread over the loop
    gap = p - out[0]
    print('loop gap', round(float(np.abs(gap).max()), 2), 'px; hem travels', round(float(np.ptp([q[-1, :, 0] for q in out], axis=0).max()), 1), 'px across')
    return [q - gap * (i / FRAMES) for i, q in enumerate(out)]


def draw(p, pegs):
    k = 4  # rasterised finer, then one tone per art px
    zoom = 12
    fine = np.dstack([nd.zoom(p[..., c], ((NY - 1) * zoom + 1, (NX - 1) * zoom + 1) / np.array([NY, NX]), order=3, mode='nearest', grid_mode=False) for c in range(3)])
    along, down = np.gradient(fine, axis=1), np.gradient(fine, axis=0)
    n = np.cross(along, down)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    light = np.array([0.62, -0.3, 0.72])
    light /= np.linalg.norm(light)
    lit = n @ light
    # near things a little larger
    s = 1 + fine[..., 2] / 420
    x = MARGIN + 44 + (fine[..., 0] - 44) * s
    y = 9 + (fine[..., 1] - 9) * s
    buf = np.full((H * k, W * k), np.nan)
    order = np.argsort(fine[..., 2], axis=None)
    ix, iy = (x * k).astype(int).ravel()[order], (y * k).astype(int).ravel()[order]
    ok = (ix >= 0) & (ix < W * k) & (iy >= 0) & (iy < H * k)
    buf[iy[ok], ix[ok]] = lit.ravel()[order][ok]
    cells = buf.reshape(H, k, W, k).transpose(0, 2, 1, 3).reshape(H, W, k * k)
    seen = np.isfinite(cells).sum(2)
    body = nd.binary_closing(np.pad(seen >= 3, 3), iterations=2)[3:-3, 3:-3]
    body = nd.binary_fill_holes(body)
    mean = np.where(seen > 0, np.nansum(cells, 2) / np.maximum(seen, 1), np.nan)
    hole = ~np.isfinite(mean)
    mean = mean[tuple(nd.distance_transform_edt(hole, return_indices=True)[1])]
    mean = nd.gaussian_filter(mean, 0.9)
    tone = np.digitize(mean, (0.28, 0.5, 0.66))
    tone = nd.median_filter(tone, 3)
    out = np.zeros((H, W, 4), 'uint8')
    out[body, :3] = TONES[tone[body]]
    out[body, 3] = 255
    line = nd.binary_dilation(body, iterations=2) & ~body
    line |= body & ~nd.binary_erosion(body, border_value=0)
    out[line] = (*INK, 255)
    px = pegs[..., 3] > 0
    out[:pegs.shape[0], MARGIN:MARGIN + pegs.shape[1]][px] = pegs[px]
    return out


def main():
    first = np.asarray(Image.open(PEGS).convert('RGBA')).copy()
    pegs = np.zeros_like(first)
    for x in (18, 64):
        pegs[:13, x:x + 8] = first[:13, x:x + 8]
    cloth = np.array([0xfde5b9, 0xd7b391])
    rgb = pegs[..., 0].astype(int) << 16 | pegs[..., 1].astype(int) << 8 | pegs[..., 2]
    pegs[np.isin(rgb, cloth)] = 0
    frames = [draw(p, pegs) for p in simulate()]
    rows = -(-FRAMES // COLS)
    sheet = np.zeros((rows * (H + 2), COLS * (W + 2), 4), 'uint8')
    spec = {}
    for i, f in enumerate(frames):
        x, y = i % COLS * (W + 2), i // COLS * (H + 2)
        sheet[y:y + H, x:x + W] = f
        size = {'w': W, 'h': H}
        spec[f'sheet_{i:02d}'] = {'frame': {'x': x, 'y': y, **size}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, **size}, 'sourceSize': size, 'anchor': {'x': 0.0, 'y': 0.0}}
    Image.fromarray(sheet).save(DIR / 'sheet.webp', lossless=True, quality=100, method=6)
    (DIR / 'sheet.json').write_text(json.dumps({'frames': spec, 'meta': {'image': 'sheet.webp', 'size': {'w': sheet.shape[1], 'h': sheet.shape[0]}, 'scale': '1'}, 'animations': {'sheet': list(spec)}}), encoding='utf-8')
    print(sheet.shape, (DIR / 'sheet.webp').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
