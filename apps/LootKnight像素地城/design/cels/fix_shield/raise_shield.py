"""12-12 fix: the win jump's drawing 10 (castbig/driver_win_big) had the shield over the head with the shield arm
showing beside the helmet ("拿盾牌的那隻手會穿出盾牌 … 應該要舉高盾牌就好"). The new drawing 10 is drawing 9 with its
shield (the forearm is behind it) lifted high beside the head; the hip / cape it uncovers comes from drawing 11,
aligned on the belt buckle. Writes the replacement cel; pack_drawing() puts it into the sheet."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[3]
SHEET = APP / 'static/assets/sprites/lootKnight/castbig/driver_win_big.json'
OUT = Path(__file__).with_name('driver_win_big_10.png')
# drawing 9's shield (ellipse incl. its outline), the lift, and 11 → 9 alignment (belt buckle)
C9, RX, RY = (122.0, 142.0), 20.6, 22.6
LIFT = (-1, -18)
FROM11 = (9, -5)  # 9's (x, y) = 11's (x - 9, y + 5)


def cels():
    d = json.loads(SHEET.read_text(encoding='utf-8'))
    img = Image.open(SHEET.with_name(d['meta']['image'])).convert('RGBA')
    frames = list(d['frames'].items())
    def get(i):
        r = frames[i][1]['frame']
        return np.array(img.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])))
    return d, img, frames, get


def ellipse(h, w, c, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx - c[0]) / rx) ** 2 + ((yy - c[1]) / ry) ** 2 <= 1


def build():
    _, _, _, get = cels()
    a9, a11 = get(9), get(11)
    h, w = a9.shape[:2]
    m9 = ellipse(h, w, C9, RX, RY) & (a9[..., 3] > 0)
    out = a9.copy()
    # uncover: what drawing 11 shows there (its hip and cape)
    ys, xs = np.nonzero(m9)
    sy, sx = ys + FROM11[1], xs + FROM11[0]
    ok = (sy >= 0) & (sy < h) & (sx >= 0) & (sx < w)
    out[ys, xs] = 0
    out[ys[ok], xs[ok]] = a11[sy[ok], sx[ok]]
    # drawing 11's cape edge sits further in: what is still empty under the old shield takes the cape cloth from
    # just below it (drawing 9's own), from the shield's former belt line down, with a dark edge on top
    hole = m9 & (out[..., 3] == 0)
    top = int(C9[1]) + 6
    outline = None
    for y, x in zip(*np.nonzero(hole)):
        if y < top:
            continue
        for shift in (14, 18, 22, 26):
            if y + shift < h and a9[y + shift, x, 3] > 0 and not m9[y + shift, x]:
                out[y, x] = a9[y + shift, x]
                break
    edge_ys, edge_xs = np.nonzero(m9 & (out[..., 3] > 0))
    dark = a9[(a9[..., 3] > 0) & (a9[..., :3].sum(-1) < 90)]
    outline = dark[0] if len(dark) else np.array([20, 21, 31, 255], np.uint8)
    for y, x in zip(edge_ys, edge_xs):
        if y >= top and (y == 0 or out[y - 1, x, 3] == 0):
            out[y, x] = outline
    # the shield, lifted
    dx, dy = LIFT
    ty, tx = ys + dy, xs + dx
    out[ty, tx] = a9[ys, xs]
    Image.fromarray(out).save(OUT)
    return out


def pack_drawing(cel):
    """Write the cel over drawing 10 in the sheet (lossless, exact); every other drawing is checked unchanged."""
    d, img, frames, get = cels()
    before = [get(i) for i in range(len(frames))]
    r = frames[10][1]['frame']
    sheet = np.array(img)
    sheet[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']] = cel
    path = SHEET.with_name(d['meta']['image'])
    Image.fromarray(sheet).save(path, 'WEBP', lossless=True, exact=True, quality=100, method=6)
    _, _, _, get2 = cels()
    for i in range(len(frames)):
        same = np.array_equal(get2(i), before[i])
        assert same == (i != 10), i
    assert np.array_equal(get2(10), cel)
    print('packed drawing 10 into', path.name)


if __name__ == '__main__':
    # run after design/cels/round2_cast.py (it rebuilds the sheet from the delivered drawings)
    cel = build()
    print('wrote', OUT)
    if '--pack' in sys.argv:
        pack_drawing(cel)
