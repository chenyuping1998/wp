"""12-12 fix (video 19:47, the line-win cheer): in castbig/driver_small drawings 9–13 the shield hand's fist punched up
out of the shield's top-right rim ("手穿破盾牌 … 應該要舉高盾牌就好"). The shield is already up at the chest in those
drawings, so the fist is taken off and the knight just holds the shield raised:
  1. fit an ellipse to the shield's gold rim (what the wrist did not cover),
  2. repaint the rim band in the top-right sector, copying each pixel from the same elliptic radius on the mirrored
     lower-right ray (outline, gold, shade, inner line keep their widths),
  3. clear what is left of the fist outside the shield inside a small box (never the red cape, helmet or plume),
     and give the cape back its dark edge where the fist had covered it.
Run after design/cels/round2_cast.py; `--pack` writes the sheet (other drawings checked unchanged)."""
import json, math, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[3]
SHEET = APP / 'static/assets/sprites/lootKnight/castbig/driver_small.json'
OUT = Path(__file__).parent
# drawing: rough shield centre, the box the fist lives in (x0, y0, x1, y1)
FIX = {
    9: ((126, 133), (127, 100, 152, 124)),
    10: ((126, 124), (128, 94, 152, 116)),
    11: ((124, 127), (128, 95, 156, 118)),
    12: ((126, 133), (128, 99, 156, 122)),
    13: ((124, 136), (127, 102, 156, 125)),
}
SECTOR = (-120.0, 20.0)  # degrees, screen space (y down): the rim the wrist sat on


def load():
    d = json.loads(SHEET.read_text(encoding='utf-8'))
    img = Image.open(SHEET.with_name(d['meta']['image'])).convert('RGBA')
    frames = list(d['frames'].items())
    def get(i):
        r = frames[i][1]['frame']
        return np.array(img.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])))
    return d, img, frames, get


def is_cape(px):
    r, g, b = (int(v) for v in px[:3])
    return r > 110 and r > g + 45 and r > b + 35


def fit_rim(a, centre):
    rgb = a[..., :3].astype(int)
    gold = (rgb[..., 0] > 170) & (rgb[..., 1] > 110) & (rgb[..., 2] < 120) & (a[..., 3] > 0)
    n, lab, st, cen = cv2.connectedComponentsWithStats(gold.astype(np.uint8), connectivity=8)
    gx, gy = centre
    best = None
    for k in range(1, n):  # the rim: big gold component whose bbox surrounds the centre
        x, y, w, h, area = st[k]
        if x < gx < x + w and y < gy < y + h and w > 20 and h > 20 and (best is None or area > st[best, 4]):
            best = k
    ys, xs = np.nonzero(lab == best)
    (cx, cy), (w, h), ang = cv2.fitEllipse(np.stack([xs, ys], 1).astype(np.float32))
    return cx, cy, w / 2, h / 2, math.radians(ang)


def rho_theta(x, y, e):
    cx, cy, a, b, t = e
    dx, dy = x - cx, y - cy
    u = dx * math.cos(t) + dy * math.sin(t)
    v = -dx * math.sin(t) + dy * math.cos(t)
    return math.hypot(u / a, v / b), math.atan2(v / b, u / a)


def at(rho, th, e):
    cx, cy, a, b, t = e
    u, v = rho * a * math.cos(th), rho * b * math.sin(th)
    return cx + u * math.cos(t) - v * math.sin(t), cy + u * math.sin(t) + v * math.cos(t)


def in_sector(x, y, e):
    cx, cy = e[0], e[1]
    ang = math.degrees(math.atan2(y - cy, x - cx))
    return SECTOR[0] <= ang <= SECTOR[1]


def fix(a, centre, box):
    e = fit_rim(a, centre)
    cx, cy = e[0], e[1]
    out = a.copy()
    h, w = a.shape[:2]
    # outer end of the rim (its dark outline) along a clean reference ray: lower-right
    def ref(rho, x, y):
        # mirror the screen-space point across the horizontal line through the centre (the clean lower-right rim,
        # same light side), same elliptic radius
        _, th = rho_theta(x, 2 * cy - y, e)
        sx, sy = at(rho, th, e)
        return a[int(round(sy)), int(round(sx))]
    probe_th = rho_theta(cx + 10, cy + 10, e)[1]
    rho_end = None
    for k in range(100, 200):
        r = k / 100
        px, py = at(r, probe_th, e)
        p = a[int(round(py)), int(round(px))]
        if p[3] > 0 and int(p[:3].sum()) < 120:
            rho_end = r
        elif rho_end is not None:
            break
    rho_end = min(rho_end or 1.15, 1.3)
    painted = 0
    for y in range(h):
        for x in range(w):
            if not in_sector(x, y, e):
                continue
            rho, _ = rho_theta(x, y, e)
            if 0.74 <= rho <= rho_end:
                out[y, x] = ref(rho, x, y)
                painted += 1
    x0, y0, x1, y1 = box
    cleared = []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rho, _ = rho_theta(x, y, e)
            if rho > rho_end and in_sector(x, y, e) and out[y, x, 3] > 0 and not is_cape(out[y, x]):
                out[y, x] = 0
                cleared.append((x, y))
    for _ in range(2):  # stray specks the sector cut left (≤ 2 opaque neighbours) inside the box
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if out[y, x, 3] > 0 and rho_theta(x, y, e)[0] > rho_end and not is_cape(out[y, x]):
                    nb = sum(out[y + dy, x + dx, 3] > 0 for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
                    if nb <= 2:
                        out[y, x] = 0
                        cleared.append((x, y))
    dark = np.array([20, 18, 28, 255], np.uint8)
    cs = set(cleared)
    for x, y in cleared:
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in cs and out[ny, nx, 3] > 0 and is_cape(out[ny, nx]):
                out[ny, nx] = dark
    return out, painted, len(cleared), e, rho_end


def main():
    d, img, frames, get = load()
    before = [get(i) for i in range(len(frames))]
    sheet = np.array(img)
    for i, (centre, box) in FIX.items():
        cel, p, c, e, re = fix(before[i], centre, box)
        Image.fromarray(cel).save(OUT / f'driver_small_{i:02d}.png')
        print(i, 'rim', tuple(round(v, 1) for v in e[:4]), 'end', re, 'painted', p, 'cleared', c)
        r = frames[i][1]['frame']
        sheet[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']] = cel
    if '--pack' in sys.argv:
        path = SHEET.with_name(d['meta']['image'])
        Image.fromarray(sheet).save(path, 'WEBP', lossless=True, exact=True, quality=100, method=6)
        _, _, _, get2 = load()
        for i in range(len(frames)):
            assert np.array_equal(get2(i), before[i]) == (i not in FIX), i
        print('packed', path.name)


if __name__ == '__main__':
    main()
