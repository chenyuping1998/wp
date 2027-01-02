"""Midnight Bloom symbol acts (2026-12-20, user: "make the symbol wins like the vampire game: big moves, and fun").

Replaces the single-picture rigs of build_bloom_symbols.py (which only bounced and tilted the whole card) with rigs cut
into parts, so every symbol plays a little scene of its own, letters included (memory: symbol-motion-fang-direction):

  A   a night moth flies in, lifts the A off its leaf, swings it and drops it; the A lands with a squash
  K   shivers, crouches and backflips
  Q   rolls off to the right, teeters on the edge, rolls back and is dizzy
  J   a spring: three hops, the third a backflip
  10  the 1 and the 0 split: the 0 rolls away like a wheel and back, the 1 hops and twirls, they bump
  H1  moonflower leaps off its leaves, pirouettes and blooms; the leaves flare
  H2  perfume: the bulb is squeezed twice (a pink puff from the nozzle, the bottle swells), then the stopper pops,
      spins and clinks back
  H3  poison vial shakes harder and harder until the skull stopper shoots up spinning; green fumes; it drops back on
  H4  black rose: the stem sways wide and the head twirls a full turn, then bows
  W   the cameo jumps and flips like a coin, twice, and lands
  S   the lantern swings wide from its ring; the flower charm under it swings against it

Every part keeps the reel still's pixels exactly (the parts are cut from the still, the plate behind a part is filled
by inpainting only where it was hidden), every clip starts and ends on that rest pose, so the hand-over from the reel
still stays seamless. Landing (0.7 s, every stop) is the old whole-card landing plus a small per-part kick.

usage: python design/build_bloom_symbol_acts.py [--preview]   (--preview writes contact sheets to D:/stake-tmp/mb/acts)
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bloom_symbols as B  # noqa: E402

APP = B.APP
RIGS = B.RIGS
S = B.S
FPS = B.FPS
PAD = 2
WIN = 1.7
MOTH = APP / "static/assets/sprites/bloomMoth"

ease, out_back, settle = B.ease, B.out_back, B.settle


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def seg(t, a, b):
    return clamp((t - a) / (b - a))


def bell(t, a, b):
    return math.sin(math.pi * seg(t, a, b))


def ein(t):
    return t * t


def eout(t):
    return 1 - (1 - t) ** 2


# ---------------------------------------------------------------- cutting
def hsv(im):
    h = cv2.cvtColor(np.ascontiguousarray(im[..., :3]), cv2.COLOR_RGB2HSV).astype(np.float32)
    return h[..., 0] * 2, h[..., 1] / 255, h[..., 2] / 255


def grabcut(im, prob_fg, sure_fg=None, iters=5):
    a = im[..., 3] > 20
    gc = np.where(a, cv2.GC_PR_BGD, cv2.GC_BGD).astype(np.uint8)
    gc[prob_fg & a] = cv2.GC_PR_FGD
    if sure_fg is not None:
        gc[sure_fg & a] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(np.ascontiguousarray(im[..., :3]), gc, None, bg, fg, iters, cv2.GC_INIT_WITH_MASK)
    return ((gc == 1) | (gc == 3)) & a


def keep_big(m, area=1200):
    k, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    out = np.zeros(m.shape, bool)
    for i in range(1, k):
        if st[i, 4] >= area:
            out |= lab == i
    return cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0


def letter_mask(im):
    H, Sa, V = hsv(im)
    metal = (Sa < .30) | ((H > 18) & (H < 55) & (Sa > .25) & (V > .55))
    core = cv2.erode(metal.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    return keep_big(grabcut(im, metal, core), 1500)


def cut(name, im):
    """-> list of (part name, bool mask), back to front. The plate/base is what is left."""
    a = im[..., 3] > 20
    yy, xx = np.mgrid[0:S, 0:S]
    H, Sa, V = hsv(im)
    if name.startswith("l"):
        m = letter_mask(im)
        if name == "l5":     # split the 1 from the 0 at the emptiest column between them
            cols = m.sum(0)
            xs = np.where(cols > 0)[0]
            lo, hi = xs.min() + (xs.max() - xs.min()) * .30, xs.min() + (xs.max() - xs.min()) * .55
            gap = int(lo + np.argmin(cols[int(lo):int(hi)]))
            return [("one", m & (xx < gap)), ("zero", m & (xx >= gap))]
        return [("glyph", m)]
    if name == "h1":
        light = (V > .55) & ~((H > 60) & (H < 170))
        dark = (V < .32) | ((H > 60) & (H < 170) & (Sa > .25))
        sure = cv2.erode(light.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        m = grabcut(im, light & ~dark, sure)
        return [("flower", keep_big(m, 3000))]
    if name == "h2":
        bulb = a & ((xx >= 226) | ((yy < 90) & (xx >= 186)))
        cap = a & (yy < 82) & (xx < 186) & ~bulb
        return [("bulb", bulb), ("cap", cap)]
    if name == "h3":
        return [("skull", a & (yy < 70))]
    if name == "h4":
        green = (H > 55) & (H < 170) & (Sa > .2)
        head = a & ((yy < 196) | ((yy < 228) & ~green & (xx > 110) & (xx < 300)))
        return [("head", keep_big(head, 3000))]
    if name == "s":
        return [("charm", a & (yy >= 290))]
    return []


def inpaint_base(im, masks, hull=False):
    """The plate behind the parts. Where a part hid the plate, a soft dark seat in the plate's own colour (blurred
    inpaint, darkened, with an inner shadow toward its edges), so the place a letter / flower / head left reads as a
    carved recess rather than a smear. Only inside the plate's own silhouette; outside it the hole is transparent."""
    hole = np.zeros(im.shape[:2], bool)
    for m in masks:
        hole |= m
    hole_d = cv2.dilate(hole.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    left = (im[..., 3] > 20) & ~hole_d
    support = cv2.morphologyEx(left.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((91, 91), np.uint8)) > 0
    if hull:     # a letter plate: the leaf continues under the whole letter
        pts = cv2.findNonZero(left.astype(np.uint8))
        hm = np.zeros(left.shape, np.uint8)
        cv2.fillConvexPoly(hm, cv2.convexHull(pts), 1)
        # transparent pockets the art encloses (the counters of Q, A...) are seat too; open notches stay open
        solid = (im[..., 3] > 20).astype(np.uint8)
        ff = solid.copy()
        cv2.floodFill(ff, np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8), (0, 0), 2)
        pockets = (ff == 0)
        support = ((support | (hm > 0)) & (solid > 0)) | pockets
        hole_d |= pockets
    else:
        support &= im[..., 3] > 20
    support = cv2.morphologyEx(support.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)) > 0
    fill = hole_d & support
    paint = cv2.inpaint(np.ascontiguousarray(im[..., :3]), hole_d.astype(np.uint8) * 255, 15, cv2.INPAINT_TELEA)
    paint = cv2.GaussianBlur(paint.astype(np.float32), (0, 0), 14)
    if hull:   # letter plates: one even tone (the leaf's median), inpainting smears the letter's metal into the seat
        ring = cv2.dilate(hole_d.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
        tone = np.median(im[ring & left, :3].reshape(-1, 3), axis=0)
        paint[:] = tone * 1.15
    dist = cv2.distanceTransform(fill.astype(np.uint8), cv2.DIST_L2, 5)
    shade = .32 + .22 * np.clip(dist / 14, 0, 1)                 # darker at the seat's rim
    yy = np.mgrid[0:im.shape[0], 0:im.shape[1]][0] / im.shape[0]
    shade *= .9 + .2 * yy                                        # light from above: the top lip is in shadow
    out = im.copy()
    out[fill, :3] = np.clip(paint[fill] * shade[fill, None], 0, 255).astype(np.uint8)
    out[fill, 3] = 255
    out[hole_d & ~support, 3] = 0
    # specks of a part left on the plate (outside the part masks' grabcut) go
    k, lab, st, _ = cv2.connectedComponentsWithStats((out[..., 3] > 20).astype(np.uint8))
    for i in range(1, k):
        if st[i, 4] < 600:
            out[lab == i, 3] = 0
    return out


def part_image(im, m):
    soft = cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8) * 255, np.ones((3, 3), np.uint8)), (3, 3), 0) / 255
    out = im.copy()
    out[..., 3] = (im[..., 3] * soft).astype(np.uint8)
    return out


def bbox(m):
    ys, xs = np.where(m)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# pivot of each part in image px: 'bottom' | 'center' | 'top' | (x, y)
PIVOTS = {"glyph": "center", "one": "center", "zero": "center", "flower": "center", "bulb": "center",
          "cap": "bottom", "skull": "bottom", "head": "center", "charm": "top"}
# parts that ride on another part (the rose head on the swaying stem)
PARENT = {("h4", "head"): "plate"}
# parts turned about their centre whose squash should sit on their base: dy is corrected by (sy - 1) * h / 2
GROUNDED = {"glyph", "one", "zero", "flower", "head"}


def pivot_of(part, box, name):
    x0, y0, x1, y1 = box
    p = PIVOTS.get(part, "center")
    if name == "l3":
        p = "center"           # the Q rolls about its middle
    return {"bottom": ((x0 + x1) / 2, y1 - 4), "center": ((x0 + x1) / 2, (y0 + y1) / 2),
            "top": ((x0 + x1) / 2, y0 + 4)}[p]


# ---------------------------------------------------------------- acts
# Each act returns {part: (dx, dy, rot, sx, sy)} (skeleton units, y up, degrees) plus optional 'whole' (applied to the
# pivot bone on top of nothing), 'puff' (alpha, scale, dy), 'moth' (dx, dy, rot, flap), 'flash' and 'glow'.
R0 = (0, 0, 0, 1, 1)


def squash(k):
    return 1 + k, 1 - k


def act_A(t, box):
    w, h = box[2] - box[0], box[3] - box[1]
    out = {}
    # moth: in from upper right, grabs at .38, carries .38-1.1, lets go at 1.1, flies off up-left
    if t < .38:
        p = eout(seg(t, 0, .38))
        mx, my = 190 * (1 - p), h * .95 + 140 * (1 - p)
    elif t < 1.1:
        q = seg(t, .38, 1.1)
        lift = 95 * ease(seg(t, .38, .6))
        sw = 26 * math.sin(2 * math.pi * (t - .45) / .55) * bell(t, .38, 1.1)
        mx, my = sw * 1.2, h * .95 + lift + 6 * math.sin(t * 30)
    else:
        q = eout(seg(t, 1.1, 1.6))
        mx, my = -200 * q, h * .95 + 95 + 150 * q
    moth = (mx, my, -12 * math.sin(t * 9), .5 + .5 * math.sin(t * 2 * math.pi * 9))
    # the A
    if t < .30:
        dx = dy = rot = 0
        sx, sy = squash(-.05 * bell(t, 0, .3))
    elif t < .38:
        dx, dy, rot = 0, 0, 0
        sx, sy = squash(.10 * bell(t, .30, .38))
    elif t < 1.1:
        lift = 95 * ease(seg(t, .38, .6))
        sw = 26 * math.sin(2 * math.pi * (t - .45) / .55) * bell(t, .38, 1.1)
        rot = -sw * .9               # a pendulum hanging from the moth: the top stays under it (pivot = centre)
        th = math.radians(rot)
        dx, dy = sw * 1.2 + h / 2 * math.sin(th), lift + h / 2 * (1 - math.cos(th))
        sx, sy = squash(-.06 * bell(t, .38, .55))
    else:
        f = seg(t, 1.1, 1.32)
        dx, dy, rot = 0, 95 * (1 - ein(f)), 0
        k = .18 * bell(t, 1.30, 1.46) - .06 * bell(t, 1.46, 1.6)
        sx, sy = squash(k)
        rot = 7 * math.sin(2 * math.pi * (t - 1.32) / .22) * math.exp(-(t - 1.32) * 6) if t > 1.32 else 0
    out["glyph"] = (dx, dy, rot, sx, sy)
    out["plate"] = (0, 0, 0, *squash(.05 * bell(t, .3, .42) + .07 * bell(t, 1.3, 1.45)))
    out["moth"] = moth
    return out


def act_K(t, box):
    if t < .35:
        rot = 6 * math.sin(t * 2 * math.pi * 14) * seg(t, 0, .1)
        dx, dy = 3 * math.sin(t * 2 * math.pi * 11), 0
        sx, sy = 1, 1
    elif t < .48:
        dx = rot = 0
        dy = 0
        sx, sy = squash(.16 * ease(seg(t, .35, .48)))
    elif t < 1.08:
        f = seg(t, .48, 1.08)
        dx, dy = 0, 120 * 4 * f * (1 - f)
        rot = -360 * ease(f)
        sx, sy = squash(-.12 * bell(t, .48, .7))
    else:
        dx = dy = 0
        rot = 5 * math.sin(2 * math.pi * (t - 1.08) / .25) * math.exp(-(t - 1.08) * 7)
        sx, sy = squash(.2 * bell(t, 1.08, 1.24) - .05 * bell(t, 1.24, 1.42))
    return {"glyph": (dx, dy, rot, sx, sy),
            "plate": (0, 0, 0, *squash(.06 * bell(t, .38, .5) + .08 * bell(t, 1.08, 1.25)))}


def act_Q(t, box):
    w = box[2] - box[0]
    R = w / 2
    if t < .12:
        dx, rot = -8 * bell(t, 0, .12), 0
    elif t < .55:
        f = ease(seg(t, .12, .55))
        dx = 92 * f
        rot = -dx / R * 180 / math.pi
    elif t < .98:
        f = t - .55
        dx = 92 + 6 * math.sin(f * 2 * math.pi * 3.2) * (1 - f / .43)
        rot = -92 / R * 180 / math.pi - 16 * math.sin(f * 2 * math.pi * 3.2) * (1 - f / .43)
    elif t < 1.38:
        f = ease(seg(t, .98, 1.38))
        dx = 92 * (1 - f)
        rot = -dx / R * 180 / math.pi
    else:
        f = t - 1.38
        dx = 0
        rot = 9 * math.sin(f * 2 * math.pi * 3) * (1 - f / .32)
    dizzy = bell(t, 1.38, 1.7)
    sx, sy = squash(.06 * math.sin(t * 40) * dizzy)
    return {"glyph": (dx, 0, rot, sx, sy), "plate": (0, 0, 0, *squash(.05 * bell(t, 1.3, 1.45)))}


def act_J(t, box):
    hops = [(.05, .40, 38), (.42, .82, 60), (.86, 1.42, 115)]
    dx = dy = rot = 0
    k = 0
    for i, (a, b, hgt) in enumerate(hops):
        if a <= t < b:
            f = seg(t, a, b)
            dy = hgt * 4 * f * (1 - f)
            k = -.14 * bell(t, a, a + (b - a) * .35)
            if i == 2:
                rot = 360 * ease(f)
        if b <= t < b + .08:
            k = .2 * bell(t, b, b + .08)
    if t >= 1.5:
        k = -.05 * bell(t, 1.5, 1.62)
    return {"glyph": (dx, dy, rot, *squash(k)),
            "plate": (0, 0, 0, *squash(sum(.06 * bell(t, b, b + .1) for _, b, _ in hops)))}


def act_10(t, box):
    # the 0 rolls out to the right and back; the 1 hops twice and twirls
    if t < .5:
        f = ease(seg(t, .05, .5))
    elif t < .9:
        f = 1
    else:
        f = 1 - ease(seg(t, .9, 1.35))
    zx = 70 * f
    zrot = -zx / 45 * 180 / math.pi
    zero = (zx + (-6 * bell(t, 1.35, 1.45)), 0, zrot, *squash(.1 * bell(t, 1.35, 1.45)))
    oy = 70 * 4 * seg(t, .45, .95) * (1 - seg(t, .45, .95)) if .45 <= t < .95 else 0
    oy += 30 * 4 * seg(t, 1.0, 1.3) * (1 - seg(t, 1.0, 1.3)) if 1.0 <= t < 1.3 else 0
    twirl = math.cos(2 * math.pi * ease(seg(t, .45, .95)))
    bump = 8 * bell(t, 1.35, 1.48)
    one = (-bump, oy, 0, twirl, 1 + .1 * bell(t, .95, 1.03))
    return {"one": one, "zero": zero, "plate": (0, 0, 0, *squash(.06 * bell(t, .95, 1.06) + .05 * bell(t, 1.35, 1.48)))}


def act_H1(t, box):
    if t < .15:
        fl = (0, -8 * ease(seg(t, 0, .15)), 0, *squash(.08 * ease(seg(t, 0, .15))))
    elif t < 1.15:
        f = seg(t, .15, 1.15)
        up = 70 * math.sin(math.pi * f) ** .7
        bloom = .22 * math.sin(math.pi * f) + .05 * math.sin(2 * math.pi * f * 3) * math.sin(math.pi * f)
        fl = (0, up, -360 * ease(f), 1 + bloom, 1 + bloom)
    else:
        fl = (0, 0, 6 * math.sin(2 * math.pi * (t - 1.15) / .3) * math.exp(-(t - 1.15) * 6),
              *squash(.14 * bell(t, 1.15, 1.3) - .04 * bell(t, 1.3, 1.45)))
    flare = .16 * bell(t, .15, .5) + .1 * bell(t, 1.12, 1.35)
    return {"flower": fl, "plate": (0, 0, 0, 1 + flare, 1 - flare * .4),
            "glow_boost": bell(t, .3, 1.1)}


def act_H2(t, box):
    # two squeezes (.1-.35, .45-.7), each puffs from the nozzle and swells the bottle; the stopper pops at .8
    sq = bell(t, .1, .35) + bell(t, .45, .7)
    bulb = (0, 0, 0, 1 - .28 * sq, 1 - .22 * sq)
    swell = .08 * (bell(t, .15, .42) + bell(t, .5, .77))
    hop = 18 * bell(t, .72, .95)
    body = (0, hop, 0, 1 + swell, 1 + swell - .05 * bell(t, .7, .8))
    if t < .8:
        cap = (0, 0, 0, 1, 1)
    elif t < 1.35:
        f = seg(t, .8, 1.35)
        cap = (14 * math.sin(math.pi * f), 120 * 4 * f * (1 - f), 540 * ease(f), 1, 1)
    else:
        k = .18 * bell(t, 1.35, 1.47)
        cap = (0, 0, 5 * math.sin((t - 1.35) * 40) * math.exp(-(t - 1.35) * 9), *squash(k))
    puff_a = max(bell(t, .12, .55), bell(t, .47, .9))
    puff_s = .4 + 1.3 * max(seg(t, .12, .55), seg(t, .47, .9) if t > .47 else 0)
    return {"bulb": bulb, "cap": cap, "plate": body, "puff": (puff_a * .9, puff_s, 30 * puff_s)}


def act_H3(t, box):
    shake = seg(t, 0, .62) ** 1.5
    if t < .62:
        rot = 11 * shake * math.sin(t * 2 * math.pi * 13)
        vial = (3 * shake * math.sin(t * 2 * math.pi * 9), 0, rot, *squash(.05 * shake * math.sin(t * 60)))
    elif t < .72:
        vial = (0, 0, 0, *squash(.16 * bell(t, .62, .72)))
    else:
        vial = (0, 22 * bell(t, .7, .95), 0, *squash(-.08 * bell(t, .7, .85) + .1 * bell(t, 1.38, 1.5)))
    if t < .62:
        skull = (0, 6 * shake * abs(math.sin(t * 2 * math.pi * 13)), 0, 1, 1)
    elif t < .66:
        skull = (0, 0, 0, *squash(.15))
    elif t < 1.4:
        f = seg(t, .66, 1.4)
        skull = (-10 * math.sin(math.pi * f), 150 * 4 * f * (1 - f), -720 * ease(f), *squash(-.1 * bell(t, .66, .8)))
    else:
        skull = (0, 0, 8 * math.sin((t - 1.4) * 45) * math.exp(-(t - 1.4) * 10), *squash(.2 * bell(t, 1.4, 1.52)))
    fume = bell(t, .64, 1.3)
    return {"plate": vial, "skull": skull, "puff": (fume * .85, .6 + 1.4 * seg(t, .64, 1.3), 40 + 120 * seg(t, .64, 1.3))}


def act_H4(t, box):
    sway = 14 * math.sin(2 * math.pi * (t - .1) / .9) * bell(t, .1, 1.5)
    stem = (0, 0, sway, 1, 1)
    if t < .2:
        head = (0, 0, 0, *squash(.06 * bell(t, 0, .2)))
    elif t < 1.0:
        f = seg(t, .2, 1.0)
        head = (0, 26 * math.sin(math.pi * f), 360 * ease(f), 1 + .12 * math.sin(math.pi * f), 1 + .12 * math.sin(math.pi * f))
    else:
        bow = 18 * bell(t, 1.05, 1.5)
        head = (0, -6 * bell(t, 1.05, 1.5), -bow, *squash(.08 * bell(t, 1.0, 1.15)))
    return {"plate": stem, "head": head}


def act_W(t, box):
    if t < .14:
        return {"whole": (0, -8 * ease(seg(t, 0, .14)), 0, *squash(.08 * ease(seg(t, 0, .14))))}
    if t < 1.1:
        f = seg(t, .14, 1.1)
        flip = math.cos(2 * math.pi * 2 * ease(f))
        return {"whole": (0, 90 * 4 * f * (1 - f), 6 * math.sin(2 * math.pi * f), flip * (1 + .2 * math.sin(math.pi * f)),
                          1 + .2 * math.sin(math.pi * f))}
    k = .14 * bell(t, 1.1, 1.26) - .04 * bell(t, 1.26, 1.42)
    return {"whole": (0, 0, 4 * math.sin((t - 1.1) * 18) * math.exp(-(t - 1.1) * 5), *squash(k))}


def act_S(t, box):
    env = bell(t, .05, 1.62) ** .5
    sw = 30 * math.sin(2 * math.pi * (t - .05) / .78) * env * math.exp(-max(0, t - .5) * .9)
    lag = -38 * math.sin(2 * math.pi * (t - .17) / .78) * env * math.exp(-max(0, t - .6) * .9)
    return {"whole": (0, 10 * bell(t, .05, .4), sw, 1 + .06 * bell(t, .05, .4), 1 + .06 * bell(t, .05, .4)),
            "charm": (0, 0, lag, 1, 1)}


ACTS = {"l1": act_A, "l2": act_K, "l3": act_Q, "l4": act_J, "l5": act_10, "h1": act_H1, "h2": act_H2, "h3": act_H3,
        "h4": act_H4, "w": act_W, "w_isolde": act_W, "s": act_S}
# The whole-card pivot for the acts that drive parts only: a soft crouch-pop-settle under the act so it still reads
# as one prize card coming forward. Kept small; the parts carry the act.
UNDER = {"l": .5, "h": .6}

# per-part landing kick on top of the whole-card landing (0.7 s)
def land_parts(name, t):
    k = bell(t, .07, .3)
    if name.startswith("l"):
        return {"glyph": (0, 16 * bell(t, .15, .45), 8 * (1 if name in ("l1", "l3", "l5") else -1) * bell(t, .15, .45), 1, 1),
                "one": (0, 18 * bell(t, .15, .45), 0, 1, 1), "zero": (0, 0, -20 * bell(t, .12, .5), 1, 1)}
    if name == "h1":
        return {"flower": (0, 0, 0, 1 + .08 * bell(t, .1, .4), 1 + .08 * bell(t, .1, .4))}
    if name == "h2":
        return {"bulb": (0, 0, 0, 1 - .2 * k, 1 - .15 * k), "cap": (0, 14 * bell(t, .12, .36), 25 * bell(t, .12, .36), 1, 1)}
    if name == "h3":
        return {"skull": (0, 22 * bell(t, .1, .38), -30 * bell(t, .1, .38), 1, 1)}
    if name == "h4":
        return {"head": (0, 0, -12 * bell(t, .1, .5), 1, 1)}
    if name == "s":
        return {"charm": (0, 0, 22 * math.sin(2 * math.pi * t / .5) * (1 - t / .7), 1, 1)}
    return {}


# ---------------------------------------------------------------- rig
def r4(v):
    return round(float(v), 4)


def pack(images):
    """shelf-pack [(name, PIL image)] -> page, {name: (x, y, w, h)}"""
    items = sorted(images, key=lambda kv: -kv[1].height)
    W = 1024
    x = y = shelf = PAD
    pos = {}
    for n, im in items:
        if x + im.width + PAD > W:
            x, y, shelf = PAD, y + shelf + PAD, PAD
        pos[n] = (x, y, im.width, im.height)
        x += im.width + PAD
        shelf = max(shelf, im.height)
    H = y + shelf + PAD
    W = max(p[0] + p[2] for p in pos.values()) + PAD
    page = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for n, im in images:
        page.paste(im, pos[n][:2])
    return page, pos


def moth_images():
    sc = .30
    out = {}
    for n in ("body", "wing_l", "wing_r"):
        im = Image.open(MOTH / f"{n}.png").convert("RGBA")
        out[n] = im.resize((round(512 * sc), round(512 * sc)), Image.LANCZOS)
    return out, sc


def build(name, code, fill, pivot, flavour, glow_hex, preview=False):
    im = B.still(code, fill)
    B.STILLS.mkdir(parents=True, exist_ok=True)
    im.save(B.STILLS / f"{name}.png")
    arr = np.asarray(im).copy()
    masks = cut(name, arr)
    base = inpaint_base(arr, [m for _, m in masks], hull=name.startswith('l')) if masks else arr
    a = arr[..., 3]
    ys, xs = np.where(a > 12)
    px = (xs.min() + xs.max()) / 2
    py = {"center": (ys.min() + ys.max()) / 2, "bottom": ys.max() - 6, "top": ys.min() + 8}[pivot]
    bx, by = px - S / 2, S / 2 - py

    imgs, attach, bones, slots = [], {}, [], []
    # plate / base: whole frame
    bb = bbox(base[..., 3] > 0)
    imgs.append(("plate", Image.fromarray(base[bb[1]:bb[3], bb[0]:bb[2]])))
    parts = [("plate", bb, ((bb[0] + bb[2]) / 2, bb[3] - 4) if name in ("h4",) else ((bb[0] + bb[2]) / 2, bb[3] - 4))]
    for pn, m in masks:
        pim = part_image(arr, m)
        b = bbox(pim[..., 3] > 0)
        imgs.append((pn, Image.fromarray(pim[b[1]:b[3], b[0]:b[2]])))
        parts.append((pn, b, pivot_of(pn, b, name)))
    if name in ("h2", "h3"):
        imgs.append(("puff", B.glow_texture(128)))
    moth = None
    if name == "l1":
        moth, msc = moth_images()
        for n, mi in moth.items():
            mb = mi.getbbox()
            imgs.append((f"moth_{n}", mi.crop(mb)))
            moth[n] = (mi, mb)
    glow = B.glow_texture()
    imgs.append(("glow", glow))
    page, pos = pack(imgs)

    out = RIGS / name
    out.mkdir(parents=True, exist_ok=True)
    page.save(out / f"{name}.png")
    atlas = [f"{name}.png", f"size:{page.width},{page.height}", "filter:Linear,Linear", "pma:false"]
    for n, (x, y, w, h) in pos.items():
        atlas += [n, f"bounds:{x},{y},{w},{h}"]
    (out / f"{name}.atlas").write_text("\n".join(atlas) + "\n", encoding="utf-8", newline="\n")

    # bones: root > pivot > art (image centre) > part bones at their pivots
    bones = [{"name": "root"}, {"name": "pivot", "parent": "root", "x": r4(bx), "y": r4(by)},
             {"name": "art", "parent": "pivot", "x": r4(-bx), "y": r4(-by)}]
    skin = {}
    slots = [{"name": "glow", "bone": "art", "color": f"{glow_hex}00", "attachment": "glow", "blend": "additive"}]
    skin["glow"] = {"glow": {"width": glow.width, "height": glow.height,
                             "scaleX": S * 1.35 / glow.width, "scaleY": S * 1.35 / glow.height}}
    flash_slots = []
    for pn, (x0, y0, x1, y1), (ppx, ppy) in parts:
        par = PARENT.get((name, pn))
        if par:
            qx, qy = part_piv[par] if False else [p for p in parts if p[0] == par][0][2]
            bones.append({"name": pn, "parent": par, "x": r4(ppx - qx), "y": r4(qy - ppy)})
        else:
            bones.append({"name": pn, "parent": "art", "x": r4(ppx - S / 2), "y": r4(S / 2 - ppy)})
        att = {"width": x1 - x0, "height": y1 - y0, "x": r4((x0 + x1) / 2 - ppx), "y": r4(ppy - (y0 + y1) / 2)}
        slots.append({"name": pn, "bone": pn, "attachment": pn})
        skin[pn] = {pn: dict(att)}
        flash_slots.append({"name": f"{pn}_flash", "bone": pn, "color": "ffffff00", "attachment": pn, "blend": "additive"})
        skin[f"{pn}_flash"] = {pn: dict(att)}
        if pn == "plate" and name in ("h2", "h3"):
            # the puff sits at the nozzle (perfume) / the neck (vial), behind nothing: additive
            nx, ny = (150, 52) if name == "h2" else (192, 74)
            bones.append({"name": "puff", "parent": "art", "x": r4(nx - S / 2), "y": r4(S / 2 - ny)})
    slots += flash_slots
    if name in ("h2", "h3"):
        col = "ffb4dc" if name == "h2" else "a6ff6a"
        slots.append({"name": "puff", "bone": "puff", "color": f"{col}00", "attachment": "puff", "blend": "additive"})
        skin["puff"] = {"puff": {"width": 128, "height": 128, "scaleX": .9, "scaleY": .9}}
    if moth:
        hx = 512 * .30
        bones += [{"name": "moth", "parent": "art", "x": 0, "y": 0},
                  {"name": "moth_wing_l", "parent": "moth", "x": r4((206 - 256) * .30), "y": r4((256 - 292) * .30)},
                  {"name": "moth_wing_r", "parent": "moth", "x": r4((306 - 256) * .30), "y": r4((256 - 292) * .30)}]
        for n, hinge in (("wing_l", (206, 292)), ("wing_r", (306, 292)), ("body", (256, 256))):
            mi, mb = moth[n]
            cx, cy = (mb[0] + mb[2]) / 2 * .30 / .30, (mb[1] + mb[3]) / 2
            bone = "moth" if n == "body" else f"moth_{n}"
            hxp, hyp = (hinge[0] * .30, hinge[1] * .30) if n != "body" else (256 * .30, 256 * .30)
            att = {"width": mb[2] - mb[0], "height": mb[3] - mb[1],
                   "x": r4((mb[0] + mb[2]) / 2 - hxp), "y": r4(hyp - (mb[1] + mb[3]) / 2)}
            slots.append({"name": f"moth_{n}", "bone": bone, "color": "ffffff00", "attachment": f"moth_{n}"})
            skin[f"moth_{n}"] = {f"moth_{n}": att}
        # body above the wings
        order = [s for s in slots if not s["name"].startswith("moth_")]
        ms = {s["name"]: s for s in slots if s["name"].startswith("moth_")}
        slots = order + [ms["moth_wing_l"], ms["moth_wing_r"], ms["moth_body"]]

    part_names = [p[0] for p in parts]
    part_piv = {p[0]: p[2] for p in parts}
    part_box = {p[0]: p[1] for p in parts}
    anims = {}
    for an, (fn, dur) in B.ANIMS.items():
        n = round((WIN if an == "win" else dur) * FPS)
        ch = {k: {"rotate": [], "translate": [], "scale": []} for k in ["pivot"] + part_names + ["moth", "moth_wing_l", "moth_wing_r", "puff"]}
        flash_c, glow_c, puff_c, moth_c = [], [], [], []
        for fi in range(n + 1):
            t = fi / FPS
            tt = 0 if fi == 0 else round(t, 6)
            if an == "win":
                act = ACTS[name](t, bbox(masks[0][1]) if masks else bb)
                whole = act.get("whole", R0)
                # a gentle card pop under part acts (the old win move, scaled down)
                if "whole" not in act:
                    dx, dy, r, sx, sy, _, _ = B.win_pose(min(t, 1.7), "hop")
                    u = UNDER[name[0]] if name[0] in UNDER else .5
                    whole = (0, dy * .35 * u, 0, 1 + (sx - 1) * u * .6, 1 + (sy - 1) * u * .6)
                flash = .55 * math.exp(-((t - .30) / .09) ** 2)
                g = .75 * ease((t - .14) / .2) * (1 - ease((t - 1.25) / .45)) + .3 * act.get("glow_boost", 0)
            else:
                dx, dy, r, sx, sy, flash, g = (fn(min(t, dur), flavour, name=name) if an == "land" else fn(min(t, dur), flavour))
                whole = (dx, dy, r, sx, sy)
                act = land_parts(name, min(t, dur)) if an == "land" else {}
            for k in ch:
                if k == "pivot":
                    v = whole
                elif k in ("moth", "moth_wing_l", "moth_wing_r"):
                    if not moth:
                        continue
                    m = act.get("moth")
                    if k == "moth":
                        gx, gy = part_piv["glyph"][0] - S / 2, S / 2 - part_piv["glyph"][1]
                        v = (gx + m[0], gy + m[1] + 22, m[2], 1, 1) if m else (0, 300, 0, 1, 1)
                    else:
                        f = m[3] if m else 0
                        sgn = 1 if k == "moth_wing_l" else -1
                        v = (0, 0, sgn * 40 * (f - .5), 1, 1)
                elif k == "puff":
                    continue
                else:
                    v = act.get(k, R0)
                    if k in GROUNDED and v[4] != 1:
                        hgt = part_box[k][3] - part_box[k][1]
                        v = (v[0], v[1] + (v[4] - 1) * hgt / 2, v[2], v[3], v[4])
                if an == "win":   # every act is home by the last frame: the last 0.15 s eases any remainder to rest
                    f = 1 - ease(seg(t, WIN - .15, WIN))
                    v = (v[0] * f, v[1] * f, v[2] * f, 1 + (v[3] - 1) * f, 1 + (v[4] - 1) * f)
                ch[k]["rotate"].append({"time": tt, "value": r4(v[2])})
                ch[k]["translate"].append({"time": tt, "x": r4(v[0]), "y": r4(v[1])})
                ch[k]["scale"].append({"time": tt, "x": r4(v[3]), "y": r4(v[4])})
            flash_c.append({"time": tt, "color": f"ffffff{round(clamp(flash) * 255):02x}"})
            glow_c.append({"time": tt, "color": f"{glow_hex}{round(clamp(g) * 255):02x}"})
            if name in ("h2", "h3"):
                pa, ps, pdy = act.get("puff", (0, 1, 0))
                col = "ffb4dc" if name == "h2" else "a6ff6a"
                puff_c.append({"time": tt, "color": f"{col}{round(clamp(pa) * 255):02x}"})
                ch["puff"]["translate"].append({"time": tt, "x": r4(-pdy * .6 if name == "h2" else 0), "y": r4(pdy * (.2 if name == "h2" else 1))})
                ch["puff"]["scale"].append({"time": tt, "x": r4(ps), "y": r4(ps)})
                ch["puff"]["rotate"].append({"time": tt, "value": 0})
            if moth:
                on = 1 if (an == "win" and .02 < t < 1.62) else 0
                moth_c.append({"time": tt, "color": f"ffffff{on * 255:02x}"})
        bones_anim = {k: v for k, v in ch.items() if v["rotate"]}
        slot_anim = {"glow": {"rgba": glow_c}}
        for pn in part_names:
            slot_anim[f"{pn}_flash"] = {"rgba": flash_c}
        if puff_c:
            slot_anim["puff"] = {"rgba": puff_c}
        if moth_c:
            for n in ("body", "wing_l", "wing_r"):
                slot_anim[f"moth_{n}"] = {"rgba": moth_c}
        anims[an] = {"bones": bones_anim, "slots": slot_anim}

    doc = {"skeleton": {"hash": name, "spine": "4.2.74", "x": -S / 2, "y": -S / 2, "width": S, "height": S, "fps": FPS},
           "bones": bones, "slots": slots, "skins": [{"name": "default", "attachments": skin}], "animations": anims}
    (out / f"{name}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"{name}: parts {part_names} page {page.width}x{page.height}")
    if preview:
        render_preview(name, imgs, pos, parts, anims, bones, skin, slots)


# ---------------------------------------------------------------- preview (same transforms, composited with PIL)
def render_preview(name, imgs, pos, parts, anims, bones, skin, slots):
    from preview_spine import contact_sheet  # design/preview_spine.py
    contact_sheet(name, RIGS / name)


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for k, v in B.SYMBOLS.items():
        if only and k not in only:
            continue
        build(k, *v, preview="--preview" in sys.argv)
