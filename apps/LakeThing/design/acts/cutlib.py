"""What cut_acts.py is made of: finds outlines in the drawings and turns pieces into nets of triangles that are the same in every drawing.

All coordinates are px of the act canvas (384 square), pixel i covers i to i + 1. The resting picture lies in the middle 80 % of it.
A drawing is told by its number: 1 (= 8) the resting picture, 2 to 7 acts/<symbol>_f<n>.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import Delaunay
from skimage import measure

APP = Path(__file__).resolve().parents[2]
ART = APP / "static/assets/sprites/lake"
SIZE, REST = 384, 0.8


@lru_cache(maxsize=None)
def drawing(symbol, k):
    """RGBA 0..1 on the act canvas"""
    if k in (1, 8):
        im = Image.open(ART / f"symbols/{symbol}.webp").convert("RGBA")
        s = im.width / (SIZE * REST)
        o = -SIZE * (1 - REST) / 2 * s
        im = im.transform((SIZE, SIZE), Image.AFFINE, (s, 0, o, 0, s, o), Image.BICUBIC)
    else:
        im = Image.open(ART / f"acts/{symbol}_f{k}.webp").convert("RGBA")
    return np.asarray(im).astype(float) / 255


def pts(*flat):
    return np.array(flat, float).reshape(-1, 2)


def inside(polygon, points):
    return measure.points_in_poly(np.asarray(points, float), np.asarray(polygon, float))


def region(polygon):
    """0..1: how much of each pixel lies in a polygon, or in one of several, near enough"""
    if isinstance(polygon, list):
        return np.max([region(p) for p in polygon], axis=0)
    n = 4
    g = (np.arange(SIZE * n) + 0.5) / n
    xy = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    return inside(polygon, xy).reshape(SIZE, n, SIZE, n).mean((1, 3))


def outlines(mask, level=0.5):
    """the closed outlines of a soft mask, longest first, clockwise on the screen"""
    padded = np.pad(mask, 1)
    found = []
    for c in measure.find_contours(padded, level):
        c = c[:-1, ::-1] - 0.5
        area = 0.5 * np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1])
        found.append(c if area > 0 else c[::-1])
    return sorted(found, key=len, reverse=True)


def near(colour, *others, image):
    """soft mask: how much nearer a pixel is to one colour than to the others (0..255 rgb), in the seen part"""
    rgb = image[..., :3] * 255
    d = np.linalg.norm(rgb - np.array(colour), axis=-1)
    e = np.min([np.linalg.norm(rgb - np.array(o), axis=-1) for o in others], axis=0)
    return np.where(image[..., 3] > 0.5, e / (d + e + 1e-6), 0)


def walk(line, a, b, n, end=False, bunch=0.0):
    """n points at equal steps along a closed outline, clockwise, from its point nearest a to the one nearest b (b itself only with `end`)"""
    line = np.asarray(line)
    i, j = (int(np.argmin(np.sum((line - np.array(p)) ** 2, 1))) for p in (a, b))
    if j <= i:
        j += len(line)
    path = line[np.arange(i, j + 1) % len(line)]
    return steps(path, n, end, bunch)


def steps(path, n, end=False, bunch=0.0):
    """equal steps along a line, or with `bunch` (up to .15) closer together at both of its ends: at the corners"""
    path = np.asarray(path, float)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    at = np.linspace(0, 1, n + 1)[: n + 1 if end else n]
    at = length[-1] * (at - bunch * np.sin(2 * np.pi * at))
    return np.stack([np.interp(at, length, path[:, c]) for c in (0, 1)], 1)


def ring(line, n, middle=None, turn=0.0):
    """n points of a closed outline at equal angles around its middle, the first one `turn` rad on from straight right, clockwise"""
    line = np.asarray(line)
    m = line.mean(0) if middle is None else np.asarray(middle, float)
    a = np.unwrap(np.arctan2(line[:, 1] - m[1], line[:, 0] - m[0]))
    order = np.argsort(a)
    a, line = a[order], line[order]
    want = turn + np.arange(n) * 2 * np.pi / n
    want = a[0] + (want - a[0]) % (2 * np.pi)
    wrap = np.r_[a, a[0] + 2 * np.pi]
    return np.stack([np.interp(want, wrap, np.r_[line[:, c], line[0, c]]) for c in (0, 1)], 1)


def lens(line, n, along=(1, 0), down=(0, 1)):
    """n points of the outline of an eye: half of them over its top from corner to corner, half under it. So an open eye and a half shut one match.
    `along` and `down`: the sides of what it is painted on"""
    line = np.asarray(line)
    far = (line - line.mean(0)) @ np.linalg.inv(np.array([along, down], float))[:, 0]
    a, b = line[far.argmin()], line[far.argmax()]
    return np.r_[walk(line, a, b, n // 2), walk(line, b, a, n - n // 2)]


def blob(mask, seed, level=0.5):
    """the outline of the spot of a soft mask that a point lies in, or lies close to"""
    lab, _ = ndimage.label(mask > level)
    y, x = np.nonzero(lab)
    d = (x + 0.5 - seed[0]) ** 2 + (y + 0.5 - seed[1]) ** 2
    if not len(d) or d.min() > 100:
        raise ValueError(f"nothing at {seed}")
    spot = lab[y[d.argmin()], x[d.argmin()]]
    keep = ndimage.binary_dilation(lab == spot, iterations=2)
    return outlines(np.where(keep, mask, 0), level)[0]


def outward(line, by):
    """a closed clockwise polygon, every corner moved out by `by`"""
    line = np.asarray(line, float)
    d = np.roll(line, -1, 0) - line
    n = np.stack([d[:, 1], -d[:, 0]], 1) / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)
    m = n + np.roll(n, 1, 0)
    m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
    c = np.clip(np.sum(m * n, 1, keepdims=True), 0.6, 1)
    return line + m * by / c


def plate(src, dst, q):
    """thin plate spline that takes the marks src to dst, at the points q"""
    src, dst, q = (np.asarray(v, float) for v in (src, dst, q))
    m, s = src.mean(0), src.std() + 1e-9
    a, b = (src - m) / s, (q - m) / s

    def u(p, r):
        d2 = np.sum((p[:, None] - r[None]) ** 2, -1)
        return d2 * np.log(d2 + 1e-12)

    n = len(a)
    k = np.zeros((n + 3, n + 3))
    k[:n, :n] = u(a, a) + 1e-6 * np.eye(n)
    k[:n, n], k[:n, n + 1 :] = 1, a
    k[n, :n], k[n + 1 :, :n] = 1, a.T
    w = np.linalg.solve(k, np.r_[dst, np.zeros((3, 2))])
    return np.c_[u(b, a), np.ones(len(b)), b] @ w


def areas(p, tri):
    a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
    return 0.5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))


def mesh(points, outline, holes=()):
    """Delaunay triangles of the points that lie in the outline (indices of points) and in no hole, clockwise"""
    tri = Delaunay(points).simplices
    mid = points[tri].mean(1)
    keep = inside(points[outline], mid)
    for hole in holes:
        keep &= ~inside(points[hole], mid)
    tri = tri[keep]
    flat = np.abs(areas(points, tri)) < 0.05
    tri = tri[~flat]
    back = areas(points, tri) < 0
    tri[back] = tri[back][:, ::-1]
    return tri


def untangle(p, tri, fixed, least=0.6):
    """moves the points that are not `fixed` away from where a triangle is turned over or pressed flat, as little as will do. At a drawing a
    point may lie anywhere: it is filled from where it lies"""
    p = p.copy()
    for _ in range(400):
        a = areas(p, tri)
        bad = np.nonzero(a < least)[0]
        if not len(bad):
            break
        for t in tri[bad]:
            x, y = p[t[0]], p[t[1]]
            for c in range(3):
                i, u, v = t[c], p[t[(c + 1) % 3]], p[t[(c + 2) % 3]]
                if i in fixed:
                    continue
                # to the inner side of the edge across from it
                e = v - u
                n = np.array([-e[1], e[0]]) / (np.hypot(*e) + 1e-9)
                p[i] = p[i] + n * 0.25
    return p


class Piece:
    """name; sets = {key: (n, 2)}; at = [(position, key)]; skins = [(from, picture, key)]; tri; show"""

    def __init__(self, name, tri, sets, at, skins, show=None, on=None):
        self.name, self.tri, self.sets, self.at, self.skins, self.show = name, np.asarray(tri), {k: np.asarray(v, float) for k, v in sets.items()}, at, skins, show
        self.on = on

    def json(self, pieces=()):
        wanted = [k for k in self.sets if any(k == a[1] for a in self.at) or any(k == s[2] for s in self.skins)]
        # what is the same is there once
        packed = {k: np.round(self.sets[k] * 4).astype(int).tolist() for k in wanted}
        same = {k: next(o for o in wanted if packed[o] == packed[k]) for k in wanted}
        used = [k for k in wanted if same[k] == k]
        r = {
            "name": self.name,
            "at": [round(p, 3) for p, _ in self.at],
            "put": [used.index(same[k]) for _, k in self.at],
            "skins": [{"from": round(f, 3), "tex": t, "cut": used.index(same[k])} for f, t, k in self.skins],
            "tri": self.tri.tolist(),
            "sets": [packed[k] for k in used],
        }
        if self.show:
            r["show"] = [round(v, 3) for v in self.show]
        if self.on:
            r["on"] = [p.name for p in pieces].index(self.on)
        return r


def lie(piece, p):
    """where the corners of a piece are at a position between its drawings, as src/game/flowWarp.ts lays them (not for one that is painted on another)"""
    at = [a for a, _ in piece.at]
    there = [piece.sets[k] for _, k in piece.at]
    mids = np.array([v.mean(0) for v in there])
    turn = [0.0]
    for v, m in zip(there[1:], mids[1:]):
        a, b = there[0] - mids[0], v - m
        t = np.arctan2(np.sum(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]), np.sum(a * b))
        turn.append(t + round((turn[-1] - t) / (2 * np.pi)) * 2 * np.pi)
    turn = np.array(turn)
    local = np.array([(v - m) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) for v, m, t in zip(there, mids, turn)])

    def curve(v):
        v = np.asarray(v, float)
        s = np.zeros_like(v)
        for k in range(1, len(at) - 1):
            h0, h1 = at[k] - at[k - 1], at[k + 1] - at[k]
            d0, d1 = (v[k] - v[k - 1]) / h0, (v[k + 1] - v[k]) / h1
            with np.errstate(divide="ignore", invalid="ignore"):
                s[k] = np.where(d0 * d1 <= 0, 0, 3 * (h0 + h1) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1))
        k = int(np.clip(np.searchsorted(at, p, side="right") - 1, 0, len(at) - 2))
        h = at[k + 1] - at[k]
        u = (p - at[k]) / h
        w = 1 - u
        return w * w * (1 + 2 * u) * v[k] + u * u * (3 - 2 * u) * v[k + 1] + h * u * w * (w * s[k] - u * s[k + 1])

    t = curve(turn)
    return curve(local) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + curve(mids)


TEX = {1: 0, 8: 0}


def keyed(name, marks, outline, *, ref=1, margin=2.5, hidden=(), grid=22, swaps=None, at=None, uv=None, show=None, holes=(), last=8, again=(), own=None, on=None, net=None):
    """A piece that is marked in every drawing it is in.

    marks    {drawing: (m, 2)}: the same marks in the same order in every drawing. 8 = 1 is added when 1 is there
    outline  the first `outline` marks are its outline, clockwise
    hidden   marks of the outline that lie under something in front: they get no margin (they are already far enough under it)
    net      marks that lie well apart, only to choose the triangles by; one of the drawings (`ref`) if not told
    grid     px between the points inside it
    swaps    {drawing: position from which on its picture is used}; halfway if not told
    on       the name of the piece it is painted on: it is carried along by that one
    again    [(position, picture, drawing it is cut from)]: more changes of picture
    uv       {drawing: (m, 2)} where a mark is found in the picture, when that is not where it lies; or a function that tells it for any points
    """
    marks = {k: np.asarray(v, float) for k, v in marks.items()}
    if 1 in marks and 8 not in marks and last == 8:
        marks[8] = marks[1]
        if uv and 1 in uv:
            uv = {**uv, 8: uv[1]}
    if ref not in marks:
        ref = max(marks, key=lambda k: np.prod(np.ptp(marks[k], axis=0)))
    base = marks[ref] if net is None else np.asarray(net, float)
    m = len(base)
    # the net reaches a little past the drawing, whose own edge is the one that is seen
    free = [i for i in range(outline) if i not in set(hidden)]
    # ... but not onto a neighbour: there it ends where the piece ends. `own` = {drawing: (the piece alone, all there is), soft masks}
    by = np.full(outline, float(margin))
    for k, (mask, shape) in (own or {}).items():
        if k not in marks:
            continue
        foreign = (shape > 0.08) & ~(ndimage.maximum_filter(mask, 3) > 0.08)
        ring_out = outward(marks[k][:outline], margin + 0.8)
        for i in range(outline):
            a, b = ring_out[i], ring_out[(i + 1) % outline]
            for f in np.linspace(0, 1, 9):
                x, y = (a + (b - a) * f).astype(int).clip(0, SIZE - 1)
                if foreign[y, x]:
                    by[i] = by[(i + 1) % outline] = 0.3
    out = {}
    for k, v in marks.items():
        moved = outward(v[:outline], by[:, None])
        out[k] = np.where(np.isin(np.arange(outline), free)[:, None], moved, v[:outline])
    rim = [i for i in free]
    # inside: a grid, kept off the marks
    lo, hi = base.min(0), base.max(0)
    g = np.stack(np.meshgrid(np.arange(lo[0] + grid / 2, hi[0], grid), np.arange(lo[1] + grid / 2, hi[1], grid)), -1).reshape(-1, 2)
    g = g[inside(base[:outline], g)]
    if len(g):
        d = np.min(np.linalg.norm(g[:, None] - base[None], axis=-1), 1)
        g = g[d > grid * 0.45]
    first_in = np.r_[base, g] if len(g) else base
    for k, v in marks.items():
        # a mark inside the piece that lies past its outline in another drawing would take a corner of its neighbour with it
        past = v[outline:][~inside(outward(v[:outline], 0.75), v[outline:])]
        if len(past):
            print(f"  {name}, drawing {k}: marks past its outline at {np.round(past, 1).tolist()}")
    points = np.r_[first_in, (out[ref] if net is None else outward(base[:outline], by[:, None]))[rim]]
    edge = [len(first_in) + rim.index(i) if i in rim else i for i in range(outline)]
    tri = mesh(points, np.array(edge), [np.array(h) for h in holes])

    def lay(v, moved):
        inner = plate(base, v, g) if len(g) else g
        return np.r_[v, inner, moved[rim]] if len(g) else np.r_[v, moved[rim]]

    sets = {k: lay(v, out[k]) for k, v in marks.items()}
    fixed = set(range(outline)) | set(range(len(first_in), len(points))) | {int(i) for hole in holes for i in hole}
    sets = {k: untangle(v, tri, fixed) for k, v in sets.items()}
    for k, v in (uv or {}).items():
        if callable(v):
            sets[("uv", k)] = v(sets[k])
            continue
        v = np.asarray(v, float)
        turned = np.sum(v[:outline, 0] * np.roll(v[:outline, 1], -1) - np.roll(v[:outline, 0], -1) * v[:outline, 1]) < 0
        moved = np.where(np.isin(np.arange(outline), free)[:, None], outward(v[:outline], -by[:, None] if turned else by[:, None]), v[:outline])
        sets[("uv", k)] = lay(v, moved)
    keys = sorted(marks)
    at = at or [(float(k), k) for k in keys]
    swaps = swaps or {}
    skins = [(swaps.get(k, (keys[i - 1] + k) / 2) if i else keys[0], TEX.get(k, k), ("uv", k) if uv and k in uv else k) for i, k in enumerate(keys)]
    # the first picture is there from the start
    start = min(k for k in keys if swaps.get(k, 1) is not None)
    skins = sorted([(keys[0], *s[1:]) if keys[i] == start else s for i, s in enumerate(skins) if swaps.get(keys[i], 1) is not None] + [(p, TEX.get(t, t), c) for p, t, c in again], key=lambda s: s[0])
    return Piece(name, tri, sets, at, skins, show, on)


def still(name, polygon, k=1, *, uv=None, show=None, margin=0):
    """a piece that never moves: a polygon out of one drawing (clockwise)"""
    p = outward(polygon, margin) if margin else np.asarray(polygon, float)
    tri = mesh(p, np.arange(len(p)))
    sets = {k: p}
    if uv is not None:
        sets["uv"] = np.asarray(uv, float)
    return Piece(name, tri, sets, [(1.0, k)], [(1.0, TEX.get(k, k), "uv" if uv is not None else k)], show)


def sound(symbol, pieces):
    """what must hold before it is worth looking at: no triangle turned over at a drawing"""
    for p in pieces:
        if len(p.tri) == 0 or p.tri.max() > 255:
            raise ValueError(f"{symbol} {p.name}: {len(p.tri)} triangles, {p.tri.max() if len(p.tri) else 0} points")
        for k, v in p.sets.items():
            if k == "seen":
                continue  # a stretch of it is there twice, mirrored
            a = areas(v, p.tri)
            if (a < 0).any() and not (isinstance(k, tuple) and (a < 0).mean() > 0.9):
                bad = p.tri[a < 0]
                print(f"  {symbol} {p.name} {k}: {len(bad)} of {len(p.tri)} triangles turned over, {np.sum(a[a < 0]):.1f} px2, at {np.round(v[bad].mean(1)[:4]).tolist()}")
