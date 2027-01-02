"""The two gunslingers' Spine 4.2 skeletons, from the layers cast_layers.py cuts.

The arms are never swapped (01-02, the player saw every change of picture). Each has one drawing for the whole game and a
move only bends it (limb_rig.py); the hand on the hip never leaves the hip. Delilah's rifle turns over on its way down: her
hand and rifle have a front and a back (one_arm.py), and the picture changes while `r3`.scaleY passes zero, edge-on to you.
Scarlett's gun hand is seen from behind, as she stands. The legs are two-bone chains with the feet planted.
Hair, braid, every leather fringe and all else that hangs from her (trims.py) are springs the game runs itself
(castMotion.ts; only their numbers are written here). She has one painted face: a clip only names the expression
(slot `mood`) and src/game/castFaces.ts moves brows, lids and lips (face_marks.py says where they are). `propTip` always sits on the muzzle.

Clips (both): idle, flirt, draw (ends as the shot breaks, .46 s), fire, aim (loop), holster, duel (the free-spins entry:
draw + 3 or 2 shots), win, raise, bigwin (loop), lower, blow; and with both hands where they rest: watch (loop: the last reel
is still turning), nod, ease (it came to nothing), glance, toss, cheer.
usage: python design/scarlet/build_cast.py [scarlett|delilah ...]  -> static/assets/spines/hostess/<who>Hostess/ + check sheets
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_hostess_rig import K, S, W_band, W_chain, breath, grid_mesh, merge, pack_atlas, ss  # noqa: E402
import build_hostess_rig as _base  # noqa: E402
import face_marks  # noqa: E402
import one_arm  # noqa: E402
import stock  # noqa: E402
import trims  # noqa: E402
from limb_rig import STATE, LimbRig, polar, rotm, solve_arm, vec, wrap  # noqa: E402

FPS = _base.FPS = 60   # keys a second before thinning: an arm that crosses the screen in .2 s shows its corners at 30
APP = HERE.parent.parent
SRC = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels/cast")
OUT = APP / "static/assets/spines/hostess"
TMP = Path("D:/AI-work/temp/sd-play/v")
SCALE = .6
TEX = .84       # packed larger than the skeleton (meshes only use uvs): she stands ~1400 px tall on a 1080p page
GRID = 240    # samples a second of a move before it is smoothed
ONLY = set()  # clips to build while a move is being worked on (all of them when empty)


def fringe(base, bone, top, depth=80, cap=.92):
    """leather strips hang from the line `top`: the further below it, the more they follow their own spring"""
    top = np.array(sorted(top), float)

    def f(P):
        out = base(P)
        y0 = np.interp(P[:, 0], top[:, 0], top[:, 1])
        w = ss((P[:, 1] - y0) / depth) * cap * ss((P[:, 0] - top[0, 0] + 24) / 20) * ss((top[-1, 0] + 24 - P[:, 0]) / 20)
        out = {k: v * (1 - w) for k, v in out.items()}
        q = ss((P[:, 1] - y0 - .42 * depth) / (.6 * depth))   # the lower half follows after the upper: it curls
        out[bone] = out.get(bone, 0) + w * (1 - q)
        out[bone + "2"] = w * q
        return out
    return f


def FR(wind=.8, ph=0.0, mx=15.0):
    return dict(kind="rot", f=2.0, z=.16, g=.62, gr=.35, gravity=.45, wind=wind, ph=ph, max=mx)


def R_(f, z, g, gr, mx, wind=1.0, ph=0.0, gravity=0.0, **more):
    return dict(kind="rot", f=f, z=z, g=g, gr=gr, gravity=gravity, wind=wind, ph=ph, max=mx, **more)


def two_fold(spec):
    """every leather fringe (bones *F / *G with a tip) gets its second half"""
    at = {n: p[2] for p in spec["bones"] for n in [p[0]]}
    for n in [k for k in spec["springs"] if k[-1] in "FG" and len(k) == 2]:
        (x, y), (u, v), s = at[n], spec["tips"].pop(n), spec["springs"][n]
        i = next(i for i, b in enumerate(spec["bones"]) if b[0] == n)
        spec["bones"].insert(i + 1, (n + "2", n, ((x + u) / 2, (y + v) / 2)))
        spec["tips"][n + "2"] = (u, v)
        spec["springs"][n + "2"] = dict(s, f=1.65, z=.13, g=.35, gr=.2, gravity=0, wind=s["wind"] * 1.3, ph=s["ph"] - .7, max=s["max"] * 1.12)


def hung(base, *tails, y0, ramp, sides=None):
    """a tied-on piece: at y0 it still sits on her, `ramp` px lower it is the spring's. tails = (bone, bone2, y where the"
    second takes over); two of them part at x = sides[0] over sides[1] px"""
    def f(P):
        x, y = P.T
        g = ss((y - y0) / ramp)
        out = {k: v * (1 - g) for k, v in base(P).items()}
        right = ss((x - sides[0]) / sides[1] + .5) if sides else None
        for i, (a, b, ym) in enumerate(tails):
            w = g * (1 if right is None else right if i else 1 - right)
            q = ss((y - ym + 14) / 34) if b else 0
            out[a] = out.get(a, 0) + w * (1 - q)
            if b:
                out[b] = out.get(b, 0) + w * q
        return out
    return f


def long_fringe(base, names, seam, side, top, floor, mids, reach=55):
    """the fringe down a leg: tiers that swing one after the other, more the further a strip reaches from the seam.
    Each tier turns about a point one tier above its middle, so that neighbours blend into one running wave"""
    sy, sx = zip(*seam)

    def f(P):
        x, y = P.T
        a = ss((y - top) / 70) * (floor + (1 - floor) * ss(side * (x - np.interp(y, sy, sx)) / reach))
        out = {k: v * (1 - a) for k, v in base(P).items()}
        for i, n in enumerate(names):
            out[n] = a * np.interp(y, mids, np.eye(len(mids))[i])
        return out
    return f


def rigid(b):
    return lambda P: {b: np.ones(len(P))}


# Pictures cut further so that parts which pass over each other move apart instead of tearing one mesh, and scraps of
# belt or shorts that came along with a hand on the hip are dropped (the body underneath has them).
# name: (picture, keep polygon or None, cut-away polygon or None, erase polygons, x/y beyond which the cut is doubled)
DERIVED = {
    "delilah": {
        "arm_rifle": ("arm_free", None, "GUN_", [[(596, 564), (610, 567), (613, 578), (622, 589), (641, 594), (637, 640), (596, 640)], [(620, 610), (660, 620), (690, 690), (694, 765), (620, 765)]], None),
        "rifle_fore": ("arm_rifle", "LOWR", None, [], None),
        "rifle_rest": ("arm_rifle", "GUN", None, [stock.OFF], None),  # its stock is a layer of its own, behind her: stock.py
        "body": ("body", None, None, [[(420, 462), (430, 466), (434, 483), (443, 499), (451, 511), (456, 521), (463, 535), (469, 541), (477, 545), (482, 560), (483, 574), (478, 586), (468, 597),
                                       (459, 607), (450, 616), (405, 616), (405, 462)]], None),  # jacket and hand scraps that only the arm used to hide
        "arm_hip": ("arm_hip", None, "LOWH+LINE", [], ("elbow", 532)),
        "hip_back": ("arm_hip", "LINE2", None, [], None),  # the inside of the jacket: behind her
        "hip_fore": ("arm_hip", "LOWH", None, "SHORTS", None),
        "hand_hip": ("hand_hip", None, None, "SHORTS", None),
    },
    "scarlett": {"arm_hip": ("arm_hip", None, None, [[(560, 581), (600, 581), (622, 588), (634, 608), (622, 603), (600, 597), (560, 597)]], "dark")},
}
# pictures of other arm poses that are no longer used: one gun arm each (one_arm.py)
DROP = {"scarlett": ("arm_gun_rest", "arm_gun_aim", "arm_gun_up", "jacket_up", "arm_hat", "arm_second"), "delilah": ("arms_aim", "arm_up", "arm_blow", "arm_lever")}
FACE = {"scarlett": ((556, 268), (50, 60)), "delilah": ((500, 290), (54, 58))}   # the patch her expressions live on (src/game/castFaces.ts `ring`)
SHAPES = {
    "GUN_": [(719, 300), (920, 300), (920, 402), (719, 402)],  # nothing of the gun is in the free arm
    "GUN": [(560, 120), (920, 120), (920, 402), (770, 402), (721, 402), (718, 424), (690, 428), (676, 438), (663, 462), (630, 445), (580, 400)],
    "LOWR": [(705, 384), (766, 384), (775, 480), (805, 560), (805, 780), (690, 780), (689, 604), (706, 582), (701, 540), (699, 492), (707, 466)],
    "LOWH": [(246, 503), (272, 510), (300, 518), (326, 536), (348, 562), (366, 594), (378, 610), (420, 600), (500, 600), (500, 700), (400, 700), (356, 655), (356, 780), (200, 780), (200, 560)],
    "LINE": [(405, 459), (419, 443), (434, 427), (452, 424), (480, 424), (480, 575), (426, 575), (424, 552), (424, 535), (421, 505), (413, 478)],
    "LINE2": [(398, 459), (414, 437), (431, 420), (452, 417), (480, 417), (480, 575), (418, 575), (416, 552), (416, 535), (413, 505), (405, 478)],
    "SHORTS": [[(392, 668), (404, 666), (418, 660), (446, 672), (452, 678), (474, 680), (470, 700), (388, 700)], [(441, 608), (470, 608), (478, 626), (470, 622), (462, 617), (446, 618), (440, 622)],
               [(478, 626), (495, 620), (495, 690), (468, 690), (477, 672), (480, 660), (486, 644)]],
}


def split_parts(who):
    """-> {layer: file} of the pictures written for this rig (cels/cast/<who>/rig_*.png, same place on the canvas)"""
    src = SRC / who
    box = json.loads((src / "layers.json").read_text(encoding="utf-8"))["layers"]
    files, todo = {}, dict(DERIVED[who])
    made = {}
    if who == "delilah":
        made = stock.make(box)
        box |= made
    made = {k: v for k, v in made.items() if k not in ("stock_lv", "stock_f")} | one_arm.make(who, box)
    for name, (pic, keep, away, erase, twice) in todo.items():
        im = np.asarray(Image.open(src / f"{pic}.png").convert("RGBA")).copy()
        h, w = im.shape[:2]
        x0, y0 = box[pic]["x"], box[pic]["y"]

        def mask(poly, blur=1.0):
            m = np.zeros((h, w), np.uint8)
            cv2.fillPoly(m, [np.int32(np.array(poly) - (x0, y0))], 255)
            return cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32) / 255
        a = im[..., 3].astype(np.float32)
        if keep:
            a *= mask(SHAPES[keep])
        if away:
            k = 1 - np.max([mask(SHAPES[n]) for n in away.split("+")], 0)
            if twice:  # a joint painted on both parts: no gap when it bends
                yy, xx = np.indices((h, w))
                k = np.maximum(k, np.clip((twice[1] - xx - x0) / 10, 0, 1) if twice[0] == "x<" else np.clip((twice[1] - yy - y0) / 12, 0, 1) * (xx + x0 < 330))
            a *= k
        for poly in SHAPES.get(erase, erase) if isinstance(erase, str) else erase:
            a *= 1 - mask(poly, .8)
        if twice == "dark":  # belt and chaps showing between the fingers
            yy, xx = np.indices((h, w))
            rgb = im[..., :3].astype(np.float32)
            skin = (rgb[..., 0] > 140) & (rgb[..., 1] > 62)
            scrap = (~skin & (xx + x0 < 619) & (yy + y0 > 598)).astype(np.float32)
            a *= 1 - cv2.GaussianBlur(cv2.erode(scrap, np.ones((2, 2))), (0, 0), .7)
        if erase == "SHORTS":  # shorts and belt between and beside her fingers
            yy, xx = np.indices((h, w))
            rgb = im[..., :3].astype(np.float32)
            skin = cv2.morphologyEx(((rgb[..., 1] < .74 * rgb[..., 0]) & (rgb[..., 0] > 105)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5)))
            scrap = ((skin == 0) & (yy + y0 > 604) & ((xx + x0 > 454) | ((xx + x0 > 388) & (yy + y0 > 662)))).astype(np.float32)
            a *= 1 - np.clip(cv2.GaussianBlur(scrap, (0, 0), .9) * 1.4, 0, 1)
        im[..., 3] = a.astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats((im[..., 3] > 6).astype(np.uint8), connectivity=8)
        im[np.isin(lab, [i for i in range(1, n) if st[i, 4] < 160])] = 0
        Image.fromarray(im).save(src / f"rig_{name}.png")
        files[name] = f"rig_{name}.png"
    made.pop("arm_free", None)
    (cx, cy), (rx, ry) = FACE[who]                   # all eight faces on the same patch, the one painted on the body too
    bx = box["body"]
    body = np.zeros((1700, 1100, 4), np.float32)
    im = np.asarray(Image.open(src / "body.png").convert("RGBA")).astype(np.float32) / 255
    X, Y = bx["x"] + 300, bx["y"] + 300
    im, X, Y = im[max(0, -Y):, max(0, -X):], max(0, X), max(0, Y)
    im = im[:1700 - Y, :1100 - X]
    body[Y:Y + im.shape[0], X:X + im.shape[1]] = im
    x0, y0, w, h = cx - rx - 2, cy - ry - 2, 2 * rx + 4, 2 * ry + 4
    yy, xx = np.mgrid[:h, :w]
    rim = ss((1.0 - np.hypot((xx - rx - 2) / rx, (yy - ry - 2) / ry)) / .1)
    base = body[y0 + 300:y0 + 300 + h, x0 + 300:x0 + 300 + w]
    def painted(f):
        """an expression as it was painted, on the face's patch"""
        o = base.copy()
        q, b = np.asarray(Image.open(src / f"face_{f}.png").convert("RGBA")).astype(np.float32) / 255, box["face_" + f]
        big = np.zeros((h + 200, w + 200, 4), np.float32)
        big[b["y"] - y0 + 100:b["y"] - y0 + 100 + b["h"], b["x"] - x0 + 100:b["x"] - x0 + 100 + b["w"]] = q
        q = big[100:100 + h, 100:100 + w]
        o[..., :3] = q[..., :3] * q[..., 3:] + o[..., :3] * (1 - q[..., 3:])
        return o

    def put(name, o, a):
        o = o.copy()
        o[..., 3] *= np.clip(a, 0, 1)
        Image.fromarray((o * 255).round().astype(np.uint8)).save(src / f"rig_{name}.png")
        made[name] = dict(x=x0, y=y0, w=w, h=h)
    marks = face_marks.figure(who)
    put("f_base", base, rim)
    # the lips, from an open mouth: everything inside their outline and a breath of skin round it
    joy, (up, low) = painted(marks["mouth"]), (marks["lips"][marks["mouth"]][k] for k in ("uo", "lo"))
    poly = lambda *ls: np.int32([[round((x - x0) * 16), round((y - y0) * 16)] for x, y in ls[0] + ls[1][::-1]])  # noqa: E731

    def fill(p):
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [p], 255, cv2.LINE_AA, 4)
        return m
    m = cv2.GaussianBlur(cv2.dilate(fill(poly(up, low)), np.ones((3, 3), np.uint8)), (0, 0), 1.1).astype(np.float32) / 255
    # her lipstick is the one of the painted face, not the one of this picture
    ring = lambda q: (cv2.erode(fill(poly(q["uo"], q["lo"])), np.ones((2, 2), np.uint8)) > 200) & ~(cv2.dilate(fill(poly(q["ui"], q["li"])), np.ones((3, 3), np.uint8)) > 60)  # noqa: E731
    here, there = joy[..., :3][ring(marks["lips"][marks["mouth"]])], base[..., :3][ring(marks["lips"]["base"])]
    lips = cv2.GaussianBlur(ring(marks["lips"][marks["mouth"]]).astype(np.float32), (0, 0), .8)[..., None]
    joy[..., :3] = np.clip(joy[..., :3] + lips * .75 * (np.median(there, 0) - np.median(here, 0)), 0, 1)
    put("lips", joy, m)
    # the lids, from the sleeping face: skin from the crease to the lashes, and of what lies under them only the lashes
    shut = painted("closed")
    dark = 1 - ss((shut[..., :3].max(-1) - .3) / .25)
    for side, q in marks["lids"].items():
        cols = np.arange(w) + x0
        line = lambda k: np.interp(cols, *np.array(q[k], float).T)[None]  # noqa: E731
        y = yy + y0
        lid = np.clip((y - line("top") + 1.5) / 3, 0, 1) * np.clip((line("shut") + 1 - y) / 1.5, 0, 1)
        lash = dark * ((y > line("shut") - .5) & (y < line("shut") + 7))
        xs = [p[0] for p in q["shut"]]
        # only what the closed eye changed: no hair, no brow rides on a lid
        new = (np.abs(cv2.GaussianBlur(shut[..., :3] - base[..., :3], (0, 0), .8)).max(-1) > .07).astype(np.uint8)
        new = cv2.GaussianBlur(cv2.morphologyEx(new, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), .8)
        put("lid_" + side, shut, cv2.GaussianBlur(np.maximum(lid, lash).astype(np.float32), (0, 0), .45) * np.clip(new * 1.6, 0, 1) * np.clip((cols - xs[0]) / 2.5, 0, 1) * np.clip((xs[-1] - cols) / 2.5, 0, 1))
    return files | {n: f"rig_{n}.png" for n in made}, {n: box[v[0]] for n, v in todo.items()} | made


def W_arm(pts, bones, band, parent=None, lead=40.0, upper=(), lower=(), hand=(), body=()):
    """W_chain, but painted parts that lie next to another part of the arm are told where they belong: polygons whose paint
    is upper arm / forearm / hand (or stays on the parent), whatever joint happens to be nearest"""
    pts = np.asarray(pts, float)
    seg = pts[1:] - pts[:-1]
    L = np.linalg.norm(seg, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(L)])
    n = len(seg)

    def inside(P, polys):
        m = np.zeros(len(P), bool)
        for q in polys:
            c = np.float32(np.array(q)).reshape(-1, 1, 2)
            m |= np.array([cv2.pointPolygonTest(c, (float(x), float(y)), False) >= 0 for x, y in P])
        return m

    def f(P):
        groups = [(np.ones(len(P), bool), 0, n - 1, -1e9, 1e9), (inside(P, lower), min(1, n - 1), min(1, n - 1), cum[1] - band * .3, cum[min(2, n)] + band * .3),
                  (inside(P, upper), 0, 0, -1e9, cum[1] - band * .5), (inside(P, hand), n - 1, n - 1, cum[n - 1] + band * .5, 1e9)]
        s = np.zeros(len(P))
        for m, i0, i1, lo, hi in groups:
            best = np.full(len(P), 1e18)
            g = np.zeros(len(P))
            for i in range(i0, i1 + 1):
                t = np.clip(((P - pts[i]) @ seg[i]) / L[i] ** 2, -np.inf if i == 0 else 0.0, np.inf if i == n - 1 else 1.0)
                d = ((P - pts[i] - t[:, None] * seg[i]) ** 2).sum(1)
                k = d < best
                best[k], g[k] = d[k], cum[i] + t[k] * L[i]
            s[m] = np.clip(g, lo, hi)[m]
        if lead <= 1:
            s = np.maximum(s, 2)
        F = [np.ones(len(P))] + [ss((s - cum[j] + band) / (2 * band)) for j in range(1, n)] + [np.zeros(len(P))]
        out = {b: F[i] - F[i + 1] for i, b in enumerate(bones)}
        if parent:
            g = ss(s / lead) * (1 - inside(P, body))
            out = {b: v * g for b, v in out.items()}
            out[parent] = out.get(parent, 0) + 1 - g
        return out
    return f


TORSO = ("hx", "hy", "hr", "wr", "cr", "nr", "hd")  # hips x/y/turn, then the turn of waist, chest, neck, head


def torso_at(t, keys, lag=.022, look=0.0):
    """the move starts in the hips and runs up the back; `look` > 0: the head goes that much earlier (eyes first)"""
    late = dict(hx=0, hy=0, hr=0, wr=lag, cr=2 * lag, nr=2.5 * lag - look, hd=3 * lag - look)
    v = {c: K(t - late[c], [(tk, p[i]) for tk, p in keys]) for i, c in enumerate(TORSO)}
    return {"hips": dict(tx=v["hx"], ty=v["hy"], rot=v["hr"]), "waist": dict(rot=v["wr"]), "chest": dict(rot=v["cr"]),
            "neck": dict(rot=v["nr"]), "head": dict(rot=v["hd"])}


def arm_at(t, keys, lag=.024):
    """shoulder first, elbow after it, wrist last"""
    late = (0, 0, lag, lag, 2 * lag, 2 * lag)
    return {c: K(t - late[i], [(tk, st[i]) for tk, st in keys]) for i, c in enumerate(STATE)}


def plus(st, **d):
    return {k: v + d.get(k, 0.0) for k, v in st.items()}


def as_state(t):
    return dict(zip(STATE, t))


def flow(a):
    """A move as written is a string of poses. Here it becomes one motion: every channel is smoothed around its own time
    (no delay, so hits stay where they were written), the gun hand trails the forearm and swings past when it stops, and
    breath and weight are the clip `sway`, run under all the others by the game (castMotion.ts). Shots (`after`) are added last and keep their snap.
    soft = smoothing of torso and arms in s, trail = how loosely the hand follows, life = size of the breathing"""
    fn, dur, loop, after = a["fn"], a["dur"], a["loop"], a.get("after")
    (st, sa), trail, life = a.get("soft", (.05, .036)), a.get("trail", .5), a.get("life", 0.0)
    n = int(round(dur * GRID))
    rows = [fn(min(i / GRID, dur)) for i in range(n if loop else n + 1)]
    keys = sorted({(c, f) for m in rows for c, v in m.items() for f in v})
    still = lambda f: 1.0 if f in ("sx", "sy") else 0.0  # noqa: E731
    X = {k: np.array([m.get(k[0], {}).get(k[1], still(k[1])) for m in rows], float) for k in keys}
    mode = "wrap" if loop else "edge"

    def soften(x, s):
        h = max(1, int(3 * s * GRID))
        g = np.exp(-.5 * (np.arange(-h, h + 1) / (s * GRID)) ** 2)
        return np.convolve(np.pad(x, h, mode=mode), g / g.sum(), "valid")
    for k in X:
        X[k] = soften(X[k], sa if k[0][0] == "@" else st)
    for side in ("@R", "@L"):
        if trail and (side, "fa") in X:
            drive = np.gradient(np.gradient(soften(X[side, "fa"] + .6 * X[side, "ua"], .02))) * GRID ** 2
            w, z, x, v, out = 2 * math.pi * 2.6, .42, 0.0, 0.0, []
            for _ in range(2 if loop else 1):
                out = []
                for d in drive:
                    v += (-w * w * x - 2 * z * w * v - trail * .5 * d) / GRID
                    x += v / GRID
                    out.append(9 * math.tanh(x / 9))
            X[side, "ga"] = X[side, "ga"] + soften(np.array(out), .012)
    t = np.arange(len(rows)) / GRID
    if life:
        # two breaths and one shift of weight a loop, or about that in a single move; gone at the ends of a single move
        T = dur / max(1, round(dur / 2.4)) if loop else 2.6
        env = life * (1.0 if loop else ss(t / .3) * ss((dur - t) / .3))
        wave = lambda q, ph=0.0: np.sin(2 * math.pi * t / q + ph)  # noqa: E731
        for c, f, x in (("chest", "ty", 2.2 * (.5 - .5 * np.cos(2 * math.pi * t / T))), ("hips", "tx", 1.8 * wave(T, .4)), ("hips", "rot", .35 * wave(T, .8)),
                        ("waist", "rot", -.3 * wave(T, .4)), ("chest", "rot", -.35 * wave(T, -.1)), ("neck", "rot", .25 * wave(T, -.5)), ("head", "rot", .55 * wave(T, -.9))):
            X[c, f] = X.get((c, f), np.zeros(len(rows))) + env * x
        for side in ("@R", "@L"):
            X[side, "ua"] = X[side, "ua"] + env * .7 * wave(T, -.7)
            X[side, "fa"] = X[side, "fa"] + env * .9 * wave(T, -1.2)
            X[side, "ga"] = X[side, "ga"] + env * 1.1 * wave(T, -1.7)

    def f(t):
        o, m = {}, len(rows)
        u = (t % dur if loop else min(max(t, 0), dur)) * GRID
        i = int(u)
        q = u - i
        i, j = (i % m, (i + 1) % m) if loop else (min(i, m - 1), min(i + 1, m - 1))
        for (c, field), x in X.items():
            o.setdefault(c, {})[field] = float(x[i] + (x[j] - x[i]) * q)
        return after(o, t) if after else o
    return f


def solver(spec):
    """turn a move (torso channels + "@..." arm states) into bone channels"""
    def wrapped(fn):
        def f(t):
            mv = fn(t)
            rig = spec["rig"]
            ch = {k: dict(v) for k, v in mv.items() if k[0] != "@"}
            A, T, ang = rig.fk(ch)
            for thigh, shin, H, Kn, Ft in spec["legs"]:
                h, k0, ft = rig.at(A, T, "hips", H), rig.to_spine(Kn), rig.to_spine(Ft)
                d = h - rig.to_spine(H)
                out = np.sign(Kn[0] - spec["mid"]) * max(0.0, -d[1]) * .22
                k = k0 + d * .48 + (out, 0)
                rig.face(ch, A, T, ang, thigh, k - h, np.linalg.norm(k - h) / np.hypot(H[0] - Kn[0], H[1] - Kn[1]))
                rig.face(ch, A, T, ang, shin, ft - k, np.linalg.norm(ft - k) / np.hypot(Ft[0] - Kn[0], Ft[1] - Kn[1]))
            rides = mv.get("@rides", {})
            if "@coin" in mv:  # 1 = her side of the rifle as it lies on the shoulder, -1 = the other side, level; it slips through her hand on the way
                w = mv["@coin"]["w"]
                ch["r3"] = {"sy": w if abs(w) > .1 else math.copysign(.1, w)}
                q = (1 - w) / 2
                ch["gb"] = dict(sx=.506 + .494 * q, tx=-188 * (1 - q))
            for side, arm in spec["arms_of"].items():
                for bones, seg in arm["pics"]:
                    solve_arm(rig, ch, A, T, ang, arm["S"], mv["@" + side], bones, seg, rides if side == "L" else {}, arm.get("hang", 0.0))
            return ch
        return f
    for a in spec["anims"].values():
        a["fn"] = wrapped(flow(a))


def seg_of(*pts):
    return [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]


def legs_on(base, chains, split, y0=800, y1=930):
    """below the hips each leg is a chain of its own; nothing is smeared between a moving pelvis and planted feet"""
    sy, sx = zip(*split)

    def f(P):
        x, y = P.T
        g = ss((y - y0) / (y1 - y0))
        right = (x > np.interp(y, sy, sx)).astype(float)
        out = {k: v * (1 - g) for k, v in base(P).items()}
        for side, w in zip(chains, (1 - right, right)):
            for k, v in side(P).items():
                out[k] = out.get(k, 0) + v * g * w
        return out
    return f


def scarlett():
    # one gun arm, one picture: hanging, level from the hip, or up beside her hat, it only ever turns at its joints
    G = [(440, 425), (366, 585), one_arm.WRIST, (185, 1006)]
    H = [(628, 440), (722, 570), (640, 630), (590, 632)]
    LL = [(440, 770), (432, 1020), (386, 1345)]
    LR = [(606, 770), (608, 1020), (622, 1345)]

    TIER = [870, 990, 1110, 1230]

    def chain(names, pts, parent="chest"):
        return [(n, parent if i == 0 else names[i - 1], pts[i], {"to": pts[i + 1]}) for i, n in enumerate(names)]
    bones = [
        ("root", None, (500, 1536)), ("hips", "root", (530, 690)), ("waist", "hips", (532, 600)), ("chest", "waist", (530, 500)),
        ("neck", "chest", (525, 365)), ("head", "neck", (535, 325)), ("jaw", "head", (571, 301)),
        ("hb1", "head", (448, 330)), ("hb2", "hb1", (380, 430)), ("hb3", "hb2", (350, 540)),
        *chain(["l1", "l2"], LL, "hips"), *chain(["m1", "m2"], LR, "hips"),
        *chain(["g1", "g2", "g3"], G), ("gF", "g1", (438, 548)), *chain(["h1", "h2", "h3"], H), ("hF", "h1", (620, 512)),
        ("lk", "head", (602, 262)),
        *[(f"cl{i}", "l1" if i < 2 else "l2", (396 - 12 * i, y - 120)) for i, y in enumerate(TIER)],
        *[(f"cr{i}", "m1" if i < 2 else "m2", (652, y - 120)) for i, y in enumerate(TIER)],
        ("hoL", "hips", (390, 735)), ("hoR", "hips", (670, 740)),
        ("nL", "chest", (468, 392)), ("nL2", "nL", (462, 445)), ("nR", "chest", (489, 392)), ("nR2", "nR", (491, 445)),
        ("tL", "waist", (517, 548)), ("tL2", "tL", (516, 582)), ("tR", "waist", (535, 548)), ("tR2", "tR", (541, 582)),
        ("propTip", "root", (185, 1006)),
    ]
    torso = W_band([(330, "head"), (374, "neck"), (425, "chest"), (520, "chest"), (605, "waist"), (695, "hips"), (2000, "hips")])
    torso = legs_on(torso, [W_chain(LL + [(386, 1420)], ["l1", "l2", "root"], band=60), W_chain(LR + [(622, 1420)], ["m1", "m2", "root"], band=60)],
                    [(760, 524), (860, 530), (1300, 510)])
    hair = W_chain([(448, 330), (380, 430), (350, 540), (315, 672)], ["hb1", "hb2", "hb3"], band=45, parent="head", lead=60)

    def body(P):
        x, y = P.T
        edge = np.interp(y, [300, 340, 400, 450, 500, 560, 620, 690], [452, 470, 440, 420, 424, 440, 440, 400])
        g = ss((edge - x) / 46) * ss((y - 306) / 40) * ss((705 - y) / 24)
        out = {k: v * (1 - g) for k, v in torso(P).items()}
        for k, v in hair(P).items():
            out[k] = out.get(k, 0) + v * g
        w = ss((x - 590) / 16) * ss((y - 268) / 34) * ss((346 - y) / 12)   # the lock in front of her far cheek
        out = {k: v * (1 - w) for k, v in out.items()}
        out["lk"] = w
        return out
    gun = W_chain(G, ["g1", "g2", "g3"], band=52, parent="chest", lead=44)
    hip = W_arm(H, ["h1", "h2", "h3"], 46, "chest", 1, body=[[(612, 396), (690, 396), (690, 462), (662, 462), (648, 440), (624, 426)]], upper=[[(500, 380), (690, 380), (706, 470), (676, 545), (672, 594), (500, 594)]], hand=[[(500, 594), (648, 594), (652, 680), (500, 680)]])
    weights = {
        "body": body, "holstered": rigid("hoR"), "holster_l": rigid("hoL"), "holster_r": rigid("hoR"),
        "chaps_l": long_fringe(body, [f"cl{i}" for i in range(4)], [(812, 406), (860, 408), (1000, 408), (1036, 407), (1072, 402), (1084, 380), (1118, 364), (1150, 353), (1176, 346), (1246, 335), (1300, 346)], -1, 816, .2, TIER),
        "chaps_r": long_fringe(body, [f"cr{i}" for i in range(4)], [(820, 650), (930, 650), (964, 641), (1004, 625), (1060, 610), (1094, 605), (1164, 612), (1197, 640), (1267, 656), (1300, 664)], 1, 824, .35, TIER),
        "bow": hung(body, ("nL", "nL2", 445), ("nR", "nR2", 445), y0=398, ramp=44, sides=(474, 16)),
        "tie": hung(body, ("tL", "tL2", 582), ("tR", "tR2", 582), y0=551, ramp=26, sides=(526, 10)),
        "arm_gun": fringe(gun, "gF", [(395, 548), (440, 556), (486, 566)]), "gun_hand": rigid("g3"),
        "arm_hip": fringe(hip, "hF", [(572, 500), (615, 508), (668, 520)], 76),
    }
    tips = {"hb3": (315, 672), "gF": (434, 632), "hF": (616, 590), "lk": (618, 322), "hoL": (376, 856), "hoR": (686, 860),
            "nL2": (468, 512), "nR2": (499, 512), "tL2": (517, 617), "tR2": (526, 634)} | {f"cl{i}": (376 - 16 * i, y + 30) for i, y in enumerate(TIER)} | {f"cr{i}": (676 + 6 * i, y + 30) for i, y in enumerate(TIER)}
    springs = {
        "hb1": dict(kind="rot", f=1.25, z=.28, g=.42, gr=.18, wind=.5, ph=0, max=3),
        "hb2": dict(kind="rot", f=1.0, z=.22, g=.72, gr=.3, wind=1.3, ph=-.7, max=8),
        "hb3": dict(kind="rot", f=.84, z=.18, g=.95, gr=.4, wind=2.3, ph=-1.4, max=15),
        "gF": dict(FR(.8, 0, 90), gravity=.7), "hF": FR(.7, -.8),
        "lk": R_(1.9, .2, .5, .3, 7, 1.0, -.5), "hoL": R_(1.55, .15, .5, .4, 4.5, .12, 0, .5), "hoR": R_(1.7, .15, .5, .4, 4.5, .12, -.6, .5),
        "nL": R_(1.5, .18, .7, .4, 11, 1.1, -.2, .5), "nL2": R_(1.2, .13, .9, .5, 20, 2.0, -1.0, .2), "nR": R_(1.65, .18, .7, .4, 10, .9, -.5, .5), "nR2": R_(1.32, .13, .9, .5, 20, 1.8, -1.3, .2),
        "tL": R_(1.8, .17, .7, .4, 11, 1.0, -.6, .5), "tL2": R_(1.5, .13, .8, .5, 18, 1.7, -1.4, .2), "tR": R_(1.65, .17, .7, .4, 11, 1.0, -.9, .5), "tR2": R_(1.35, .13, .8, .5, 20, 1.9, -1.7, .2),
    } | {f"c{s}{i}": {**R_(1.7 - .15 * i, .13, 1.5, .6, 11, 1.1 + .25 * i, -.55 * i - .3 * (s == "r")), "from": "hips"} for s in "lr" for i in range(4)}
    GUN = {"rest": ("g3", (185, 1006))}
    poses = {"rest": ["arm_gun", "gun_hand", "arm_hip", "holstered"]}

    # the gun arm: hanging / level at the board from the hip / up, the elbow bent, the barrel past her hat
    REST = tuple(polar(*G).values())
    HOLD = (147, 158, 180, 172, 183, 262)
    UP = (152, 160, 214, 172, 240, 265)
    HIP = tuple(polar(*H).values())                  # the other hand stays on her hip, always
    ZERO = (0, 0, 0, 0, 0, 0, 0)
    T_AIM = (11, -3, .8, .6, -1.9, .5, 1.4)
    T_UP = (-7, -20, 2.3, -1.2, -2.1, .8, 2.6)

    def sway(t, T=6.0):
        b = breath(t, 3.0)
        return {"hips": dict(tx=10 * S(t, T), rot=1.5 * S(t, T, .2), ty=-1.8 * b), "waist": dict(rot=-1.1 * S(t, T, -.3)),
                "chest": dict(rot=-.9 * S(t, T, -.6), ty=2.4 * b, sy=1 + .009 * b), "head": dict(rot=1.3 * S(t, T, -1.3) + .5 * S(t, 3, -.5))}

    def move(torso, r=REST):
        return {**torso, "@R": r if isinstance(r, dict) else as_state(r), "@L": as_state(HIP), "@rides": {"hips": 1.0}}

    def idle(t):
        # the gun hangs easy; once in the loop she lifts it a touch and lets the wrist roll
        w = K(t, [(2.7, 0), (3.2, -5), (3.8, 7), (4.5, 0)])
        u = K(t, [(2.6, 0), (3.2, 1), (3.8, .8), (4.7, 0)])
        return move(torso_at(9, [(0, ZERO)]), plus(as_state(REST), ua=1.5 * u, fa=5 * u, ga=5 * u + w))

    def flirt(t):
        # a hip goes out, she looks back over her shoulder; the barrel comes up a little way and rolls in her hand
        r = arm_at(t, [(.1, REST), (.34, (111, 177, 107, 192, 112, 281)), (.95, (121, 173, 131, 186, 140, 276)), (1.35, (122, 173, 134, 186, 150, 275)), (1.8, (121, 173, 131, 186, 138, 276)), (2.6, REST)], .03)
        tor = torso_at(t, [(0, ZERO), (.2, (-4, -3, -.8, .5, .8, 0, -1.2)), (.75, (12, -1, 2.3, -1.2, -2.2, .7, 3.0)), (1.15, (12, -2, 2.3, -1.2, -2.3, 1.2, 4.6)), (1.9, (10, -1, 1.9, -1, -1.9, .7, 2.6)), (2.6, (-1, 0, -.2, 0, .2, 0, -.2)), (2.8, ZERO)], .03, .05)
        return move(tor, r)

    DRAW = [(0, REST), (.09, (111, 177, 106, 192, 109, 281)), (.25, (132, 167, 148, 183, 150, 270)), (.36, (147, 158, 181, 172, 185, 262)), (.42, HOLD)]
    DRAW_T = [(0, ZERO), (.1, (-4, -3, -.8, -.4, 1.2, -.3, -.6)), (.32, (12, -4, 1, .8, -2.3, .6, 1.7)), (.42, T_AIM)]

    def draw(t):
        return move(torso_at(t, DRAW_T, .018, .05), arm_at(t, DRAW, .012))

    def kick(o, a):
        """one shot: wrist, elbow, shoulder give in that order and settle; the weight takes it last"""
        r = lambda d: K(a - d, [(0, 0), (.035, 1), (.12, .48), (.27, -.1), (.47, 0)])  # noqa: E731
        o = merge_move(o, {"chest": dict(rot=-1.3 * r(.02)), "head": dict(rot=1.1 * r(.03)), "hips": dict(tx=3 * r(.03))})
        o["@R"] = plus(o["@R"], ga=12 * r(0), gl=-4 * r(0), fa=6 * r(.008), fl=-10 * r(.008), ua=-2.5 * r(.016), ul=-6 * r(.016))
        return o

    def held(t=0.0, live=0.0):
        o = move(torso_at(9, [(0, T_AIM)]), HOLD)
        b = breath(t) * live
        o["chest"]["ty"] = 1.4 * b
        o["@R"] = plus(o["@R"], ua=.5 * live * S(t, 2), fa=.7 * live * S(t, 2, -.4), ga=.9 * live * S(t, 2, -.8))
        return o

    def fire(t):
        return held()

    def aimed(t):
        return held(t, 1.0)

    def holster(t):
        r = arm_at(t, [(0, HOLD), (.08, (148, 158, 182, 171, 187, 262)), (.3, (133, 167, 148, 183, 146, 271)), (.52, (113, 176, 106, 192, 104, 281)), (.68, REST)], .02)
        tor = torso_at(t, [(0, T_AIM), (.1, (12, -2, .9, .6, -2.1, .5, 1.6)), (.46, (-2, -2, -.4, -.1, .4, 0, -.3)), (.66, ZERO)], .018)
        return move(tor, r)

    def shots(kick_, at_):
        def f(o, t):
            for s in at_:
                o = kick_(o, t - s)
            return o
        return f

    def duel(t):
        # the last shot fired, the barrel drifts up off the target and her weight comes back
        g = K(t, [(.8, 0), (1.15, 1), (1.5, 1.15)])
        o = merge_move(draw(min(t, .46)), {"hips": dict(tx=-5 * g), "chest": dict(rot=.7 * g), "head": dict(rot=1.0 * g)})
        o["@R"] = plus(o["@R"], ua=2.5 * g, fa=6 * g, ga=12 * g)
        return o

    RISE = [(0, REST), (.15, (111, 177, 104, 192, 105, 282)), (.36, (132, 168, 153, 182, 162, 272)), (.56, (151, 160, 210, 172, 238, 265)), (.68, (154, 160, 218, 172, 245, 265)), (.8, UP)]
    RISE_T = [(0, ZERO), (.17, (6, -20, -1.6, .9, 1.9, -.4, -2)), (.5, (-9, -12, 2.8, -1.5, -2.6, .9, 3)), (.7, T_UP)]

    def rise(t):
        return move(torso_at(t, RISE_T, .022, .02), arm_at(t, RISE, .02))

    def shot_up(o, a):
        r = lambda d: K(a - d, [(0, 0), (.035, 1), (.13, .46), (.3, -.09), (.5, 0)])  # noqa: E731
        o = merge_move(o, {"chest": dict(ty=-3 * r(.02), rot=.7 * r(.02)), "head": dict(rot=-1.1 * r(.03)), "hips": dict(ty=-3 * r(.03))})
        o["@R"] = plus(o["@R"], ga=9 * r(0), fa=5 * r(.008), fl=-8 * r(.01), ua=-3 * r(.018), ul=-5 * r(.018))
        return o

    def up_live(t, k=1.0):
        """weight from foot to foot, the shoulders answering the hips, the raised arm last"""
        o = move(torso_at(9, [(0, T_UP)]), UP)
        o = merge_move(o, {"hips": dict(tx=11 * k * S(t, 1.2), rot=-2.9 * k * S(t, 1.2), ty=k * (4.5 * S(t, .6, 1.57) - 4.5)), "waist": dict(rot=1.9 * k * S(t, 1.2, -.35)), "chest": dict(rot=2.1 * k * S(t, 1.2, -.7)),
                           "neck": dict(rot=-.6 * k * S(t, 1.2, -.9)), "head": dict(rot=-2.1 * k * S(t, 1.2, -1.1))})
        o["@R"] = plus(o["@R"], ua=2.2 * k * S(t, 1.2, -.8), fa=3 * k * S(t, 1.2, -1.15), ga=4 * k * S(t, 1.2, -1.5))
        return o

    def bigwin(t):
        return up_live(t)

    LOWER = [(0, UP), (.13, (154, 160, 217, 172, 243, 265)), (.45, (141, 165, 176, 178, 188, 270)), (.72, (124, 173, 130, 189, 130, 278)), (.95, (113, 176, 106, 192, 104, 281)), (1.15, REST)]
    LOWER_T = [(0, T_UP), (.14, (-7, -22, 2.5, -1.3, -2.3, .8, 2.6)), (.7, (2, 1, -.6, .3, .6, 0, -.6)), (1.05, ZERO)]

    def lower(t):
        return move(torso_at(t, LOWER_T, .022), arm_at(t, LOWER, .024))

    def win(t):
        if t <= .8:
            return rise(t)
        if t >= 1.75:
            return lower(t - 1.75)
        return up_live(t - .8, K(t, [(.8, 0), (1.15, .8), (1.45, .8), (1.75, 0)]))

    def blow(t):
        # she tips the barrel up beside her to let the smoke off it, gives it a slow look, and down it goes
        r = arm_at(t, [(0, REST), (.12, (112, 177, 106, 192, 108, 281)), (.55, (134, 170, 178, 180, 222, 272)), (.72, (136, 169, 184, 179, 236, 271)), (1.25, (135, 169, 182, 179, 232, 271)), (1.7, (124, 173, 136, 188, 146, 277)), (2.1, REST)], .03)
        tor = torso_at(t, [(0, ZERO), (.14, (3, -3, .6, -.4, -1, 0, -1)), (.6, (-7, -2, 1.5, -.7, -1.5, .6, 2.4)), (1.3, (-7, -2, 1.5, -.7, -1.5, .7, 3.0)), (1.8, (1, -2, .2, 0, -.3, 0, -.4)), (2.1, ZERO)], .024, .03)
        return move(tor, r)

    R0 = [(0, "rest")]
    anims = {
        "idle": dict(dur=6.0, loop=True, fn=idle, arms=R0, face=[(1.1, 1.24, "closed"), (2.75, 4.2, "smile"), (4.75, 4.89, "closed")]),
        "flirt": dict(dur=2.9, loop=False, fn=flirt, arms=R0, face=[(.5, 1.3, "wink"), (1.3, 2.45, "smile")]),
        "draw": dict(dur=.46, loop=False, fn=draw, soft=(.016, .012), trail=0, arms=R0, face=[(.02, 9, "focus")]),
        "fire": dict(dur=.56, loop=False, fn=fire, after=shots(kick, (0,)), trail=0, arms=R0, face=[(-1, 9, "focus")]),
        "aim": dict(dur=2.0, loop=True, fn=aimed, trail=0, arms=R0, face=[(-1, 9, "focus")]),
        "holster": dict(dur=.76, loop=False, fn=holster, arms=R0, face=[(-1, .12, "focus")]),
        "duel": dict(dur=1.5, loop=False, fn=duel, after=shots(kick, (.46, .58, .695)), soft=(.016, .012), trail=0, arms=R0, face=[(.02, .8, "focus"), (.8, 9, "smile")]),
        "raise": dict(dur=.8, loop=False, fn=rise, arms=R0, face=[(.14, 9, "joy")]),
        "bigwin": dict(dur=2.4, loop=True, fn=bigwin, after=shots(shot_up, (.3, 1.5)), life=.4, arms=R0, face=[(-1, 9, "joy")]),
        "hold": dict(dur=2.4, loop=True, fn=bigwin, life=.4, arms=R0, face=[(-1, 9, "joy")]),
        "lower": dict(dur=1.25, loop=False, fn=lower, arms=R0, face=[(-1, .2, "joy"), (.2, 1.1, "smile")]),
        "win": dict(dur=3.0, loop=False, fn=win, after=shots(shot_up, (.86,)), arms=R0, face=[(.14, 1.9, "joy"), (1.9, 2.75, "smile")]),
        "blow": dict(dur=2.2, loop=False, fn=blow, arms=R0, face=[(.3, 1.25, "wink"), (1.25, 1.85, "smile")]),
    }
    anims["sway"] = dict(dur=6.0, loop=True, fn=lambda t: move(sway(t), plus(as_state(REST), ua=1.2 * S(t, 6, -1), fa=1.6 * S(t, 6, -1.5), ga=1.8 * S(t, 6, -1.9))), soft=(.01, .01), trail=0, arms=R0, face=[])
    anims |= extras(move, 1.25, lambda t, lift, flick: plus(as_state(REST), ua=2 * lift, fa=7 * lift + flick * .15, fl=-3 * lift, ga=8 * lift + flick * .7))
    spec = dict(bones=bones, weights=weights, tips=tips, springs=springs, anims=anims, gun=GUN, poses=poses, grid={"body": 24}, mid=524,
                legs=[("l1", "l2", *LL), ("m1", "m2", *LR)],
                arms_of={"R": dict(S=G[0], hang=.5, pics=[(("g1", "g2", "g3"), seg_of(*G))]), "L": dict(S=H[0], pics=[(("h1", "h2", "h3"), seg_of(*H))])},
                joints={"arm_gun": ("g1", "g2", "g3"), "arm_hip": ("h1", "h2", "h3")})
    solver(spec)
    return spec


def extras(move, calm, gun):
    """small moves that never change a picture, so they can cut in anywhere. torso: (hips x y turn, waist, chest, neck, head), + leans toward
    the reels. `gun(t, lift, flick)` = her resting weapon raised a little / rolled in the hand. calm < 1: smaller and later"""
    Z = (0, 0, 0, 0, 0, 0, 0)
    c = lambda *q: tuple(x * calm for x in q)  # noqa: E731
    LEAN = c(-13, -9, 1.6, -.4, 3.0, .9, 3.2)

    def watch(t):
        # up on her toes toward the last reel: shallow quick breath, the gun hand cannot keep still, a small shift each bar
        o = move(torso_at(9, [(0, LEAN)]), gun(t, 1 + .2 * S(t, 2.4), 2.6 * S(t, .6) * (.55 + .45 * S(t, 2.4, .8))))
        b = breath(t, .8)
        return merge_move(o, {"hips": dict(tx=3 * calm * S(t, 2.4), rot=.7 * calm * S(t, 2.4, .3), ty=-1.5 * breath(t, 1.2)), "chest": dict(ty=1.7 * b, rot=.5 * S(t, 2.4, -.6)),
                              "head": dict(rot=-.9 * calm * S(t, 2.4, -1.0) + .35 * S(t, .8, -.6))})

    def nod(t):
        # yes: the chin dips, comes up past the line, dips again smaller; a hip goes out with it
        tor = torso_at(t, [(0, Z), (.13, c(3, -7, -1.0, .5, 1.0, -.4, -3.4)), (.3, c(-9, 1, 2.6, -1.3, -1.8, 1.0, 5.4)), (.47, c(-7, -4, 2.0, -1.0, -1.3, 0, .6)), (.64, c(-9, 0, 2.4, -1.2, -1.7, .7, 4.0)),
                           (1.0, c(-8, 0, 2.1, -1.0, -1.5, .5, 3.2)), (1.3, c(1, -1, -.3, .1, .3, 0, -.5)), (1.45, Z)], .026, .04)
        return move(tor, gun(t, K(t, [(0, 0), (.3, .9), (.9, .6), (1.35, 0)]), K(t, [(.1, 0), (.26, -9), (.42, 11), (.62, -3), (.8, 0)])))

    def ease(t):
        # she lets the breath go: up, then the shoulders drop, the head rolls away from the board and comes back amused
        tor = torso_at(t, [(0, c(-8, -6, 1.0, -.2, 2.0, .6, 2.2)), (.22, c(-4, 5, .4, 0, .4, .4, 2.0)), (.55, c(8, -9, -2.0, 1.0, -1.6, -1.0, -4.4)), (.8, c(9, -8, -2.1, 1.1, -1.4, -.9, -3.6)),
                           (1.2, c(3, -2, -.8, .4, -.6, .4, 2.0)), (1.5, c(1, -1, -.2, .1, 0, .3, 1.2)), (1.85, Z)], .03, .05)
        o = move(tor, gun(t, K(t, [(0, .8), (.25, 1), (.6, 0), (1.9, 0)]), K(t, [(.5, 0), (.68, 6), (.9, -2), (1.1, 0)])))
        return merge_move(o, {"chest": dict(ty=K(t, [(0, 0), (.22, 4.5), (.6, -3), (1.1, -1), (1.8, 0)]))})

    def glance(t):
        # eyes first: a look along the reels, held; then back over her shoulder with a smile
        tor = torso_at(t, [(0, Z), (.26, c(-6, -1, 1.0, -.3, 1.6, 1.1, 5.0)), (.4, c(-7, -1, 1.1, -.3, 1.8, 1.0, 4.4)), (1.05, c(-7, -1, 1.1, -.3, 1.8, 1.0, 4.6)), (1.38, c(7, -2, -1.5, .8, -1.5, -.9, -4.2)),
                           (1.55, c(8, -1, -1.6, .8, -1.6, -.8, -3.6)), (2.1, c(7, -1, -1.4, .7, -1.4, -.7, -3.2)), (2.7, Z)], .03, .07)
        return move(tor, gun(t, K(t, [(.9, 0), (1.35, .8), (2.0, .6), (2.6, 0)]), K(t, [(1.3, 0), (1.45, -7), (1.65, 9), (1.9, -2), (2.1, 0)])))

    def toss(t):
        # the weight goes over to the other hip and the hair is thrown after it
        tor = torso_at(t, [(0, Z), (.24, c(-11, -6, 2.2, -1.2, -1.6, .9, 5.2)), (.5, c(13, -1, -3.2, 1.7, 2.6, -1.5, -7.2)), (.68, c(12, 0, -2.9, 1.5, 2.3, -.7, -3.8)), (1.5, c(11, -1, -2.6, 1.4, 2.0, -.6, -3.2)),
                           (2.0, c(5, -3, -1.0, .5, .7, -.1, -.6)), (2.45, c(-1, 0, .2, -.1, -.1, 0, .2)), (2.65, Z)], .034)
        return move(tor, gun(t, K(t, [(.1, 0), (.5, 1), (1.4, .7), (2.3, 0)]), K(t, [(.35, 0), (.55, 12), (.75, -7), (.95, 2), (1.2, 0)])))

    def cheer(t):
        # two bounces on the beat (.3, .8), shoulders after the hips; the arms stay where they are
        tor = torso_at(t, [(0, Z), (.13, c(4, -15, -1.6, .8, 1.6, -.4, -2.4)), (.3, c(-11, 7, 3.0, -1.6, -2.6, .9, 4.6)), (.52, c(-5, -13, 1.0, -.4, -.6, .2, .4)), (.63, c(3, -14, -1.0, .6, .8, -.3, -1.8)),
                           (.8, c(12, 7, -3.0, 1.6, 2.6, -.9, -4.4)), (1.05, c(8, -7, -1.8, .9, 1.5, -.3, -1.4)), (1.35, c(5, 0, -1.2, .6, 1.0, -.2, -1.6)), (1.75, Z)], .03)
        return move(tor, gun(t, K(t, [(.1, 0), (.3, 1.2), (.55, .3), (.8, 1.2), (1.1, .4), (1.6, 0)]), K(t, [(.2, 0), (.34, -8), (.5, 5), (.8, 0), (.9, -7), (1.1, 3), (1.3, 0)])))

    REST_ = [(0, "rest")]
    return {
        "watch": dict(dur=2.4, loop=True, fn=watch, arms=REST_, face=[(-1, 9, "focus")]),
        "nod": dict(dur=1.5, loop=False, fn=nod, arms=REST_, face=[(.1, 1.3, "smile")]),
        "ease": dict(dur=1.9, loop=False, fn=ease, arms=REST_, face=[(-1, .1, "focus"), (.5, .95, "half"), (.95, 1.7, "smile")]),
        "glance": dict(dur=2.8, loop=False, fn=glance, arms=REST_, face=[(.05, .19, "closed"), (1.3, 2.4, "smile")]),
        "toss": dict(dur=2.7, loop=False, fn=toss, arms=REST_, face=[(.12, .5, "closed"), (.5, 2.1, "smile")]),
        "cheer": dict(dur=1.85, loop=False, fn=cheer, arms=REST_, face=[(.1, 1.15, "joy"), (1.15, 1.7, "smile")]),
    }


def merge_move(o, torso):
    """add torso channels to a move, arm states untouched"""
    at = {k: v for k, v in o.items() if k[0] == "@"}
    return {**merge({k: v for k, v in o.items() if k[0] != "@"}, torso), **at}


def delilah():
    H = [(420, 395), (280, 522), (404, 645), (480, 650)]
    R = [(655, 440), (735, 565), (748, 385), (867, 195)]
    LL = [(430, 750), (380, 965), (306, 1290)]
    LR = [(600, 750), (578, 965), (600, 1300)]

    def chain(names, pts, parent="chest"):
        return [(n, parent if i == 0 else names[i - 1], pts[i], {"to": pts[i + 1]}) for i, n in enumerate(names)]
    bones = [
        ("root", None, (500, 1536)), ("hips", "root", (530, 690)), ("waist", "hips", (540, 590)), ("chest", "waist", (545, 490)),
        ("neck", "chest", (545, 375)), ("head", "neck", (540, 330)), ("jaw", "head", (508, 303)),
        ("b1", "head", (474, 335)), ("b2", "b1", (460, 450)), ("b3", "b2", (452, 556)), ("bw", "b3", (441, 562)), ("lk", "head", (588, 268)),
        ("cA", "hips", (605, 682)), ("cA2", "cA", (613, 742)), ("cB", "hips", (618, 680)), ("sc", "chest", (556, 366)),
        ("eL", "hips", (407, 724)), ("eL2", "eL", (406, 764)), ("eR", "hips", (678, 724)), ("eR2", "eR", (683, 764)),
        *chain(["l1", "l2"], LL, "hips"), *chain(["m1", "m2"], LR, "hips"),
        *chain(["h1", "h2", "h3"], H), ("hF", "h1", (330, 480)), ("hG", "h2", (290, 590)),
        *chain(["r1", "r2", "r3"], R), ("rF", "r2", (715, 590)), ("gb", "r3", R[2], {"to": R[3], "plain": True}),
        ("propTip", "root", (867, 195)),
    ]
    torso = W_band([(336, "head"), (376, "neck"), (425, "chest"), (520, "chest"), (595, "waist"), (685, "hips"), (2000, "hips")])
    torso = legs_on(torso, [W_chain(LL + [(300, 1380)], ["l1", "l2", "root"], band=60), W_chain(LR + [(604, 1380)], ["m1", "m2", "root"], band=60)],
                    [(740, 520), (900, 505), (1000, 480), (1300, 430)], 770, 890)

    def body(P):
        x, y = P.T
        out = torso(P)
        w = ss((y - 276) / 36) * ss((346 - y) / 10) * ss((x - 566) / 16)   # the hair in front of her far ear
        out = {k: v * (1 - w) for k, v in out.items()}
        out["lk"] = w
        return out
    hip = W_arm(H, ["h1", "h2", "h3"], 50, "chest", 44, upper=[[(310, 395), (440, 350), (475, 470), (460, 570), (405, 606), (378, 604), (348, 552), (330, 524), (306, 470)]],
                hand=[[(412, 605), (500, 605), (500, 700), (412, 700)]])
    rifle = W_arm(R, ["r1", "r2", "r3"], 44, "chest", 40, upper=[[(540, 340), (860, 340), (860, 800), (540, 800)]])
    hfore = W_chain(H[1:], ["h2", "h3"], band=44)
    plait = W_chain([(474, 335), (460, 450), (452, 556), (415, 650)], ["b1", "b2", "b3"], band=40, parent="head", lead=36)

    def braid(P):
        x, y = P.T
        w = ss((434 - x) / 18) * ss((y - 570) / 18) * ss((632 - y) / 12)   # the loose end of her ribbon
        out = {k: v * (1 - w) for k, v in plait(P).items()}
        out["bw"] = w
        return out
    F_r = lambda f: fringe(f, "rF", [(632, 566), (700, 604), (792, 560)], 90)  # noqa: E731
    weights = {
        "body": body,
        "braid": braid,
        "charm_a": hung(body, ("cA", "cA2", 744), y0=684, ramp=12), "charm_b": hung(body, ("cB", None, 0), y0=682, ramp=12),
        "lace_l": hung(body, ("eL", "eL2", 764), y0=727, ramp=18), "lace_r": hung(body, ("eR", "eR2", 764), y0=722, ramp=16),
        "scarf": hung(body, ("sc", None, 0), y0=378, ramp=40),
        "arm_hip": fringe(hip, "hF", [(305, 452), (330, 458), (370, 480), (420, 530)], 80), "hip_back": hip, "hip_fore": fringe(hfore, "hG", [(240, 520), (262, 528), (290, 596), (320, 636), (350, 642)], 90),
        "hand_hip": hfore, "arm_rifle": rifle, "rifle_arm": rifle, "rifle_fore": F_r(rigid("r2")), "rifle_rest": rigid("r3"), "stock": rigid("r3"), "gun_b": rigid("gb"), "hand_b": rigid("r3"),
    }
    tips = {"b3": (415, 650), "bw": (405, 612), "lk": (586, 336), "cA2": (618, 778), "cB": (635, 755), "sc": (569, 420), "eL2": (408, 814), "eR2": (688, 838), "hF": (350, 590), "hG": (290, 715), "rF": (715, 700)}
    springs = {
        "b1": dict(kind="rot", f=1.4, z=.27, g=.48, gr=.24, gravity=.6, wind=.45, ph=0, max=4),
        "b2": dict(kind="rot", f=1.08, z=.21, g=.72, gr=.35, gravity=.3, wind=1.1, ph=-.7, max=8),
        "b3": dict(kind="rot", f=.95, z=.18, g=.95, gr=.44, gravity=.2, wind=2.0, ph=-1.4, max=15),
        "bw": R_(1.7, .14, .8, .5, 18, 2.0, -1.9, .3), "lk": R_(1.9, .2, .5, .3, 6, 1.0, -.5), "sc": R_(2.1, .18, .55, .4, 7, .9, -.3),
        "cA": R_(1.8, .085, .95, .5, 13, .5, 0, .9), "cA2": R_(2.3, .08, .8, .5, 16, .5, -1.2, .6), "cB": R_(2.15, .085, .9, .5, 13, .5, -.7, .9),
        "eL": R_(1.6, .14, .8, .45, 11, 1.0, -.2, .6), "eL2": R_(1.3, .11, .9, .5, 18, 1.7, -1.1, .2), "eR": R_(1.7, .14, .8, .45, 12, 1.1, -.5, .6), "eR2": R_(1.35, .11, .9, .5, 20, 1.9, -1.4, .2),
        "hF": FR(.7), "hG": FR(.9, -.5, 40), "rF": dict(FR(.9, -.8, 150), gravity=.85),
    }
    GUN = {"rest": ("r3", None)}
    poses = {"rest": ["stock", "hip_back", "arm_hip", "hip_fore", "hand_hip", "rifle_arm", "arm_rifle", "rifle_fore", "rifle_rest", "gun_b", "hand_b"]}

    REST = tuple(polar(*R).values())                 # rifle over her shoulder
    HOLD = (60, 142, -166, 138, -177, 224)           # level from the hip, the stock under her elbow
    UP = (40, 146, -92, 186, -74, 232)               # lifted off the shoulder, elbow out
    HIP = tuple(polar(*H).values())                  # the other hand stays on her hip, always
    ZERO = (0, 0, 0, 0, 0, 0, 0)
    T_AIM = (11, -3, -.8, -.4, 1.5, -.6, -1.4)
    T_UP = (7, -22, -2.2, 1.2, 2.2, -.8, -2.4)

    def sway(t, T=6.0):
        b = breath(t, 3.0)
        return {"hips": dict(tx=9 * S(t, T), rot=-1.5 * S(t, T, .2), ty=-1.8 * b), "waist": dict(rot=1.1 * S(t, T, -.3)),
                "chest": dict(rot=.9 * S(t, T, -.6), ty=2.4 * b, sy=1 + .009 * b), "head": dict(rot=-1.3 * S(t, T, -1.3) + .6 * S(t, 3, -.4))}

    def move(torso, r=REST, coin=1.0):
        return {**torso, "@R": r if isinstance(r, dict) else as_state(r), "@L": as_state(HIP), "@rides": {"hips": 1.0}, "@coin": dict(w=coin)}

    def idle(t):
        lift = K(t, [(2.8, 0), (3.15, 1), (3.5, .3), (3.9, 0)])  # she settles the rifle on her shoulder
        drop = K(t, [(3.0, 0), (3.25, -3), (3.6, 3.5), (4.3, 0)])
        return move(torso_at(9, [(0, ZERO)]), plus(as_state(REST), ua=-3 * lift, fl=3 * lift, ga=drop))

    def flirt(t):
        # the head goes over to one side, a hip to the other, the rifle rocks on her shoulder
        rock = K(t, [(.2, 0), (.7, 5), (1.2, -3), (1.7, 2), (2.3, 0)])
        lift = K(t, [(.2, 0), (.75, 1), (1.7, .7), (2.4, 0)])
        tor = torso_at(t, [(0, ZERO), (.18, (4, -3, .8, -.5, -.9, 0, 1.2)), (.7, (-11, -1, -2.2, 1.3, 2.0, .8, 3.0)), (1.1, (-11, -2, -2.2, 1.3, 2.1, 1.2, 4.4)), (1.8, (-9, -1, -1.8, 1, 1.7, .6, 2.4)), (2.5, (1, 0, .2, 0, -.2, 0, .2)), (2.7, ZERO)], .03, .05)
        return move(tor, plus(as_state(REST), ua=-3.5 * lift, fl=3 * lift, ga=rock - 2 * lift))

    DRAW = [(0, REST), (.08, (54, 150, -84, 182, -53, 224)), (.2, (50, 148, -96, 170, -90, 226)), (.3, (55, 144, -142, 146, -140, 226)), (.38, (60, 142, -167, 138, -178, 224)), (.43, HOLD)]
    DRAW_C = [(.1, 1), (.3, -1)]

    def draw(t):
        tor = torso_at(t, [(0, ZERO), (.09, (-4, -3, .8, .4, -1.1, .3, .5)), (.32, (13, -4, -1, -.5, 1.9, -.8, -1.8)), (.42, T_AIM)], .018, .05)
        return move(tor, arm_at(t, DRAW, .004), K(t, DRAW_C))

    def kick(o, a):
        r = lambda d: K(a - d, [(0, 0), (.035, 1), (.13, .46), (.3, -.09), (.5, 0)])  # noqa: E731
        o = merge_move(o, {"chest": dict(rot=-1.9 * r(.014), tx=3 * r(.014)), "waist": dict(rot=-.5 * r(.03)), "head": dict(rot=-.9 * r(.03)), "hips": dict(tx=4 * r(.035))})
        o["@R"] = plus(o["@R"], ga=6 * r(0), fa=3 * r(.006), fl=-15 * r(.004), ua=-2 * r(.014))
        return o

    def held(t=0.0, live=0.0):
        o = move(torso_at(9, [(0, T_AIM)]), HOLD, -1.0)
        o["chest"]["ty"] = 1.4 * live * breath(t)
        o["@R"] = plus(o["@R"], ua=.4 * live * S(t, 2), fa=.5 * live * S(t, 2, -.4), ga=.6 * live * S(t, 2, -.8))
        return o

    def fire(t):
        return held()

    def aimed(t):
        return held(t, 1.0)

    def holster(t):
        # the barrel tips up, the rifle turns over in her hand and drops back on her shoulder; it bounces once
        r = arm_at(t, [(0, HOLD), (.08, (60, 142, -165, 139, -176, 224)), (.28, (55, 144, -140, 148, -136, 226)), (.46, (49, 148, -97, 172, -88, 227)), (.64, (54, 149, -83, 183, -53, 225)), (.8, REST)], .008)
        settle = K(t, [(.6, 0), (.7, -4), (.82, 3), (.95, 0)])
        tor = torso_at(t, [(0, T_AIM), (.08, (12, -2, -.9, -.4, 1.7, -.6, -1.6)), (.5, (-2, -2, .4, .1, -.4, 0, .3)), (.72, ZERO)], .018)
        return move(tor, plus(r, ga=settle), K(t, [(.26, -1), (.56, 1)]))

    def shots(kick_, at_):
        def f(o, t):
            for s in at_:
                o = kick_(o, t - s)
            return o
        return f

    def duel(t):
        g = K(t, [(.86, 0), (1.2, 1), (1.5, 1.15)])
        o = merge_move(draw(min(t, .46)), {"hips": dict(tx=-5 * g), "chest": dict(rot=-.7 * g), "head": dict(rot=-.9 * g)})
        o["@R"] = plus(o["@R"], fa=1.5 * g, ga=3.5 * g)
        return o

    def rise(t):
        r = arm_at(t, [(0, REST), (.16, (61, 146, -84, 178, -54, 223)), (.42, (42, 147, -92, 187, -70, 231)), (.58, (37, 146, -93, 188, -79, 233)), (.76, UP)], .022)
        tor = torso_at(t, [(0, ZERO), (.16, (-6, -21, 1.6, -.9, -1.9, .4, 2)), (.46, (9, -13, -2.6, 1.4, 2.6, -.9, -2.7)), (.66, T_UP)], .022, .02)
        return move(tor, r)

    def up_live(t, k=1.0):
        o = move(torso_at(9, [(0, T_UP)]), UP)
        o = merge_move(o, {"hips": dict(tx=11 * k * S(t, 1.2), rot=-2.9 * k * S(t, 1.2), ty=k * (4.5 * S(t, .6, 1.57) - 4.5)), "waist": dict(rot=1.8 * k * S(t, 1.2, -.35)), "chest": dict(rot=2.0 * k * S(t, 1.2, -.7)),
                           "neck": dict(rot=-.6 * k * S(t, 1.2, -.9)), "head": dict(rot=-2.1 * k * S(t, 1.2, -1.1))})
        pump = breath(t, .6)
        o["@R"] = plus(o["@R"], ua=(2 * S(t, 1.2, -.8) + 4 * pump) * k, fa=2.4 * k * S(t, 1.2, -1.15), fl=-7 * k * pump, ga=5 * k * S(t, 1.2, -1.4))
        return o

    def bigwin(t):
        return up_live(t)

    def lower(t):
        r = arm_at(t, [(0, UP), (.14, (37, 146, -93, 188, -76, 233)), (.55, (50, 148, -88, 183, -62, 227)), (.85, (60, 148, -85, 179, -55, 223)), (1.1, REST)], .022)
        tor = torso_at(t, [(0, T_UP), (.14, (7, -23, -2.4, 1.3, 2.4, -.8, -2.4)), (.7, (-2, 1, .6, -.3, -.6, 0, .6)), (1.05, ZERO)], .022)
        return move(tor, r)

    def win(t):
        if t <= .8:
            return rise(t)
        if t >= 1.75:
            return lower(t - 1.75)
        return up_live(t - .8, K(t, [(.8, 0), (1.05, .9), (1.45, .9), (1.75, 0)]))

    def blow(t):
        # the barrel comes up off her shoulder to let the smoke out; she watches it go, and it drops back
        r = arm_at(t, [(0, REST), (.1, (59, 147, -85, 179, -55, 223)), (.5, (47, 148, -93, 186, -82, 230)), (.68, (45, 148, -94, 187, -88, 231)), (1.15, (46, 148, -94, 187, -85, 231)), (1.55, (55, 148, -86, 181, -57, 225)), (1.8, REST)], .024)
        tor = torso_at(t, [(0, ZERO), (.12, (-3, -3, .6, -.4, -.8, 0, .8)), (.6, (7, -2, -1.6, .8, .8, -.7, -2.6)), (1.15, (7, -2, -1.6, .8, .8, -.8, -3.2)), (1.55, (1, -2, -.2, .1, 0, 0, .3)), (1.9, ZERO)], .024, .03)
        return move(tor, r)

    R0 = [(0, "rest")]
    anims = {
        "idle": dict(dur=6.0, loop=True, fn=idle, arms=R0, face=[(.9, 1.04, "closed"), (2.9, 4.3, "smile"), (4.8, 4.94, "closed")]),
        "flirt": dict(dur=2.8, loop=False, fn=flirt, arms=R0, face=[(.5, 1.25, "wink"), (1.25, 2.4, "smile")]),
        "draw": dict(dur=.46, loop=False, fn=draw, soft=(.016, .012), trail=0, arms=R0, face=[(.02, 9, "focus")]),
        "fire": dict(dur=.56, loop=False, fn=fire, after=shots(kick, (0,)), trail=0, arms=R0, face=[(-1, 9, "focus")]),
        "aim": dict(dur=2.0, loop=True, fn=aimed, trail=0, arms=R0, face=[(-1, 9, "focus")]),
        "holster": dict(dur=.96, loop=False, fn=holster, soft=(.04, .02), trail=0, arms=R0, face=[(-1, .12, "focus")]),
        "duel": dict(dur=1.5, loop=False, fn=duel, after=shots(kick, (.46, .73)), soft=(.016, .012), trail=0, arms=R0, face=[(.02, .88, "focus"), (.88, 9, "smile")]),
        "raise": dict(dur=.8, loop=False, fn=rise, arms=R0, face=[(.14, 9, "joy")]),
        "bigwin": dict(dur=2.4, loop=True, fn=bigwin, life=.4, arms=R0, face=[(-1, 9, "joy")]),
        "hold": dict(dur=2.4, loop=True, fn=bigwin, life=.4, arms=R0, face=[(-1, 9, "joy")]),
        "lower": dict(dur=1.25, loop=False, fn=lower, arms=R0, face=[(-1, .2, "joy"), (.2, 1.1, "smile")]),
        "win": dict(dur=3.0, loop=False, fn=win, arms=R0, face=[(.14, 1.9, "joy"), (1.9, 2.75, "smile")]),
        "blow": dict(dur=2.0, loop=False, fn=blow, arms=R0, face=[(.3, 1.1, "half"), (1.1, 1.75, "smile")]),
    }
    anims["sway"] = dict(dur=6.0, loop=True, fn=lambda t: move(sway(t), plus(as_state(REST), ua=.7 * S(t, 6, -1.2), fa=1.1 * S(t, 6, -1.6), ga=1.5 * S(t, 6, -2))), soft=(.01, .01), trail=0, arms=R0, face=[])
    anims |= extras(move, 1.1, lambda t, lift, flick: plus(as_state(REST), ua=-3 * lift, fl=3 * lift, fa=-.8 * lift, ga=-1.5 * lift + flick * .35))
    spec = dict(bones=bones, weights=weights, tips=tips, springs=springs, anims=anims, gun=GUN, poses=poses, grid={"body": 24, "braid": 12}, mid=515,
                legs=[("l1", "l2", *LL), ("m1", "m2", *LR)],
                arms_of={"R": dict(S=R[0], pics=[(("r1", "r2", "r3"), seg_of(*R))]), "L": dict(S=H[0], pics=[(("h1", "h2", "h3"), seg_of(*H))])},
                joints={"arm_hip": ("h1", "h2", "h3"), "arm_rifle": ("r1", "r2", "r3")})
    solver(spec)
    return spec


def audit(who, an, spec, rig, frames, arms, skin):
    """how far each picture is pushed while it is on show, how fast the joints turn, and how far the muzzle jumps at a swap"""
    worst, prev, tips = {}, {}, None

    def note(k, v, t):
        if v > worst.get(k, (0, 0))[0]:
            worst[k] = (v, t)
    for fi, ch in enumerate(frames):
        t = fi / FPS
        pose = [p for s, p in arms if s <= t + 1e-4][-1]
        A, T, ang = rig.fk(ch)
        for L in spec["poses"][pose]:
            if L not in spec["joints"]:
                continue
            js = spec["joints"][L]
            g = [ang[rig.idx[n]] for n in js]
            note(L[4:] + " elbow", abs(wrap(g[1] - g[0])), t)
            if len(js) > 2:
                note(L[4:] + " wrist", abs(wrap(g[2] - g[1])), t)
            for n in js:
                k = ch[n].get("sx", 1.0)
                note(L[4:] + " length", max(k, 1 / k), t)
                if n in prev and prev[n][1] == fi - 1:
                    note("turn/frame " + n, abs(wrap(ang[rig.idx[n]] - prev[n][0])), t)
                prev[n] = (ang[rig.idx[n]], fi)
        tip = T[rig.idx["propTip"]]
        if tips is not None:
            note("muzzle px/frame", float(np.linalg.norm(tip - tips)), t)
        tips = tip
    lim = lambda k: 85 if "elbow" in k else 62 if "wrist" in k else 1.5 if "length" in k else 23 if "turn" in k else 165  # noqa: E731
    bad = {k: f"{v:.3g}@{t:.2f}" for k, (v, t) in worst.items() if v > lim(k)}
    print(f"  {who} {an}: {'ok' if not bad else bad}")


def thin(keys, fields, tol):
    """drop the baked keys a straight line already gives"""
    out, i = [keys[0]], 0
    while i < len(keys) - 1:
        j = i + 1
        while j + 1 < len(keys) and j + 1 - i < 24:
            a, b = keys[i], keys[j + 1]
            ok = all(abs(a[f] + (b[f] - a[f]) * (keys[k]["time"] - a["time"]) / (b["time"] - a["time"]) - keys[k][f]) <= tol for k in range(i + 1, j + 1) for f in fields)
            if not ok:
                break
            j += 1
        out.append(keys[j])
        i = j
    return out


def face_keys(spans):
    """the expression she goes for, from when (castFaces.ts bends one into the next)"""
    out = [(0.0, next((n for a, b, n in spans if a <= 0 < b), "base"))]
    for a, b, n in spans:
        out += [(a, n)] if a > 0 else []
        if not any(abs(c - b) < .01 for c, _, _ in spans):
            out.append((b, "base"))
    return out


def face_at(keys, t):
    return [n for a, n in keys if a <= t + 1e-6][-1]


def at(keys, t):
    return float(np.interp(t, [k[0] for k in keys], [k[1] for k in keys]))


def lips_mesh(who, at):
    """rows that run along the edges of her lips, so an edge stays a line however far they part; between them, rows of the
    inside of her mouth that the lower lip covers one after the other"""
    q = face_marks.figure(who)
    q = q["lips"][q["mouth"]]
    x0, x1 = q["l"][0], q["r"][0]
    cols = [x0 - 2.5, *np.linspace(x0, x1, 22), x1 + 2.5]
    rows = []
    for x in cols:
        a, b_, c, d = (float(np.interp(x, *np.array(q[k], float).T)) for k in ("uo", "ui", "li", "lo"))
        c, d = max(b_, c), max(b_, c, d)
        rows.append([a - 2.5, a, (a + b_) / 2, *np.linspace(b_, c, 12), (c + d) / 2, d, d + 2.5])
    n = len(rows[0])
    verts = np.array([(x, y) for x, r in zip(cols, rows) for y in r]) - at
    tris = np.array([t for i in range(len(cols) - 1) for j in range(n - 1) for t in ((i * n + j, i * n + n + j, i * n + n + j + 1), (i * n + j, i * n + n + j + 1, i * n + j + 1))])
    lo, hi = np.floor(verts.min(0)).astype(int) - 1, np.ceil(verts.max(0)).astype(int) + 1
    return verts, tris, dict(x=int(lo[0]), y=int(lo[1]), w=int(hi[0] - lo[0]), h=int(hi[1] - lo[1]))


def build(who):
    spec = {"scarlett": scarlett, "delilah": delilah}[who]()
    two_fold(spec)
    files, where = split_parts(who)
    where |= trims.cut(who, files.get("body", "body.png"))
    files |= {n: f"rig_{n}.png" for n in ["body", *trims.TRIMS[who]]}
    rig = spec["rig"] = LimbRig(spec)
    info = json.loads((SRC / who / "layers.json").read_text(encoding="utf-8"))
    order, box = info["order"], info["layers"]
    if who == "scarlett":
        k = order.index("arm_gun_rest")
        order[k:k] = ["arm_gun", "gun_hand"]
    order = [L for L in order if L not in DROP[who] and not L.startswith("face_")]
    if who == "delilah":
        for old, new in (("arm_rifle", ["rifle_arm", "arm_rifle", "gun_b", "rifle_fore", "rifle_rest", "hand_b"]), ("arm_hip", ["arm_hip", "hip_fore"])):
            k = order.index(old)
            order = order[:k] + new + order[k + 1:]
        order[order.index("body"):order.index("body")] = ["stock", "hip_back"]
        order.remove("braid")                        # the level rifle passes in front of her braid
        order.insert(order.index("hip_fore") + 1, "braid")
    k = order.index("body") + 1                      # what hangs from her, right over her; the holsters over the fringe
    order[k:k] = trims.TRIMS[who]
    box = {**box, **where}
    faces = ["f_base", "lips", "lid_near", "lid_far"]
    k = next((i for i, L in enumerate(order) if i > order.index("body") and L in ("braid",)), order.index("body") + 1 + len(trims.TRIMS[who]))
    order = order[:k] + faces + order[k:]
    spec["weights"] |= {f: spec["weights"]["body"] for f in faces}
    meshes, crops = {}, {}
    for L in order:
        im = np.asarray(Image.open(SRC / who / files.get(L, f"{L}.png")).convert("RGBA"))
        b = box[L]
        step = spec["grid"].get(L, 4 if L == "f_base" else 2 if L in faces else 12)
        M = 40
        padded = np.pad(im, ((M, M), (M, M), (0, 0)))
        verts, tris, crop = lips_mesh(who, (b["x"] - M, b["y"] - M)) if L == "lips" else grid_mesh(padded[..., 3], step)
        P = verts + (b["x"] - M, b["y"] - M)
        wd = spec["weights"][L](P)
        names = list(wd)
        W = np.stack([np.clip(np.asarray(wd[n], float) * np.ones(len(P)), 0, None) for n in names], 1)
        W[W < .01] = 0
        top = np.argsort(-W, 1)[:, :4]
        keep = np.zeros_like(W)
        np.put_along_axis(keep, top, np.take_along_axis(W, top, 1), 1)
        keep /= keep.sum(1, keepdims=True)
        cen = verts[tris].mean(1).astype(int)
        painted = np.array([padded[max(0, cy - 5):cy + 6, max(0, cx - 5):cx + 6, 3].max(initial=0) > 40 for cx, cy in cen])
        V = np.stack([rig.to_spine(v) for v in P])
        if L in ("gun_b", "hand_b"):  # the other side of the rifle: right way round when the bone is turned over (scaleY -1)
            r3 = rig.idx["r3"]
            d0 = rig.to_spine(one_arm.B_MUZZLE) - rig.to_spine(one_arm.B_TO)
            d0 = d0 / np.linalg.norm(d0)
            q = V - rig.to_spine(one_arm.B_TO)
            V = rig.P[r3] + np.stack([q @ d0, -(q @ (-d0[1], d0[0]))], 1) @ rotm(rig.theta[r3]).T
        meshes[L] = dict(V=V, tris=tris, crop=crop, bones=[rig.idx[n] for n in names], W=keep, painted=painted, verts=verts, tex=padded, P=P)
        crops[L] = dict(file=files.get(L, f"{L}.png"), x=crop["x"] - M, y=crop["y"] - M, w=crop["w"], h=crop["h"])
    # muzzles that were not given: the far end of the gun in its layer
    for pose, far in ({"rest": ("rifle_rest", (.6, -.8))} if who == "delilah" else {}).items():
        im = np.asarray(Image.open(SRC / who / files.get(far[0], f"{far[0]}.png")).convert("RGBA"))[..., 3]
        ys, xs = np.where(im > 128)
        s = xs * far[1][0] + ys * far[1][1]
        k = s >= s.max() - 6
        spec["gun"][pose] = (spec["gun"][pose][0], (float(xs[k].mean() + box[far[0]]["x"]), float(ys[k].mean() + box[far[0]]["y"])))
    print(who, "muzzles", {k: tuple(round(v) for v in g[1]) for k, g in spec["gun"].items()})

    def skin(ch, L):
        A, T, _ = rig.fk(ch)
        m = meshes[L]
        o = np.zeros_like(m["V"])
        for k, bi in enumerate(m["bones"]):
            w = m["W"][:, k]
            if w.any():
                o += w[:, None] * ((m["V"] - rig.P[bi]) @ (A[bi] @ rig.back[bi]).T + T[bi])
        return o

    r3, r4 = lambda x: round(float(x), 3), lambda x: round(float(x), 4)
    jb = []
    for i, n in enumerate(rig.names):
        b = {"name": n}
        if rig.parent[i] >= 0:
            b.update(parent=rig.names[rig.parent[i]], x=r4(rig.local[i][0] * SCALE), y=r4(rig.local[i][1] * SCALE))
        if abs(rig.setup_rot[i]) > 1e-6:
            b["rotation"] = r4(rig.setup_rot[i])
        if rig.noscale[i]:
            b["inherit"] = "noScale"
        jb.append(b)
    slots, atts = [], {}
    for L in order:
        slots.append({"name": "face" if L == "f_base" else L, "bone": "root", "attachment": L} | ({"color": "ffffff00"} if L in faces[1:] or L in ("gun_b", "hand_b") else {}))
        m, c = meshes[L], meshes[L]["crop"]
        vv = []
        for vi in range(len(m["V"])):
            ks = [k for k in range(len(m["bones"])) if m["W"][vi, k] > 0]
            vv.append(len(ks))
            for k in ks:
                bx, by = rig.back[m["bones"][k]] @ (m["V"][vi] - rig.P[m["bones"][k]]) * SCALE
                vv += [m["bones"][k], r3(bx), r3(by), round(float(m["W"][vi, k]), 4)]
        uv = ((m["verts"] - (c["x"], c["y"])) / (c["w"], c["h"])).round(4).ravel().tolist()
        atts.setdefault("face" if L == "f_base" else L, {})[L] = {"type": "mesh", "uvs": uv, "triangles": m["tris"].ravel().tolist(), "vertices": vv, "hull": 0, "width": r3(c["w"] * SCALE), "height": r3(c["h"] * SCALE)}
    # the expression a clip asks for: a name on a slot that draws nothing, castFaces.ts does the rest
    moods = ("base", "half", "closed", "smile", "joy", "focus", "wink")
    slots.append({"name": "mood", "bone": "root", "attachment": "f_base"})
    atts["mood"] = {f"f_{n}": {"type": "point"} for n in moods}
    baked, alpha, anims, folds, ends = {}, {}, {}, {}, {}
    for an, a in spec["anims"].items():
        if ONLY and an not in ONLY:
            continue
        frames = [{k: dict(v) for k, v in a["fn"](min(fi / FPS, a["dur"])).items()} for fi in range(int(a["dur"] * FPS + 1e-6) + 1)]  # the springs run in the game
        arms = a["arms"]
        for fi, ch in enumerate(frames):
            t = fi / FPS
            pose = [p for s, p in arms if s <= t + 1e-6][-1]
            bn, tip = spec["gun"].get(pose, spec["gun"]["rest"])
            A, T, _ = rig.fk(ch)
            i = rig.idx[bn]
            world = A[i] @ rig.back[i] @ (rig.to_spine(tip) - rig.P[i]) + T[i]
            if ch.get("r3", {}).get("sy", 1) < 0:
                i = rig.idx["gb"]
                world = A[i] @ (np.hypot(*np.subtract(one_arm.B_MUZZLE, one_arm.B_TO)), 0) + T[i]
            d = world - rig.local[rig.idx["propTip"]] - rig.P[0]
            ch = dict(ch)
            ch["propTip"] = dict(tx=d[0], ty=d[1])
            frames[fi] = ch
        for n in rig.names:  # one turn a clip, no jump from 180 to -180 between two keys
            q = np.degrees(np.unwrap(np.radians([c.get(n, {}).get("rot", 0.0) for c in frames])))
            after = {"aim": "draw", "fire": "draw", "holster": "draw", "bigwin": "raise", "hold": "raise", "lower": "raise"}.get(an)
            near = ends[after][n][1] if after in ends else ends["idle"][n][0] if an != "idle" else 0.0
            q = q - 360 * round((q[0] - near) / 360)
            ends.setdefault(an, {})[n] = (q[0], q[-1])
            for c, v in zip(frames, q):
                if n in c:
                    c[n]["rot"] = float(v)
        baked[an] = frames
        alpha[an] = face_keys(a["face"])
        tl = {}
        for n in rig.names:
            ks = {"rotate": [], "translate": [], "scale": []}
            for fi, ch in enumerate(frames):
                t, c = r4(min(fi / FPS, a["dur"])), ch.get(n, {})
                ks["rotate"].append({"time": t, "value": r3(c.get("rot", 0))})
                ks["translate"].append({"time": t, "x": r3(c.get("tx", 0) * SCALE), "y": r3(c.get("ty", 0) * SCALE)})
                ks["scale"].append({"time": t, "x": r4(c.get("sx", 1)), "y": r4(c.get("sy", 1))})
            d = {}
            if any(abs(k["value"]) > .01 for k in ks["rotate"]):
                d["rotate"] = thin(ks["rotate"], ["value"], .03)
            if any(abs(k["x"]) + abs(k["y"]) > .01 for k in ks["translate"]):
                d["translate"] = thin(ks["translate"], ["x", "y"], .05)
            if any(abs(k["x"] - 1) + abs(k["y"] - 1) > .0005 for k in ks["scale"]):
                d["scale"] = thin(ks["scale"], ["x", "y"], .0004)
            if d:
                tl[n] = d
        anims[an] = {"bones": tl, "slots": {"mood": {"attachment": [{"time": r4(t), "name": f"f_{n}"} for t, n in alpha[an] if t < a["dur"]]}}}
        # folded paint while it is on show, with everything that hangs thrown as far as it ever goes, one way and the other
        n = {}
        for fi, ch in list(enumerate(frames))[::4]:
            way = 1 if fi % 8 else -1
            ch = ch | {s: {**ch.get(s, {}), "rot": ch.get(s, {}).get("rot", 0.0) + way * (1 if fi % 16 < 8 or s[-1] != "2" else -1) * v["max"]} for s, v in spec["springs"].items()}
            for L in order:
                if L in faces or not sight(L, ch):
                    continue
                side = -1 if L in ("gun_b", "hand_b") else 1
                v = skin(ch, L)[meshes[L]["tris"]]
                o = meshes[L]["V"][meshes[L]["tris"]]
                cr = lambda q: (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])  # noqa: E731
                k = int(((side * cr(v) * cr(o) <= 0) & meshes[L]["painted"]).sum())
                if k:
                    n[L] = max(n.get(L, 0), k)
        if n:
            folds[an] = n
        audit(who, an, spec, rig, frames, arms, skin)
    name = f"{who}Hostess"
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    if ONLY:
        print("folds", folds)
        return render(who, spec, rig, order, meshes, baked, alpha, skin)
    off = {(an, n): round(e[n][1] - ends["idle"][n][0]) for an, e in ends.items() for n in e if an in ("holster", "lower", "win", "flirt", "blow", "nod", "toss") and abs(e[n][1] - ends["idle"][n][0]) > 20}
    print("  turned on coming home:", off or "none")
    anims["fire2"] = anims["fire"]
    write_springs(who, spec, rig)
    face_marks.write()
    sk = {"skeleton": {"spine": "4.2.74", "x": r3(-rig.O[0] * SCALE), "y": 0, "width": r3(1024 * SCALE), "height": r3(1536 * SCALE), "images": "", "audio": ""},
          "bones": jb, "slots": slots, "skins": [{"name": "default", "attachments": atts}], "animations": anims}
    (out / f"{name}.json").write_text(json.dumps(sk, separators=(",", ":")), encoding="utf-8", newline="\n")
    # crops may start outside the cut picture: PIL's crop pads with nothing
    pack_atlas(SRC / who, crops, out, name, TEX)
    print(who, "json KB", (out / f"{name}.json").stat().st_size // 1024, "folds", folds)
    if "--quick" not in sys.argv:
        render(who, spec, rig, order, meshes, baked, alpha, skin)


def write_springs(who, spec, rig):
    """src/game/castSprings.ts: the hair and fringe the game swings itself, in the skeleton's own units (y up)"""
    path = APP / "src/game/castSprings.ts"
    have = json.loads(path.read_text(encoding="utf-8").split("// data\n")[1].split(" as const")[0].split("= ", 1)[1]) if path.exists() else {}
    kids = {rig.names[p]: rig.names[i] for i, p in enumerate(rig.parent) if p >= 0 and rig.names[i] in spec["springs"]}
    rows = []
    for n, s in spec["springs"].items():
        end = rig.P[rig.idx[kids[n]]] if n in kids and n not in spec["tips"] else rig.to_spine(spec["tips"][n])
        rows.append(dict(bone=n, tip=[round(float(v) * SCALE, 2) for v in end], f=s["f"], z=s["z"], g=s["g"], gr=s["gr"], gravity=s.get("gravity", 0), wind=s["wind"], ph=s["ph"], max=s["max"], **({"from": s["from"]} if "from" in s else {})))
    have[who] = rows
    path.write_text("// Written by design/scarlet/build_cast.py: each spring bone's far end in the rest pose and its numbers (castMotion.ts).\n// data\nexport const CAST_SPRINGS = "
                    + json.dumps({k: have[k] for k in sorted(have)}, indent=1).replace('"bone"', '\n"bone"') + " as const;\n", encoding="utf-8", newline="\n")


def sight(L, ch):
    """the two sides of Delilah's rifle: whichever faces us (castMotion.ts does the same)"""
    w = ch.get("r3", {}).get("sy", 1)
    return not (L in ("stock", "rifle_rest") and w < 0 or L in ("gun_b", "hand_b") and w > 0)


def render(who, spec, rig, order, meshes, baked, alpha, skin):
    """check sheet: six frames of every clip, drawn with the same weights the game uses"""
    Q, X0, Y0, W_, H_ = .3, -330, -330, 1330, 1180
    rows = []
    for an, a in spec["anims"].items():
        if an not in baked:
            continue
        n = len(baked[an])
        row = []
        for fi in [int(round(x * (n - 1))) for x in ((0, .2, .4, .6, .8, 1) if an in ("idle", "aim", "bigwin", "fire") else (.1, .22, .32, .45, .7, .92))]:
            buf = np.full((int(H_ * Q), int(W_ * Q), 3), .42, np.float32)
            for L in order:
                if L in ("lips", "lid_near", "lid_far") or not sight(L, baked[an][fi]):
                    continue
                al = 1
                m = meshes[L]
                dst = (rig.to_img(skin(baked[an][fi], L)) - (X0, Y0)) * Q
                draw_mesh(buf, m, dst, al)
            img = (buf * 255).clip(0, 255).astype(np.uint8)
            row.append(cv2.putText(img.copy(), f"{an} {fi / FPS:.2f}", (4, 14), 0, .42, (255, 240, 120), 1))
        rows.append(np.hstack(row))
    half = (len(rows) + 1) // 2
    for k in range(2):
        Image.fromarray(np.vstack(rows[k * half:(k + 1) * half])).save(TMP / f"rig_{who}{k}.jpg", quality=88)


def draw_mesh(buf, m, dst, al):
    """piecewise-affine through an inverse map: fast enough for a sheet"""
    H, W = buf.shape[:2]
    tex = m.setdefault("pre", None)
    if tex is None:
        t = m["tex"].astype(np.float32) / 255
        t[..., :3] *= t[..., 3:]
        m["pre"] = tex = t
    mx, my = np.full((H, W), -9, np.float32), np.full((H, W), -9, np.float32)
    for t in m["tris"]:
        p, q = dst[t], m["verts"][t]
        x0, y0 = np.floor(p.min(0)).astype(int)
        x1, y1 = np.ceil(p.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-6:
            continue
        a = ((p[1, 1] - p[2, 1]) * (gx - p[2, 0]) + (p[2, 0] - p[1, 0]) * (gy - p[2, 1])) / d
        b = ((p[2, 1] - p[0, 1]) * (gx - p[2, 0]) + (p[0, 0] - p[2, 0]) * (gy - p[2, 1])) / d
        c = 1 - a - b
        k = (a >= -1e-3) & (b >= -1e-3) & (c >= -1e-3)
        mx[y0:y1, x0:x1][k] = (a * q[0, 0] + b * q[1, 0] + c * q[2, 0])[k]
        my[y0:y1, x0:x1][k] = (a * q[0, 1] + b * q[1, 1] + c * q[2, 1])[k]
    s = cv2.remap(cv2.GaussianBlur(tex, (0, 0), 1.1), mx, my, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)) * al
    buf *= 1 - s[..., 3:]
    buf += s[..., :3]


if __name__ == "__main__":
    for w in [a for a in sys.argv[1:] if a[0] != "-"] or ["scarlett", "delilah"]:
        build(w)
