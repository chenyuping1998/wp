"""The side figures' standing loops, people/{driver,rival}_idle.{webp,json}: 24 drawings of a draught and a breath, and two of a blink.

    python -X utf8 design/build_cast_idle.py [preview.png]      (with a preview it only draws the sheet)

12-26: the round-2 loops were painted over: the red of the cape moved and its outline stayed, the boss's teeth turned yellow
when he blinked. Here drawing 0 of the sheet is taken apart (it is never changed, so this can run again): the cloth is moved by
a wave that runs from where it hangs to its hem and grows on the way, whole dots at a time, and gets its line of ink afresh;
the body is in front of it and breathes by a dot, the head after the chest.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent.parent / 'static/assets/sprites/lootKnight/people'
INK = (0x15, 0x13, 0x21)
RED = ['681d36', '9c263d', 'd34242', 'ed713e', '38203c', '562b60']
N = 24
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
FRINGE = [rgb(h) for h in ('304c49', '507471', '1e2234', '2c3148', '38203c', '3a425e')]
Y, X = np.mgrid[0:256, 0:256]


def read(who):
    meta = json.loads((HERE / f'{who}_idle.json').read_text('utf-8'))
    sheet = Image.open(HERE / f'{who}_idle.webp').convert('RGBA')
    return meta, [np.array(sheet.crop((f['frame']['x'], f['frame']['y'], f['frame']['x'] + f['frame']['w'], f['frame']['y'] + f['frame']['h']))) for f in meta['frames'].values()]


def is_(a, colours):
    return np.any([(a[..., :3] == c).all(2) for c in colours], axis=0) & (a[..., 3] > 0)


def crisp(a):
    """one line of ink round the figure: no green or grey specks along it, none missing"""
    a = a.copy()
    a[a[..., 3] < 128] = 0
    a[a[..., 3] > 0, 3] = 255
    a[is_(a, FRINGE[:2])] = (*INK, 255)
    for _ in range(2):
        rim = (a[..., 3] > 0) & nd.binary_dilation(a[..., 3] == 0, np.ones((3, 3)))
        a[rim & is_(a, FRINGE)] = (*INK, 255)
    solid = a[..., 3] > 0
    bare = ~solid & nd.binary_dilation(solid & ~is_(a, [INK]))
    a[bare] = (*INK, 255)
    lab, n = nd.label(a[..., 3] > 0, np.ones((3, 3)))
    for i, size in enumerate(nd.sum(a[..., 3] > 0, lab, range(1, n + 1)), 1):
        if size < 6:
            a[lab == i] = 0
    # pinholes between the hem and the boots
    lab, n = nd.label(a[..., 3] == 0)
    for i, size in enumerate(nd.sum(a[..., 3] == 0, lab, range(1, n + 1)), 1):
        if size < 9:
            a[lab == i] = (*INK, 255)
    return a


def cloth(a, inside, colours=RED):
    """(the cloth with what of it is under the body, the figure without it): `inside` is where it is, on the screen"""
    fill = inside & is_(a, [rgb(c) for c in colours])
    lab, n = nd.label(fill, np.ones((3, 3)))
    for i, size in enumerate(nd.sum(fill, lab, range(1, n + 1)), 1):
        if size < 4:
            fill[lab == i] = False
    ink = is_(a, [INK]) & inside
    open_ = nd.binary_dilation(a[..., 3] == 0, np.ones((3, 3)))
    near = nd.binary_dilation(fill, np.ones((3, 3)))
    rest = (a[..., 3] > 0) & ~fill & ~ink
    folds = ink & near & ~open_ & (nd.uniform_filter(fill.astype(float), 3) > 0.4) & ~nd.binary_dilation(rest, np.ones((3, 3)))
    edge = ink & open_ & near & ~nd.binary_dilation(rest, np.ones((3, 3)))
    layer = np.zeros_like(a)
    own = fill | folds
    layer[own] = a[own]
    body = a.copy()
    body[own | edge] = 0
    # specks of ink that belonged to neither
    stray = ink & ~own & ~edge & ~nd.binary_dilation(rest, np.ones((3, 3)), 2)
    body[stray] = 0
    # it goes on behind the body: the nearest of its own colours, nine dots deep
    d, (iy, ix) = nd.distance_transform_edt(~fill, return_indices=True)
    under = (body[..., 3] > 0) & (d <= 9) & (Y[:a.shape[0], :a.shape[1]] <= np.nonzero(fill)[0].max() - 1)
    layer[under] = a[iy[under], ix[under]]
    return layer, body


def moved(layer, dx, dy):
    """every dot of the picture from where the wave has brought it; dx, dy by place"""
    h, w = layer.shape[:2]
    sy = np.clip(Y[:h, :w] - np.rint(dy).astype(int), 0, h - 1)
    sx = np.clip(X[:h, :w] - np.rint(dx).astype(int), 0, w - 1)
    out = layer[sy, sx]
    # (the steps of the wave leave teeth in the edge: it is smoothed, and what is new takes the colour beside it)
    solid = out[..., 3] > 0
    for _ in range(2):
        solid = nd.uniform_filter(solid.astype(float), 3) > 0.5
    ink = is_(out, [INK])
    clean = (out[..., 3] > 0) & ~(ink & nd.binary_dilation(~solid, np.ones((3, 3))))
    dark = ink & clean
    clean &= ~(dark & (nd.uniform_filter(dark.astype(float), 3) < 0.28))
    iy, ix = nd.distance_transform_edt(~clean, return_distances=False, return_indices=True)
    out = np.where(solid[..., None], out[iy, ix], 0)
    rim = nd.binary_dilation(solid) & ~solid
    out[rim] = (*INK, 255)
    return out


def lifted(body, parts):
    """`parts`: [(where, dots up)], the rest stays; the row that opens at the seam is filled from below it"""
    out = body.copy()
    taken = np.zeros(body.shape[:2], bool)
    for where, _ in parts:
        taken |= where
    out[taken] = 0
    for where, up in reversed(parts):
        part = np.where(where[..., None], body, 0)
        part = np.roll(part, -up, 0)
        out = np.where(part[..., 3:] > 0, part, out)
        if up:
            hole = (out[..., 3] == 0) & where & (body[..., 3] > 0)
            below = np.roll(out, -1, 0)
            deep = hole & (np.roll(~where, -1, 0)) & (np.roll(body[..., 3] > 0, -1, 0))
            out[deep] = body[deep]
    return out


def over(*layers):
    out = np.zeros_like(layers[0])
    for l in layers:
        out = np.where(l[..., 3:] > 0, l, out)
    return out


def recolour(a, where, table):
    out = a.copy()
    for frm, to in table:
        out[where & is_(a, [rgb(frm)])] = (*rgb(to), 255)
    return out


wave = lambda t, turns, lag: np.sin(2 * np.pi * (t * turns / N) - lag)
grow = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
#: chest and head, up by a dot: the head a little after
BREATH = [0] * 4 + [1] * 11 + [0] * 9
HEAD = [0] * 6 + [1] * 11 + [0] * 7


def driver(a, old):
    h, w = a.shape[:2]
    y, x = Y[:h, :w], X[:h, :w]
    shield = (x - 122) ** 2 + (y - 145.5) ** 2 < 18.6 ** 2
    plume, a1 = cloth(a, (y < 91) & (x >= 104) & (y < 75 + (x - 104) * 1.2) & ~((x < 113) & (y > 73)))
    cape, body = cloth(a1, ((y > 126) & (y < 188) & (x > 117) & ~shield) | ((y > 158) & (x > 98) & (x < 106)) & (y < 188), RED[:4])
    out = []
    far = np.hypot(x - 107, y - 74)
    head = (y < 109) & (x < 125)
    upper = ((y <= 141) | ((x <= 80) & (y <= 189)) | (x <= 72) | shield | ((x > 100) & (y < 134))) & ~head
    for t in range(N):
        gust = 1 + 0.3 * wave(t, 1, 0)
        k = grow(far, 6, 34) ** 1.2
        sway = wave(t, 2, far / 9) * k * gust
        p = moved(plume, 2.2 * sway - HEAD[t] * 0, 2.6 * sway - HEAD[t])
        g = grow(y, 128, 184)
        c = moved(cape, (1.2 * g + 3.2 * g * wave(t, 2, y / 13) * gust), 1.7 * g * wave(t, 2, y / 13 + (147 - x) / 7) * (x > 108))
        out.append(over(c, p, lifted(body, [(head, HEAD[t]), (upper, BREATH[t])])))
    # the lids of the old sheet's blink, on the head where it is by then
    shut = []
    for t in (18, 19):
        f = out[t].copy()
        box = (slice(91, 97), slice(86, 100))
        f[box] = (old[12] if len(old) == 14 else old[25])[box]
        shut.append(f)
    return out + shut


def rival(a, old):
    h, w = a.shape[:2]
    y, x = Y[:h, :w], X[:h, :w]
    hair, a1 = cloth(a, (x > 97) & (x < 118) & (y > 86) & (y < 107) & (y < 110 - (118 - x) * 0.2))
    where = ((x > 108) & (y > 126) & ~((x < 118) & (y < 159))) | ((x > 118) & (y > 126)) | ((x > 101) & (y > 160) & (y < 206) & ~((x < 106) & (y > 192))) | ((x < 52) & (y > 147)) | ((x < 59) & (y > 184) & (y < 204)) | ((x > 70) & (x < 83) & (y > 184) & (y < 205))
    cape, body = cloth(a1, where & ~((x > 39) & (x < 49)), RED[:3] + ['38203c'])
    out = []
    head = (y < 106) & (x > 57)
    upper = (((y <= 143) & (x > 50)) | ((x >= 88) & (x < 118) & (y > 143) & (y < 162))) & ~head
    orb = (x - 43.5) ** 2 + (y - 84) ** 2 < 11 ** 2
    for t in range(N):
        gust = 1 + 0.3 * wave(t, 1, 0)
        g = grow(y, 130, 200)
        side = np.where(x > 75, 1, -1)
        c = moved(cape, side * (0.8 * g + 2.8 * g * wave(t, 2, y / 14) * gust), 1.6 * g * wave(t, 2, y / 14 + abs(x - 78) / 8))
        k = grow(np.hypot(x - 98, y - 96), 3, 18)
        s = wave(t, 2, np.hypot(x - 98, y - 96) / 6) * k * gust
        b = body
        # a light goes round in the orb once a loop
        lit = {7: 1, 8: 1, 9: 2, 10: 2, 11: 1, 12: 1}.get(t, 0)
        for _ in range(lit):
            b = recolour(b, orb, [('7e4488', 'a469a4'), ('562b60', '7e4488'), ('38203c', '562b60')])
        out.append(over(c, moved(hair, 1.6 * s, 2.0 * s - HEAD[t]), lifted(b, [(head, HEAD[t]), (upper, BREATH[t])])))
    shut = []
    for t in (18, 19):
        f = out[t].copy()
        eye = (x > 73) & (x < 84) & (y > 88) & (y < 95) & is_(f, [rgb(c) for c in ('e6a64b', 'ffce73', 'ed713e', 'b87b39')])
        f[eye] = (*rgb('7e4488'), 255)
        low = eye & ~np.roll(eye, -1, 0)
        f[low] = (*INK, 255)
        shut.append(f)
    return out + shut


def main():
    preview = sys.argv[1] if len(sys.argv) > 1 else None
    rows = []
    for who, build in (('driver', driver), ('rival', rival)):
        meta, old = read(who)
        first = crisp(old[0])
        cels = [crisp(c) for c in build(first, old)]
        h, w = first.shape[:2]
        if preview:
            rows.append(np.concatenate([np.concatenate(cels[i:i + 9], 1) for i in (0, 9, 18)][:3] if len(cels) % 9 == 0 else [np.concatenate((cels + [np.zeros_like(first)] * (27 - len(cels)))[i:i + 9], 1) for i in (0, 9, 18)], 0))
            continue
        # drawing 0 of the sheet stays what it is taken from
        cols = 9
        sheet = Image.new('RGBA', (cols * (w + 2) - 2, -(-(len(cels) + 1) // cols) * (h + 2) - 2))
        frames = {}
        shape = next(iter(meta['frames'].values()))
        for i, cel in enumerate([first] + cels):
            px, py = i % cols * (w + 2), i // cols * (h + 2)
            sheet.paste(Image.fromarray(cel), (px, py))
            frames[f'{who}_idle_{i:02d}'] = {**shape, 'frame': {'x': px, 'y': py, 'w': w, 'h': h}}
        meta = {'frames': frames, **{k: v for k, v in meta.items() if k not in ('frames', 'meta', 'animations')},
                'animations': {f'{who}_idle': list(frames)} if 'animations' in meta else {}, 'meta': {**meta['meta'], 'size': {'w': sheet.width, 'h': sheet.height}, 'source': 'design/build_cast_idle.py'}}
        if not meta['animations']:
            del meta['animations']
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from pixel_kit import replaced
        replaced(HERE / f'{who}_idle.webp', lambda f: sheet.save(f, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(HERE / f'{who}_idle.json', lambda f: f.write_text(json.dumps(meta), 'utf-8'))
        print(who, len(frames), sheet.size)
    if preview:
        wide = max(r.shape[1] for r in rows)
        im = Image.new('RGB', (wide, sum(r.shape[0] for r in rows)), (70, 90, 70))
        at = 0
        for r in rows:
            p = Image.fromarray(r)
            im.paste(p, (0, at), p)
            at += r.shape[0]
        im.save(preview)


if __name__ == '__main__':
    main()
