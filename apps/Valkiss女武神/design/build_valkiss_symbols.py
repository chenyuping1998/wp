"""VALKISS symbols (2026-12-27): VK-E art -> reel stills (gbH1 ...) + Spine 4.2 rigs whose PARTS act (fangWin*).

The rest pose is the still exactly: every moving part is cut out of the still itself, and the picture under it is only
replaced (from the registered part sheets, valkiss_symbol_parts.py) well inside the part's edge. Acts are functions of
time, baked at 30 fps; every clip starts and ends at rest.
  H1 helmet    wings fold in, then beat open twice and lift it; the red cloth streams
  H2 axe       rears back and chops; the molten veins flare on the hit
  H3 horn      mouth lifts, three calls glow out of it; cord and tassels swing after it
  H4 goblet    a toast: tips one way, then the other; foam surges, the scarf flies
  S  gate      both leaves swing open on the fire and fall shut again
  W  Sigrun    twelve spears wheel round her, hair streams    W Freya  eight shields wheel, stop like a lock, ponytail whips
  A stamps down twice   K thrusts like a spear   Q rises while the plate's wings beat   J turns once about its own axis
  10 the two figures part and ram together like shields
usage: python design/build_valkiss_symbols.py [names]   (default all)
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from valkiss_symbol_parts import N, TMP, box, load, over, pieces, registered  # noqa: E402

APP = Path(__file__).resolve().parents[1]
STILLS, RIGS = APP / "static/assets/sprites/bloomSymbols", APP / "static/assets/spines/bloomWins"
S, FPS = 384, 30
SRC = {"h1": "H1", "h2": "H2", "h3": "H3", "h4": "H4", "l1": "L1", "l2": "L2", "l3": "L3", "l4": "L4", "l5": "L5", "s": "S", "w": "W-sigrun", "w_freya": "W-freya"}
FILL = {"h1": .97, "h2": .97, "h3": .97, "h4": .97, "s": .97, "w": .97, "w_freya": .97, "l1": .82, "l2": .82, "l3": .8, "l4": .78, "l5": .78}
YY, XX = np.mgrid[0:N, 0:N].astype(np.float32)


# ---------------------------------------------------------------- time helpers
def cl(x, a=0., b=1.): return max(a, min(b, x))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def K(t, *keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b: return u + (v - u) * sm((t - a) / (b - a))
    return keys[-1][1]
def ring(t, t0, amp, f, d):
    """a damped swing started at t0"""
    return 0. if t < t0 else amp * math.sin(2 * math.pi * f * (t - t0)) * math.exp(-d * (t - t0))
def win(t, a, b, r=.08): return sm((t - a) / r) * (1 - sm((t - b + r) / r))


# ---------------------------------------------------------------- masks
def ell(cx, cy, rx, ry, tilt=0., soft=1.5):
    a = math.radians(tilt); x, y = XX - cx, YY - cy
    u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    return np.clip((1 - np.hypot(u / rx, v / ry)) * min(rx, ry) / soft + .5, 0, 1)
def poly(pts, soft=1.2):
    m = np.zeros((N, N), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return cv2.GaussianBlur(m, (0, 0), soft).astype(np.float32) / 255
def grow(m, r):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * abs(r) + 1,) * 2)
    return (cv2.dilate if r > 0 else cv2.erode)(m.astype(np.float32), k)
def cut(a, m): o = a.copy(); o[..., 3] = a[..., 3] * m; return o
def put(a, b, m):
    """a with b laid over it, inside m only"""
    c = over(a, b); m = m[..., None]; return a * (1 - m) + c * m
def flat(col, m): o = np.zeros((N, N, 4), np.float32); o[..., :3] = col; o[..., 3] = 255 * m; return o
def solid(m): return np.clip((m - 110) / 90, 0, 1)
def disc(a, cx, cy, rx, ry, R, smear=0):
    """the ellipse of the picture straightened to a circle of radius R (texture px), optionally smeared along the turn"""
    M = np.float32([[R / rx, 0, R + 2 - cx * R / rx], [0, R / ry, R + 2 - cy * R / ry]])
    p = a.copy(); p[..., :3] *= p[..., 3:] / 255
    d = 2 * R + 4; o = cv2.warpAffine(p, M, (d, d), flags=cv2.INTER_AREA)
    if smear:
        n = 15; o = sum(cv2.warpAffine(o, cv2.getRotationMatrix2D((R + 2, R + 2), (i / (n - 1) - .5) * smear, 1), (d, d), flags=cv2.INTER_LINEAR) for i in range(n)) / n
    y, x = np.mgrid[0:d, 0:d]; o *= np.clip(R - np.hypot(x - R - 2, y - R - 2) + .5, 0, 1)[..., None]
    al = o[..., 3:].clip(1, 255); o[..., :3] = o[..., :3] * 255 / al
    return o.clip(0, 255)


class Rig:
    def __init__(s, name):
        s.name = name; s.st = load(SRC[name]); x0, y0, x1, y1 = box(s.st, 30)
        s.k = S * FILL.get(name, .82) / max(x1 - x0, y1 - y0); s.cx, s.cy = (x0 + x1) / 2, (y0 + y1) / 2
        s.bones = [("root", None, 0, 0, {})]; s.pos = {"root": (0., 0.)}; s.slots = []; s.imgs = {}; s.acts = {}
        s.bone("art", "root", s.cx, s.cy)
    def p(s, x, y): return (x - s.cx) * s.k, (s.cy - y) * s.k
    def bone(s, n, parent, x, y, **setup):
        X, Y = s.p(x, y); px, py = s.pos[parent]; s.pos[n] = (X, Y); s.bones.append((n, parent, X - px, Y - py, setup))
    def tex(s, a, premul=True):
        d = round(N * s.k); M = np.float32([[s.k, 0, S / 2 - s.cx * s.k + 32], [0, s.k, S / 2 - s.cy * s.k + 32]])
        p = a.copy(); p[..., :3] *= p[..., 3:] / 255
        # area filter first, the shift is sub-pixel afterwards
        q = 1 / round(1 / s.k) if s.k < .5 else 1.
        if q < 1: p = cv2.resize(p, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); M[:, :2] /= q; M[:, 2] += M[0, 0] * .5 * (q - 1) * 0
        o = cv2.warpAffine(p, M, (S + 64, S + 64), flags=cv2.INTER_CUBIC).clip(0, 255)
        al = o[..., 3:].clip(1, 255); o[..., :3] = o[..., :3] * 255 / al; o[o[..., 3] < 1] = 0
        return Image.fromarray(o.clip(0, 255).round().astype(np.uint8))
    def slot(s, n, bone, a, add=False, hide=False, mesh=None):
        """a: full-canvas picture. mesh: (bone2, weight fn over canvas px) bends the picture between two bones"""
        im = a if isinstance(a, Image.Image) else s.tex(a); b = im.getbbox(); im = im.crop(b)
        s.imgs[n] = im
        x, y = (b[0] + b[2]) / 2 - S / 2 - 32, S / 2 + 32 - (b[1] + b[3]) / 2; bx, by = s.pos[bone]
        if mesh:
            b2, wf = mesh; C, R = 12, 12; v, uv, tri = [], [], []
            for r in range(R + 1):
                for c in range(C + 1):
                    X, Y = b[0] + im.width * c / C - S / 2 - 32, S / 2 + 32 - b[1] - im.height * r / R
                    w = float(wf(X / s.k + s.cx, s.cy - Y / s.k)); uv += [c / C, r / R]
                    ps = [(q, ww) for q, ww in ((bone, 1 - w), (b2, w)) if ww > 1e-4]; v.append([(q, X - s.pos[q][0], Y - s.pos[q][1], ww) for q, ww in ps])
            for r in range(R):
                for c in range(C): i = r * (C + 1) + c; tri += [i, i + 1, i + C + 2, i, i + C + 2, i + C + 1]
            att = ("mesh", uv, tri, v)
        else: att = ("region", x - bx, y - by, im.width, im.height, 1., 1.)
        s.slots.append(dict(n=n, bone=bone, att=att, add=add, hide=hide))
    def round(s, n, bone, arr, R, add=False, hide=True, size=None):
        """a straightened disc centred on its bone, drawn `size` across (bone units)"""
        im = Image.fromarray(arr.round().astype(np.uint8)); s.imgs[n] = im; k = (size or 2 * R) / (2 * R)
        s.slots.append(dict(n=n, bone=bone, att=("region", 0, 0, im.width, im.height, k, k), add=add, hide=hide))
    def glow(s, n, bone, col, w, h, x=0, y=0):
        s.imgs.setdefault("glow", GLOW); s.slots.append(dict(n=n, bone=bone, att=("region", x, y, 128, 128, w / 128, h / 128), add=True, hide=True, col=col, tex="glow"))


yy, xx = np.mgrid[0:128, 0:128]; g = np.clip(1 - np.hypot(xx - 63.5, yy - 63.5) / 63, 0, 1); g = g * g * (3 - 2 * g)
GLOW = Image.fromarray(np.dstack([np.full((128, 128, 3), 255), g * 255]).astype(np.uint8))


# ---------------------------------------------------------------- shared whole-picture moves (art bone): rot, x, y, sx, sy
def pop(t, big=.13, at=.2):
    s = K(t, (0, 0), (at * .7, -.06), (at + .12, big), (at + .32, big * .55), (1.25, big * .5), (1.55, -.02), (1.7, 0))
    return s
def landing(t, drop=7, sq=.09):
    q = K(t, (0, 0), (.07, 1), (.2, -.45), (.34, .16), (.5, 0)); return 0, 0, -drop * q, 1 + sq * q, 1 - sq * q
def still(*_): return {}, {}
D = 1.6


# ---------------------------------------------------------------- the symbols
def red(a): return np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2]) - 45) / 30, 0, 1) * np.clip((a[..., 0] * .42 - a[..., 1]) / 14 + .5, 0, 1) * (a[..., 3] > 60)
def shut(m, r): return cv2.morphologyEx(m.astype(np.float32), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
def veins(a): return np.clip((a[..., 0] - a[..., 2] - 110) / 60, 0, 1) * np.clip((a[..., 0] - 205) / 35, 0, 1) * np.clip((a[..., 1] - 110) / 50, 0, 1)
def blur(m, r): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), r)


def h1(r):
    p = registered("H1"); st = r.st; vis = (st[..., 3] > 30).astype(np.float32); under = over(p["bowl"], p["guard"]); ms = {}
    for n, hx in (("wl", 318), ("wr", 938)):
        m = vis * (1 - blur(grow(solid(under[..., 3]), 4), 1))
        # the bowl's and guard's own gold stay on the helmet: a wing owns everything outside its hinge
        side = np.clip((hx + 100 - XX) / 3, 0, 1) if n == "wl" else np.clip((XX - hx + 100) / 3, 0, 1)
        ms[n] = np.maximum(m * side, ell(hx, 640, 58, 88) * vis)
    allm = np.maximum(ms["wl"], ms["wr"]); hole = allm; base = st.copy(); u = under[..., 3:] / 255 * hole[..., None]
    base[..., :3] = st[..., :3] * (1 - hole[..., None]) + under[..., :3] * hole[..., None]; base[..., 3] = st[..., 3] * (1 - allm) + under[..., 3] * allm
    r.slot("base", "art", base)
    for n, hx, s in (("wl", 318, 1), ("wr", 938, -1)):
        r.bone(n, "art", hx, 640); r.bone("c" + n, n, hx, 800)
        r.slot(n, n, cut(st, ms[n]), mesh=("c" + n, lambda x, y: sm((y - 780) / 420)))
    r.bone("gem", "art", 620, 500); r.glow("gem", "gem", "ff5030", 120, 130)
    def beat(a, c): return {"wl": (a,), "wr": (-a,), "cwl": (c,), "cwr": (-c,)}
    def W(t):
        a = K(t, (0, 0), (.2, -13), (.36, 15), (.52, -7), (.7, 13), (.88, -5), (1.06, 7), (1.3, -2), (1.55, 0)); c = K(t, (0, 0), (.2, 9), (.4, -20), (.58, 10), (.78, -16), (.98, 8), (1.2, -7), (1.45, 2), (1.65, 0))
        up = K(t, (0, 0), (.18, -7), (.38, 15), (.54, 9), (.74, 19), (1.0, 12), (1.24, -5), (1.42, 1), (1.6, 0)); sc = 1 + pop(t, .1)
        return {"art": (0, 0, up, sc, sc), **beat(a, c)}, {"gem": .6 * win(t, .3, 1.3, .25)}
    def L(t): e = 1 - cl(t / .7); return {"art": landing(t), **beat(-ring(t, .02, 12, 2.6, 5) * e, ring(t, .06, 16, 2.4, 4) * e)}, {}
    def I(t): b = math.sin(math.pi * t / 2.4); return beat(5 * math.sin(math.pi * 2 * t / 2.4) * b, 7 * math.sin(math.pi * 2 * t / 2.4 - .9) * b), {}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return beat(8 * b, -9 * math.sin(2 * math.pi * t / D) * b), {"gem": .4 * b}
    def T(t): b = math.sin(math.pi * t / 1.5); return beat(4 * math.sin(4 * math.pi * t / 1.5) * b, 5 * math.sin(4 * math.pi * t / 1.5 - .8) * b), {"gem": .4 * b * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=T)


def h2(r):
    st = r.st; r.bone("grip", "art", 620, 1130); r.slot("base", "grip", st)
    v = blur(veins(st) * grow(ell(620, 420, 430, 330), 0) * (YY < 830), 2); r.slot("hot", "grip", cut(st, v), add=True, hide=True)
    r.bone("edge", "grip", 620, 380); r.glow("heat", "edge", "ff7a1c", 400, 250)
    def W(t):
        a = K(t, (0, 0), (.3, 21), (.42, 23), (.56, -27), (.64, -21), (.72, -25), (1.0, -22), (1.34, 3), (1.52, -1), (1.68, 0)); hit = K(t, (.5, 0), (.57, 1), (.75, .75), (1.5, 0)); sh = ring(t, .56, 5, 9, 7) if t < 1.4 else 0
        sc = 1 + pop(t, .08, .28); return {"art": (0, sh, -8 * hit + sh * .6, sc, sc), "grip": (a,)}, {"hot": .9 * hit, "heat": .5 * hit}
    def L(t): q = landing(t, 9, .06); return {"art": q, "grip": (ring(t, .04, 9, 3, 5.5) * (1 - t / .7),)}, {"hot": .5 * win(t, .02, .5, .1)}
    def I(t): b = math.sin(math.pi * t / 2.4) ** 2; return {"grip": (3 * math.sin(2 * math.pi * t / 2.4) * b,)}, {"hot": .6 * b}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return {"grip": (-5 * b,)}, {"hot": .8 * b, "heat": .3 * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"grip": (1.6 * math.sin(t * 25.13) * math.sin(math.pi * t / 1.5),)}, {"hot": .7 * math.sin(math.pi * t / 1.5) ** 2}))


def h3(r):
    p = registered("H3"); st = r.st; vis = (st[..., 3] > 60).astype(np.float32)
    # cord, tassels and cloth: everything crimson plus its gold trim, below the horn's belly line
    belly = poly([(0, 640), (195, 640), (195, 470), (300, 470), (330, 660), (560, 800), (860, 780), (975, 640), (975, 470), (1090, 470), (1090, 640), (1254, 640), (1254, 1254), (0, 1254)], .8)
    m = np.maximum(shut(red(st), 9), 0); m = np.maximum(m, vis * (YY > 835)) * belly; m = np.maximum(m, vis * np.maximum(ell(238, 800, 66, 100), ell(1030, 720, 50, 85)))
    m = np.clip(blur((m > .5) * vis, .8) * 1.3 - .1, 0, 1); horn = solid(p["horn"][..., 3])
    base = st.copy(); hole = m[..., None]; inn = grow(m, -3)[..., None]; base[..., :3] = st[..., :3] * (1 - inn) + p["horn"][..., :3] * inn; base[..., 3] = st[..., 3] * (1 - m) + 255 * horn * m * (YY < 835)
    r.slot("base", "art", base)
    r.bone("hang", "art", 620, 560); r.bone("swing", "hang", 620, 900); r.slot("cord", "hang", cut(st, m), mesh=("swing", lambda x, y: sm((y - 640) / 480)))
    r.bone("mouth", "art", 215, 280); mm = ell(218, 283, 178, 178, soft=8); r.slot("call", "art", flat((255, 150, 40), blur(ell(205, 290, 120, 160, 38), 14) * .9), add=True, hide=True)
    r.glow("blow", "mouth", "ffb450", 230, 230, -20, 20)
    def call(t): return win(t, .3, .52, .07) + win(t, .56, .78, .07) + win(t, .82, 1.2, .1)
    def W(t):
        a = K(t, (0, 0), (.16, 6), (.34, -13), (1.14, -11), (1.32, 4), (1.52, -1), (1.66, 0)); b = call(t); sc = 1 + pop(t, .09) + .035 * b
        sw = K(t, (0, 0), (.2, -9), (.4, 26), (.6, 8), (.8, 20), (1.0, 6), (1.24, -16), (1.46, 6), (1.66, 0)); return {"art": (a, 5 * b, 4 * b, sc, sc), "swing": (0, sw, 0)}, {"call": .75 * b, "blow": .55 * b}
    def L(t): e = 1 - cl(t / .7); return {"art": (ring(t, .03, 5, 3, 6) * e, *landing(t)[1:]), "swing": (0, ring(t, .05, 24, 2.4, 3.6) * e, 0)}, {}
    def I(t): b = math.sin(math.pi * t / 2.4); return {"swing": (0, 12 * math.sin(2 * math.pi * t / 2.4) * b, 0)}, {}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return {"art": (-3 * b,), "swing": (0, 9 * math.sin(2 * math.pi * t / D) * b, 0)}, {"call": .5 * b, "blow": .3 * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"swing": (0, 7 * math.sin(4 * math.pi * t / 1.5) * math.sin(math.pi * t / 1.5), 0)}, {"call": .4 * math.sin(math.pi * t / 1.5) ** 2}))


def h4(r):
    p = registered("H4"); st = r.st; vis = (st[..., 3] > 60).astype(np.float32)
    lo, hi = st[..., :3].min(2), st[..., :3].max(2); fo = shut(np.clip((lo - 95) / 40, 0, 1) * np.clip((115 - hi + lo) / 40, 0, 1) * (YY < 205) * (XX > 395) * (XX < 975), 7)
    k, lab, sts, _ = cv2.connectedComponentsWithStats((fo > .5).astype(np.uint8)); fo = blur(grow((lab == 1 + np.argmax(sts[1:, 4])).astype(np.float32), 3), 1.4) * vis
    # the scarf's free end: it only meets the cup along the knot
    tl = poly([(748, 700), (860, 690), (1000, 720), (1254, 800), (1254, 1254), (930, 1130), (905, 1010), (790, 960), (735, 860)], .8); tk = 1 - grow(tl, -5) * (XX > 762)
    liq = p["liquid"]; base = put(st, over(cut(st, (1 - grow(fo, 3))), cut(liq, grow(fo, 4) * (liq[..., 3] > 0))), grow(fo, -2) * ell(618, 146, 330, 78)); base[..., 3] = np.where(YY < 205, st[..., 3] * (1 - fo * (1 - ell(618, 146, 372, 100))), base[..., 3])
    base = cut(base, tk)
    r.slot("base", "art", base); r.bone("sc0", "art", 770, 830); r.bone("sc1", "sc0", 1000, 960); r.slot("scarf", "sc0", cut(st, tl), mesh=("sc1", lambda x, y: sm((x - 790) / 360)))
    r.bone("foam", "art", 640, 170); r.slot("foam", "foam", cut(st, fo)); r.slot("shine", "art", cut(st, ell(618, 146, 330, 80, soft=20)), add=True, hide=True); r.bone("top", "art", 618, 130); r.glow("gold", "top", "ffb63c", 330, 190)
    def W(t):
        a = K(t, (0, 0), (.18, -5), (.4, 17), (.62, 13), (.82, -13), (1.02, -10), (1.24, 4), (1.44, -1), (1.62, 0)); y = K(t, (0, 0), (.18, -6), (.4, 14), (.8, 10), (1.1, 8), (1.26, -5), (1.5, 0)); sc = 1 + pop(t, .1)
        f = K(t, (0, 0), (.3, .1), (.44, 1), (.62, .45), (.86, .9), (1.1, .3), (1.5, 0)); w = K(t, (0, 0), (.2, -8), (.42, 30), (.6, 8), (.84, 26), (1.04, -6), (1.26, 14), (1.48, -3), (1.66, 0))
        return {"art": (a, 0, y, sc, sc), "foam": (-a * .45, 0, 5 * f, 1 + .05 * f, 1 + .34 * f), "sc1": (w, 0, 5 * f), "sc0": (w * .22,)}, {"shine": .5 * f, "gold": .45 * f}
    def L(t): e = 1 - cl(t / .7); f = max(0, ring(t, .06, 1, 2, 5)) * e; return {"art": landing(t), "foam": (0, 0, 6 * f, 1, 1 + .5 * f), "sc1": (ring(t, .04, 22, 2.4, 4) * e,)}, {}
    def I(t): b = math.sin(math.pi * t / 2.4); return {"sc1": (10 * math.sin(2 * math.pi * t / 2.4) * b,), "foam": (0, 0, 2.2 * b * b, 1, 1 + .1 * b * b)}, {"shine": .25 * b * b}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return {"sc1": (11 * math.sin(2 * math.pi * t / D) * b,), "foam": (0, 0, 3 * b, 1, 1 + .14 * b)}, {"shine": .4 * b, "gold": .3 * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"foam": (0, 0, 3 * abs(math.sin(math.pi * 2 * t / 1.5)), 1, 1 + .16 * abs(math.sin(math.pi * 2 * t / 1.5)))}, {"shine": .4 * math.sin(math.pi * t / 1.5) ** 2}))


def gate(r):
    p = registered("S"); st = r.st; rd = shut(red(st), 5) * ((XX < 345) | (XX > 898)); X = {"dl": 292, "dr": 950}; ms = {}
    for n in X: m = solid(p[n][..., 3]) * (1 - rd); ms[n] = np.clip(blur(cv2.morphologyEx((shut(m, 9) * (1 - rd) > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), 1) * 1.4 - .2, 0, 1)
    both = np.maximum(ms["dl"], ms["dr"]); r.slot("base", "art", put(st, p["light"], grow(both, -3)))
    fire = cut(st, blur(poly([(590, 270), (655, 270), (660, 1130), (585, 1130)], 3), 4)); r.slot("fire", "art", fire, add=True, hide=True)
    r.bone("light", "art", 622, 740); r.glow("glow", "light", "ffa030", 250, 440)
    for n, x in X.items(): r.bone(n, "art", x, 700); r.slot(n, n, cut(st, ms[n]))
    def leaf(o): return {"dl": (0, 0, 0, 1 - o, 1 + .05 * o), "dr": (0, 0, 0, 1 - o, 1 + .05 * o)}
    def W(t):
        o = K(t, (0, 0), (.16, -.05), (.44, .62), (.56, .54), (1.12, .58), (1.32, -.05), (1.4, .06), (1.5, 0)); g = K(t, (.14, 0), (.5, 1), (1.1, .85), (1.34, .1), (1.6, 0)); sc = 1 + pop(t, .13); sh = ring(t, 1.32, 3.5, 9, 9) if 1.32 < t < 1.66 else 0
        return {"art": (0, sh, 0, sc, sc), **leaf(o)}, {"glow": .13 * g, "fire": .1 * g}
    def L(t): e = 1 - cl(t / .7); return {"art": landing(t, 9, .08), **leaf(.16 * abs(ring(t, .04, 1, 2.6, 4.5)) * e)}, {"glow": .16 * win(t, .03, .6, .12)}
    def I(t): b = math.sin(math.pi * cl((t - .3) / 1.8)) ** 2; return leaf(.1 * b), {"glow": .12 * b, "fire": .12 * b}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return leaf(.2 * b), {"glow": .15 * b, "fire": .13 * b}
    def T(t): b = math.sin(math.pi * t / 1.5) ** 2; return {"art": (.7 * math.sin(t * 40) * b,), **leaf(.07 * b * (1 + math.sin(t * 25.13)))}, {"glow": .15 * b, "fire": .13 * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=T)


def wild(r):
    j = r.name == "w_freya"; p = registered(SRC[r.name]); st = r.st; c = (625, 600) if j else (r.cx, r.cy)
    figure = np.clip(blur((solid(p["figure"][..., 3]) > .4).astype(np.float32), 1) * 1.5 - .25, 0, 1)
    SH = ((627, 172), (922, 291), (1056, 580), (953, 878), (627, 1025), (301, 878), (200, 580), (332, 291))
    if j: props = [ell(x, y, 98, 84) for x, y in SH]
    else: props = [ell(c[0] + 470 * math.sin(a), c[1] - 470 * math.cos(a), 34, 84, math.degrees(a)) for a in (math.radians(30 * i) for i in range(12))]
    pm = np.maximum.reduce(props) * (1 - figure)
    gl = p["glass"].copy(); gl[..., :3] *= .92
    r.slot("base", "art", put(st, gl, np.maximum(grow(figure, 2), pm) * ell(r.cx, r.cy, 520, 520, soft=5)))
    lum = st[..., :3].max(2); ink = pm * (np.clip(blur(shut((lum > 88) * (pm > .5), 9 if j else 4), 1.2) * 1.4 - .1, 0, 1)); 
    if j: ink = np.maximum(ink, np.maximum.reduce([ell(x, y, 63, 63) for x, y in SH]) * (1 - figure))
    r.bone("ring", "art", *c); r.slot("ring", "ring", cut(st, ink)); r.slot("ringhot", "ring", cut(st, ink), add=True, hide=True)
    hx, hy = (760, 470) if j else (700, 470); r.bone("fig", "art", 600, 900); r.bone("hair", "fig", hx, hy)
    wf = (lambda x, y: sm((x - 740) / 170) * sm((y - 400) / 260)) if j else (lambda x, y: sm((x - 660) / 360) * sm((y - 400) / 240))
    r.slot("figure", "fig", cut(st, figure), mesh=("hair", wf)); r.slot("flash", "fig", cut(st, figure), add=True, hide=True, mesh=("hair", wf))
    rm = np.clip(ell(r.cx, r.cy, 590, 598) - ell(r.cx, r.cy, 528, 534), 0, 1); r.slot("edge", "art", cut(st, blur(rm, 3)), add=True, hide=True)
    def hair(t, a, d): return a * math.sin(4 * math.pi * t / d) * math.sin(math.pi * t / d)
    def W(t):
        sc = 1 + pop(t, .14); e = K(t, (.2, 0), (.62, 1), (1.05, .9), (1.6, 0)); wh = K(t, (0, 0), (.18, 5), (.42, -12), (.7, -3), (.95, -10), (1.2, 4), (1.45, -1.5), (1.7, 0)); fg = K(t, (0, 1), (.2, .97), (.36, 1.07), (1.2, 1.04), (1.55, 1), (1.7, 1))
        # spears: one long wheel; shields: click round an eighth at a time
        turn = -360 * sm((t - .15) / 1.2) if not j else -45 * sum(sm((t - .2 - .24 * i) / .13) for i in range(5)) - 135 * sm((t - 1.36) / .26)
        rs_ = 1 + .05 * win(t, .2, 1.3, .2); return {"art": (K(t, (0, 0), (.18, -4), (.4, 4), (.9, 2), (1.3, -1), (1.7, 0)), 0, 0, sc, sc), "hair": (wh,), "fig": (0, 0, 0, fg, fg), "ring": (turn, 0, 0, rs_, rs_)}, {"edge": .55 * e, "flash": .28 * e, "ringhot": .45 * e}
    def L(t): e = 1 - cl(t / .7); return {"art": landing(t, 8, .07), "hair": (-ring(t, .04, 8, 2.4, 5) * e,), "ring": (-(45 if j else 30) * sm(t / .42) + ring(t, .42, 3, 5, 12) * e,)}, {"ringhot": .4 * win(t, .02, .55, .1)}
    def I(t): return {"hair": (hair(t, 3, 2.4),), "ring": (-(45 if j else 30) * sm((t - .7) / .9),)}, {}
    def O(t): e = math.sin(math.pi * t / D) ** 2; return {"hair": (hair(t, 5, D),)}, {"edge": .5 * e, "flash": .2 * e, "ringhot": .3 * e}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"hair": (hair(t, 4, 1.5),)}, {"edge": .4 * math.sin(math.pi * t / 1.5) ** 2, "ringhot": .4 * math.sin(math.pi * t / 1.5) ** 2}))


def letter(r):
    n = r.name; p = registered(SRC[n]); st = r.st; vis = (st[..., 3] > 40)
    ms = [solid(p[k][..., 3]) * vis for k in ("metal", "metal2") if k in p]
    if n == "l3": ms = [np.maximum(ms[0], solid(p["tail"][..., 3]) * vis)]
    if n == "l2":  # the ribbon belongs to the letter
        rb = shut(red(st) * ell(620, 620, 520, 480) * (XX > 195) * (XX < 1112), 12); k, lab, s4, _ = cv2.connectedComponentsWithStats((rb > .5).astype(np.uint8)); rb = np.isin(lab, [i for i in range(1, k) if s4[i, 4] > 2500]).astype(np.float32)
        ms = [np.clip(blur(shut(np.maximum(ms[0], grow(rb, 7)) > .5, 6), 1) * 1.4 - .2, 0, 1) * vis]
    if n == "l4": ms = [np.clip(blur(shut(ms[0] > .5, 5), 1) * 1.4 - .2, 0, 1) * vis]
    allm = np.maximum.reduce(ms)
    # low pays stand back: their plates are darker and quieter than the high symbols, the letter keeps its light
    q = {"l1": .8, "l2": .8, "l3": .68, "l4": .72, "l5": .66}[n]; g = st[..., :3].mean(2, keepdims=True)
    dim = lambda a: np.concatenate([(a[..., :3] * .82 + a[..., :3].mean(2, keepdims=True) * .18) * q, a[..., 3:]], 2)
    st = dim(st) * (1 - allm[..., None]) + st * allm[..., None]; st[..., 3] = r.st[..., 3]; r.st = st
    bk = dim(p["back"]); back = np.where(bk[..., 3:] > 30, bk, flat((34, 22, 16), np.ones((N, N))))
    lift = [solid(p[k][..., 3]) * vis * (1 - allm) * (np.abs(XX - 624) > 392) for k in ("wl", "wr")] if n == "l3" else []
    # the plate is rebuilt well past the letter's edge, so nothing of the painted letter or its hard shadow stays behind when
    # it moves; a soft contact shadow is laid back in, and the still is this same composite
    inside = grow(vis.astype(np.float32), -3); hole = np.maximum(blur(grow(allm, 24), 7), blur(grow(np.maximum.reduce([*lift, 0 * allm]), 12), 4)) * inside
    base = put(st, cut(back, vis.astype(np.float32)), hole); sh = blur(cv2.warpAffine(allm.astype(np.float32), np.float32([[1, 0, 8], [0, 1, 14]]), (N, N)), 13); base[..., :3] *= 1 - .42 * sh[..., None]
    r.slot("base", "art", base)
    for i, m in enumerate(lift): r.bone(f"w{i}", "art", (150, 1098)[i], 780); r.slot(f"w{i}", f"w{i}", cut(st, m))
    P = {"l1": [(620, 1040)], "l2": [(560, 700)], "l3": [(590, 560)], "l4": [(640, 620)], "l5": [(370, 940), (790, 940)]}[n]
    x0, y0, x1, y1 = box(st); w = (y1 - y0) / 4; vn = veins(st)
    for i, (m, c) in enumerate(zip(ms, P)): r.bone(f"m{i}", "art", *c); r.slot(f"m{i}", f"m{i}", cut(st, m))
    # the metal in the cracks brightens from the foot up; it rides on the letter
    for i in range(4):
        band = np.clip(1 - abs(YY - y1 + w * (i + .5)) / w, 0, 1)
        for k, m in enumerate(ms): r.slot(f"n{i}{k}", f"m{k}", cut(st, np.clip(blur(vn * m, 2.5) * 1.5, 0, 1) * band), add=True, hide=True)
    NK = [(i, k) for i in range(4) for k in range(len(ms))]
    def run(t, a, d=.12, hold=.34): return {f"n{i}{k}": .9 * K(t, (a + i * d, 0), (a + i * d + .08, 1), (a + i * d + hold, .55), (a + i * d + hold + .4, 0)) for i, k in NK}
    even = lambda v: {f"n{i}{k}": v for i, k in NK}
    def W(t):
        sc = 1 + pop(t, .1); b = {"art": (0, 0, 0, sc, sc)}; s = run(t, .26)
        if n == "l1":
            y = K(t, (0, 0), (.1, -3), (.26, 26), (.38, 0), (.46, 0), (.62, 17), (.74, 0), (1.7, 0)); sq = K(t, (0, 0), (.1, .07), (.26, -.05), (.385, .13), (.5, 0), (.62, -.03), (.745, .09), (.9, 0))
            b["m0"] = (K(t, (0, 0), (.26, 7), (.38, 0), (.62, -5), (.74, 0)), 0, y, 1 + sq, 1 - sq); b["art"] = (0, 0, -5 * (win(t, .37, .5, .05) + .7 * win(t, .73, .86, .05)), sc, sc)
        elif n == "l2":
            x = K(t, (0, 0), (.24, -17), (.34, 20), (.42, 13), (.56, 15), (.74, -12), (.84, 20), (.92, 13), (1.12, 13), (1.36, -2), (1.5, 0)); b["m0"] = (K(t, (0, 0), (.24, 8), (.34, -9), (.56, -6), (.74, 6), (.84, -8), (1.12, -5), (1.36, 1), (1.5, 0)), x, x * .3, 1 + abs(x) * .003, 1 - abs(x) * .002)
        elif n == "l3":
            f = K(t, (0, 0), (.16, -9), (.34, 17), (.5, -5), (.68, 15), (.86, -4), (1.04, 11), (1.3, -2), (1.5, 0)); b["w0"] = (f,); b["w1"] = (-f,)
            y = K(t, (0, 0), (.16, -5), (.4, 11), (.55, 8), (.74, 17), (1.1, 13), (1.3, -4), (1.48, 0)); z = 1 + max(0, y) * .008; b["m0"] = (K(t, (0, 0), (.4, 4), (.75, -4), (1.1, 2), (1.4, 0)), 0, y, z, z)
        elif n == "l4":
            u = sm((t - .16) / .84); z = 1 + .12 * win(t, .12, 1.1, .18); b["m0"] = (K(t, (0, 0), (.14, 3), (.5, -6), (1.0, 4), (1.2, -2), (1.38, 0)), 0, 8 * win(t, .12, 1.1, .2), z * math.cos(2 * math.pi * u) if 0 < u < 1 else z, z)
        else:
            x = K(t, (0, 0), (.24, 15), (.34, -7), (.42, 2), (.5, 0), (.68, 12), (.77, -6), (.85, 1), (.92, 0)); k = win(t, .32, .42, .04) + win(t, .75, .86, .04)
            b["m0"] = (.55 * x, -x, 0, 1, 1); b["m1"] = (-.55 * x, x, 0, 1, 1); b["art"] = (0, 0, 4 * k, sc + .02 * k, sc + .02 * k)
        return b, s
    def L(t):
        e = 1 - cl(t / .7); b = {"art": landing(t, 6, .07)}
        if n == "l1": b["m0"] = (0, 0, 15 * K(t, (0, 0), (.09, 1), (.22, 0), (.3, .3), (.4, 0)))
        elif n == "l2": b["m0"] = (ring(t, .03, 4, 3.6, 5) * e, ring(t, .03, 11, 3.6, 5) * e, 0)
        elif n == "l3": a = ring(t, .02, 14, 2.6, 5) * e; b["w0"] = (a,); b["w1"] = (-a,); b["m0"] = (0, 0, 7 * abs(ring(t, .04, 1, 2, 5)) * e)
        elif n == "l4": b["m0"] = (ring(t, .03, 9, 2.6, 4.5) * e, 0, 0, 1 - .16 * abs(ring(t, .03, 1, 2.2, 4)) * e, 1)
        else: x = 9 * K(t, (0, 0), (.08, 1), (.18, -.5), (.3, .2), (.42, 0)); b["m0"] = (0, -x, 0); b["m1"] = (0, x, 0)
        return b, {}
    def I(t):
        e = math.sin(math.pi * t / 2.4) ** 2; v = math.sin(2 * math.pi * t / 2.4) * e
        b = {"l1": {"m0": (1.6 * v, 0, 3 * e)}, "l2": {"m0": (-2 * v, 3.4 * v, 0)}, "l3": {"w0": (6 * v,), "w1": (-6 * v,)}, "l4": {"m0": (3.4 * v,)}, "l5": {"m0": (0, -2.6 * e, 0), "m1": (0, 2.6 * e, 0)}}[n]
        return b, even(.5 * e)
    def O(t): return {}, even(.75 * math.sin(math.pi * t / D) ** 2)
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({}, even(.5 * math.sin(math.pi * t / 1.5) ** 2)))


MAKE = dict(h1=h1, h2=h2, h3=h3, h4=h4, s=gate, w=wild, w_freya=wild, l1=letter, l2=letter, l3=letter, l4=letter, l5=letter)
DUR = dict(win=1.7, land=.7, idle=2.4, win_loop=1.6, tease=1.5)


# ---------------------------------------------------------------- output
def pack(imgs):
    best = None
    for W in (512, 640, 768, 1024):
        x = y = h = 0; at = {}
        for n, im in sorted(imgs.items(), key=lambda q: -q[1].height):
            w, hh = im.width + 4, im.height + 4
            if w > W: break
            if x + w > W: x, y, h = 0, y + h, 0
            at[n] = (x + 2, y + 2); x += w; h = max(h, hh)
        else:
            if best is None or W * (y + h) < best[0]: best = (W * (y + h), W, y + h, at)
    return best[1:]


def thin(keys):
    """drop keys a straight line already gives"""
    out = [keys[0]]
    for i in range(1, len(keys) - 1):
        a, b, c = out[-1], keys[i], keys[i + 1]; u = (b[0] - a[0]) / (c[0] - a[0])
        if any(abs(x + (z - x) * u - y) > 2e-3 for x, y, z in zip(a[1:], b[1:], c[1:])): out.append(b)
    return out + [keys[-1]]


def build(name):
    r = Rig(name); MAKE[name](r); out = RIGS / name; out.mkdir(parents=True, exist_ok=True)
    # the reel still IS the rig at rest, so nothing jumps when a clip takes over; `was` is the painted symbol it came from
    was = r.tex(r.st).crop((32, 32, 32 + S, 32 + S)); whole = Image.fromarray(render(r, *still())); whole.save(STILLS / f"{name}.png")
    W, H, at = pack(r.imgs); page = Image.new("RGBA", (W, H)); txt = [f"{name}.png", f"size:{W},{H}", "filter:Linear,Linear", "pma:false"]
    for n, (x, y) in at.items(): page.paste(r.imgs[n], (x, y)); txt += [n, f"bounds:{x},{y},{r.imgs[n].width},{r.imgs[n].height}"]
    page.save(out / f"{name}.png"); (out / f"{name}.atlas").write_text("\n".join(txt) + "\n", encoding="utf-8", newline="\n")
    f = lambda v: round(float(v), 4); ids = {b[0]: i for i, b in enumerate(r.bones)}
    bones = [{"name": n, **({"parent": p} if p else {}), "x": f(x), "y": f(y), **s} for n, p, x, y, s in r.bones]
    slots, skin = [], {}
    for s in r.slots:
        c = s.get("col", "ffffff") + ("00" if s["hide"] else "ff"); slots.append({"name": s["n"], "bone": s["bone"], "color": c, "attachment": s["n"], **({"blend": "additive"} if s["add"] else {})})
        a = s["att"]; path = {"path": s["tex"]} if "tex" in s else {}
        if a[0] == "region": skin[s["n"]] = {s["n"]: {**path, "x": f(a[1]), "y": f(a[2]), "width": a[3], "height": a[4], "scaleX": f(a[5]), "scaleY": f(a[6])}}
        else:
            v = []
            for ps in a[3]:
                v.append(len(ps))
                for q, x, y, w in ps: v += [ids[q], f(x), f(y), round(w, 5)]
            skin[s["n"]] = {s["n"]: {"type": "mesh", "uvs": [f(u) for u in a[1]], "triangles": a[2], "vertices": v, "hull": 48, "width": r.imgs[s["n"]].width, "height": r.imgs[s["n"]].height}}
    anims = {}
    for an, fn in r.acts.items():
        d = DUR[an]; fr = [min(d, i / FPS) for i in range(math.ceil(d * FPS - 1e-6) + 1)]; pose = [fn(t) for t in fr]
        B, Z = {}, {}
        for bn in sorted({b for p, _ in pose for b in p}):
            v = [(*p.get(bn, ()), *((0, 0, 0, 1, 1)[len(p.get(bn, ())):])) for p, _ in pose]; ch = {}
            if any(abs(q[0]) > 1e-4 for q in v): ch["rotate"] = [{"time": f(k[0]), "value": f(k[1])} for k in thin([(t, q[0]) for t, q in zip(fr, v)])]
            if any(abs(q[1]) + abs(q[2]) > 1e-4 for q in v): ch["translate"] = [{"time": f(k[0]), "x": f(k[1]), "y": f(k[2])} for k in thin([(t, q[1], q[2]) for t, q in zip(fr, v)])]
            if any(abs(q[3] - 1) + abs(q[4] - 1) > 1e-5 for q in v): ch["scale"] = [{"time": f(k[0]), "x": f(k[1]), "y": f(k[2])} for k in thin([(t, q[3], q[4]) for t, q in zip(fr, v)])]
            if ch: B[bn] = ch
        for sl in r.slots:
            n = sl["n"]; base = 0. if sl["hide"] else 1.; v = [cl(p[1].get(n, base)) for p in pose]
            if any(abs(q - base) > 1e-3 for q in v):
                c = sl.get("col", "ffffff"); Z[n] = {"rgba": [{"time": f(k[0]), "color": c + format(round(k[1] * 255), "02x")} for k in thin(list(zip(fr, v)))]}
        # every clip must begin and end on the picture
        for t in (0, -1):
            p, s = pose[t]
            for bn, q in p.items():
                q = (*q, *((0, 0, 0, 1, 1)[len(q):])); free = bn in ("spf", "ring", "fan", "rim")
                e = (0 if free else abs(q[0])) + abs(q[1]) + abs(q[2]) + 50 * (abs(q[3] - 1) + abs(q[4] - 1))
                if e > .08: print(f"  !! {name} {an} {bn} off rest at {'start' if t == 0 else 'end'}: {q}")
            for sl in r.slots:
                if abs(s.get(sl["n"], 0. if sl["hide"] else 1.) - (0. if sl["hide"] else 1.)) > .02: print(f"  !! {name} {an} slot {sl['n']} off rest")
        anims[an] = {"bones": B, "slots": Z}
    doc = {"skeleton": {"hash": name, "spine": "4.2.74", "x": -S / 2, "y": -S / 2, "width": S, "height": S, "fps": FPS}, "bones": bones, "slots": slots, "skins": [{"name": "default", "attachments": skin}], "animations": anims}
    (out / f"{name}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    rest = render(r, *still()); whole = was; d = np.abs(np.asarray(whole).astype(int) - rest.astype(int)); d = (d * (np.maximum(np.asarray(whole)[..., 3:], rest[..., 3:]) > 8)).max(2)
    sheet = Image.new("RGB", (10 * 200, 2 * 200), (38, 40, 46))
    for i in range(20):
        an, t = ("win", .1 + i * .11) if i < 14 else ("land", (i - 14) * .1 + .05)
        im = Image.fromarray(render(r, *r.acts[an](t))).resize((196, 196), Image.LANCZOS); sheet.paste(im, (i % 10 * 200, i // 10 * 200), im)
    sheet.save(TMP / f"act_{name}.png")
    return f"{name}: page {W}x{H}, {len(r.slots)} slots, rest vs still: max {d.max()}, over 24: {(d > 24).sum()} px, json {(out / f'{name}.json').stat().st_size // 1024} KB"


def render(r, pb, ps):
    """the same pose composited here (for check sheets and the rest test)"""
    Ms = {}
    for n, parent, x, y, s in r.bones:
        q = pb.get(n, ()); rot, tx, ty, sx, sy = (*q, *((0, 0, 0, 1, 1)[len(q):])); a = math.radians(rot); sx *= s.get("scaleX", 1)
        L = np.array([[math.cos(a) * sx, -math.sin(a) * sy, x + tx], [math.sin(a) * sx, math.cos(a) * sy, y + ty], [0, 0, 1]]); Ms[n] = Ms[parent] @ L if parent else L
    can = np.zeros((S, S, 4), np.float32); T = np.array([[1, 0, S / 2], [0, -1, S / 2], [0, 0, 1.]])
    for s in r.slots:
        al = cl(ps.get(s["n"], 0. if s["hide"] else 1.))
        if al < .004: continue
        im = np.asarray(r.imgs[s.get("tex", s["n"])]).astype(np.float32).copy(); h, w = im.shape[:2]; im[..., :3] *= im[..., 3:] / 255
        if "col" in s: im[..., :3] *= np.array([int(s["col"][i:i + 2], 16) for i in (0, 2, 4)]) / 255
        a = s["att"]
        if a[0] == "region":
            M = T @ Ms[s["bone"]] @ np.array([[a[5], 0, a[1]], [0, a[6], a[2]], [0, 0, 1]]) @ np.array([[1, 0, -w / 2 + .5], [0, -1, h / 2 - .5], [0, 0, 1]])
            M[:2, 2] -= .5; o = cv2.warpAffine(im, M[:2].astype(np.float32), (S, S), flags=cv2.INTER_LINEAR)
        else:
            V = np.array([sum(ww * (Ms[q] @ np.array([x, y, 1]))[:2] for q, x, y, ww in p) for p in a[3]]); V = np.stack([V[:, 0] + S / 2, S / 2 - V[:, 1]], 1); C = 13
            # inverse of a gently bent grid: iterate the forward map
            gx = cv2.resize(V[:, 0].reshape(C, C).astype(np.float32), None, fx=1, fy=1); gy = V[:, 1].reshape(C, C).astype(np.float32)
            o = np.zeros((S, S, 4), np.float32)
            src = np.float32([[c / 12 * w, q / 12 * h] for q in range(C) for c in range(C)])
            for q in range(12):
                for c in range(12):
                    i = [q * C + c, q * C + c + 1, q * C + c + C + 1, q * C + c + C]; d = V[i].astype(np.float32); x0, y0 = np.floor(d.min(0)).astype(int) - 1; x1, y1 = np.ceil(d.max(0)).astype(int) + 2
                    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, S), min(y1, S)
                    if x1 <= x0 or y1 <= y0: continue
                    M = cv2.getPerspectiveTransform(src[i] - .5, d - .5 - np.float32([x0, y0])); m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillConvexPoly(m, np.round((d - .5 - np.float32([x0, y0])) * 16).astype(np.int32), 1, shift=4)
                    pt = cv2.warpPerspective(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); o[y0:y1, x0:x1] = np.where(m[..., None] > 0, pt, o[y0:y1, x0:x1])
        o = o * al
        if s["add"]: can[..., :3] += o[..., :3]; can[..., 3] = np.maximum(can[..., 3], o[..., :3].max(2))
        else: can = can * (1 - o[..., 3:] / 255) + o
        can = can.clip(0, 255)
    al = can[..., 3:].clip(1, 255); can[..., :3] = (can[..., :3] * 255 / al).clip(0, 255)
    return can.round().astype(np.uint8)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(6) as ex:
        for line in ex.map(build, sys.argv[1:] or list(MAKE)): print(line)
