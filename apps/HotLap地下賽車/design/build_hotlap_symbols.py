"""HOT LAP symbols (2026-12-26): HL-E art -> reel stills (gbH1 ...) + Spine 4.2 rigs whose PARTS act (fangWin*).

The rest pose is the still exactly: every moving part is cut out of the still itself, and the picture under it is only
replaced (from the registered part sheets, hotlap_symbol_parts.py) well inside the part's edge. Acts are functions of
time, baked at 30 fps; every clip starts and ends at rest.
  H1 car       revs: rear squats, body trembles, wheels blur, headlamps blink twice, springs back and lunges
  H2 turbo     impeller spools up, the hot side glows red, blow-off kick
  H3 helmet    visor flips open, snaps shut, the helmet nods with it
  H4 wheel     rim spins, brakes hard, disc glows
  S  lights    three lamps go out, then light one by one
  W  Roxy      tread ring turns round the medallion, hair streams   W Jade  needle runs into the red, ponytail whips
  A plate jumps forward, the orange line runs across   K arm kicks   Q ring turns, tail flicks   J swings from its top
  10 the 1 knocks the 0 round
usage: python design/build_hotlap_symbols.py [names]   (default all)
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from hotlap_symbol_parts import N, TMP, box, load, over, pieces, registered  # noqa: E402

APP = Path(__file__).resolve().parents[1]
STILLS, RIGS = APP / "static/assets/sprites/bloomSymbols", APP / "static/assets/spines/bloomWins"
S, FPS = 384, 30
SRC = {"h1": "H1", "h2": "H2", "h3": "H3", "h4": "H4", "l1": "L1", "l2": "L2", "l3": "L3", "l4": "L4", "l5": "L5", "s": "S", "w": "W-roxy", "w_jade": "W-jade"}
FILL = {"h1": .99, "h2": .95, "h3": .93, "h4": .95, "s": .95, "w": .97, "w_jade": .97}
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
    s = K(t, (0, 0), (at * .62, -.105), (at + .09, big * 1.58), (at + .29, big * .5),
          (at + .49, big), (1.25, big * .72), (1.55, -.035), (1.7, 0))
    return s
def landing(t, drop=7, sq=.09):
    # Impact before the next reel stops. Follow with a lifted, expanding rebound, then settle.
    q = K(t, (0, 0), (.067, 1), (.2, -.78), (.335, .38), (.46, -.16), (.625, 0))
    lift = K(t, (0, 0), (.067, 0), (.2, 1), (.34, 0), (.46, .24), (.625, 0))
    return 0, 0, -drop * (2.05 * q - 1.35 * lift), 1 + sq * (1.45 * q + 1.64 * lift), 1 - sq * 1.95 * q
def still(*_): return {}, {}
D = 1.6


# ---------------------------------------------------------------- the symbols
def h1(r):
    st = r.st; F, B = (947, 787, 86, 187), (1192, 704, 42, 138)
    wf, wb = ell(*F), ell(*B); w = np.maximum(wf, wb)
    r.bone("body", "art", 200, 900); r.bone("wf", "art", *F[:2]); r.bone("wb", "art", *B[:2])
    r.bone("sqf", "wf", *F[:2], scaleX=.43); r.bone("spf", "sqf", *F[:2]); r.bone("ll", "body", 140, 665); r.bone("lr", "body", 680, 668)
    r.slot("well", "body", cut(flat((14, 12, 14), np.maximum(ell(947, 780, 92, 186), ell(1190, 704, 44, 140))), solid(st[..., 3]) * (YY < 880)))
    r.slot("wheels", "art", cut(st, grow(w, 3)))
    rim = (957, 786, 70, 163); R = round(163 * r.k); r.round("spin", "spf", disc(st, *rim, R, 46), R)
    r.slot("body", "body", cut(st, 1 - w))
    lamp = np.clip((st[..., 0] + st[..., 1] - 330) / 90, 0, 1) * np.maximum(ell(140, 665, 95, 70), ell(690, 668, 170, 80))
    r.slot("lamps", "body", cut(st, cv2.GaussianBlur(lamp, (0, 0), 3)), add=True, hide=True)
    r.glow("gl", "ll", "ffe2a0", 210, 130); r.glow("gr", "lr", "ffe2a0", 250, 150)
    blink = lambda t: win(t, .34, .5, .05) + win(t, .6, .82, .05)
    def rev(t, a):  # engine note through the shell
        return a * (math.sin(t * 74) * .6 + math.sin(t * 51) * .4)
    def W(t):
        q = K(t, (0, 0), (.26, 1), (1.02, 1.1), (1.13, -.75), (1.3, .35), (1.5, -.1), (1.7, 0)); on = win(t, .2, 1.1, .12)
        # Load the suspension, hold the rev, launch to camera-left and recover.
        lunge = K(t, (0, 0), (.24, 10), (.94, 13), (1.12, -30), (1.25, -28), (1.5, 4), (1.7, 0)); b = blink(t)
        sc = 1 + pop(t, .1, .24)
        bounce = K(t, (0, 0), (.23, -8), (.41, 3), (.94, -5), (1.12, 9), (1.28, -4), (1.46, 2), (1.7, 0))
        return {"art": (0, lunge, bounce, sc, sc), "body": (-4.4 * q, 0, -5 * q + rev(t, 1.6) * on), "spf": (-t * 900,)}, {"spin": on, "lamps": .9 * b, "gl": .7 * b, "gr": .8 * b}
    def L(t):
        q = K(t, (0, 0), (.09, 1), (.24, -.7), (.4, .3), (.58, 0))
        return {"body": (-2.6 * q, 0, -19 * q), "art": landing(t, 5, .063)}, {}
    def I(t):
        b = .6 * win(t, .36, .82, .16) + .85 * win(t, .94, 1.86, .29)
        return {"body": (-1.5 * b, 0, -5 * b + rev(t, .8) * b)}, {"lamps": b, "gl": .65 * b, "gr": .75 * b}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return {"body": (0, 0, rev(t, .8) * b)}, {"lamps": .5 * b, "gl": .45 * b, "gr": .5 * b}
    def T(t): b = math.sin(math.pi * t / 1.5) ** 2; return {"body": (-1.6 * b, 0, rev(t, 1) * b)}, {"lamps": .7 * b, "gl": .6 * b, "gr": .6 * b}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=T)


def h2(r):
    st = r.st; E = (830, 677, 211, 246); m = ell(*E)
    r.bone("sq", "art", *E[:2], scaleX=E[2] / E[3]); r.bone("fan", "sq", *E[:2]); r.bone("hotb", "art", 170, 900)
    r.slot("base", "art", put(st, flat((16, 17, 22), m), grow(m, -4)))
    R = round(E[3] * r.k)
    r.round("blades", "fan", disc(st, *E, R), R, hide=False, size=2 * E[3] * r.k)
    r.round("blur", "fan", disc(st, *E, R, 60), R)
    r.slot("rest", "art", cut(st, grow(m, 3)))
    warm = np.clip((st[..., 0] - st[..., 2] - 18) / 60, 0, 1) * (XX < 420)
    r.slot("hot", "art", cut(st, cv2.GaussianBlur(warm, (0, 0), 6)), add=True, hide=True)
    r.glow("heat", "hotb", "ff5a18", 230, 300)
    def spin(t, a, b, turns): u = cl((t - a) / (b - a)); return -360 * turns * (u * u * (3 - 2 * u))
    def W(t):
        run = win(t, .5, 1.25, .2); h = K(t, (.25, 0), (.8, 1), (1.12, 1), (1.6, 0)); kick = K(t, (0, 0), (1.06, 0), (1.14, 1), (1.3, -.4), (1.5, .12), (1.7, 0))
        sh = 2.2 * run; sc = 1 + pop(t, .12)
        return {"art": (-3.5 * kick + sh * .3 * math.sin(t * 80), 8 * kick + sh * math.sin(t * 69), sh * math.sin(t * 57), sc * (1 - .05 * kick), sc * (1 + .05 * kick)), "fan": (spin(t, .05, 1.65, 7),)}, \
            {"rest": 1 - win(t, 0, 1.7, .04), "blur": .85 * run, "hot": .5 * h, "heat": .38 * h}
    def turn(d, n): return lambda t: ({"fan": (spin(t, .1, d - .1, n),)}, {"rest": 1 - win(t, 0, d, .06)})
    def L(t): a = landing(t); return {"art": (ring(t, .05, 3, 4.2, 6) * (1 - t / .7), *a[1:]), "fan": (spin(t, .04, .66, 1),)}, {"rest": 1 - win(t, 0, .7, .04)}
    def O(t): b, s = turn(D, 2)(t); h = math.sin(math.pi * t / D) ** 2; return b, {**s, "hot": .4 * h, "heat": .28 * h}
    r.acts = dict(win=W, land=L, idle=turn(2.4, 1), win_loop=O, tease=turn(1.5, 2))


def h3(r):
    p = registered("H3"); st = r.st; vm = solid(p["visor"][..., 3]) * (st[..., 3] > 40)
    r.bone("visor", "art", 1043, 470)
    inner = over(flat((13, 12, 15), np.ones((N, N))), p["liner"], p["shell"])
    knob = ell(1043, 470, 74, 74); hole = np.maximum(vm - knob, 0)
    r.slot("shell", "art", put(st, cut(inner, (st[..., 3] > 40).astype(np.float32)), grow(hole, -4)))
    r.slot("visor", "visor", cut(st, vm)); r.slot("shine", "visor", cut(st, grow(vm, -6)), add=True, hide=True)
    def V(a): return (-a, 0, 0, 1 - .0022 * a, 1 - .0035 * a)
    def W(t):
        o = K(t, (0, 0), (.1, -1.5), (.3, 31), (.42, 27), (.52, 29), (.98, 29), (1.1, 0), (1.18, 3), (1.27, 0))
        nod = K(t, (0, 0), (.14, -3), (.34, 6), (.95, 4), (1.12, -5), (1.32, 2), (1.55, 0)); sc = 1 + pop(t, .13)
        return {"art": (nod, 0, K(t, (0, 0), (.3, 9), (1.0, 7), (1.12, -7), (1.35, 2), (1.6, 0)), sc, sc), "visor": V(o)}, {"shine": .75 * K(t, (1.04, 0), (1.12, 1), (1.6, 0)) + .35 * win(t, .16, .5, .12)}
    def L(t): q = landing(t); return {"art": (-ring(t, .02, 14, 2.6, 5) * (1 - t / .7), *q[1:]), "visor": V(17 * abs(ring(t, .06, 1, 2.4, 5)) * (1 - t / .7))}, {}
    def I(t):
        lift = K(t, (.28, 0), (.72, 1), (.88, .86), (1.42, .86), (1.65, 0), (1.78, .1), (1.98, 0))
        return {"art": (3 * lift, 0, 5 * lift), "visor": V(17 * lift)}, {"shine": .38 * win(t, 1.55, 2.1, .14)}
    def O(t): b = math.sin(math.pi * t / D) ** 2; return {"visor": V(10 * b), "art": (1.6 * b,)}, {}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"visor": V(8 * abs(math.sin(math.pi * 2 * t / 1.5)))}, {}))


def h4(r):
    p = registered("H4"); st = r.st; E = (515, 646, 425, 500); face = ell(*E)
    r.bone("sq", "art", *E[:2], scaleX=E[2] / E[3]); r.bone("rim", "sq", *E[:2])
    holes = over(flat((15, 14, 17), face), p["disc"], p["caliper"])
    r.slot("base", "art", put(st, cut(holes, face), grow(face, -4)))
    dm = ell(500, 640, 262, 318) * solid(p["disc"][..., 3])
    hot = flat((255, 70, 16), cv2.GaussianBlur(dm, (0, 0), 8)); hot[..., :3] *= (.45 + .55 * np.clip(p["disc"][..., :3].mean(2, keepdims=True) / 170, 0, 1))
    r.slot("hot", "art", hot, add=True, hide=True)
    sp = cut(st, solid(p["rim"][..., 3])); R = round(E[3] * r.k)
    r.round("rim", "rim", disc(sp, *E, R), R, hide=False, size=2 * E[3] * r.k); r.round("blur", "rim", disc(sp, *E, R, 40), R, size=2 * E[3] * r.k)
    r.slot("rest", "art", cut(st, grow(face, 3)))
    def W(t):
        u = cl((t - .08) / .92); a = -360 * 5 * (u * u * (1.6 - .6 * u)); a += ring(t, 1.0, 16, 3.4, 7) if t > 1 else 0
        run = win(t, .3, .98, .16); h = K(t, (.7, 0), (1.02, 1), (1.2, .9), (1.65, 0)); sc = 1 + pop(t, .12)
        lurch = K(t, (0, 0), (.2, 4), (.9, 5), (1.06, -11), (1.26, 4), (1.46, -1), (1.7, 0))
        hop = K(t, (.85, 0), (1, -9), (1.14, 13), (1.29, -4), (1.46, 2), (1.7, 0))
        return {"art": (lurch, -lurch * 1.65, hop, sc, sc), "rim": (a,)}, {"rest": 1 - win(t, 0, 1.7, .04), "blur": .9 * run, "hot": h}
    def L(t): q = landing(t); e = 1 - sm(t / .5); return {"art": (0, 26 * e * (1 - sm(t / .12) * 0) * 0, *q[2:]), "rim": (-180 * 2 * (1 - (1 - cl(t / .55)) ** 3) + ring(t, .52, 5, 4, 14),)}, {"rest": 1 - win(t, 0, .7, .04)}
    def I(t):
        a = K(t, (.2, 0), (.48, 14), (1.58, -372), (1.85, -357), (2.06, -360))
        return {"rim": (a,)}, {"rest": 1 - win(t, .1, 2.25, .12), "hot": .45 * win(t, 1.28, 2.2, .29)}
    def O(t): return {"rim": (-360 * sm(t / D),)}, {"rest": 1 - win(t, 0, D, .05)}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"rim": (-360 * sm(t / 1.5),)}, {"rest": 1 - win(t, 0, 1.5, .05)}))


def lamps(r):
    st = r.st; X = [230, 607, 988]
    red = np.clip((st[..., 0] - np.maximum(st[..., 1], st[..., 2]) - 45) / 40, 0, 1)
    lens = [cv2.GaussianBlur(cv2.morphologyEx(red * ell(x, 552, 152, 152, soft=3), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 1.2) for x in X]
    r.slot("base", "art", st)
    g = st[..., :3].mean(2, keepdims=True); dark = st.copy(); dark[..., :3] = np.clip(g * .62 + 8, 0, 255) * np.array([1.02, .98, 1.0])
    for i, x in enumerate(X):
        r.bone(f"b{i}", "art", x, 552); r.slot(f"d{i}", f"b{i}", cut(dark, lens[i]), hide=True)
    for i, x in enumerate(X):
        r.slot(f"f{i}", f"b{i}", cut(st, lens[i]), add=True, hide=True); r.glow(f"g{i}", f"b{i}", "ff2418", 215, 215)
    def lit(vals, gain=1.):  # 0 dark, 1 normal, 2 flaring
        o = {}
        for i, v in enumerate(vals): o[f"d{i}"] = 1 - cl(v); o[f"f{i}"] = .8 * cl(v - 1) * gain; o[f"g{i}"] = .7 * cl(v - 1) * gain
        return o
    step = lambda t, a: K(t, (a, 0), (a + .05, 2), (a + .42, 1))
    def W(t):
        off = 1 - sm((t - .06) / .08); v = [max(off, step(t, .32 + .2 * i)) for i in range(3)]
        al = K(t, (.98, 0), (1.06, 1), (1.6, 0)); sc = 1 + pop(t, .13); j = sum(ring(t, .32 + .2 * i, 2.4, 6, 9) for i in range(3)) * (1 - sm((t - 1.4) / .3))
        return {"art": (j, 0, 0, sc, sc)}, lit([x + al for x in v])
    def L(t): q = landing(t, 9, .08); return {"art": (ring(t, .05, 2.4, 4, 6) * (1 - t / .7), *q[1:])}, lit([max(1 - sm(t / .04), step(t, .08 + .12 * i) if t < .68 else 1) if t < .66 else 1 for i in range(3)])
    def I(t): b = math.sin(math.pi * cl((t - .4) / 1.6)) ** 2; return {}, lit([1, 1 + .6 * b, 1])
    def O(t): return {}, lit([1 + .8 * max(0, math.sin(2 * math.pi * (t / D - i / 3))) ** 2 * math.sin(math.pi * t / D) ** .5 for i in range(3)])
    def T(t): b = math.sin(math.pi * t / 1.5) ** 2; return {"art": (.8 * math.sin(t * 40) * b,)}, lit([1 + b * (.6 + .4 * math.sin(t * 25.13))] * 3)
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=T)


def wild(r):
    j = r.name == "w_jade"; p = registered(SRC[r.name]); st = r.st; c = (r.cx, r.cy)
    f = solid(p["figure"][..., 3]); f = np.maximum(f, 0)
    col = st[..., :3]; hue = (col[..., 2] - col[..., 0] > 60) & (col[..., 1] > 110) if j else (col[..., 0] - col[..., 2] > 90) & (col[..., 0] > 110)
    inside = ell(*c, 478, 478); f = cv2.GaussianBlur(((hue & (grow(f, 14) > .3)) * inside).astype(np.float32), (0, 0), 1.0); fm = np.clip(f * 1.7 - .2, 0, 1)
    # figure with its dark linework: everything enclosed by the coloured shape stays with it
    shape = cv2.morphologyEx((fm > .5).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8)).astype(np.float32); shape = np.maximum(fm, cv2.GaussianBlur(shape, (0, 0), 1))
    figure = cut(st, shape)
    r.slot("base", "art", put(st, p["glass"], grow(shape, 2) * ell(*c, 474, 474)))
    r.bone("ring", "art", *c)
    if not j: r.slot("ring", "ring", p["ring"], hide=True)
    else:
        nd = pieces("W-jade", [[(506, 1143)]])[0]; b = box(nd); q = nd[b[1]:b[3] + 1, b[0]:b[2] + 1]
        # the wedge lies nearly flat, blunt red end at the right: stand it at 9 o'clock pointing out, tip at the dial's marks
        L, H = 330, 60; nl = cv2.resize(cv2.warpAffine(q, cv2.getRotationMatrix2D((q.shape[1] / 2, q.shape[0] / 2), -17, 1), (q.shape[1], q.shape[0])), (L, H), interpolation=cv2.INTER_CUBIC)
        y, x = np.mgrid[0:H, 0:L]; w = np.clip((H * .5 * (.25 + .75 * (1 - x / L)) - abs(y - H / 2 + .5)) + .5, 0, 1)
        full = np.zeros((N, N, 4), np.float32); y0, x0 = round(c[1] - H / 2), round(c[0] + 60)
        full[y0:y0 + H, x0:x0 + L, :3] = np.array([255, 62, 40]) * (.65 + .35 * (y < H / 2))[..., None]; full[y0:y0 + H, x0:x0 + L, 3] = 255 * w
        r.slot("needle", "ring", full, hide=True)
    # hair: the free side of the figure bends on a second bone
    hx, hy = (430, 420) if j else (640, 470)
    r.bone("fig", "art", 640, 960); r.bone("hair", "fig", hx, hy)
    wf = (lambda x, y: sm((430 - x) / 220) * sm((y - 380) / 170)) if j else (lambda x, y: sm((x - 600) / 430) * (1 - sm((y - 800) / 200)))
    r.slot("figure", "fig", figure, mesh=("hair", wf)); r.slot("flash", "fig", figure, add=True, hide=True, mesh=("hair", wf))
    rm = np.clip(ell(*c, 590, 590) - ell(*c, 455, 455), 0, 1)
    edge = cut(st, cv2.GaussianBlur(rm, (0, 0), 3)); edge[..., :3] = edge[..., :3].mean(2, keepdims=True) * (np.array([.55, .9, 1.1]) if j else np.array([1.15, .5, .16]))
    r.slot("edge", "art", edge.clip(0, 255), add=True, hide=True)
    s = 1 if j else -1
    def hair(t, a, d): return s * a * math.sin(2 * math.pi * t / d * 2) * math.sin(math.pi * t / d)
    def W(t):
        sc = 1 + pop(t, .14); e = K(t, (.2, 0), (.62, 1), (1.05, .9), (1.6, 0)); wh = K(t, (0, 0), (.18, -6), (.42, 13), (.7, 4), (.95, 11), (1.2, -3), (1.45, 1.5), (1.7, 0))
        fg = K(t, (0, 1), (.2, .97), (.36, 1.08), (1.2, 1.05), (1.55, 1), (1.7, 1))
        b = {"art": (K(t, (0, 0), (.18, -4), (.4, 4), (.9, 2), (1.3, -1), (1.7, 0)), 0, 0, sc, sc), "hair": (s * wh,), "fig": (0, 0, 0, fg, fg)}
        if j: b["ring"] = (K(t, (.12, 218), (.3, 222), (.72, -8), (.8, 4), (.88, -6), (.96, 1), (1.04, -4), (1.2, -2), (1.6, 0)),); a = win(t, .12, 1.5, .14); return b, {"needle": a, "edge": e, "flash": .3 * e}
        b["ring"] = (-360 * sm((t - .15) / 1.15),); return b, {"ring": win(t, .1, 1.45, .12), "edge": e, "flash": .3 * e}
    def L(t):
        q = landing(t, 8, .08); b = {"art": q, "hair": (s * ring(t, .04, 16, 2.4, 5) * (1 - t / .7),)}
        b["ring"] = (30 * (1 - sm(t / .45)) + ring(t, .1, 9, 3, 6) if j else 24 * math.sin(math.pi * cl(t / .6)) * (1 - t / .7),)
        return b, ({"needle": win(t, .02, .6, .08)} if j else {"ring": win(t, 0, .66, .06)})
    def I(t): b = {"hair": (hair(t, 3.2, 2.4),)}; return (b, {}) if not j else ({**b, "ring": (6 * math.sin(t * 21) * win(t, .5, 1.7, .3),)}, {"needle": .9 * win(t, .4, 1.9, .3)})
    def O(t): e = math.sin(math.pi * t / D) ** 2; return {"hair": (hair(t, 5, D),)}, {"edge": .7 * e, "flash": .2 * e}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({"hair": (hair(t, 4, 1.5),)}, {"edge": .5 * math.sin(math.pi * t / 1.5) ** 2}))


def letter(r):
    n = r.name; p = registered(SRC[n]); st = r.st
    ms = [solid(p[k][..., 3]) * (st[..., 3] > 40) for k in ("metal", "metal2", "tail") if k in p]
    if n == "l2":  # K: the raised arm is its own piece
        # K: the arm's cut runs from the crotch notch to the elbow on the right
        arm = poly([(560, 590), (690, 720), (800, 640), (1240, 180), (1240, 130), (880, 130)]); full = ms[0]
        ms = [full * (1 - grow(arm, -6)), full * arm]
    allm = np.maximum.reduce(ms); back = np.where(p["back"][..., 3:] > 30, p["back"], flat((26, 24, 26), np.ones((N, N))))
    r.slot("base", "art", put(st, cut(back, (st[..., 3] > 40).astype(np.float32)), grow(allm, -4)))
    neon = np.clip((st[..., :3].max(2) - st[..., :3].min(2) - 115) / 60, 0, 1) * (1 - grow(allm, 1)) if n != "l5" else np.clip((st[..., :3].min(2) - 170) / 50, 0, 1) * np.clip(grow(allm, 9) - grow(allm, -2), 0, 1)
    if n == "l5": neon = np.clip(grow(allm, 11) - grow(allm, 1), 0, 1) * np.clip((st[..., :3].min(2) - 120) / 70, 0, 1)
    x0, _, x1, _ = box(st); w = (x1 - x0) / 4
    for i in range(4):
        band = np.clip(1 - abs(XX - x0 - w * (i + .5)) / w, 0, 1); lit = cut(st, cv2.GaussianBlur(neon * band, (0, 0), 5)); lit[..., 3] = np.clip(lit[..., 3] * 1.7, 0, 255)
        r.slot(f"n{i}", "art", lit, add=True, hide=True)
    P = {"l1": [(600, 1040)], "l2": [(330, 1040), (640, 690)], "l3": [(596, 612), (640, 790)], "l4": [(1030, 200)], "l5": [(210, 1010), (812, 650)]}[n]
    for i, (m, q) in enumerate(zip(ms, P)):
        r.bone(f"m{i}", "art", *q); r.slot(f"m{i}", f"m{i}", cut(st, m)); r.slot(f"mf{i}", f"m{i}", cut(st, grow(m, -5)), add=True, hide=True)
    def run(t, a, d=.13, hold=.34): return {f"n{i}": K(t, (a + i * d, 0), (a + i * d + .08, 1), (a + i * d + hold, .55), (a + i * d + hold + .4, 0)) for i in range(4)}
    def W(t):
        sc = 1 + pop(t, .1); b = {"art": (0, 0, 0, sc, sc)}; s = run(t, .28); s["mf0"] = .28 * K(t, (.24, 0), (.34, 1), (.8, 0))
        if n == "l1":
            z = K(t, (0, 0), (.14, -.03), (.32, .2), (.5, .15), (.86, .17), (1.0, -.03), (1.12, .03), (1.25, 0)); lean = K(t, (0, 0), (.14, 3), (.34, -7), (.86, -5), (1.0, 2), (1.2, 0))
            b["m0"] = (lean, -30 * z, 26 * z, 1 + z, 1 + z)
        elif n == "l2":
            b["m1"] = (K(t, (0, 0), (.2, -7), (.36, 26), (.48, 18), (.6, 24), (.92, 20), (1.04, -5), (1.16, 2), (1.3, 0)), 0, 0)
            b["m0"] = (K(t, (0, 0), (.2, 2), (.36, -4), (.92, -2), (1.06, 2), (1.3, 0)),)
        elif n == "l3":
            z = win(t, .12, 1.12, .2) * .1; b["m0"] = (-360 * sm((t - .2) / .72), 0, 0, 1 + z, 1 + z); b["m1"] = (K(t, (0, 0), (.2, 8), (.42, -42), (.9, -34), (1.04, 14), (1.18, -6), (1.32, 0)), 10 * win(t, .2, 1.0, .2), -8 * win(t, .2, 1.0, .2))
        elif n == "l4": b["m0"] = (K(t, (0, 0), (.16, -5), (.4, 17), (.66, -13), (.9, 9), (1.1, -5), (1.28, 2.4), (1.45, 0)), 0, 5 * win(t, .16, 1.2, .2))
        else:
            b["m0"] = (K(t, (0, 0), (.18, 9), (.32, -15), (.44, -7), (.9, -6), (1.15, 1.5), (1.3, 0)),)
            u = sm((t - .31) / .72); b["m1"] = (-360 * u, 12 * math.sin(math.pi * cl((t - .31) / .75)), 16 * abs(math.sin(math.pi * cl((t - .31) / .75))), *([1 + .05 * win(t, .31, 1.05, .15)] * 2))
        # Give each letter its own centre of gravity while its parts swing or spin.
        kick = K(t, (0, 0), (.14, -.35), (.36, 1), (.74, .42), (1.03, -.23), (1.27, .09), (1.56, 0))
        tilt = {"l1": 4, "l2": -6, "l3": 3, "l4": 7, "l5": -4}[n]
        b["art"] = (tilt * kick, -tilt * kick, 12 * kick, sc, sc)
        return b, s
    def L(t):
        q = landing(t, 6, .07); e = 1 - cl(t / .7); b = {"art": q}
        if n == "l1": z = K(t, (0, 0), (.08, .08), (.2, -.03), (.34, 0)); b["m0"] = (0, 0, 40 * z, 1 + z, 1 + z)
        elif n == "l2": b["art"] = (ring(t, .03, 4.5, 3.6, 5) * e, *q[1:]); b["m1"] = (ring(t, .06, 9, 3.6, 5) * e,)
        elif n == "l3": b["m0"] = (-ring(t, .02, 13, 2.2, 6) * e,); b["m1"] = (ring(t, .07, 16, 3, 5) * e,)
        elif n == "l4": b["m0"] = (ring(t, .03, 12, 2.3, 4.5) * e,)
        else: b["m0"] = (0, 0, 15 * K(t, (0, 0), (.05, 1), (.16, 0), (.24, .2), (.32, 0))); b["m1"] = (0, 0, 20 * K(t, (0, 0), (.08, 1), (.3, 0), (.4, .2), (.5, 0)))
        lean = {"l1": -6, "l2": 5, "l3": 9, "l4": -10, "l5": 6}[n]
        b["art"] = (b["art"][0] + ring(t, .025, lean, 2.65, 4.4) * e, *q[1:])
        return b, {}
    def I(t):
        e = math.sin(math.pi * t / 2.4) ** 2; b = {"l3": {"m1": (3 * math.sin(2 * math.pi * t / 2.4) * e,)}, "l4": {"m0": (2.2 * math.sin(2 * math.pi * t / 2.4) * e,)}, "l5": {"m1": (3 * math.sin(2 * math.pi * t / 2.4) * e,)}}.get(n, {})
        return b, {f"n{i}": .55 * e for i in range(4)}
    def O(t): e = math.sin(math.pi * t / D) ** 2; return {}, {f"n{i}": .8 * e for i in range(4)}
    r.acts = dict(win=W, land=L, idle=I, win_loop=O, tease=lambda t: ({}, {f"n{i}": .5 * math.sin(math.pi * t / 1.5) ** 2 for i in range(4)}))


MAKE = dict(h1=h1, h2=h2, h3=h3, h4=h4, s=lamps, w=wild, w_jade=wild, l1=letter, l2=letter, l3=letter, l4=letter, l5=letter)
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
    whole = r.tex(r.st).crop((32, 32, 32 + S, 32 + S)); whole.save(STILLS / f"{name}.png")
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
    rest = render(r, *still()); d = np.abs(np.asarray(whole).astype(int) - rest.astype(int)); d = (d * (np.maximum(np.asarray(whole)[..., 3:], rest[..., 3:]) > 8)).max(2)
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
