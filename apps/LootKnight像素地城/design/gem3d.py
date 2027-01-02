"""Cut stones on the dot grid: solids made of flat facets, turned in space and lit facet by facet (12-26).

The four low symbols were one flat colour with a stroke of light on it (Stake: "don't meet visual quality standards"), and
their acts moved that picture about. Here a stone is a solid: each facet takes one flat tone of the stone's ramp from where
it faces, so that a turn makes the light run through the facets the way it does in a real one.
"""

import math

import numpy as np

from pixel_kit import colour, fill

RAMPS = {
    # shade ... body ... light, glint. Three of them have tones of their own beside the 32 (palette_master.json "gems")
    'ruby': ('38203c', '681d36', 'a01f3c', 'd9364a', 'f8695f', 'ffbba4', 'fff0d2'),
    'sapphire': ('1e2234', '293c65', '2f5da8', '4b8fd6', '8cc6ee', 'd3eef8', 'fff0d2'),
    'emerald': ('16302f', '1f5247', '2c8159', '4db36a', '9add7f', 'dcf5bd', 'fff0d2'),
    'amethyst': ('38203c', '562b60', '7a3fa0', 'a469d0', 'cf9cec', 'f0d6f7', 'fff0d2'),
}
LIGHT = np.array((-0.52, -0.62, 0.59))
HALF = np.array((-0.29, -0.35, 0.89))


# ── solids: facets as rings of points (x right, y down, z towards the eye) ─────────────────────────────────────────
def ring(n, radius, y, phase=0.0, rz=None):
    return [(math.cos(a) * radius, y, math.sin(a) * (rz or radius)) for a in (math.radians(phase + 360 * i / n) for i in range(n))]


def brilliant(radius=17.5, table=9.5, crown=8.5, depth=17.0, n=8):
    """a round brilliant: table, eight stars, eight kites, eight long facets to the point"""
    step = 360 / n
    top = ring(n, table, -crown, step / 2)
    major = ring(n, radius, 0)
    minor = ring(n, radius, 0, step / 2)
    point = (0, depth, 0)
    facets = [list(top)]
    for i in range(n):
        j = (i + 1) % n
        facets.append([top[i - 1], top[i], major[i]])
        facets.append([top[i], major[j], minor[i], major[i]])
        facets.append([major[i], minor[i], major[j], point])
    return facets


def drop(n=8):
    """a briolette: a drop cut all over in three bands, its tip up"""
    rows = [(-20.0, 0.0), (-9.5, 6.6), (0.5, 12.6), (9.0, 13.4), (15.5, 7.6), (17.5, 0.0)]
    facets, last, turned_ = [], None, 0
    for y, r in rows:
        now = [(0, y, 0)] * n if r == 0 else ring(n, r, y, turned_ * 180 / n)
        if last:
            for i in range(n):
                j = (i + 1) % n
                if r == 0:
                    facets.append([last[i], last[j], now[0]])
                elif last[0] == last[1]:
                    facets.append([last[0], now[i], now[j]])
                else:
                    a, b = (i, j) if turned_ % 2 == 0 else (i, j)
                    facets.append([last[a], last[b], now[a]])
                    facets.append([last[b], now[a], now[b]])
        last, turned_ = now, turned_ + 1
    return facets


def step_cut(width=26, height=34, corner=7, layers=((0.62, 6.5), (0.84, 4.0), (1.0, 0.0)), depth=9.0):
    """an emerald cut facing the eye: a table in two steps, and a keel behind"""
    def outline(k, z):
        w, h, c = width / 2 * k, height / 2 - (1 - k) * width / 2, corner * (0.55 + 0.45 * k)
        return [(-w + c, -h, z), (w - c, -h, z), (w, -h + c, z), (w, h - c, z), (w - c, h, z), (-w + c, h, z), (-w, h - c, z), (-w, -h + c, z)]
    rings = [outline(k, z) for k, z in layers]
    facets = [rings[0]]
    for inner, outer in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            facets.append([inner[i], inner[j], outer[j], outer[i]])
    back = outline(0.45, -depth)
    for i in range(8):
        j = (i + 1) % 8
        facets.append([rings[-1][i], rings[-1][j], back[j], back[i]])
    facets.append(back)
    return facets


def slab(k0, k1, z0, z1, width=26, height=34, corner=7):
    """a slice of the emerald cut between two depths"""
    def outline(k, z):
        w, h, c = width / 2 * k, height / 2 - (1 - k) * width / 2, corner * (0.55 + 0.45 * k)
        return [(-w + c, -h, z), (w - c, -h, z), (w, -h + c, z), (w, h - c, z), (w - c, h, z), (-w + c, h, z), (-w, h - c, z), (-w, -h + c, z)]
    front, back = outline(k0, z0), outline(k1, z1)
    return [front, back, *([front[i], front[(i + 1) % 8], back[(i + 1) % 8], back[i]] for i in range(8))]


def crystal(foot, lean, length, radius, n=6, phase=10.0):
    """a six-sided prism with a pointed end, growing from `foot`, leaning `lean` = (to the right, to the eye) degrees"""
    if length < 2:
        return []
    neck = length * 0.68 if length > radius * 2 else length * 0.4
    base, collar, tip = ring(n, radius, 3.0, phase), ring(n, radius, -neck, phase), (0, -length, 0)
    facets = [[base[i], base[(i + 1) % n], collar[(i + 1) % n], collar[i]] for i in range(n)]
    facets += [[collar[i], collar[(i + 1) % n], tip] for i in range(n)]
    turn = rotation(roll=lean[0], pitch=lean[1])
    return [[tuple(np.array(foot) + turn @ np.array(p)) for p in facet] for facet in facets]


# ── in space ───────────────────────────────────────────────────────────────────────────────────────────────────────
def rotation(yaw=0.0, pitch=0.0, roll=0.0):
    """yaw about the upright axis, then pitch (the top towards the eye), then roll (clockwise)"""
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    about_y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    about_x = np.array([[1, 0, 0], [0, math.cos(b), math.sin(b)], [0, -math.sin(b), math.cos(b)]])
    about_z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return about_z @ about_x @ about_y


def placed(facets, yaw=0.0, pitch=0.0, roll=0.0, at=(0, 0, 0), scale=(1, 1, 1)):
    turn = rotation(yaw, pitch, roll)
    return [[tuple(turn @ (np.array(p) * scale) + np.array(at)) for p in facet] for facet in facets]


def cut(canvas, facets, ramp, centre, lit=0.0, gloss=0.17):
    """The solid on the canvas, its origin at `centre`. `lit` 0..1: light inside it; `gloss`: how much a facet's light falls
    off across it. Returns the dots it covers."""
    ramp = RAMPS[ramp] if isinstance(ramp, str) else ramp
    H, W = canvas.shape[:2]
    y, x = np.mgrid[0:H, 0:W] + 0.5
    x, y = x - centre[0], y - centre[1]
    depth, tone, owner = np.full((H, W), -1e9), np.zeros((H, W)), np.full((H, W), -1)
    points = np.concatenate([np.array(f) for f in facets])
    middle = points.mean(0)
    reach = max(1.0, np.abs(points - middle).max())
    for index, facet in enumerate(facets):
        p = np.array(facet)
        normal = np.zeros(3)
        for a, b in zip(p, np.roll(p, -1, 0)):
            normal += np.cross(a, b)
        size = np.linalg.norm(normal)
        if size < 1e-6:
            continue
        normal /= size
        if normal @ (p.mean(0) - middle) < 0:
            normal = -normal
        if normal[2] <= 0.02:
            continue
        inside = np.zeros((H, W), bool)
        for (x0, y0, _), (x1, y1, _) in zip(p, np.roll(p, -1, 0)):
            if y0 != y1:
                crosses = (y0 <= y) != (y1 <= y)
                inside ^= crosses & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        z = p[0][2] - (normal[0] * (x - p[0][0]) + normal[1] * (y - p[0][1])) / normal[2]
        shown = inside & (z > depth)
        if not shown.any():
            continue
        shade = 0.20 + 0.54 * max(0.0, normal @ LIGHT) + 0.30 * max(0.0, normal @ HALF) ** 16
        # light that came in above leaves through the facets on the far side, low on the right
        away = p.mean(0) - middle
        through = max(0.0, (0.55 * away[0] + 0.7 * away[1]) / reach) * max(0.0, 0.75 * normal[0] + 0.45 * normal[1] + 0.35)
        shade += 1.0 * through
        # neighbours never quite the same: every other facet a shade down
        shade += (-0.07, 0.045, 0.0)[index % 3] + 0.30 * lit
        if ramp is RAMPS['ruby']:
            shade -= 0.07
        # across a facet the light falls off by a step or so: a straight seam of two flat tones, as in polished stone
        falling = (-0.62 * (x - middle[0]) - 0.78 * (y - middle[1])) / reach
        depth[shown], tone[shown], owner[shown] = z[shown], (shade + gloss * falling)[shown], index
    solid = owner >= 0
    step = np.clip(np.floor(np.clip(tone, 0, 0.999) * len(ramp)), 0, len(ramp) - 1).astype(int)
    # a lone dot of another tone is noise at this size
    for _ in range(2):
        near = np.stack([np.where(np.roll(solid, s, (0, 1)), np.roll(step, s, (0, 1)), -1) for s in ((0, 1), (0, -1), (1, 0), (-1, 0))])
        alone = solid & (near != step).all(0)
        ordered = np.sort(near, 0)
        step[alone] = np.maximum(ordered[2], 0)[alone]
    for i, letter in enumerate(ramp):
        canvas[solid & (step == i)] = colour(letter)
    return solid
