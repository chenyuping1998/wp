"""Scarlet Draw hostesses: layered art -> weighted-mesh Spine 4.2 skeletons with baked secondary motion.

Layers come from assemble_mb_layers.py (cels/layers/<who>/, full 1024x1536 canvases, layers.json = draw order).
Every layer becomes a grid mesh whose vertices are weighted to bones by rule:
  vband   - body: head / neck / chest / waist / hips / root bands down the figure
  chain   - hair locks, arms, hip chain: weights follow a polyline, blending at the joints
  blob    - bust / hips jiggle: elliptical falloff to a spring bone, zero at the silhouette so no outline is exposed
Hair, hat, feather, flower, hip chain and the jiggle bones are damped springs driven by the keyed body
motion (inertia + parent rotation) plus a looping breeze; they are simulated at 120 Hz and baked into 30 fps keys,
so the game needs no physics and every play is the same. Loops are simulated three cycles and the last one is kept.

Outputs
  cels/rig/<who>/<who>Hostess.json/.atlas/.png   Spine 4.2.74, export scale SCALE
  D:/AI-work/temp/scarlet-draw/rig/<who>_*.png/.gif           check sheets and previews (temporary)
  D:/AI-work/temp/scarlet-draw/rig/<who>_verify.json          sample vertices for verify_hostess_rig.mjs

usage: python design/build_hostess_rig.py [delilah|scarlett ...] [--no-gif]
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

CELS = Path(r"E:/stake/proposals/ScarletDraw西部女槍手/cels")
LAYERS = CELS / "layers"
OUTR = CELS / "rig"
TMP = Path("D:/AI-work/temp/scarlet-draw/rig")
PACK = Path(r"E:/stake/wp/tools/mascot-rig/py/pack.py")
FPS, SIM = 30, 120
SCALE = 0.6  # export scale (1024x1536 canvas -> 614x922 skeleton units)
PATCHES = ("eyes_closed", "mouth_smile")


def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- weights (vertex image coords -> {bone: w})
def W_rigid(b):
    return lambda P: {b: np.ones(len(P))}


def W_band(stops, axis=1):
    """stops [(coord, bone)] in increasing coord; full weight at each stop, smooth blend between."""
    def f(P):
        y = P[:, axis]
        out = {}
        for i, (yy, b) in enumerate(stops):
            w = np.zeros(len(P))
            if i == 0:
                w = np.where(y <= yy, 1.0, 0.0)
            if i == len(stops) - 1:
                w = np.maximum(w, np.where(y >= yy, 1.0, 0.0))
            if i > 0:
                y0 = stops[i - 1][0]
                m = (y > y0) & (y <= yy)
                w = np.where(m, ss((y - y0) / (yy - y0)), w)
            if i < len(stops) - 1:
                y1 = stops[i + 1][0]
                m = (y > yy) & (y < y1)
                w = np.where(m, 1 - ss((y - yy) / (y1 - yy)), w)
            out[b] = out.get(b, 0) + w
        return out
    return f


def W_chain(pts, bones, band=30.0, parent=None, lead=40.0):
    """bones[i] owns segment pts[i]->pts[i+1]; weights blend +-band around interior joints along the arc.
    With a parent, the first `lead` px of the chain (and anything before its start) fade in from the parent."""
    pts = np.asarray(pts, float)
    segs = len(pts) - 1
    assert len(bones) == segs
    L = np.linalg.norm(pts[1:] - pts[:-1], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(L)])

    def f(P):
        n = len(P)
        best = np.full(n, 1e18)
        s = np.zeros(n)
        for i in range(segs):
            a, d = pts[i], pts[i + 1] - pts[i]
            t = ((P - a) @ d) / (d @ d)
            t = np.clip(t, -np.inf if i == 0 else 0.0, np.inf if i == segs - 1 else 1.0)
            q = a + t[:, None] * d
            dist = ((P - q) ** 2).sum(1)
            m = dist < best
            best[m] = dist[m]
            s[m] = cum[i] + t[m] * L[i]
        F = [np.ones(n)] + [ss((s - cum[j] + band) / (2 * band)) for j in range(1, segs)] + [np.zeros(n)]
        out = {}
        for i, b in enumerate(bones):
            out[b] = out.get(b, 0) + (F[i] - F[i + 1])
        if parent:
            g = ss(s / lead)
            for b in list(out):
                out[b] = out[b] * g
            out[parent] = out.get(parent, 0) + (1 - g)
        return out
    return f


def W_blob(base, blobs, envelope):
    """blobs [(bone, (cx, cy), (rx, ry))]: weight 1 at the centre falling to 0 at the ellipse edge."""
    def f(P):
        out = base(P)
        limit = envelope(P)
        ws = []
        for b, (cx, cy), (rx, ry) in blobs:
            r = np.sqrt(((P[:, 0] - cx) / rx) ** 2 + ((P[:, 1] - cy) / ry) ** 2)
            ws.append((b, (1 - ss(r)) * limit))
        tw = sum(w for _, w in ws)
        k = np.where(tw > 1, 1 / np.maximum(tw, 1e-9), 1.0)
        for b in out:
            out[b] = out[b] * (1 - np.minimum(tw, 1))
        for b, w in ws:
            out[b] = out.get(b, 0) + w * k
        return out
    return f


def W_split(fa, fb, x0, x1, axis=0):
    """fa below x0, fb above x1 (along axis), blended between."""
    def f(P):
        g = ss((P[:, axis] - x0) / (x1 - x0))
        a, b = fa(P), fb(P)
        out = {}
        for k, v in a.items():
            out[k] = out.get(k, 0) + v * (1 - g)
        for k, v in b.items():
            out[k] = out.get(k, 0) + v * g
        return out
    return f


# ---------------------------------------------------------------- motion helpers
def S(t, period, ph=0.0):
    return math.sin(2 * math.pi * t / period + ph)


def C(t, period, ph=0.0):
    return math.cos(2 * math.pi * t / period + ph)


def K(t, keys):
    """Catmull-Rom through (time, value) keys, held flat outside."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            vp = keys[i - 1][1] if i > 0 else v0
            vn = keys[i + 2][1] if i + 2 < len(keys) else v1
            tp = keys[i - 1][0] if i > 0 else t0 - (t1 - t0)
            tn = keys[i + 2][0] if i + 2 < len(keys) else t1 + (t1 - t0)
            u = (t - t0) / (t1 - t0)
            m0 = (v1 - vp) / (t1 - tp) * (t1 - t0)
            m1 = (vn - v0) / (tn - t0) * (t1 - t0)
            if (v0 - vp) * (v1 - v0) <= 0:  # turning point: flat tangent, no overshoot
                m0 = 0.0
            if (v1 - v0) * (vn - v1) <= 0:
                m1 = 0.0
            u2, u3 = u * u, u * u * u
            return (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v1 + (u3 - u2) * m1
    return keys[-1][1]


def breath(t, period=2.0):
    return 0.5 - 0.5 * C(t, period)


# ---------------------------------------------------------------- characters
def delilah():
    bones = [
        ("root", None, (500, 1536)),
        ("hips", "root", (480, 650)), ("waist", "hips", (495, 545)), ("chest", "waist", (510, 430)),
        ("neck", "chest", (520, 285)), ("head", "neck", (520, 235)),
        ("bustL", "chest", (481, 413)), ("bustR", "chest", (614, 417)),
        ("beltVialRing", "hips", (570, 658)), ("beltVialSwing", "beltVialRing", (596, 687)),
        ("shoulderR", "chest", (645, 320)), ("elbowR", "shoulderR", (672, 600)), ("handR", "elbowR", (686, 804)),
        ("shoulderL", "chest", (400, 372)), ("elbowL", "shoulderL", (305, 540)), ("handL", "elbowL", (205, 372)),
        ("propTip", "handL", (211, 237)),
        ("hb1", "neck", (522, 256)), ("hb2", "hb1", (520, 407)), ("hb3", "hb2", (516, 556)),
        ("hfl1", "head", (440, 160)), ("hfl2", "hfl1", (425, 300)), ("hfl3", "hfl2", (410, 450)),
        ("hfr1", "head", (595, 160)), ("hfr2", "hfr1", (610, 300)), ("hfr3", "hfr2", (625, 450)),
        ("hat", "head", (440, 125)), ("feather", "hat", (370, 95)),
    ]
    hfl = W_chain([(440, 160), (425, 300), (410, 450), (400, 590)], ["hfl1", "hfl2", "hfl3"], band=50, parent="head", lead=60)
    hfr = W_chain([(595, 160), (610, 300), (625, 450), (640, 590)], ["hfr1", "hfr2", "hfr3"], band=50, parent="head", lead=60)
    front = W_split(hfl, hfr, 505, 535)
    back = W_chain([(522, 256), (520, 407), (516, 556), (517, 688)], ["hb1", "hb2", "hb3"],
                   band=65, parent="neck", lead=64)
    raised_arm = W_chain([(400, 372), (305, 540), (205, 372), (215, 250)],
                         ["shoulderL", "elbowL", "handL"], band=55, parent="chest", lead=55)
    lower_arm = W_chain([(645, 320), (672, 600), (686, 804), (665, 940)],
                        ["shoulderR", "elbowR", "handR"], band=45, parent="chest", lead=70)
    torso = W_band([(215, "head"), (275, "neck"), (330, "chest"), (446, "chest"), (502, "waist"),
                    (650, "hips"), (800, "hips"), (940, "root")])

    def bust_outline(P):
        # Fall back to the same weights as the corset along the underside of both cups.
        x, y = P.T
        hem = np.interp(x, [392, 433, 476, 516, 549, 576, 616, 649, 685],
                           [425, 445, 452, 451, 458, 469, 473, 461, 430])
        return ss((hem - y) / 27)

    weights = {
        "body": torso,
        "bust": W_blob(torso, [("bustL", (481, 413), (85, 68)), ("bustR", (614, 417), (78, 74))], bust_outline),
        "belt_vials": W_chain([(570, 658), (596, 687), (618, 762)],
                              ["beltVialRing", "beltVialSwing"], band=19, parent="hips", lead=21),
        "arm_r": W_split(lower_arm, W_rigid("handR"), 774, 811, axis=1),
        "arm_l": raised_arm,
        "vial_liquid": raised_arm,
        "hair_front": W_split(W_rigid("head"), front, 167, 242, axis=1),
        "hair_back": W_split(W_rigid("head"), back, 201, 296, axis=1),
        "hat": W_band([(335, "feather"), (395, "hat")], axis=0),
        "eyes_closed": W_rigid("head"),
        "mouth_smile": W_rigid("head"),
    }
    tips = {"hfl3": (400, 551), "hfr3": (640, 551), "hb3": (517, 688), "hat": (470, 60), "feather": (320, 40),
            "beltVialSwing": (618, 757)}
    springs = {
        "bustL": dict(kind="trans", f=2.8, z=0.37, g=(1.6, 2.9), max=12.0, squash=.004),
        "bustR": dict(kind="trans", f=3.05, z=0.40, g=(1.5, 2.85), max=11.5, squash=.004),
        "beltVialRing": dict(kind="rot", f=2.8, z=0.52, g=.24, gr=.12, gravity=.75, wind=0, ph=0, max=2.2),
        "beltVialSwing": dict(kind="rot", f=2.15, z=0.43, g=.36, gr=.10, gravity=.85, wind=0, ph=0, max=4.0),
        "hfl1": dict(kind="rot", f=1.6, z=0.44, g=0.33, gr=0.14, wind=0.28, ph=0.0, max=1.6),
        "hfl2": dict(kind="rot", f=1.25, z=0.35, g=0.56, gr=0.22, wind=0.58, ph=-0.65, max=3.2),
        "hfl3": dict(kind="rot", f=1.05, z=0.31, g=0.68, gr=0.27, wind=0.87, ph=-1.30, max=4.2),
        "hfr1": dict(kind="rot", f=1.58, z=0.43, g=0.34, gr=0.14, wind=0.31, ph=-0.25, max=1.7),
        "hfr2": dict(kind="rot", f=1.21, z=0.36, g=0.55, gr=0.22, wind=0.61, ph=-0.94, max=3.2),
        "hfr3": dict(kind="rot", f=1.01, z=0.30, g=0.69, gr=0.27, wind=0.90, ph=-1.61, max=4.2),
        "hb1": dict(kind="rot", f=1.34, z=0.46, g=0.31, gr=0.12, wind=0.27, ph=-0.20, max=1.45),
        "hb2": dict(kind="rot", f=1.12, z=0.38, g=0.47, gr=0.19, wind=0.61, ph=-0.90, max=2.4),
        "hb3": dict(kind="rot", f=0.94, z=0.32, g=0.55, gr=0.20, wind=0.80, ph=-1.52, max=3.2),
        "hat": dict(kind="rot", f=3.0, z=0.25, g=0.28, gr=0.2, wind=0.0, ph=0.0, max=2.7),
        "feather": dict(kind="rot", f=1.9, z=0.2, g=0.7, gr=0.32, wind=1.25, ph=-0.8, max=6.3),
    }

    def idle(t):
        b = breath(t)
        return {
            "hips": dict(tx=4 * S(t, 4), rot=-1.0 * S(t, 4, 0.3)),
            "waist": dict(rot=0.7 * S(t, 4, -0.5)),
            "chest": dict(rot=0.9 * S(t, 4, -1.0), ty=1.5 * b, sy=1 + 0.012 * b),
            "neck": dict(rot=-0.5 * S(t, 4, -1.3)),
            "head": dict(rot=-1.3 * S(t, 4, -1.6) + 0.6 * S(t, 2, -0.4)),
            "bustL": dict(ty=1.65 * breath(t - .12)), "bustR": dict(ty=1.5 * breath(t - .17)),
            "shoulderL": dict(rot=1.5 * S(t, 4, -1.2)), "elbowL": dict(rot=-1.8 * S(t, 4, -1.5)),
            "handL": dict(rot=4 * S(t, 4, -1.9)),
            "shoulderR": dict(rot=0.8 * S(t, 4, -1.2)), "elbowR": dict(rot=0.6 * S(t, 4, -1.5)),
            "handR": dict(rot=2.0 * S(t, 4, -1.9)),
        }

    def win(t):
        return {
            "hips": dict(tx=K(t, [(0, 0), (0.22, -3), (0.45, 6), (1.0, 5), (1.7, 0), (2.2, 0)]),
                         ty=K(t, [(0, 0), (0.22, -4), (0.45, 2), (0.8, 0), (2.2, 0)])),
            "chest": dict(rot=K(t, [(0, 0), (0.22, 1.5), (0.45, -3), (1.0, -2.5), (1.7, 0), (2.2, 0)]),
                          ty=K(t, [(0, 0), (0.22, -7), (0.42, 9), (0.7, 2), (1.0, 4), (1.6, 0), (2.2, 0)])),
            "head": dict(rot=K(t, [(0, 0), (0.25, 3), (0.5, -5), (1.2, -4), (1.8, 0), (2.2, 0)])),
            "shoulderL": dict(rot=K(t, [(0, 0), (0.25, 4), (0.5, -14), (1.2, -12), (1.8, 0), (2.2, 0)])),
            "elbowL": dict(rot=K(t, [(0, 0), (0.25, -2), (0.5, 8), (1.2, 6), (1.8, 0), (2.2, 0)])),
            "handL": dict(rot=K(t, [(0, 0), (0.3, -6), (0.55, 10), (1.2, 6), (1.8, 0), (2.2, 0)])),
            "shoulderR": dict(rot=K(t, [(0, 0), (0.25, 1), (0.5, -2), (1.2, -1.5), (1.8, 0), (2.2, 0)])),
        }

    def bigwin(t):
        return {
            "hips": dict(tx=7 * S(t, 1.2), ty=-5 * C(t, 0.6), rot=-2 * S(t, 1.2, 0.2)),
            "chest": dict(rot=1.5 * S(t, 1.2, -0.6), ty=-3 * C(t, 0.6, -0.5)),
            "head": dict(rot=-2 * S(t, 1.2, -1.0) + 1 * S(t, 0.6, -1)),
            "shoulderL": dict(rot=-8 * (0.5 - 0.5 * C(t, 1.2))), "elbowL": dict(rot=3 * (0.5 - 0.5 * C(t, 1.2, -0.3))),
            "handL": dict(rot=6 * S(t, 0.6, -1)),
            "shoulderR": dict(rot=2 * S(t, 1.2, -0.8)),
        }

    def cast(t):
        return {
            "hips": dict(tx=K(t, [(0, 0), (.27, -1.8), (.47, 3.0), (.7, 1.1), (1.25, 0)]),
                         rot=K(t, [(0, 0), (.27, .38), (.47, -.68), (.7, -.24), (1.25, 0)])),
            "chest": dict(rot=K(t, [(0, 0), (.28, 2), (.46, -3), (.73, -1.5), (1.25, 0)])),
            "head": dict(rot=K(t, [(0, 0), (.28, 3), (.52, -4), (.8, -2), (1.25, 0)])),
            "shoulderL": dict(rot=K(t, [(0, 0), (.28, 4), (.46, -13), (.66, -10), (1.25, 0)])),
            "elbowL": dict(rot=K(t, [(0, 0), (.28, -2), (.46, 8), (.69, 5), (1.25, 0)])),
            "handL": dict(rot=K(t, [(0, 0), (.31, -8), (.46, 11), (.62, -2), (.8, 3), (1.25, 0)])),
        }

    anims = {
        "idle": dict(dur=4.0, loop=True, fn=idle, eyes=[(0.72, 0.83), (2.08, 2.20), (3.22, 3.32), (3.46, 3.56)], smile=[]),
        "cast": dict(dur=1.25, loop=False, fn=cast, eyes=[(0.15, 0.24)], smile=[(0.46, 1.1)]),
        "win": dict(dur=2.2, loop=False, fn=win, eyes=[(1.85, 1.96)], smile=[(0.35, 2.0)]),
        "bigwin": dict(dur=2.4, loop=True, fn=bigwin, eyes=[(1.64, 1.75)], smile=[(0.0, 2.4)]),
    }
    return dict(name="delilahHostess", bones=bones, weights=weights, tips=tips, springs=springs, anims=anims,
                grid={"body": 22, "bust": 10, "belt_vials": 10, "arm_l": 12, "arm_r": 12, "hair_front": 12,
                      "hair_back": 16, "vial_liquid": 6, "eyes_closed": 14, "mouth_smile": 12})


def scarlett():
    bones = [
        ("root", None, (520, 1536)),
        ("hips", "root", (515, 640)), ("waist", "hips", (500, 490)), ("chest", "waist", (480, 340)),
        ("neck", "chest", (490, 225)), ("head", "neck", (470, 190)),
        ("cheekL", "hips", (478, 657)), ("cheekR", "hips", (623, 673)),
        ("shoulderL", "chest", (375, 335)), ("elbowL", "shoulderL", (300, 475)), ("handL", "elbowL", (225, 285)),
        ("flower", "handL", (245, 235)), ("propTip", "flower", (265, 148)),
        # the right hand rests on the hip: it hangs from the hips, the forearm stretches between
        ("shoulderR", "chest", (650, 330)), ("elbowR", "shoulderR", (770, 430)), ("handR", "hips", (650, 545)),
        # the long back hair lies on the back: it hangs from the neck, so turning the head cannot
        # open a gap between hair and back (12-20 review)
        ("hb1", "neck", (560, 110)), ("hb2", "hb1", (600, 270)), ("hb3", "hb2", (640, 430)),
        ("hs1", "head", (598, 110)), ("hs2", "hs1", (600, 250)), ("hs3", "hs2", (600, 370)),
        ("hfl1", "head", (420, 110)), ("hfl2", "hfl1", (405, 190)),
        ("hc1", "hips", (400, 595)), ("hc2", "hc1", (395, 645)),
    ]
    torso = W_band([(170, "head"), (230, "neck"), (290, "chest"), (420, "chest"), (500, "waist"),
                    (600, "hips"), (740, "hips"), (880, "root")])

    def cheek_outline(P):
        # Keep the upper waistband, central seam and the stocking edges supported by the pelvis.
        x, y = P.T
        return ss((y - 589) / 45) * ss((748 - y) / 37) * ss(np.abs(x - 549) / 31)

    weights = {
        "body": torso,
        "pelvis": W_blob(torso, [("cheekL", (478, 657), (107, 99)), ("cheekR", (623, 673), (83, 85))],
                         cheek_outline),
        "hair_back": W_chain([(560, 110), (600, 270), (640, 430), (660, 610)], ["hb1", "hb2", "hb3"],
                             band=55, parent="neck", lead=70),
        "hair_side": W_chain([(598, 110), (600, 250), (600, 370), (600, 450)], ["hs1", "hs2", "hs3"],
                             band=35, parent="head", lead=30),
        "hair_front": W_split(W_chain([(420, 110), (405, 190), (400, 255)], ["hfl1", "hfl2"], band=30,
                                      parent="head", lead=30), W_rigid("head"), 430, 460),
        "arm_l": W_chain([(375, 335), (300, 475), (225, 285), (230, 240)], ["shoulderL", "elbowL", "handL"],
                         band=40, parent="chest", lead=50),
        "flower": W_chain([(235, 300), (245, 235), (265, 140)], ["handL", "flower"], band=25),
        "arm_r": W_chain([(650, 330), (770, 430), (650, 545), (620, 560)], ["shoulderR", "elbowR", "handR"],
                         band=45, parent="chest", lead=50),
        "hipchain": W_chain([(500, 520), (400, 595), (395, 645), (398, 702)], ["hips", "hc1", "hc2"], band=15),
        "eyes_closed": W_rigid("head"),
        "mouth_smile": W_rigid("head"),
    }
    tips = {"hb3": (660, 610), "hs3": (600, 450), "hfl2": (400, 255), "flower": (265, 140), "hc2": (398, 702)}
    springs = {
        "cheekL": dict(kind="trans", f=2.55, z=0.31, g=(4.25, 5.15), max=20.0, squash=.0038),
        "cheekR": dict(kind="trans", f=2.79, z=0.35, g=(4.55, 5.3), max=18.5, squash=.004),
        "hb1": dict(kind="rot", f=1.3, z=0.35, g=0.25, gr=0.08, wind=0.25, ph=0.0, max=1.0),
        "hb2": dict(kind="rot", f=1.1, z=0.3, g=0.4, gr=0.12, wind=0.6, ph=-0.7, max=2.2),
        "hb3": dict(kind="rot", f=0.9, z=0.26, g=0.6, gr=0.2, wind=1.1, ph=-1.4, max=4.0),
        "hs1": dict(kind="rot", f=1.6, z=0.25, g=0.7, gr=0.24, wind=0.6, ph=-0.3, max=3.6),
        "hs2": dict(kind="rot", f=1.3, z=0.22, g=0.7, gr=0.28, wind=1.0, ph=-1.0, max=5.4),
        "hs3": dict(kind="rot", f=1.1, z=0.2, g=0.7, gr=0.32, wind=1.5, ph=-1.7, max=7.2),
        "hfl1": dict(kind="rot", f=1.6, z=0.3, g=0.4, gr=0.12, wind=0.5, ph=-0.5, max=2.0),
        "hfl2": dict(kind="rot", f=1.3, z=0.25, g=0.7, gr=0.28, wind=1.0, ph=-1.2, max=5.4),
        "flower": dict(kind="rot", f=2.2, z=0.2, g=0.52, gr=0.28, wind=1.25, ph=-0.6, max=6.3),
        "hc1": dict(kind="rot", f=1.6, z=0.15, g=0.88, gr=0.36, wind=0.0, ph=0.0, max=9.9),
        "hc2": dict(kind="rot", f=1.4, z=0.15, g=0.88, gr=0.36, wind=0.0, ph=0.0, max=11.2),
    }

    def idle(t):
        b = breath(t)
        return {
            "hips": dict(tx=5 * S(t, 4), rot=1.4 * S(t, 4, 0.2), ty=-1.5 * breath(t, 2.0)),
            "waist": dict(rot=-0.7 * S(t, 4, -0.4)),
            "chest": dict(rot=-0.6 * S(t, 4, -0.8), ty=1.4 * b, sy=1 + 0.010 * b),
            "head": dict(rot=1.0 * S(t, 4, -1.4) + 0.5 * S(t, 2, -0.6)),
            "cheekL": dict(ty=4.2 * S(t, 4, -.54)), "cheekR": dict(ty=-3.8 * S(t, 4, -.73)),
            "shoulderL": dict(rot=1.5 * S(t, 4, -1.0)), "elbowL": dict(rot=-1.5 * S(t, 4, -1.3)),
            "handL": dict(rot=4 * S(t, 4, -1.7)),
            "shoulderR": dict(rot=0.5 * S(t, 4, -1.0)),
        }

    def win(t):
        return {
            "hips": dict(rot=K(t, [(0, 0), (0.22, -2), (0.42, 6), (0.9, 4.5), (1.6, 0), (2.2, 0)]),
                         tx=K(t, [(0, 0), (0.22, 4), (0.42, -12), (0.9, -9), (1.6, 0), (2.2, 0)]),
                         ty=K(t, [(0, 0), (0.22, -5), (0.42, 3), (0.7, 0), (2.2, 0)])),
            "waist": dict(rot=K(t, [(0, 0), (0.42, -2.5), (0.9, -2), (1.6, 0), (2.2, 0)])),
            "chest": dict(rot=K(t, [(0, 0), (0.45, -2.5), (0.9, -2), (1.6, 0), (2.2, 0)])),
            "head": dict(rot=K(t, [(0, 0), (0.3, -2), (0.55, 4), (1.2, 3), (1.8, 0), (2.2, 0)])),
            "shoulderL": dict(rot=K(t, [(0, 0), (0.3, 4), (0.55, -10), (1.2, -8), (1.8, 0), (2.2, 0)])),
            "handL": dict(rot=K(t, [(0, 0), (0.35, -6), (0.6, 8), (1.3, 5), (1.8, 0), (2.2, 0)])),
        }

    def bigwin(t):
        return {
            "hips": dict(rot=5 * S(t, 1.2), tx=-10 * S(t, 1.2), ty=-4 * C(t, 0.6)),
            "waist": dict(rot=-2 * S(t, 1.2, -0.3)),
            "chest": dict(rot=-2 * S(t, 1.2, -0.6)),
            "head": dict(rot=2 * S(t, 1.2, -1.0)),
            "shoulderL": dict(rot=-6 * (0.5 - 0.5 * C(t, 1.2))),
            "handL": dict(rot=6 * S(t, 0.6, -1)),
        }

    def cast(t):
        return {
            "hips": dict(tx=K(t, [(0, 0), (.25, 5), (.46, -11), (.7, -7), (1.25, 0)])),
            "chest": dict(rot=K(t, [(0, 0), (.25, 1.5), (.46, -3), (.7, -2), (1.25, 0)])),
            "head": dict(rot=K(t, [(0, 0), (.26, -3), (.52, 4), (.78, 2), (1.25, 0)])),
            "shoulderL": dict(rot=K(t, [(0, 0), (.27, 4), (.46, -10), (.7, -7), (1.25, 0)])),
            "handL": dict(rot=K(t, [(0, 0), (.28, -7), (.46, 9), (.63, 6), (1.25, 0)])),
        }

    anims = {
        "idle": dict(dur=4.0, loop=True, fn=idle, eyes=[(0.87, 0.98), (2.53, 2.65), (3.63, 3.73)], smile=[]),
        "cast": dict(dur=1.25, loop=False, fn=cast, eyes=[(0.15, 0.24)], smile=[(0.46, 1.1)]),
        "win": dict(dur=2.2, loop=False, fn=win, eyes=[(1.85, 1.96)], smile=[(0.35, 2.0)]),
        "bigwin": dict(dur=2.4, loop=True, fn=bigwin, eyes=[(1.42, 1.53)], smile=[(0.0, 2.4)]),
    }
    return dict(name="scarlettHostess", bones=bones, weights=weights, tips=tips, springs=springs, anims=anims,
                grid={"body": 26, "pelvis": 12, "eyes_closed": 14, "mouth_smile": 12, "hipchain": 14})


# ---------------------------------------------------------------- meshes
def load_rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def grid_mesh(alpha, step):
    """Vertices on a step-px lattice over every cell that holds paint (grown one cell)."""
    H, W = alpha.shape
    ys, xs = np.where(alpha > 8)
    x0, y0 = (xs.min() // step - 1) * step, (ys.min() // step - 1) * step
    x1, y1 = (xs.max() // step + 2) * step, (ys.max() // step + 2) * step
    nx, ny = (x1 - x0) // step, (y1 - y0) // step
    pad = np.zeros((y1 - y0, x1 - x0), np.uint8)
    sx0, sy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(W, x1), min(H, y1)
    pad[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = alpha[sy0:sy1, sx0:sx1] > 8
    cells = pad.reshape(ny, step, nx, step).max(axis=(1, 3)).astype(np.uint8)
    cells = cv2.dilate(cells, np.ones((3, 3), np.uint8))
    vid = -np.ones((ny + 1, nx + 1), int)
    verts, tris = [], []

    def v(i, j):
        if vid[j, i] < 0:
            vid[j, i] = len(verts)
            verts.append((x0 + i * step, y0 + j * step))
        return vid[j, i]

    for j in range(ny):
        for i in range(nx):
            if not cells[j, i]:
                continue
            a, b, c, d = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)
            if (i + j) % 2:
                tris += [a, b, c, a, c, d]
            else:
                tris += [a, b, d, b, c, d]
    verts = np.array(verts, float)
    crop = dict(x=int(verts[:, 0].min()), y=int(verts[:, 1].min()))
    crop["w"] = int(verts[:, 0].max()) - crop["x"]
    crop["h"] = int(verts[:, 1].max()) - crop["y"]
    return verts, np.array(tris, int).reshape(-1, 3), crop


# ---------------------------------------------------------------- skeleton math (spine coords: y up, origin at root)
class Rig:
    def __init__(self, spec):
        self.spec = spec
        self.names = [b[0] for b in spec["bones"]]
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.parent = [self.idx[b[1]] if b[1] else -1 for b in spec["bones"]]
        ox, oy = spec["bones"][0][2]
        self.O = (ox, oy)
        self.P = np.array([self.to_spine(b[2]) for b in spec["bones"]])  # setup world positions
        self.local = np.array([self.P[i] - (self.P[p] if p >= 0 else 0) for i, p in enumerate(self.parent)])

    def to_spine(self, p):
        return np.array([p[0] - self.O[0], self.O[1] - p[1]], float)

    def to_img(self, q):
        return np.stack([q[..., 0] + self.O[0], self.O[1] - q[..., 1]], -1)

    def fk(self, ch):
        """ch: {bone: dict(rot, tx, ty, sx, sy)} -> world A (n,2,2), t (n,2), angle (n) in degrees."""
        n = len(self.names)
        A = np.zeros((n, 2, 2))
        T = np.zeros((n, 2))
        ang = np.zeros(n)
        for i in range(n):
            c = ch.get(self.names[i], {})
            r = math.radians(c.get("rot", 0.0))
            R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
            Sc = np.diag([c.get("sx", 1.0), c.get("sy", 1.0)])
            lp = self.local[i] + np.array([c.get("tx", 0.0), c.get("ty", 0.0)])
            p = self.parent[i]
            if p < 0:
                A[i] = R @ Sc
                T[i] = lp
                ang[i] = c.get("rot", 0.0)
            else:
                A[i] = A[p] @ R @ Sc
                T[i] = A[p] @ lp + T[p]
                ang[i] = ang[p] + c.get("rot", 0.0)
        return A, T, ang


def merge(a, b):
    out = {k: dict(v) for k, v in a.items()}
    for k, v in b.items():
        d = out.setdefault(k, {})
        for f, x in v.items():
            d[f] = d.get(f, 0.0) + x
    return out


def simulate(rig, spec, anim):
    """Keyed channels + springs -> per-frame channels at FPS."""
    dur, fn, loop = anim["dur"], anim["fn"], anim["loop"]
    springs = spec["springs"]
    order = [n for n in rig.names if n in springs]
    tips = spec["tips"]
    child_of = {}
    for i, p in enumerate(rig.parent):
        if p >= 0:
            child_of.setdefault(rig.names[p], rig.names[i])
    seg = {}
    for n in order:
        if springs[n]["kind"] != "rot":
            continue
        a = rig.P[rig.idx[n]]
        nxt = child_of.get(n)
        b = rig.P[rig.idx[nxt]] if nxt in springs else rig.to_spine(tips[n])
        d = b - a
        seg[n] = (d / np.linalg.norm(d), np.linalg.norm(d))
    state = {n: dict(x=np.zeros(2) if springs[n]["kind"] == "trans" else 0.0,
                     v=np.zeros(2) if springs[n]["kind"] == "trans" else 0.0, hist=[]) for n in order}
    cycles = 3 if loop else 1
    dt = 1.0 / SIM
    steps = int(round(dur * SIM))
    frames = []
    for cyc in range(cycles):
        for s in range(steps + (1 if cyc == cycles - 1 else 0)):
            t = s * dt
            base = fn(min(t, dur))
            ch = {k: dict(v) for k, v in base.items()}
            for n in order:
                st = state[n]
                d = ch.setdefault(n, {})
                if springs[n]["kind"] == "trans":
                    m = float(np.linalg.norm(st["x"]))
                    o = st["x"] * (springs[n]["max"] * math.tanh(m / springs[n]["max"]) / m if m > 1e-9 else 0.0)
                    d["tx"] = d.get("tx", 0.0) + o[0]
                    d["ty"] = d.get("ty", 0.0) + o[1]
                    stretch = 1 + springs[n]["squash"] * o[1]
                    d["sy"] = d.get("sy", 1.0) * stretch
                    d["sx"] = d.get("sx", 1.0) / stretch
                else:
                    d["rot"] = d.get("rot", 0.0) + springs[n]["max"] * math.tanh(st["x"] / springs[n]["max"])
            A, T, ang = rig.fk(ch)
            if cyc == cycles - 1 and s % (SIM // FPS) == 0:
                frames.append(ch)
            for n in order:
                sp, st = springs[n], state[n]
                i = rig.idx[n]
                p = rig.parent[i]
                anchor = A[p] @ rig.local[i] + T[p]
                pang = ang[p]
                st["hist"].append((anchor, pang))
                if len(st["hist"]) > 3:
                    st["hist"].pop(0)
                if len(st["hist"]) < 3:
                    continue
                (a0, g0), (a1, g1), (a2, g2) = st["hist"]
                acc = (a2 - 2 * a1 + a0) / dt ** 2
                alpha = (g2 - 2 * g1 + g0) / dt ** 2
                w = 2 * math.pi * sp["f"]
                if sp["kind"] == "trans":
                    local_acc = np.linalg.solve(A[p], acc)
                    f = -w * w * st["x"] - 2 * sp["z"] * w * st["v"] - np.asarray(sp["g"]) * local_acc
                    st["v"] = st["v"] + f * dt
                    st["x"] = st["x"] + st["v"] * dt

                else:
                    d0, L = seg[n]
                    r = math.radians(pang + st["x"])
                    dw = np.array([math.cos(r) * d0[0] - math.sin(r) * d0[1], math.sin(r) * d0[0] + math.cos(r) * d0[1]])
                    perp = np.array([-dw[1], dw[0]])
                    period = dur if loop else 2.0
                    wind = sp["wind"] * math.sin(2 * math.pi * t / period * max(1, round(period / 2.0)) + sp["ph"])
                    rest = wind - sp.get("gravity", 0.0) * pang
                    f = (-w * w * (st["x"] - rest) - 2 * sp["z"] * w * st["v"]
                         - sp["g"] * float(acc @ perp) / L * 180 / math.pi - sp["gr"] * alpha)
                    st["v"] = st["v"] + f * dt
                    st["x"] = float(st["x"] + st["v"] * dt)
    # the last cycle's frames; a loop ends on its first frame exactly
    if loop:
        frames[-1] = frames[0]
    return frames


# ---------------------------------------------------------------- atlas
def pack_atlas(src, crops, out, name, scale, pad=2):
    """One page, as small as it fits (MaxRects, best short side fit). The mascot-rig shelf packer put the tall
    body on a shelf of its own and spilled Scarlett onto a 2048x2048 page; every page is decoded at start (iPhone 12
    memory budget), so a 1024x1024 page saves 12 MB. Edges bleed into the padding like pack.py."""
    parts = []
    for L, c in crops.items():
        im = Image.open(src / c["file"]).convert("RGBA")
        part = Image.new("RGBA", (c["w"], c["h"]), (0, 0, 0, 0))
        part.paste(im.crop((c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"])), (0, 0))
        w, h = max(1, round(c["w"] * scale)), max(1, round(c["h"] * scale))
        parts.append((L, part.resize((w, h), Image.LANCZOS)))
    parts.sort(key=lambda t: -max(t[1].size))

    def try_pack(W, H):
        free = [(0, 0, W, H)]
        placed = []
        for L, im in parts:
            w, h = im.width + 2 * pad, im.height + 2 * pad
            best = None
            for fx, fy, fw, fh in free:
                if w <= fw and h <= fh:
                    key = (min(fw - w, fh - h), max(fw - w, fh - h))
                    if best is None or key < best[0]:
                        best = (key, fx, fy)
            if best is None:
                return None
            _, x, y = best
            placed.append((L, im, x + pad, y + pad))
            nf = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    nf.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    nf.append((fx, fy, x - fx, fh))
                if x + w < fx + fw:
                    nf.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy:
                    nf.append((fx, fy, fw, y - fy))
                if y + h < fy + fh:
                    nf.append((fx, y + h, fw, fy + fh - y - h))
            free = [r for r in nf if not any(r != q and q[0] <= r[0] and q[1] <= r[1] and
                                             q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3] for q in nf)]
        return placed

    sizes = sorted({(w, h) for w in (512, 1024, 2048) for h in (512, 1024, 2048)}, key=lambda t: (t[0] * t[1], t[0]))
    for W, H in sizes:
        placed = try_pack(W, H)
        if placed:
            break
    else:
        raise SystemExit(f"{name}: parts do not fit one 2048x2048 page")
    page = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = [f"{name}.png", f"size:{W},{H}", "format:RGBA8888", "filter:Linear,Linear", "repeat:none", "pma:false"]
    for L, im, x, y in sorted(placed, key=lambda t: t[0]):
        page.paste(im.resize((im.width + 2 * pad, im.height + 2 * pad), Image.NEAREST), (x - pad, y - pad))
        page.paste(im, (x, y))
        lines += [L, f"bounds:{x},{y},{im.width},{im.height}"]
    page.save(out / f"{name}.png")
    (out / f"{name}.atlas").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"atlas {name}: {len(placed)} regions on {W}x{H}")


# ---------------------------------------------------------------- build
def build(who, gif=True):
    spec = {"delilah": delilah, "scarlett": scarlett}[who]()
    rig = Rig(spec)
    src = LAYERS / ("delilah_polished" if who == "delilah" else who)
    order = json.loads((src / "layers.json").read_text(encoding="utf-8"))["order"]
    out = OUTR / who
    out.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    name = spec["name"]

    meshes = {}
    for L in order:
        img = load_rgba(src / f"{L}.png")
        verts, tris, crop = grid_mesh(img[..., 3], spec["grid"].get(L, 20))
        wd = spec["weights"][L](verts)
        names = list(wd)
        Wm = np.stack([np.clip(np.asarray(wd[b], float) * np.ones(len(verts)), 0, None) for b in names], 1)
        Wm[Wm < 0.01] = 0
        top = np.argsort(-Wm, 1)[:, :4]
        keep = np.zeros_like(Wm)
        np.put_along_axis(keep, top, np.take_along_axis(Wm, top, 1), 1)
        keep /= keep.sum(1, keepdims=True)
        cen = verts[tris].mean(1).astype(int)
        al = img[..., 3]
        painted = np.array([al[max(0, min(1535, cy - 6)):max(0, min(1535, cy + 6)) + 1,
                              max(0, min(1023, cx - 6)):max(0, min(1023, cx + 6)) + 1].max() > 24 for cx, cy in cen])
        meshes[L] = dict(img=img, verts=verts, tris=tris, crop=crop, bones=[rig.idx[b] for b in names], W=keep,
                         painted=painted)

    # ---------- animations
    baked = {k: simulate(rig, spec, a) for k, a in spec["anims"].items()}

    def skin(ch, L):
        A, T, _ = rig.fk(ch)
        m = meshes[L]
        V = np.stack([rig.to_spine(v) for v in m["verts"]])
        out_ = np.zeros_like(V)
        for k, bi in enumerate(m["bones"]):
            w = m["W"][:, k]
            if not w.any():
                continue
            bind = V - rig.P[bi]
            out_ += w[:, None] * (bind @ A[bi].T + T[bi])
        return out_

    # ---------- spine json
    S_ = SCALE
    r3 = lambda x: round(float(x), 3)
    r4 = lambda x: round(float(x), 4)
    jb = []
    for i, n in enumerate(rig.names):
        b = {"name": n}
        if rig.parent[i] >= 0:
            b["parent"] = rig.names[rig.parent[i]]
            b["x"], b["y"] = r4(rig.local[i][0] * S_), r4(rig.local[i][1] * S_)
        jb.append(b)
    slots, atts, crops = [], {}, {}
    for L in order:
        m = meshes[L]
        slot = {"name": L, "bone": "root"}
        if L not in PATCHES:
            slot["attachment"] = L
        if L == "vial_liquid":
            slot["color"] = "ffffff00"
        slots.append(slot)
        c = m["crop"]
        uvs = []
        for x, y in m["verts"]:
            uvs += [r3((x - c["x"]) / c["w"]), r3((y - c["y"]) / c["h"])]
        vv = []
        V = np.stack([rig.to_spine(v) for v in m["verts"]])
        for vi in range(len(V)):
            ks = [k for k in range(len(m["bones"])) if m["W"][vi, k] > 0]
            vv.append(len(ks))
            for k in ks:
                bi = m["bones"][k]
                bx, by = (V[vi] - rig.P[bi]) * S_
                vv += [bi, r4(bx), r4(by), round(float(m["W"][vi, k]), 6)]
        atts[L] = {L: {"type": "mesh", "uvs": uvs, "triangles": m["tris"].ravel().tolist(), "vertices": vv,
                       "hull": 0, "width": r3(c["w"] * S_), "height": r3(c["h"] * S_)}}
        crops[L] = dict(file=f"{L}.png", **c)
    anims_json = {}
    for an, frames in baked.items():
        a = spec["anims"][an]
        tl = {}
        for n in rig.names:
            keys = {"rotate": [], "translate": [], "scale": []}
            for fi, ch in enumerate(frames):
                t = round(fi / FPS, 6)
                c = ch.get(n, {})
                keys["rotate"].append({"time": t, "value": r4(c.get("rot", 0.0))})
                keys["translate"].append({"time": t, "x": r4(c.get("tx", 0.0) * S_), "y": r4(c.get("ty", 0.0) * S_)})
                keys["scale"].append({"time": t, "x": round(c.get("sx", 1.0), 5), "y": round(c.get("sy", 1.0), 5)})
            d = {}
            if any(k["value"] for k in keys["rotate"]):
                d["rotate"] = keys["rotate"]
            if any(k["x"] or k["y"] for k in keys["translate"]):
                d["translate"] = keys["translate"]
            if any(k["x"] != 1 or k["y"] != 1 for k in keys["scale"]):
                d["scale"] = keys["scale"]
            if d:
                tl[n] = d
        sl = {}
        for slot_name, spans in (("eyes_closed", a["eyes"]), ("mouth_smile", a["smile"])):
            keys = [{"time": 0, "name": None}]
            for t0, t1 in spans:
                keys.append({"time": r3(t0), "name": slot_name})
                if t1 < a["dur"]:
                    keys.append({"time": r3(t1), "name": None})
            sl[slot_name] = {"attachment": keys}
        anims_json[an] = {"bones": tl, "slots": sl}
    sk = {"skeleton": {"spine": "4.2.74", "x": r3(-rig.O[0] * S_), "y": 0, "width": r3(1024 * S_),
                       "height": r3(1536 * S_), "images": "", "audio": ""},
          "bones": jb, "slots": slots, "skins": [{"name": "default", "attachments": atts}], "animations": anims_json}
    (out / f"{name}.json").write_text(json.dumps(sk, separators=(",", ":")), encoding="utf-8")
    (TMP / f"{who}_crops.json").write_text(json.dumps(crops), encoding="utf-8")
    pack_atlas(src, crops, out, name, S_)

    # ---------- checks: folds, seam, extremes, verify samples
    report = {"anims": {}}
    verify = {"name": name, "samples": []}
    for an, frames in baked.items():
        folds = 0
        maxmove = {}
        rest = {L: skin({}, L) for L in order}
        for fi, ch in enumerate(frames):
            for L in order:
                Vw = skin(ch, L)
                tri = meshes[L]["tris"]
                p0 = rest[L][tri]
                p1 = Vw[tri]
                cr = lambda q: ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1])
                                - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
                a0, a1 = cr(p0), cr(p1)
                # only triangles with paint in them count (empty grid cells may flip unseen)
                nf_ = int((((a0 * a1) <= 0) & meshes[L]["painted"]).sum())
                folds += nf_
                if nf_:
                    report.setdefault("fold_slots", {}).setdefault(an, {}).setdefault(L, 0)
                    report["fold_slots"][an][L] += nf_
                mv = float(np.abs(Vw - rest[L]).max())
                maxmove[L] = max(maxmove.get(L, 0), mv)
                if fi % 10 == 0 and L not in PATCHES:
                    verify["samples"].append({"anim": an, "time": fi / FPS, "slot": L,
                                              "v": np.round(Vw.ravel() * S_, 3).tolist()})
        report["anims"][an] = {"frames": len(frames), "folds": folds,
                               "max_move_px": {k: round(v, 1) for k, v in maxmove.items()}}
    (TMP / f"{who}_verify.json").write_text(json.dumps(verify), encoding="utf-8")
    (out / "rig_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")

    # ---------- render
    import os
    Q = float(os.environ.get("MB_Q", 0.5))
    OW, OH = int(1024 * Q), int(1150 * Q)
    tex = {}
    for L in order:
        im = Image.fromarray(meshes[L]["img"]).resize((int(1024 * Q), int(1536 * Q)), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        a[..., :3] *= a[..., 3:4]
        tex[L] = a

    def raster(buf, t, dst, uv, tris):
        P, U = dst[tris], uv[tris]
        x0 = np.clip(np.floor(P[..., 0].min(1)).astype(int), 0, OW - 1)
        x1 = np.clip(np.ceil(P[..., 0].max(1)).astype(int), 0, OW - 1)
        y0 = np.clip(np.floor(P[..., 1].min(1)).astype(int), 0, OH - 1)
        y1 = np.clip(np.ceil(P[..., 1].max(1)).astype(int), 0, OH - 1)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        cnt = w * h
        tid = np.repeat(np.arange(len(tris)), cnt)
        off = np.arange(tid.size) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        px, py = x0[tid] + off % w[tid], y0[tid] + off // w[tid]
        cx, cy = px + 0.5, py + 0.5
        a, b, c = P[tid, 0], P[tid, 1], P[tid, 2]
        den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        den = np.where(np.abs(den) < 1e-9, 1e-9, den)
        l0 = ((b[:, 1] - c[:, 1]) * (cx - c[:, 0]) + (c[:, 0] - b[:, 0]) * (cy - c[:, 1])) / den
        l1 = ((c[:, 1] - a[:, 1]) * (cx - c[:, 0]) + (a[:, 0] - c[:, 0]) * (cy - c[:, 1])) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        tid, px, py, l0, l1, l2 = tid[ins], px[ins], py[ins], l0[ins], l1[ins], l2[ins]
        u = l0 * U[tid, 0, 0] + l1 * U[tid, 1, 0] + l2 * U[tid, 2, 0]
        v = l0 * U[tid, 0, 1] + l1 * U[tid, 1, 1] + l2 * U[tid, 2, 1]
        hh, ww = t.shape[:2]
        u = np.clip(u, 0, ww - 1.001)
        v = np.clip(v, 0, hh - 1.001)
        xi, yi = u.astype(int), v.astype(int)
        fx, fy = (u - xi)[:, None], (v - yi)[:, None]
        col = (t[yi, xi] * (1 - fx) * (1 - fy) + t[yi, xi + 1] * fx * (1 - fy)
               + t[yi + 1, xi] * (1 - fx) * fy + t[yi + 1, xi + 1] * fx * fy)
        lay = np.zeros((OH, OW, 4), np.float32)
        lay[py, px] = col
        buf *= 1 - lay[..., 3:4]
        buf += lay

    def render(an, fi, label=True):
        ch = baked[an][fi]
        t = fi / FPS
        a = spec["anims"][an]
        vis = {"eyes_closed": any(t0 <= t < t1 for t0, t1 in a["eyes"]),
               "mouth_smile": any(t0 <= t < t1 for t0, t1 in a["smile"])}
        buf = np.zeros((OH, OW, 4), np.float32)
        buf[..., :3] = (0.42, 0.40, 0.45)
        buf[..., 3] = 1
        for L in order:
            if L in PATCHES and not vis[L]:
                continue
            dst = rig.to_img(skin(ch, L)) * Q
            raster(buf, tex[L], dst, meshes[L]["verts"] * Q, meshes[L]["tris"])
        img = Image.fromarray((np.clip(buf[..., :3], 0, 1) * 255).astype(np.uint8))
        if label:
            ImageDraw.Draw(img).text((8, 6), f"{who} {an} {t:.2f}s", fill=(255, 230, 140))
        return img

    if os.environ.get("MB_STILLS"):
        for it in os.environ["MB_STILLS"].split(","):
            an, fi = it.split(":")
            render(an, int(fi)).save(TMP / f"{who}_still_{an}_{fi}.png")
        return
    picks = []
    for an, frames in baked.items():
        n = len(frames)
        picks += [(an, int(n * f)) for f in (0.0, 0.2, 0.4, 0.6, 0.8)]
    cells = [render(an, fi) for an, fi in picks]
    sheet = Image.new("RGB", (OW * 5, OH * 3))
    for k, im in enumerate(cells):
        sheet.paste(im, ((k % 5) * OW, (k // 5) * OH))
    sheet.save(TMP / f"{who}_sheet.png")
    if gif:
        for an, frames in baked.items():
            ims = [render(an, fi, False).resize((OW * 3 // 4, OH * 3 // 4), Image.LANCZOS) for fi in range(len(frames))]
            ims[0].save(TMP / f"{who}_{an}.gif", save_all=True, append_images=ims[1:], duration=int(1000 / FPS), loop=0)
    print(who, json.dumps({k: {"folds": v["folds"]} for k, v in report["anims"].items()}),
          "| max move:", {k: v for k, v in report["anims"]["bigwin"]["max_move_px"].items() if v > 3})


if __name__ == "__main__":
    who = [a for a in sys.argv[1:] if not a.startswith("--")] or ["delilah", "scarlett"]
    for w in who:
        build(w, gif="--no-gif" not in sys.argv)
