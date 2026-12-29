#!/usr/bin/env python3
"""Cuts the drawn acts of the symbols into the pieces that move (src/game/flowWarp.ts) and writes rigs.json; design/flat_acts.mjs packs it.

    cut_acts.py [symbol ...]        only these again; the others stay as they are in rigs.json. At the end once more without a name: all of them
    look.py <symbol> <out.png>      shows it

What is told per symbol is where its corners are in each drawing, px of the act canvas; the outlines between them are found in the drawing.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from skimage import measure

from cutlib import APP, ART, REST, SIZE, TEX, Piece, areas, blob, drawing, inside, keyed, lens, lie, mesh, near, outlines, outward, plate, pts, region, ring, sound, steps, still, untangle, walk

RIGS = {}


def rig(*still_pieces):
    def take(f):
        RIGS[f.__name__] = (f, list(still_pieces))
        return f

    return take


LIGHT, DEEP, DARK = (235, 87, 58), (170, 41, 25), (48, 28, 27)


def square(line):
    """the four corners of an upright shape, clockwise from the upper left one"""
    return np.array([line[np.argmin(line @ np.array(d))] for d in ((1, 1), (-1, 1), (-1, -1), (1, -1))])


# ── H1, the handle: its plate stands still; the loop is pulled up tight, drops, laughs, and springs back past its place ─────────────────
@rig("plate")
def h1():
    # the legs' four edges, how far down the hole goes and where its corners are, how far down the sides are straight, where the underside begins and ends
    told = {
        1: ((88.5, 114.5, 268.5, 294.5), pts(117, 240, 266, 240), 243, pts(268, 273.5, 113, 273.5)),
        2: ((83.5, 114, 270.5, 300.5), None, 207, pts(256, 230.5, 126, 230.5)),
        3: ((89, 115.5, 268, 294.5), pts(117, 252.5, 266, 252.5), 262, pts(268, 289.5, 114, 289.5)),
        4: ((88.5, 115.5, 267.5, 294), pts(118, 295, 265, 295), 310, pts(264, 337, 121, 337)),
        5: ((88.5, 115, 268, 294.5), pts(116.5, 274.5, 267.5, 274.5), 290, pts(269, 324, 113, 324)),
        6: ((88.5, 114.5, 269, 294.5), pts(115, 230.5, 268.5, 230.5), 244, pts(264, 269.5, 120, 269.5)),
        7: ((89, 115.5, 268, 294.5), pts(117, 251.5, 266, 251.5), 262, pts(268, 288.5, 114, 288.5)),
    }
    loops, own = {}, {}
    for k, ((x0, x1, x2, x3), hole, straight, under) in told.items():
        alpha = drawing("h1", k)[..., 3]
        below = 195.5
        line = outlines(alpha * region(pts(0, below, SIZE, below, SIZE, SIZE, 0, SIZE)))[0]
        top = 188 if hole is not None else 183
        if hole is None:
            inner = np.r_[steps([(x1, top), (x1, 192)], 5), steps([(x1, 192), (x2, 192)], 9), steps([(x2, 192), (x2, top)], 5, end=True)]
        else:
            gap = blob((1 - alpha) * region(pts(x1 - 6, below, x2 + 6, below, x2 + 6, 320, x1 - 6, 320)), (191, 205))
            down, up = (walk(gap, *way, 4, end=True)[::-1] for way in ((hole[0], (x1, 198)), ((x2, 198), hole[1])))
            inner = np.r_[[(x1, top)], down[:4], walk(gap, hole[1], hole[0], 9, end=True, bunch=0.08)[::-1][:9], up, [(x2, top)]]
        a, b = (x3, straight), (x0, straight)
        outer = np.vstack([[(x3, top)], walk(line, (x3, 197), a, 2), walk(line, a, under[0], 4), walk(line, under[0], under[1], 8), walk(line, under[1], b, 4), walk(line, b, (x0, 197), 3, end=True), [(x0, top)]])
        loops[k] = np.r_[inner, outer]
        own[k] = (alpha * region(pts(0, below - 6, SIZE, below - 6, SIZE, SIZE, 0, SIZE)) * region(np.r_[outer, [(x0, 180), (x3, 180)]]), alpha)
    n = len(loops[1])
    under_plate = [i for i in range(n) if loops[1][i, 1] < 189]
    loops[2] = untangle(loops[2], mesh(loops[4], np.arange(n)), set(range(17)))
    loop = keyed("loop", loops, n, ref=4, own=own, hidden=under_plate, grid=16, swaps={2: 1.85, 3: 2.2})

    alpha = drawing("h1", 1)[..., 3]
    # the plate ends where its own underside ends, also where the legs go on
    line = outlines(alpha * region(pts(0, 0, SIZE, 0, SIZE, 194.6, 0, 194.6)))[0]
    q = square(line)
    plate_ = still("plate", outward(np.vstack([walk(line, a, b, m, bunch=0.12) for a, b, m in zip(q, np.roll(q, -1, 0), (10, 9, 16, 9))]), 1.0))

    pieces = [plate_, loop]
    opens, shuts = 3.12, 5.88
    at = (opens, 3.45, 3.8, 5.12, 5.5, shuts)
    for side, m, eye, cap in (("left", (94, 147.2), (97.8, 136), (100.5, 96)), ("right", (288, 147.2), (285, 136), (282.5, 96))):
        around_it = np.arange(14) * 2 * np.pi / 14
        circle = np.c_[np.cos(around_it), np.sin(around_it)]
        # the plate goes on behind the eye
        bare = still(f"{side} eye, behind", circle * 29.5 + m, uv=circle * 29.5 + (191, 143.5), show=(opens, shuts))
        # the ring goes in behind the open eye
        rim = {"on": circle * 28.6 + m, "off": circle * 14 + eye}
        around = Piece(f"{side} eye, ring", mesh(np.r_[rim["on"], [m]], np.arange(14)), {key: np.r_[v, [v.mean(0)]] for key, v in rim.items()}, [(at[0], "on"), (at[1], "off"), (at[4], "off"), (at[5], "on")], [(at[0], 0, "on")], (opens, shuts))
        dark = near(DARK, (212, 204, 46), image=drawing("h1", 5))
        open_ = ring(blob(dark, eye), 14)
        tri = around.tri
        wide = np.r_[outward(open_, 1), [open_.mean(0)]]
        half = np.r_[circle * 21 + m, [m]]
        ball = Piece(f"{side} eye", tri, {"wide": wide, "half": half}, [(at[0], "half"), (at[2], "wide"), (at[3], "wide"), (at[5], "half")], [(at[0], 5, "wide")], (opens, shuts))
        # the lid: a cap that comes off the eye and stands on top of the plate
        lids = {}
        for k in (4, 5):
            im = drawing("h1", k)
            olive = near((146, 136, 18), (212, 204, 46), image=im)
            x, y = cap
            box = region(pts(x - 36, 70, x + 36, 70, x + 36, 111.5, x + 27, 114.5, x - 27, 114.5, x - 36, 111.5))
            shape = outlines(im[..., 3] * box * np.maximum(region(pts(0, 0, SIZE, 0, SIZE, 107, 0, 107)), olive))[0]
            corner = (shape[np.argmin(shape[:, 0])], shape[np.argmax(shape[:, 0])])
            lids[k] = np.r_[walk(shape, corner[0], corner[1], 10), walk(shape, corner[1], corner[0], 8)]
        base = lids[5]
        lo, hi = base.min(0), base.max(0)
        # shut: the upper half of the eye, inside its ring
        shut = (base - lo) / (hi - lo) * (40.5, 19) + (m[0] - 20.25, m[1] - 20.4)
        t = mesh(base, np.arange(18))
        lid = Piece(f"{side} lid", t, {"up": outward(base, 1.2), "shut": shut}, [(at[0], "shut"), (at[2], "up"), (at[3], "up"), (at[5], "shut")], [(at[0], 5, "up")], (opens, shuts))
        pieces += [bare, around, ball, lid]
    return pieces


# ── H2, the hinge: the pin stands, its two leaves close like a book and are flung open ───────────────────────────────────────────────
@rig("pin")
def h2():
    # outer corner at the top, where the top edge meets the pin, the same at the bottom, outer corner at the bottom (left leaf)
    left = {
        1: pts(58, 100, 166, 98, 166, 284, 58, 284),
        2: pts(68, 98, 166, 94, 166, 285, 71, 287),
        3: pts(97, 68, 166, 89, 166, 286, 100, 303),
        4: pts(134, 63, 166, 81, 166, 298, 137, 315),
        5: pts(47, 62, 166, 99, 166, 275, 58, 225),
        6: pts(71, 137, 166, 122, 166, 276, 47, 294),
        7: pts(63, 105, 166, 98, 166, 275, 59, 279),
    }
    right = {
        1: pts(326, 100, 218, 98, 218, 284, 326, 284),
        2: pts(319, 100, 218, 94, 218, 284, 317, 286),
        3: pts(286, 67, 218, 90, 218, 286, 288, 303),
        4: pts(249, 64, 218, 81, 218, 298, 249, 316),
        5: pts(336, 60, 218, 99, 218, 275, 327, 220),
        6: pts(314, 137, 218, 122, 218, 276, 339, 298),
        7: pts(324, 103, 218, 98, 218, 275, 332, 277),
    }
    spots = {
        "left": {
        1: pts(112, 156, 112, 224), 2: pts(116, 154, 117, 222), 3: pts(133, 150, 132, 224), 4: pts(147, 145, 146, 226),
        5: pts(111, 119, 117, 191), 6: pts(116, 175, 109, 235), 7: pts(116, 158, 114, 216),
        },
        "right": {
        1: pts(270, 156, 269, 224), 2: pts(271, 154, 271, 222), 3: pts(249, 150, 249, 224), 4: pts(235, 145, 235, 226),
        5: pts(277, 119, 272, 191), 6: pts(272, 177, 276, 238), 7: pts(276, 158, 278, 212),
        },
    }  # fmt: skip
    pieces = []
    for side, corners in (("left", left), ("right", right)):
        marks, seen = {}, {}
        for k, c in corners.items():
            im = drawing("h2", k)
            if side == "right":
                im, c = im[:, ::-1], c * (-1, 1) + (SIZE, 0)
            line = outlines(im[..., 3] * region(pts(0, 0, 166, 0, 166, SIZE, 0, SIZE)))[0]
            tl, t, b, bl = c
            under = steps([t + (5, 0), b + (5, 0)], 6)
            edge = np.r_[walk(line, tl, t, 6, bunch=0.1), under, [b + (5, 0)], walk(line, b, bl, 6, bunch=0.1)[1:], walk(line, bl, tl, 8, bunch=0.12)]
            dark = near(DARK, LIGHT, image=im)
            s = spots[side][k]
            holes = [lens(blob(dark, p * (-1, 1) + (SIZE, 0) if side == "right" else p), 14, t - tl, bl - tl) for p in s]
            # where the light face ends and the shade under it begins
            deep = near(DEEP, LIGHT, image=im)
            shade = []
            for f in (0.12, 0.37, 0.62, 0.87):
                x = bl[0] + (166 - bl[0]) * f
                col = deep[:, int(max(0, x - 3)) : int(x + 4)].mean(1)
                y = int(np.interp(x, [bl[0], b[0]], [bl[1], b[1]])) - 5
                while col[y] > 0.5:
                    y -= 1
                shade.append((x, y + 1))
            m = np.vstack([edge, *holes, np.array(shade)])
            n = len(edge)
            if side == "right":
                m = m * (-1, 1) + (SIZE, 0)
                m = np.r_[m[:n][::-1], m[n:]]
            marks[k] = m
            # what lies under the pin is the leaf's own colour, drawn out
            seen[k] = m.copy()
            seen[k][:n, 0] = np.minimum(m[:n, 0], 163.5) if side == "left" else np.maximum(m[:n, 0], SIZE - 163.5)
        pin = [i for i in range(n) if abs(marks[1][i][0] - (171 if side == "left" else SIZE - 171)) < 0.6]
        pieces.append(keyed(side, marks, n, hidden=pin, grid=26, swaps={5: 4.35}, uv=seen))
    # the pin, a little into the leaves' colour is not wanted: from its own outline
    im = drawing("h2", 1)
    pin = region(pts(161, 0, 222.6, 0, 222.6, SIZE, 161, SIZE)) * im[..., 3] * np.maximum(near(DEEP, LIGHT, image=im), near(DARK, LIGHT, image=im))
    line = outlines(pin)[0]
    corners = square(line)
    return [*pieces, still("pin", np.vstack([walk(line, a, b, 9) for a, b in zip(corners, np.roll(corners, -1, 0))]), margin=0.3)]

# ── H5, the dowels: the biggest one lies still and only looks, the other two are pressed down, fly up, and come down on their feet ───────
WOOD, WOOD_DEEP, WOOD_FACE, PAPER, INK = (241, 139, 64), (162, 72, 34), (254, 206, 134), (255, 246, 228), (72, 38, 34)


def slit(name, k, line, thick, *, show, order=None):
    """the bare paper between two shapes that touch, only while they do: it closes as they part. `line` from left to right along its middle"""
    line = np.asarray(line, float)
    n = len(line)
    up, down = line - (0, thick / 2), line + (0, thick / 2)
    open_, shut = np.r_[up, down[::-1]], np.r_[line - (0, 0.05), (line + (0, 0.05))[::-1]]
    tri = [t for i in range(n - 1) for t in ((i, i + 1, 2 * n - 1 - i), (i + 1, 2 * n - 2 - i, 2 * n - 1 - i))]
    a, b = show
    at = [(p, key) for p, key in ((a, "shut" if a > 1 else "open"), (k if k < 8 else 8, "open"), (b, "shut")) if p <= 8]
    at = [v for i, v in enumerate(at) if not i or v[0] > at[i - 1][0]]
    return Piece(name, tri, {"open": open_, "shut": shut}, at, [(a, TEX.get(k, k), "open")], (a, b if b <= 8 else 9))


@rig("bottom")
def h5():
    def wood(k):
        im = drawing("h5", k)
        paper = np.linalg.norm(im[..., :3] * 255 - PAPER, axis=-1)
        return im, im[..., 3] * np.clip((paper - 25) / 60, 0, 1)

    # corners: where the straight edges begin; clockwise from the far end's (small log) or the face's (middle log) upper one
    small = {
        1: (pts(172, 137, 276.5, 66.8, 299, 111, 204, 167), pts(150, 0, 384, 0, 384, 200, 238, 153, 234, 149.5, 177, 132.5), pts(180, 128, 236, 147, 204, 168, 182, 162, 171, 138)),
        2: (pts(138, 114, 258.5, 100, 258.5, 136, 145, 143), pts(120, 90, 290, 90, 290, 146, 218, 145, 213, 143, 169, 143.2, 164, 146, 120, 146), None),
        3: (pts(191, 117.5, 289.5, 50, 314.5, 87.5, 212, 144), pts(180, 0, 384, 0, 384, 145, 225, 147, 180, 140), None),
        4: (pts(205, 111, 300, 48.5, 325, 80, 230, 134.5), pts(200, 0, 384, 0, 384, 160, 243, 148, 204, 126.5, 200, 124), pts(204, 124, 236, 132, 221, 139, 209, 136)),
        5: (pts(108.5, 158.5, 261, 46, 288.5, 78.5, 136, 187.5), [pts(180, 0, 384, 0, 384, 160, 275, 148, 236, 123, 226, 112.7, 199, 91.8), pts(80, 120, 143.7, 132.6, 155.8, 139.9, 170, 148.6, 183.7, 156, 200, 170, 150, 200, 90, 200)], pts(143, 133, 200, 91, 238, 122, 184, 157)),
        6: (pts(207, 199, 217, 66, 263, 68.5, 249.5, 198.5), pts(212, 0, 384, 0, 384, 197.3, 251, 197.3, 207.5, 200, 206.2, 193, 207.4, 180, 208.4, 159, 210, 140), None),
        7: (pts(169.5, 129, 280, 65.5, 300, 107, 206, 160), pts(160, 0, 384, 0, 384, 200, 232, 147, 200, 140, 168, 130), pts(171, 127, 231, 142, 206, 161, 181, 150)),
    }  # fmt: skip
    middle = {
        1: (pts(114.8, 113.2, 279.5, 165, 258, 234, 87.8, 183.2), pts(60, 90, 114, 111, 177, 132, 234, 150, 282, 164, 300, 180, 290, 197, 155, 209.8, 60, 214), pts(165, 204, 288, 194, 284, 215, 258, 234)),
        2: (pts(123, 152, 281, 146, 283.5, 189, 128.5, 207.5), pts(110, 185, 118, 145, 123, 150, 145, 148.6, 168, 148.2, 213, 147.8, 255, 146.4, 280, 144.6, 300, 146, 300, 188, 285, 192, 208, 201.3, 130, 206, 122, 208, 110, 200), None),
        3: (pts(114.5, 129, 275.5, 173.5, 260, 230, 93, 192.5), pts(60, 120, 115, 126, 277, 171, 290, 190, 285, 195, 130, 208, 60, 212), pts(128, 204, 285, 191, 282, 212, 260, 230)),
        4: (pts(107.5, 71, 242.5, 152, 216, 194, 75, 127), pts(50, 60, 107, 60, 168, 98, 178.5, 113.2, 195, 124, 203, 129.2, 211, 133.8, 217, 133, 243, 150, 260, 160, 250, 210, 50, 210), None),  # without the light rim it has where the small one leaves it
        5: (pts(139.5, 45, 275, 148.5, 243.5, 188.5, 98.5, 95), pts(80, 30, 139.5, 40, 176.7, 68, 199, 92.2, 226, 113, 236, 123.2, 244, 129, 272, 145, 290, 160, 285, 200, 241.7, 194, 183.7, 155.3, 170, 148.2, 155.8, 139.4, 143.7, 132.6, 98, 100, 80, 90), None),
        6: (pts(184.5, 48.5, 208, 191, 147, 209.5, 116, 61), pts(100, 10, 195, 10, 209, 160, 207.3, 196, 199.5, 201.6, 147, 204.6, 130, 205, 100, 100), None),
        7: (pts(113.8, 118.8, 280, 159.5, 258, 231, 90, 186.8), pts(60, 90, 112, 116, 168, 130, 232, 146, 282, 158.5, 300, 175, 290, 195, 165, 206, 60, 212), pts(162, 202, 290, 191, 285, 212, 258, 231)),
    }  # fmt: skip
    faces = {
        "small": {1: pts(292, 85), 2: pts(262, 116), 3: pts(304, 65), 4: pts(315, 65), 5: pts(278, 65), 6: pts(242, 65), 7: pts(292, 84)},
        "middle": {1: pts(96.5, 147.5), 2: pts(121, 181.5), 3: pts(97, 161), 4: pts(84, 98), 5: pts(112, 67), 6: pts(148, 46), 7: pts(97, 154)},
        "bottom": {1: pts(86, 268), 4: pts(86, 268)},
    }
    # how far the faces are tilted, degrees
    tilt = {"small": {2: 17, 4: -9, 6: 6}, "middle": {2: -28}, "bottom": {}}

    def look(log, k):
        """the light face at the end of a log: its rim, both eyes, the mouth"""
        im, _ = wood(k)
        c = faces[log][k][0]
        r = {"small": 20, "middle": 29, "bottom": 38}[log]
        t = np.radians(tilt[log].get(k, 0))
        along, down = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)])
        light = np.maximum(near(WOOD_FACE, WOOD, WOOD_DEEP, image=im), near(INK, WOOD, WOOD_DEEP, image=im) * (np.hypot(*(np.stack(np.meshgrid(np.arange(SIZE), np.arange(SIZE)), -1) + 0.5 - c).transpose(2, 0, 1)) < r * 0.82))
        far = {"small": 1.25, "middle": 1.25, "bottom": 1.25}[log]
        light = light * (np.hypot(*(np.stack(np.meshgrid(np.arange(SIZE), np.arange(SIZE)), -1) + 0.5 - c).transpose(2, 0, 1)) < r * far)
        rim = blob(light, c)
        m = (rim.min(0) + rim.max(0)) / 2
        dark = near(INK, WOOD_FACE, image=im)
        size = (rim.max(0) - rim.min(0)) / 2
        eyes = [lens(blob(dark, m + along * s * size[0] * 0.42 - down * size[1] * 0.16), 8, along, down) for s in (-1, 1)]
        mouth = blob(dark, m + down * size[1] * 0.3)
        ends = (mouth - mouth.mean(0)) @ along
        a, b, e, d = {"small": small, "middle": middle}[log][k][0] if log != "bottom" else pts(0, 1, 1, 1, 1, 0, 0, 0)
        start = np.arctan2(*(b - a + e - d)[::-1])
        return np.vstack([ring(rim, 14, m, start), *eyes, mouth[[ends.argmin()]], mouth[[ends.argmax()]]])

    # the line behind which the resting picture does not show a log
    under = {"small": pts(180, 131.2, 236, 148), "middle": pts(152, 208.5, 290, 194.8)}

    def log(name, corners, mirrored=()):
        marks, seen, own = {}, {}, {}
        for k, (c, where, fill) in corners.items():
            im, there = wood(k)
            mask = there * region(where)
            if fill is not None:
                mask = np.maximum(mask, region(fill))
            if k in (1, 2) or (k == 4 and name == "middle") or (k == 3 and name == "small") or (k == 5 and name == "middle") or k == 6:
                own[k] = (mask, im[..., 3])
            line = outlines(mask)[0]
            a, b, e, d = c
            n = (6, 6, 6, 5) if name == "small" else (6, 5, 6, 8)
            arcs = [walk(line, p, q, m, bunch=0.06) for p, q, m in zip((a, b, e, d), (b, e, d, a), n)]
            rim = look(name, k)[:14]
            marks[k] = np.vstack([*arcs, rim])
            if k in mirrored:
                # the shade is on the other side of this drawing: it is looked at in a mirror that stands on the log's own axis
                top, foot = (b + e) / 2, (d + a) / 2
                along = (foot - top) / np.hypot(*(foot - top))
                there_ = 2 * top + 2 * ((marks[k] - top) @ along)[:, None] * along - marks[k]
                m = sum(n)
                there_[:m] = [line[np.argmin(np.sum((line - q) ** 2, 1))] for q in there_[:m]]
                seen[k] = there_
            elif k == 1:
                # what lies under another log goes on as the last that is seen of it, along the grain. Its marks are where that begins
                (p, q), (u, v) = under[name], b - a + e - d if name == "small" else a - b + d - e
                axis, normal = np.array([u, v]) / np.hypot(u, v), np.array([p[1] - q[1], q[0] - p[0]])
                normal = normal * np.sign(normal @ axis)

                def grain(z, p=p, axis=axis, normal=normal):
                    return z + axis * (np.maximum(0, (p - z) @ normal) / (axis @ normal))[:, None]

                seen[k] = grain
        there = {k: v for k, v in seen.items() if callable(v) or k in mirrored}
        edge = {1: steps(under[name], 5, end=True)}
        for k in marks:
            if k != 1:
                edge[k] = plate(marks[1], marks[k], edge[1])
                # it stays inside the log: past its outline it would take a corner of the log behind it along
                rim_ = outward(marks[k][: sum(n)], -0.8)
                line = steps(np.r_[rim_, rim_[:1]], 600)
                for i in range(5):
                    if not inside(rim_, edge[k][i : i + 1])[0]:
                        edge[k][i] = line[np.argmin(np.sum((line - edge[k][i]) ** 2, 1))]
        marks = {k: np.r_[v, edge[k]] for k, v in marks.items()}
        there = {k: v if callable(v) else np.r_[v, plate(marks[k][: len(v)], v, edge[k])] for k, v in there.items()}
        # the drawings that show a log whole do for the others
        swaps = {2: 1.3, 4: None, 5: None, 7: None, 8: 7.5} if name == "small" else {2: 1.3, 3: None, 4: 2.6, 7: None, 8: 7.5}
        again = [(6.5, 3, 3)] if name == "small" else [(6.5, 4, 4)]
        return keyed(name, marks, sum(n), uv=there, grid=24, swaps=swaps, again=again, ref=4, own=own)

    def disc(log):
        """the bare end of a log: what is painted on the drawing of it goes under this"""
        marks = {k: look(log, k)[:14] for k in range(1, 8)}
        # a clean spot under the biggest one's mouth
        plain = {1: (v := marks[1] - marks[1].mean(0)) / np.abs(v).max() * 4 + (86, 293)}
        return keyed(f"{log}'s end", marks, 14, margin=0.5, grid=60, uv=plain, swaps={k: None for k in range(2, 9)}, on=log)

    def face(log):
        """eyes and mouth, and as much around them as is all one colour"""
        marks = {}
        for k in faces[log]:
            m = look(log, k)
            c, t = m[:14].mean(0), np.radians(tilt[log].get(k, 0))
            marks[k] = np.vstack([ring(np.r_[m[:14], m[:1]], 14, c, t) * 0.86 + c * 0.14, m[14:]]) if log != "bottom" else m
        if log == "bottom":
            marks[8] = marks[1]
            return keyed("bottom's face", marks, 14, margin=0.7, grid=16, at=[(1, 1), (3.3, 1), (4, 4), (6.3, 4), (7, 1), (8, 1)], swaps={4: 3.4, 8: 6.9})
        return keyed(f"{log}'s face", marks, 14, margin=0, grid=14, on=log)

    im, there = wood(1)
    line = outlines(there * region(pts(40, 216, 90, 214.3, 96.7, 214, 130, 212, 153, 211.6, 187, 209.2, 227, 204.6, 263, 200.4, 287, 198.4, 298, 196, 340, 215, 340, 330, 40, 330)))[0]
    top = [line[np.argmin(np.sum((line - p) ** 2, 1))] for p in pts(92, 215, 297.5, 198)]
    edge_ = np.vstack([top[0][None], walk(line, top[1], top[0], 34)])
    # along the top, where the bare paper is, it ends inside its own colour
    base = still("bottom", np.where((np.arange(len(edge_)) < 2)[:, None], edge_ + (0, 0.6), outward(edge_, 1.2)))
    seam = pts(155, 210.6, 187, 207.8, 227, 203.2, 263, 199.2, 287, 197.3)
    return [
        log("small", small, mirrored=(6,)),
        disc("small"),
        face("small"),
        slit("gap 1", 1, pts(175, 133, 204, 141.5, 235, 150.5), 3.2, show=(1, 1.35)),
        slit("gap 7", 7, pts(168.5, 130, 200, 139.5, 226, 145.5), 4, show=(6.6, 7.6)),
        slit("gap 8", 8, pts(175, 133, 204, 141.5, 235, 150.5), 3.2, show=(7.65, 9)),
        log("middle", middle),
        disc("middle"),
        face("middle"),
        base,
        slit("seam 1", 1, seam, 3, show=(1, 1.35)),
        slit("seam 8", 8, seam, 3, show=(7.65, 9)),
        face("bottom"),
    ]


# ── H3, the key: it is turned round on its long arm; the short one comes to the front with the face, goes round and passes behind ───────
@rig()
def h3():
    corners = {
        1: pts(210, 240.5, 258, 240.5, 284, 285, 259, 330, 208.5, 330, 188, 285),
        2: pts(198, 243, 236, 243, 255.5, 275.5, 236, 309.5, 198, 309.5, 178, 276),
        3: pts(160, 218, 224, 218.5, 257, 274.5, 224, 331, 159, 331, 127.5, 275.5),
        4: pts(154, 197, 232, 197, 271.5, 265.5, 232, 335.5, 152.5, 335.5, 112.5, 267),
        5: pts(131, 243, 184, 243.5, 212, 290.5, 184, 336.5, 130.5, 336.5, 103, 290.5),
        6: pts(173, 237.5, 212, 237.5, 230.5, 270, 212, 303, 173, 303.5, 153.5, 270),
        7: pts(208.5, 255, 252, 260.5, 271.5, 300.5, 244, 337, 199.5, 334, 183, 291.5),
    }
    spots = {
        1: pts(217, 281, 252.5, 281, 234.5, 301.5), 2: pts(203.5, 273, 231, 273, 217, 288.5), 3: pts(170, 268, 216, 268, 192.5, 294.5),
        4: pts(167, 254, 219.5, 254, 193, 289), 5: pts(140.5, 282.5, 176, 282.5, 158, 306), 7: pts(211.5, 291, 243.5, 294.5, 225, 310.5),
    }  # fmt: skip
    marks, own = {}, {}
    for k, c in corners.items():
        own[k] = (region(c), drawing("h3", k)[..., 3])
        if k == 6:
            continue
        # its edges are not straight to the pixel: every corner and two points between
        along = c[1] - c[0]
        dark = near(DARK, (221, 238, 246), image=drawing("h3", k))
        edge = np.vstack([steps(np.array([a, b]), 2) for a, b in zip(c, np.roll(c, -1, 0))])
        eyes = [lens(blob(dark, p), 10, along, (-along[1], along[0])) for p in spots[k][:2]]
        mouth = blob(dark, spots[k][2])
        turn = np.arctan2(along[1], along[0])
        marks[k] = np.vstack([edge, *eyes, ring(mouth, 6, turn=turn)])
    # behind the long arm the face is not seen, and has to stay behind it
    squeeze = marks[5].copy()
    m = corners[5].mean(0)
    squeeze[12:] = m + (squeeze[12:] - m) * (0.72, 1)
    marks[6] = plate(corners[5], corners[6], squeeze)
    del own[6]
    marks[8] = marks[1]
    fore = keyed("end in front", {k: marks[k] for k in range(1, 7)}, 12, own=own, show=(1, 5.55), last=9, swaps={2: 1.4, 6: None})

    # the long arm with the bend. Corners: top left, top right, the outer side of the bend where the long side ends, and the two ends of the
    # cut across it, clockwise. Under the end it goes on
    rod = {
        1: (pts(101, 61, 134, 55, 103.5, 272, 148, 267.5, 148, 304), None, None),
        2: (pts(130, 61.5, 163.5, 57.5, 131.5, 266, 172, 262, 172, 297), None, None),
        3: (pts(132, 61, 166, 57, 131, 262, 172, 262, 172, 296), pts(120, 40, 175, 40, 175, 218, 160, 218.5, 128, 274, 120, 274), pts(130.5, 214, 166, 214, 167, 252, 172, 262, 172, 296, 160, 296, 146, 290, 138, 280, 131, 262)),
        4: (pts(175, 61, 208.5, 57, 175.5, 262, 211, 264, 211, 286), pts(165, 40, 220, 40, 220, 197, 165, 197), pts(175.5, 190, 209, 190, 209, 258, 211, 264, 211, 286, 195, 286, 182, 280, 175.5, 262)),
    }  # fmt: skip
    rod_back = {
        4: (pts(175, 61, 208.5, 57, 209, 262, 176, 286, 173, 264), pts(165, 40, 220, 40, 220, 197, 165, 197), pts(175.5, 190, 209, 190, 209, 262, 202, 280, 189, 286, 176, 286, 173, 264, 175, 258)),
        5: (pts(217, 67, 250, 58.5, 280.5, 264, 236, 299.5, 236, 259), None, None),
        6: (pts(175.5, 63, 209, 58, 209, 311, 177, 318, 175.4, 262), pts(170, 40, 215, 40, 215, 236, 209.3, 237, 209.3, 304, 215, 305, 215, 335, 170, 335, 170, 304, 175.2, 303, 175.2, 237, 170, 236), None),
    }
    rod_home = {
        6: (pts(175.5, 63, 209, 58, 175.5, 311, 209.2, 262, 208, 318), rod_back[6][1], None),
        7: (pts(114.5, 63.5, 148.5, 58.5, 118.5, 266, 164, 268.3, 160, 305), None, None),
        8: (rod[1][0], None, None),
    }

    def shaft(name, told, left, **more):
        """`left`: the short arm goes off to the left"""
        out, alone = {}, {}
        for k, (c, where, fill) in told.items():
            alpha = drawing("h3", k)[..., 3]
            tl, tr, outer, c1, c2 = c
            if where is None:
                where = np.array([(0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE), (0, c1[1]), c1, c2, (0, c2[1])] if left else [(0, 0), (SIZE, 0), (SIZE, c1[1]), c1, c2, (SIZE, c2[1]), (SIZE, SIZE), (0, SIZE)])
            mask = alpha * region(where)
            if fill is not None:
                mask = np.maximum(mask, region(fill))
            line = outlines(mask)[0]
            if left:
                out[k] = np.vstack([walk(line, tl, tr, 3), walk(line, tr, outer, 6), walk(line, outer, c1, 7), steps([c1, c2], 3), walk(line, c2, tl, 6)])
            else:
                out[k] = np.vstack([walk(line, tl, tr, 3), walk(line, tr, c1, 6), steps([c1, c2], 3), walk(line, c2, outer, 7), walk(line, outer, tl, 6)])
            alone[k] = (mask, alpha)
        used = [k for k in alone if more.get("swaps", {}).get(k, 1) is not None]
        return keyed(name, out, 25, own={k: alone[k] for k in used}, grid=20, last=9, **more)

    def arm(name, told, seen, **more):
        """the short arm, six corners clockwise from its far upper one; `seen`: which of them are where they are drawn. Its near end lies in the bend"""
        return keyed(name, told, 6, grid=60, last=9, uv={k: v[seen] for k, v in told.items()}, **more)

    at_front = {
        1: pts(142, 267.8, 185, 268, 214, 268, 214, 304, 185, 304, 142, 303.8),
        2: pts(166, 262, 178, 262.2, 206, 262.5, 206, 297, 178, 297, 166, 297),
        3: pts(166, 262, 177, 263, 192, 265, 192, 293, 177, 295, 166, 296),
        4: pts(205, 264, 214, 265, 218, 266, 218, 284, 214, 285, 205, 286),
    }
    at_back = {
        4: pts(169, 268, 174, 266, 179, 265, 182, 285, 174, 285, 169, 282),
        5: pts(178, 271, 215, 264.8, 242, 258.3, 242, 298.6, 215, 302.8, 178, 309),
        6: pts(179, 270, 184, 267, 192, 264, 194, 314, 184, 305, 179, 300),
    }
    at_home = {
        6: pts(203, 263, 205, 266, 208, 270, 208, 300, 205, 305, 202, 316),
        7: pts(158, 267.1, 181, 272.9, 212, 281, 208, 316, 181, 309.6, 154, 303.5),
        8: at_front[1],
    }
    # under the end the arm goes on as the last that is seen of it
    to_right, to_left = [0, 1, 1, 4, 4, 5], [1, 1, 2, 3, 4, 4]
    round_ = {k: marks[k] for k in (5, 6, 7, 8)}
    turn = {6: None, 7: 6, 8: 7.5}
    return [
        arm("short arm", at_front, to_right, show=(1, 4), swaps={2: None, 3: None, 4: None}, on="long arm"),
        arm("short arm, left", at_back, to_left, show=(4, 6), swaps={4: None, 5: 4, 6: None}, on="long arm, left"),
        arm("short arm, back", at_home, to_right, show=(6, 9), swaps={6: None, 7: 6, 8: 7.5}, on="long arm, back"),
        keyed("end behind", round_, 12, own=own, last=9, show=(5.55, 6.5), swaps=turn),
        shaft("long arm", rod, False, show=(1, 4), swaps={2: 1.4, 3: None, 4: None}),
        shaft("long arm, left", rod_back, True, show=(4, 6), swaps={4: None, 5: 4, 6: 5.7}),
        shaft("long arm, back", rod_home, False, show=(6, 9), swaps={7: 6.4, 8: 7.5}),
        fore,
        keyed("end back in front", round_, 12, own=own, last=9, show=(6.5, 9), swaps=turn),
    ]


# ── H4, the bolt: it stretches, turns so that its face goes off to the right and comes back from the left, and is driven home ───────────
@rig()
def h4():
    # the head, clockwise: its left end, the slot (four corners), its right end, right and left end of its flat side
    corners = {
        1: pts(85, 124, 175, 57, 175, 79.5, 208, 80, 208.5, 57, 298.5, 122, 296, 133.5, 89, 133.5),
        2: pts(86.5, 99.5, 173.5, 38.5, 173.5, 59.5, 205.5, 60, 205.5, 38.5, 292.5, 103, 287, 114.5, 91.5, 114),
        3: pts(96.5, 112, 172, 46.5, 172, 67, 205.5, 67, 205.5, 46.5, 282, 117, 274.5, 128, 101, 132.5),
        4: pts(88, 125, 172.5, 69, 172.5, 87, 207.5, 87, 207.5, 69, 293.5, 131, 288.5, 145.5, 95, 145.5),
        5: pts(66, 197, 171, 140, 171, 161.5, 209, 162, 209, 140, 310, 196, 306, 209.5, 72, 209),
        6: pts(103, 97, 173.5, 35, 173.5, 56, 203.5, 56, 203.5, 35, 272.5, 97, 267, 113, 108, 113),
        7: pts(85.5, 114.5, 175, 56.5, 175, 78.5, 208.5, 78.5, 208.5, 56.5, 296.5, 118, 292, 132.5, 89.5, 131.5),
    }
    marks, own = {}, {}
    for k, c in corners.items():
        alpha = drawing("h4", k)[..., 3]
        flat = np.array([(0, 0), (SIZE, 0), (SIZE, c[6, 1] + 1), c[6] + (0, 1), (235, c[6, 1] + 1.5), (150, c[7, 1] + 1.5), c[7] + (0, 1), (0, c[7, 1] + 1)])
        mask = alpha * region(flat)
        line = outlines(mask)[0]
        marks[k] = np.vstack([walk(line, a, b, n) for a, b, n in zip(c, np.roll(c, -1, 0), (7, 2, 2, 2, 7, 3, 6, 3))])
        own[k] = (mask, alpha)
    # the fourth drawing shows it from behind: without a face, which lies on it as three pieces of its own while it turns
    face = (2.2, 7.3)
    n = len(marks[1])
    head = keyed("head", marks, n, own={k: own[k] for k in (1, 4)}, grid=26, swaps={k: None for k in (2, 3, 5, 6, 7)} | {4: face[0], 8: face[1]})

    # the rest of it is one picture, drawn out and pressed together: where the head ends, where the thread begins, its first and its last tip, its end
    tall = {
        1: (133.5, 178, 193.5, 300.5, 326), 2: (114.5, 156, 175.5, 293, 326), 3: (132, 197, 212, 305.5, 326), 4: (145.5, 185.5, 200.5, 299.5, 326),
        5: (210, 221, 232, 297, 326), 6: (113, 150.5, 168, 293.5, 326), 7: (132, 177, 193, 298.5, 326),
    }  # fmt: skip
    # left tip, left and right side of the smooth part, right tip
    wide = {
        1: (138, 156, 227, 240.5), 2: (139, 155.5, 225.5, 238.5), 3: (135, 151, 228, 239.5), 4: (134.5, 152, 230, 243),
        5: (127, 141.5, 236, 248), 6: (139, 156, 225.5, 239), 7: (138.5, 156, 227, 240.5),
    }  # fmt: skip
    alpha = drawing("h4", 1)[..., 3]
    top = tall[1][0] - 8
    line = outlines(np.maximum(alpha * region(pts(0, 134, SIZE, 134, SIZE, SIZE, 0, SIZE)), region(pts(156.3, top, 227, top, 227, 140, 156.3, 140))))[0]
    # every tip and every notch of the thread is a corner
    teeth = pts(
        240.5, 177, 226, 193.5, 240.5, 203.5, 226, 220.5, 240.5, 230.5, 227, 248, 241, 257.5, 227, 274.5, 241, 284.5,
        138, 300.5, 154, 284.5, 138, 273.5, 154, 258, 138, 246.5, 154, 232, 138, 220, 153, 204, 138, 193.5,
    )  # fmt: skip
    shape = pts(156.3, top, 191, top, 227, top, 227, 134, 227, 152, 227, 168.5, 156.3, 134, 156, 155, 156, 178, 174, 326, 190, 326, 205, 326, 226, 300, 154, 311)
    keep = np.array(sorted({int(np.argmin(np.sum((line - q) ** 2, 1))) for q in np.r_[teeth, shape]}))
    # and there are more between them: with the long sides of the teeth in one stretch the net leaves some of them out
    ends = np.r_[keep[1:], keep[0] + len(line)]
    rim = np.vstack([line[np.linspace(a, b, max(1, round((b - a) / 9)) + 1)[:-1].astype(int) % len(line)] for a, b in zip(keep, ends)])

    def drawn_out(k):
        def f(q):
            y = np.interp(q[:, 1], (0, *tall[1], SIZE), (tall[k][0] - tall[1][0], *tall[k], SIZE))
            mid = np.mean(wide[1][1:3])
            x = np.where(True, np.interp(q[:, 0], (0, *wide[1], SIZE), (wide[k][0] - wide[1][0], *wide[k], wide[k][3] - wide[1][3] + SIZE)), mid)
            return np.c_[x, y]

        return f

    body = keyed("thread", {1: rim}, len(rim), hidden=[i for i in range(len(rim)) if rim[i, 1] < 134], grid=17, margin=2, last=9)
    base = body.sets[1]
    # under the head it goes on as it is where the head ends
    seen = base.copy()
    seen[:, 1] = np.where(base[:, 1] < 136, 136, base[:, 1])
    sets = {k: drawn_out(k)(base) for k in tall} | {"uv": seen}
    body = Piece("thread", body.tri, sets, [(float(k), k) for k in range(1, 8)] + [(8.0, 1)], [(1.0, 0, "uv")])

    # the face: how far it is turned to the right, degrees, at positions of the act
    def turned(p):
        return np.interp(p, (2, 3, 4, 5), (0, 64, 180, 360))

    # the eyes and the mouth on the head, seen from its middle: how far to the side of the widest there, and how far up from its flat side
    def of(m):
        """middle, half the width at the height of the eyes, flat side, height"""
        left, right_ = m[0], m[15]
        flat = m[18:24, 1].mean()
        return (left[0] + right_[0]) / 2, (right_[0] - left[0]) / 2 * 0.93, flat, flat - m[7, 1]

    face_at = {
        "left eye": {1: (169.5, 91), 5: (166, 174.5), 6: (169.5, 74)},
        "right eye": {1: (213.5, 91), 5: (217, 176), 6: (211, 74)},
        "mouth": {1: (192, 109), 5: (191.5, 190.5), 6: (190.5, 88.5)},
    }
    pieces = []
    for name, where in face_at.items():
        ink = {}
        for k, c in where.items():
            dark = near(DARK, (105, 200, 170), image=drawing("h4", k))
            spot = blob(dark, c)
            q = square(spot)
            ink[k] = lens(spot, 10) if "eye" in name else np.vstack([walk(spot, a, b, 2) for a, b in zip(q, np.roll(q, -1, 0))])
        flat = {k: keyed(name, {k: v}, len(v), margin=1.2, grid=60, ref=k, last=9) for k, v in ink.items()}
        shapes = {k: v.sets[k] for k, v in flat.items()}
        tri = flat[1].tri

        def on_head(k, p, turn=0.0):
            """the shape of drawing k as it lies on the head at position p, turned"""
            cx, r, foot, tall_ = of(marks[k])
            cx1, r1, foot1, tall1 = of(lie(head, p))
            a = np.arcsin(np.clip((shapes[k][:, 0] - cx) / r, -1, 1)) + np.radians(turn)
            return np.c_[cx1 + r1 * np.sin(a), foot1 - (foot - shapes[k][:, 1]) / tall_ * tall1]

        # it goes out of sight on the right ...
        away_, back = [], []
        mid_angle = np.degrees(np.arcsin((shapes[1][:, 0].mean() - of(marks[1])[0]) / of(marks[1])[1]))
        for p in np.arange(2, 3.6, 0.125):
            if turned(p) + mid_angle < 80:
                away_.append(p)
        for p in np.arange(4.4, 5.001, 0.1):
            if turned(p) - 360 + mid_angle > -80:
                back.append(round(p, 3))
        sets = {("away", p): on_head(1, p, turned(p)) for p in away_} | {1: shapes[1]}
        pieces.append(Piece(f"{name}, going", tri, sets, [(p, ("away", p)) for p in away_], [(away_[0], 0, 1)], (face[0], away_[-1])))
        # ... and comes round from the left, wide awake
        sets = {("back", p): on_head(5, p, turned(p) - 360) for p in back} | {5: shapes[5], 6: shapes[6]}
        late = {("late", p): on_head(6, p) for p in (6.0, 6.5, 7.0, 7.4)}
        sets |= late
        at = [(p, ("back", p)) for p in back] + [(p, ("late", p)) for p in (6.0, 6.5, 7.0, 7.4)]
        pieces.append(Piece(f"{name}, back", tri, sets, at, [(back[0], 5, 5), (5.5, 6, 6)], (back[0], face[1])))
    return [body, head, *pieces]


# ── B, the part: a board on two hinges whose corners come up one after the other, as wood does; its knob pops out and back ──────────────
@rig("hinges, upper", "hinges, lower")
def b():
    # corners that lie flat, and those that are turned over: where the turn meets the edge before it and the one after it, clockwise
    flat = {
        1: pts(73.5, 62.5, 332.5, 62, 332.5, 321, 72.5, 321), 2: pts(68.5, 55.5, 326.5, 52, 329, 323.5, 65, 326.5), 3: pts(72.5, 56.5, 0, 0, 325, 325, 69.5, 326),
        4: pts(73.5, 56.5, 0, 0, 0, 0, 70.5, 327.5), 6: pts(73, 66, 322.5, 66, 316, 315, 71.5, 316), 7: pts(72.5, 56.5, 0, 0, 330, 323.5, 69.5, 325),
    }  # fmt: skip
    over = {
        3: {1: pts(279, 48, 323.5, 98.5)},
        4: {1: pts(303, 49.5, 318, 97), 2: pts(329, 288, 305.5, 327)},
        5: {0: pts(62.5, 72, 90, 48), 1: pts(302, 48, 316.5, 79), 2: pts(319, 303.5, 290, 332), 3: pts(84, 337, 62.5, 312)},
        7: {1: pts(292, 48, 329.5, 86)},
    }
    where = {1: pts(300, 70), 2: pts(300, 312), 0: pts(85, 65), 3: pts(82, 318)}
    # the side that hangs on the hinges: y, x
    hung = {
        1: pts(50, 72.5, 330, 72.5),
        2: pts(55, 68.5, 80, 71, 112, 73, 143, 73.5, 187, 74, 232, 73, 263, 71.5, 295, 68, 326, 64.5),
        3: pts(56, 72.5, 112, 74.5, 187, 74.5, 263, 73.5, 326, 69),
        4: pts(56, 73.5, 112, 75.5, 187, 76, 263, 74.5, 326, 70),
        5: pts(72, 62.5, 80, 68, 112, 76, 143, 81, 187, 87.5, 232, 83, 263, 76, 295, 68, 312, 62.5),
        6: pts(66, 73, 80, 68, 112, 60, 143, 55.5, 187, 52.5, 232, 55, 263, 59.5, 295, 65, 316, 71.5),
        7: pts(56, 72.5, 112, 74.5, 187, 74.5, 263, 73.5, 326, 69),
    }
    knob = {1: pts(302, 137), 2: pts(293, 137), 3: pts(292.5, 136.5), 4: pts(282, 139), 5: pts(315, 142), 6: pts(296.5, 137), 7: pts(296.5, 137)}
    # beside the hinges and in the heart of it the board does not move
    fixed = pts(97, 80, 97, 112, 97, 146, 97, 228, 97, 263, 97, 298, 140, 115, 215, 115, 140, 190, 215, 190, 140, 262, 215, 262)
    brown, cream, sand, tan = (165, 76, 44), (242, 206, 140), (232, 186, 116), (204, 156, 78)
    sides = (19, 19, 28, 21)  # how wide its light border is: top, right, bottom, left
    marks, turned, discs, rolled = {}, {}, {}, {}
    for k in range(1, 8):
        im = drawing("b", k)
        side = hung[k][:, ::-1]
        mask = im[..., 3] * region(np.array([(side[0, 0], 0), *side, (side[-1, 0], SIZE), (SIZE, SIZE), (SIZE, 0)])[::-1])
        if k == 5:
            # the knob has left the board: it and its stem are not part of it
            mask = mask * region(pts(0, 0, SIZE, 0, SIZE, 84, 302.5, 84.5, 295, 97, 282.5, 119.5, 275, 142, 271, 167, 270.5, 192, SIZE, 192, SIZE, SIZE, 0, SIZE))
        line = outlines(mask)[0]
        on_left = lambda y: (float(np.interp(y, hung[k][:, 0], hung[k][:, 1])), y)
        groups = []
        for c in range(4):
            if c in over.get(k, {}):
                p, q = over[k][c]
                g = walk(line, p, q, 6, end=True)
                rolled[k, c] = g.copy()
                # what is under the turned corner ends a little inside it
                g[1:6] = outward(g, -3)[1:6]
                if c in (0, 3):
                    g[0 if c == 0 else 6] = on_left(80 if c == 0 else 298)
            else:
                c0 = line[np.argmin(np.sum((line - flat[k][c]) ** 2, 1))]
                before = [on_left(80), c0 - (40, 0), c0 - (0, 40), c0 + (40, 0)][c]
                after = [c0 + (40, 0), c0 + (0, 40), c0 - (40, 0), on_left(298)][c]
                g = np.r_[walk(line, before, c0, 3), walk(line, c0, after, 3, end=True)]
                rolled[k, c] = g.copy()
            groups.append(g)
        tl, tr, br, bl = groups
        # the right side has a corner of the net where the knob's own picture begins and ends, see below
        down = np.array([line[np.argmin(np.where(line[:, 0] > 230, np.abs(line[:, 1] - y), 999))] for y in (112, 137, 162)]) if k in (1, 8) else None
        right = walk(line, tr[-1], br[0], 9, end=True)[1:-1]
        if k == 1:
            right = np.r_[down, steps([down[-1], br[0]], 6)[1:]]
        top, bottom = walk(line, tl[-1], tr[0], 9)[1:], walk(line, br[-1], bl[0], 9)[1:]
        left = np.array([on_left(y) for y in (280, 263, 246, 228, 208, 187, 167, 146, 129, 112, 94)])
        edge = np.vstack([tl, top, tr, right, br, bottom, bl, left])
        inward = outward(edge, -1) - edge
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        i = np.cumsum([0, 7, len(top), 7, len(right), 7, len(bottom), 7, len(left)])
        border = np.vstack([edge[i[s] : i[s + 1]] + inward[i[s] : i[s + 1]] * w for s, w in zip((1, 3, 5), sides)] + [edge[i[7] + 4 : i[7] + 7] + inward[i[7] + 4 : i[7] + 7] * sides[3]])
        marks[k] = np.vstack([edge, border, fixed])
        n = len(edge)

        # the corners that are turned over
        brown_ = im[..., 3] * near(brown, cream, sand, tan, image=im)
        for c in over.get(k, {}):
            p, q = over[k][c]
            spot = blob(brown_ * region(where[c][0] + pts(-60, -60, 60, -60, 60, 60, -60, 60)), where[c][0])
            turned[k, c] = np.r_[walk(spot, p, q, 6, end=True), walk(spot, q, p, 6)[1:]]
        disc = near((160, 74, 42), cream, sand, image=im) * im[..., 3]
        discs[k] = ring(blob(np.maximum(disc, near((112, 38, 22), cream, sand, image=im)) * region(knob[k][0] + pts(-26, -26, 26, -26, 26, 26, -26, 26)), knob[k][0]), 12)
    board = keyed("board", marks, n, grid=36, margin=2, swaps={k: None for k in range(2, 9)})

    # The knob and the hinges are pieces of their own, so the board needs a picture without them: a stretch of the same border from further along
    # it is laid over each
    lie_ = board.sets[1]
    seen, mids = lie_.copy(), lie_[board.tri].mean(1)
    twice_ = []
    for x0, x1, y0, y1, by in ((284, SIZE, 111, 163, 62), (0, 98, 79, 147, 72), (0, 98, 227, 299, -78)):
        over_it = inside(pts(x0, y0, x1, y0, x1, y1, x0, y1), mids)
        twice = np.unique(board.tri[over_it])
        new = {int(v): len(seen) + i for i, v in enumerate(twice)}
        board.tri[over_it] = np.vectorize(new.get)(board.tri[over_it])
        seen = np.r_[seen, lie_[twice] + (0, by)]
        twice_ += twice.tolist()
    board.sets = {k: np.r_[v, v[twice_]] for k, v in board.sets.items()}
    board.sets["uv"] = seen
    board.skins = [(1.0, 0, "uv")]

    # A corner rolls in from its own edge: it starts as nothing along that edge, which is the board's at any moment
    flaps = []
    for c, name, keys in ((0, "corner, top left", (4, 5, 6)), (1, "corner, top right", (2, 3, 4, 5, 6, 7, 8)), (2, "corner, bottom right", (3, 4, 5, 6)), (3, "corner, bottom left", (4, 5, 6))):
        has = [k for k in keys if (k, c) in turned]
        sets = {}
        for k in keys:
            if k in has:
                sets[k] = outward(turned[k, c], 1.0)
            else:
                g = rolled[1 if k == 8 else k, c]
                sets[k] = np.r_[g, outward(g, -1.2)[5:0:-1]]
        skins = [(float(keys[0]) if i == 0 else (has[i - 1] + k) / 2, k, k) for i, k in enumerate(has)]
        # a strip from the edge it hangs on to its fold, each stretch halved the way that stays flat at all times
        across = [(0, 1, 11), (5, 6, 7)]
        for i in range(1, 5):
            ways = [((i, i + 1, 11 - i), (i, 11 - i, 12 - i)), ((i, i + 1, 12 - i), (i + 1, 11 - i, 12 - i))]
            across += max(ways, key=lambda way: min(areas(v, np.array(way)).min() for v in sets.values()))
        flaps.append(Piece(name, across, sets, [(float(k), k) for k in keys], skins, (keys[0] + 0.03, keys[-1] - 0.03)))

    discs[8] = discs[1]
    round_ = {k: np.r_[outward(v, 1), [v.mean(0)]] for k, v in discs.items()}
    # as soon as it can look out past the board it is the one of drawing 5: there is nothing behind that one, the others have a rim of the board on them
    ball = Piece("knob", mesh(round_[5], np.arange(12)), round_, [(float(k), k) for k in range(1, 9)], [(1.0, 0, 1), (1.5, 2, 2), (2.5, 5, 5), (7.5, 0, 1)])
    stem = pts(262, 146, 297, 137, 300, 148.5, 267, 160)
    small = (stem - stem.mean(0)) * 0.3
    pin = Piece("stem", [(0, 1, 3), (1, 2, 3)], {4: small + knob[4], 5: stem, 6: small + knob[6]}, [(4.0, 4), (5.0, 5), (6.0, 6)], [(4.0, 5, 5)], (4.05, 5.95))
    im = drawing("b", 1)
    red = np.maximum(near((235, 88, 62), cream, sand, image=im), near((190, 42, 32), cream, sand, image=im)) * im[..., 3]
    hinges = []
    for name, y in (("upper", 112), ("lower", 263)):
        shape = blob(red * region(pts(40, y - 40, 106, y - 40, 106, y + 40, 40, y + 40)), (80, y))
        hinges.append(still(f"hinges, {name}", steps(np.r_[shape, shape[:1]], 34), margin=0.4))
    return [board, *flaps, pin, ball, *hinges]


# ── S, the manual: the star and the ribbon stand still, the book on it opens by itself ──────────────────────────────────────────────────
@rig("star", "star, behind the book", "star, behind its foot", "ribbon")
def s():
    deep = 262  # the book goes on behind the ribbon down to here; what looks out under the ribbon is pieces of its own
    shut = 5.45  # on its way back the cover stands on edge here

    def down(a, b, y=deep):
        """where the line from a through b is at y"""
        a, b = np.array(a, float), np.array(b, float)
        return a + (b - a) * (y - a[1]) / (b[1] - a[1])

    def at_height(line, ys):
        line = np.array(line, float)
        return np.stack([np.interp(ys, line[:, 1], line[:, 0]), ys], 1)

    pic = drawing("s", 1)
    pieces = [still("star", pts(40, 40, 344, 40, 344, 344, 40, 344))]
    # the drawing of the star has the book on it. Where that was, it is as green as beside it
    behind = pts(105, 99, 107, 95.5, 116, 95.5, 180, 88, 249, 80.8, 252.3, 82.2, 257, 110, 272, 256, 119, 256)
    foot = pts(122.5, 290, 272, 290, 268, 307, 137, 312, 122.5, 312)

    def plain(polygon, box):
        lo, hi = polygon.min(0), polygon.max(0)
        return box[0] + (polygon - lo) / (hi - lo) * (np.array(box[1], float) - box[0])

    pieces += [still("star, behind the book", behind, uv=plain(behind, ((272, 150), (288, 168)))), still("star, behind its foot", foot, uv=plain(foot, ((218, 317), (230, 322))))]

    # its spine: top left, top right, and where it is at the ribbon's upper edge
    told = {
        1: pts(107, 98.4, 117, 98.2, 130.6, 249, 120.6, 249), 2: pts(104, 110.4, 115.2, 110.2, 141.9, 249, 130.3, 249), 3: pts(107, 107, 118.6, 107, 132, 249, 120.9, 249),
        4: pts(103.2, 71, 117.2, 71.5, 121, 249, 106.8, 249), 5: pts(187, 116, 198, 116, 198, 249, 187, 249), shut: pts(143, 74, 153, 74, 158, 249, 146, 249),
        6: pts(111, 106, 121.8, 106, 132.6, 249, 121.6, 249), 7: pts(107, 99.4, 117.8, 99.2, 131, 249, 120.6, 249),
    }  # fmt: skip
    keys = [1, 2, 3, 4, 5, shut, 6, 7, 8]
    spine = {}
    for k, (tl, tr, br, bl) in told.items():
        a, b = (tr - tl), 1.0
        spine[k] = outward(np.array([tl + (0.4, 3), tl + (2.2, 0), tr - (2.2, 0), tr + (0, 2.6), *(tr + (br - tr) * f for f in (0.35, 0.7)), down(tr, br), down(tl, bl), *(tl + (bl - tl) * f for f in (0.7, 0.35))]), 0.4)
    spine[8] = spine[1]
    pieces.append(Piece("spine", mesh(spine[1], np.arange(10)), spine, [(float(k), k) for k in keys], [(1.0, 0, 1)]))

    # its pages: seven points along the top, then down the right side
    ys = (130, 180, 222, deep)
    top = {
        1: pts(117.3, 99.5, 140, 96.8, 162, 94.2, 184, 91.5, 206, 88.9, 230, 86, 250.5, 83.6), 2: pts(115, 110.5, 137, 105.5, 160, 100.3, 182, 95.3, 205, 90, 228, 84.9, 249.5, 80),
        3: pts(118.6, 112, 140, 104.5, 165, 96.5, 190, 94.5, 214, 92.9, 240, 91.4, 262.8, 90.2), 4: pts(119, 100.7, 143, 98.6, 167, 96.6, 191, 95, 215, 93.4, 240, 91.9, 263.5, 90.7),
        5: pts(192, 110.5, 215, 106, 240, 100.4, 270, 97.4, 300, 96, 316, 96.2, 330, 97.5), 6: pts(122.6, 106, 136, 100.5, 152, 97.8, 175, 95.5, 198.5, 93.8, 240, 91.4, 263.3, 90.2),
        7: pts(118.2, 101, 139, 97.8, 161, 94.6, 183, 91.5, 205, 88.4, 226, 85.4, 246.6, 82.4),
    }  # fmt: skip
    side = {
        1: pts(250.5, 83.6, 268.7, 249, 270.1, 262), 2: pts(249.5, 80, 281.7, 249, 284.2, 262), 3: pts(262.8, 90.2, 272, 249, 272.8, 262), 4: pts(263.5, 90.7, 271.7, 249, 272.4, 262),
        5: pts(330, 97.5, 327, 130, 322, 180, 317.2, 230, 315, 257), 6: pts(263.3, 90.2, 271.7, 249, 272.4, 262), 7: pts(246.6, 82.4, 270, 249, 272, 262),
    }  # fmt: skip
    left = {1: (132, deep), 2: (145, deep), 3: (133.6, deep), 4: (122, deep), 5: (192, deep), 6: (133.6, deep), 7: (132.4, deep)}
    pages = {k: np.r_[top[k], at_height(side[k], ys), [left[k]]] for k in top}
    pages[8] = pages[1]
    pages[shut] = (pages[5] + pages[6]) / 2 - (2, 0)
    net = mesh(pages[4], np.arange(12))
    # the back of the cover looks out around them only when it lies open
    back = {k: pages[k] + np.r_[[(1, 3)] * 6, [(-3, 3)], [(-3, 0)] * 4, [(1, 0)]] for k in (4, 6)}
    back[5] = np.r_[pts(192, 110.5, 215, 104.6, 240, 97.4, 270, 92.8, 302, 90.9, 330, 91, 337.4, 98), at_height(pts(337.4, 98, 334.6, 130, 330.6, 170, 325, 215, 321.5, 255, 321, 262), ys), [(192, deep)]]
    back[shut] = (back[5] + back[6]) / 2 - (2, 0)
    # the fifth drawing without its ribbon: the last stretch above it goes on down
    def above(v):
        v = v.copy()
        low = v[:, 1] > 246
        v[low, 1] = 246
        return v

    back["above"], pages["above"] = above(back[5]), above(pages[5])
    pieces.append(Piece("cover, back", net, back, [(4.0, 4), (5.0, 5), (shut, shut), (6.0, 6)], [(4.0, 5, "above")], (4.03, 5.97)))
    # under the cover they are not in the first picture: as soon as it moves it is the fourth
    pieces.append(Piece("pages", net, pages, [(float(k), k) for k in keys], [(1.0, 0, 1), (2.0, 4, 4), (4.5, 5, "above"), (5.5, 4, 4), (7.6, 0, 1)]))

    # the inside of the cover with the first page on it, from on edge to flat on the left and up again
    ys = (130, 180, 222, 258)
    flat = np.r_[pts(192, 110.5), at_height(pts(192, 110, 192, 262), ys), at_height(pts(47, 98, 50.5, 130, 55, 170, 59.5, 215, 62.4, 255, 62.8, 262), ys)[::-1], pts(47, 98, 53, 91.5, 82, 91, 112, 93.6, 142, 98.4, 169, 104.6)]
    n = len(flat)

    def on_edge(hinge, outer):
        """hinge and outer edge of it, as lines: top, bottom"""
        (h0, h1), (o0, o1) = np.array(hinge, float), np.array(outer, float)
        r = []
        for x, y in flat:
            f = (192 - x) / (192 - np.interp(y, (98, 262), (47, 62.8)))
            f = min(f, 1)
            t0 = 110.5 + (92 - 110.5) * f
            g = np.clip((y - t0) / (262 - t0), 0, 1)
            r.append((h0 + (h1 - h0) * g) * (1 - f) + (o0 + (o1 - o0) * g) * f)
        return np.array(r)

    inside_ = {
        4: on_edge(pts(119, 100, 122, deep), pts(117.5, 71, 120.8, deep)),
        5: flat,
        shut: on_edge(pts(152.5, 104, 156, deep), pts(148.5, 68, 152.5, deep)),
    }
    pieces.append(Piece("cover, inside", mesh(np.r_[flat, pts(120, 150, 120, 210)], np.arange(n)), {k: np.r_[v, [(v[[2, 7]].mean(0)), v[[3, 6]].mean(0)]] for k, v in {**inside_, "above": above(flat)}.items()}, [(4.0, 4), (5.0, 5), (shut, shut)], [(4.0, 5, "above")], (4.03, shut)))

    # a page that comes after the cover; it is the last to lie down
    leaf = {
        shut: pts(152, 103, 155, 68, 155.4, 90, 156, 130, 157, deep, 156, deep),
        6: pts(122.6, 106.6, 196.8, 64.6, 197.5, 90, 198, 130, 198.5, deep, 133.6, deep),
        7: pts(118.2, 101, 246.8, 81.8, 289.7, 116.8, 261, 150.4, 270.5, deep, 132.4, deep),
        8: pts(118, 103, 247.5, 89, 250.5, 115, 253.5, 145, 264, deep, 132, deep),
    }  # fmt: skip
    fan = [(0, 1, 2), (0, 2, 3), (0, 3, 5), (3, 4, 5)]
    # its steps are printed on it further down: this is the bare strip along its upper edge
    white = {**leaf, "white": plain(leaf[7], ((132, 104), (254, 109)))}
    pieces.append(Piece("page", fan, white, [(float(k), k) for k in (shut, 6, 7, 8)], [(shut, 4, "white")], (shut, 7.95)))

    # the cover: its corners, then the cupboard on it: the ends of its top, its body, its feet
    quad = {
        1: (117, 101.8, 249, 87, 265, 249, 130.6, 249), 2: (115, 113, 247, 84, 278.4, 249, 141.9, 249), 3: (118.6, 110.2, 229, 70.8, 234.3, 249, 132, 249),
        6: (122, 109.4, 198, 66, 198.7, 249, 132.6, 249), 7: (118, 103, 246, 85.6, 265.6, 249, 131, 249),
    }  # fmt: skip
    cupboard = {
        1: pts(128.5, 130.5, 242, 118.5, 242.5, 128.5, 130.5, 140, 138, 199.5, 245.5, 187.5, 146, 217, 241.5, 209.5), 2: pts(130.5, 139, 243, 116, 244.5, 125.5, 133.5, 148.5, 145.5, 205, 252.5, 186, 155, 221, 251, 207.5),
        3: pts(128, 138.5, 221, 113, 221.5, 122.5, 130, 148.5, 136.5, 208.5, 220.5, 193.5, 143, 225.5, 217, 215.5), 6: pts(130.5, 143, 192.5, 112, 192.5, 124.5, 131.5, 152.5, 137, 212, 190.5, 194.5, 141, 229.5, 188, 217.5),
        7: pts(130, 131, 239.5, 117.5, 240.5, 126.5, 132, 140.5, 140, 196.5, 245.5, 187, 148, 214, 241.5, 207),
    }  # fmt: skip

    # it is flat, so what is on it is seen as a flat thing is: one projection a drawing, by its corners and by the cupboard
    corners = {k: np.array([q[:2], q[2:4], down(q[2:4], q[4:6]), down(q[:2], q[6:])]) for k, q in quad.items()}

    def seen_as(k, q):
        if k == 1:
            return q
        src, dst = np.r_[corners[1], cupboard[1]], np.r_[corners[k], cupboard[k]]
        weigh = np.r_[np.full(4, 6.0), np.ones(8)]
        rows = []
        for (x, y), (u, v), w in zip(src / 100, dst / 100, weigh):
            rows += [np.array([x, y, 1, 0, 0, 0, -u * x, -u * y, -u]) * w, np.array([0, 0, 0, x, y, 1, -v * x, -v * y, -v]) * w]
        h = np.linalg.svd(np.array(rows))[2][-1].reshape(3, 3)
        p = np.c_[q / 100, np.ones(len(q))] @ h.T
        return p[:, :2] / p[:, 2:] * 100

    tl, tr, br, bl = corners[1]
    grid = lambda u, v: (tl + (tr - tl) * u) * (1 - v) + (bl + (br - bl) * u) * v
    us, vs = np.linspace(0, 1, 7), np.linspace(0, 1, 7)
    flat_uv = [(u, 0) for u in us] + [(1, v) for v in vs[1:]] + [(u, 1) for u in us[::-1][1:]] + [(0, v) for v in vs[::-1][1:-1]]
    rim_ = len(flat_uv)
    flat_uv += [(u, v) for v in vs[1:-1] for u in us[1:-1]]
    lies = np.array([grid(u, v) for u, v in flat_uv])
    front = {k: seen_as(k, lies) for k in quad}
    front[8] = front[1]

    def edgewise(hinge, outer):
        return np.array([(hinge[0] + (hinge[1] - hinge[0]) * v) * (1 - u) + (outer[0] + (outer[1] - outer[0]) * v) * u for u, v in flat_uv])

    front["up"] = edgewise(pts(117.2, 100, 121, deep), pts(119.4, 71, 123.4, deep))
    front[shut] = edgewise(pts(152.5, 104, 156, deep), pts(155, 68, 158.6, deep))
    front = {k: np.r_[outward(v[:rim_], 0.5), v[rim_:]] for k, v in front.items()}
    net = mesh(lies, np.arange(rim_))
    pieces.append(Piece("cover", net, front, [(1.0, 1), (2.0, 2), (3.0, 3), (4.0, "up")], [(1.0, 0, 1)], (1, 4.0)))
    pieces.append(Piece("cover, back again", net, front, [(shut, shut), (6.0, 6), (7.0, 7), (8.0, 8)], [(shut, 0, 8)], (shut, 9)))

    # what looks out under the ribbon: the foot of the spine, the cover's edge, the pages' edge
    band = {
        1: pts(135, 306.3, 265.3, 299.3, 265.3, 304.5, 135, 308.7), 2: pts(151.4, 304.3, 236, 296, 236, 298.6, 151.4, 307), 3: pts(135.7, 303.6, 266.6, 296, 266.6, 301.8, 135.7, 306.7),
        4: pts(123, 292, 267.4, 292, 267.4, 302, 123, 306.5), 5: pts(123, 285, 267.4, 285, 267.4, 293, 123, 293), 6: pts(135.7, 303.8, 266.6, 296, 266.6, 301.7, 135.7, 306.8), 7: pts(135.7, 303.9, 266.6, 298, 266.6, 301.7, 135.7, 306.8),
    }  # fmt: skip
    band[8] = band[1]
    whole = [float(k) for k in range(1, 9)]
    two = [(0, 1, 2), (0, 2, 3)]
    edge = {k: np.array([(b[0, 0], min(289, b[1, 1] - 2)), (b[1, 0] + 2, min(289, b[1, 1] - 2)), b[1] + (2, 0.6), b[0] + (0, 0.6)]) for k, b in band.items()}
    pieces.append(Piece("cover, its foot", two, edge, [(k, int(k)) for k in whole], [(1.0, 0, 1)]))
    strip = {k: outward(b, 0.4) for k, b in band.items()}
    strip["white"] = pts(150, 103, 250, 103, 250, 108, 150, 108)
    pieces.append(Piece("pages, their foot", two, strip, [(k, int(k)) for k in whole], [(1.0, 0, 1), (2.6, 4, "white"), (6.6, 0, 1)]))
    stub = {1: (125, 135, 309.4), 2: (139.3, 151.2, 307.9), 3: (125, 135.6, 307), 4: (112, 123, 296), 5: (112, 123, 293), 6: (125, 135.6, 307), 7: (125, 135.6, 307)}
    stub[8] = stub[1]
    stub = {k: outward(np.array([(a - 0.6, 290), (b - 0.6, 290), (b, y - 1), (b - 1.5, y), (a + 1.5, y), (a, y - 1.5)]), 0.3) for k, (a, b, y) in stub.items()}
    pieces.append(Piece("spine, its foot", mesh(stub[1], np.arange(6)), stub, [(k, int(k)) for k in whole], [(1.0, 0, 1)]))

    red = near((197, 51, 37), (184, 208, 145), (149, 176, 104), (250, 243, 228), image=pic)
    dark = near((150, 36, 24), (184, 208, 145), (149, 176, 104), (250, 243, 228), (142, 173, 100), image=pic)
    line = blob(np.maximum(red, dark) * pic[..., 3] * region(pts(40, 246, 344, 246, 344, 312, 40, 312)), (192, 252))
    pieces.append(still("ribbon", steps(np.r_[line, line[:1]], 90)))
    return pieces


# ── J, the bag of screws: it is pressed down, swells, is poked from inside and then bursts (that is a picture of its own) ───────────────
@rig("label")
def j():
    blue, light, slot = (150, 188, 205), (190, 215, 224), (45, 22, 26)
    paper, shade, rim_, hollow = (247, 150, 134), (212, 112, 96), (254, 200, 176), (188, 80, 74)
    told = {
        1: dict(rim=pts(100, 138, 115.5, 146, 129.3, 150.7, 137.6, 148, 152.8, 159, 161, 158.2, 171.5, 161.8, 183, 156.2, 197, 160.4, 216, 149.3, 239.7, 153.5, 256, 141, 272.8, 141.9, 293, 135), neck=pts(261, 173, 126, 173), foot=pts(289, 310, 297, 326, 87, 326, 96, 310)),
        2: dict(rim=pts(88.5, 153.5, 101, 157, 111.7, 159.8, 125.5, 158.2, 142, 160.4, 152, 162.5, 162.7, 164.5, 180.6, 160.4, 200, 165.9, 222, 159, 247, 161.8, 260.7, 154.9, 276, 154, 293, 154), neck=pts(289, 178, 96, 180), foot=pts(293, 305, 305, 325, 80, 325, 92, 305)),
        3: dict(rim=pts(109, 136.6, 134.8, 143.5, 144.5, 142.2, 170.7, 151.8, 180.4, 150.4, 198.3, 158.7, 219, 146.9, 238.3, 153.2, 257.6, 138, 289, 137), neck=pts(267, 173, 123, 160), foot=pts(288, 308, 302, 325, 98, 325, 112, 310)),
        4: dict(rim=pts(90, 144.4, 117.2, 149, 144.8, 154.6, 164, 161.5, 175, 158.7, 192.2, 166.2, 206.9, 156.5, 216.5, 158.7, 235.8, 146.3, 267, 135.5), neck=pts(257, 158, 112, 175), foot=pts(276, 312, 287, 325, 87, 325, 95, 310)),
        5: dict(rim=pts(80.5, 123.4, 105.9, 128, 130.7, 130.8, 144.5, 130, 165.2, 137.7, 177.6, 134.4, 197, 133.6, 224.5, 135, 246.6, 129.5, 279.7, 125.3, 304.5, 123), neck=pts(273, 149, 103, 150), foot=pts(290, 308, 320, 328, 62, 328, 87, 308)),
        6: dict(rim=pts(125.5, 111, 139.3, 119.8, 158.6, 126.7, 169.6, 137.2, 186, 136.4, 204, 149.3, 223.4, 145.5, 244, 151, 263.4, 144.6, 288, 148.8, 299.5, 148.5), neck=pts(271, 174, 131, 130), foot=pts(286, 309.5, 291, 325.5, 92, 325.5, 98, 311)),
        7: dict(rim=pts(104.5, 125, 119.7, 132.5, 129.3, 134.2, 139, 132.5, 152.8, 142.4, 161, 140.8, 172, 145.2, 181.8, 141.6, 195.5, 145, 216, 131.4, 237, 138.9, 253.5, 127.8, 270, 127.8, 286.5, 123.5), neck=pts(258, 157, 125.5, 158.5), foot=pts(283, 309.5, 290, 324.5, 92, 324.5, 99.5, 309.5)),
    }  # fmt: skip
    # around the label nothing moves; the label itself is a piece of its own, the bag has a hole there
    box = pts(118.5, 184.5, 265.5, 184.5, 265.5, 271.5, 118.5, 271.5)
    label = np.vstack([steps([a, b], m) for a, b, m in zip(box, np.roll(box, -1, 0), (16, 9, 16, 9))])
    disc = np.hypot(*np.mgrid[-13:14, -13:14]) <= 13
    marks, screws, mouths = {}, {}, {}
    for k, t in told.items():
        im = drawing("j", k)
        screws[k] = im[..., 3] * np.maximum(near(blue, paper, shade, rim_, hollow, image=im), np.maximum(near(light, paper, rim_, hollow, (255, 248, 235), image=im), near(slot, hollow, shade, blue, image=im)))
        bag = im[..., 3] * np.maximum(near(paper, blue, light, hollow, slot, image=im), np.maximum(near(rim_, blue, light, hollow, slot, image=im), near(shade, blue, light, hollow, slot, image=im)))
        edge = steps(t["rim"], 13, end=True) if len(t["rim"]) != 14 else t["rim"].copy()
        if k in (1, 2, 7):
            line = outlines(np.where(bag > 0.5, bag, 0))[0]
            for i in range(1, 13):
                d = np.linalg.norm(line - edge[i], axis=1)
                if d.min() < 4:
                    edge[i] = line[d.argmin()]
        mouths[k] = edge
        # the body without what pokes through it: the outline runs on across those
        body = (im[..., 3] > 0.5) & (screws[k] < 0.5) & (region(np.r_[edge, pts(SIZE, edge[-1, 1], SIZE, SIZE, 0, SIZE, 0, edge[0, 1])]) > 0.5)
        poked = {3: [pts(30, 200, 90, 200, 90, 250, 30, 250)], 4: [pts(288, 187, 350, 187, 350, 280, 288, 280)], 5: [pts(30, 185, 90, 185, 90, 222, 30, 222), pts(292, 184, 350, 184, 350, 280, 292, 280)]}
        if k in poked:
            whole = ndimage.binary_closing(np.pad(ndimage.binary_opening(body, iterations=2), 20), disc)[20:-20, 20:-20]
            body = np.where(region(poked[k]) > 0.5, whole, body)
        line = outlines(ndimage.gaussian_filter(body.astype(float), 0.7))[0]
        (nr, nl), (r1, r2, l2, l1) = t["neck"], t["foot"]
        marks[k] = np.vstack([edge, walk(line, edge[-1], nr, 4)[1:], walk(line, nr, r1, 13), walk(line, r1, r2, 2), walk(line, r2, l2, 10), walk(line, l2, l1, 2), walk(line, l1, nl, 13), walk(line, nl, edge[0], 4), label])
    n = len(marks[1]) - len(label)
    sizes = {k: float(k) for k in marks}
    # the hollow behind the screws
    hole = {}
    for k, e in mouths.items():
        a, b = e[0], e[-1]
        back = [a + (b - a) * f + (0, -2.5 * np.sin(np.pi * f)) for f in np.linspace(0.015, 0.985, 7)]
        hole[k] = np.array([*back, *(e[i] + (0, 5) for i in (12, 9, 6, 3, 1))])
    dark = np.zeros((SIZE, SIZE))
    im = drawing("j", 3)
    dark = im[..., 3] * near(hollow, paper, shade, blue, slot, image=im) * region(pts(150, 128, 260, 128, 260, 155, 150, 155))
    y, x = np.unravel_index(ndimage.uniform_filter(dark, 7).argmax(), dark.shape)
    hole["flat"] = pts(x - 2, y - 2) + (hole[3] - hole[3].min(0)) / np.ptp(hole[3], axis=0) * 5
    pieces = [Piece("hollow", mesh(hole[1], np.arange(12)), hole, [(sizes[k], k) for k in marks], [(1.0, 3, "flat")])]

    # A screw does not bend. Where its head (or its point) is in each drawing, where its middle goes into the bag, how large it is
    way = {
        "point, right": ({1: (296.5, 70, 250, 140), 2: (276.4, 109, 260.7, 152), 3: (287, 90.6, 257.6, 134), 4: (222, 84.8, 241.4, 138), 5: (332, 70.5, 260.4, 125.3), 6: (309.8, 107.4, 271.7, 139), 7: (282, 73, 252, 123.7)}, None, 5),
        "point, middle": ({1: (251, 95, 228, 150), 2: (242, 121, 234.5, 157), 3: (241.4, 98.8, 220.4, 145), 4: (192.8, 93, 215, 152), 5: (248, 53, 215, 129.5), 6: (268.4, 108, 227.6, 140.5), 7: (245.2, 88.4, 223, 134.7)}, None, 5),
        "point, small": ({1: (165.5, 87, 171, 155), 2: (167, 118, 171, 162), 3: (171, 172, 174, 220), 4: (171, 182, 174, 230), 5: (171, 172, 174, 220), 6: (172, 158, 174, 206), 7: (163, 82, 169, 138)}, None, 1),
        "head, left": ({1: (115, 95, 140, 152), 2: (130, 130, 138, 158), 3: (112, 85, 155, 148), 4: (97, 105, 154.4, 151.8), 5: (87, 86, 132, 126.7), 6: (168.5, 82, 175, 129.5), 7: (125, 85, 143, 134.7)}, (44.9, 42, 44.2, 42, 38.5, 38.5, 38.5), 3),
        "head, middle": ({1: (204, 83, 199, 158), 2: (200.5, 118, 201, 160), 3: (181, 71, 185, 152), 4: (158, 92, 187.5, 155), 5: (164, 67, 176, 129.5), 6: (233.5, 89, 197, 139), 7: (197.5, 76, 195.5, 139)}, (43.5, 40, 43.5, 41.4, 39.5, 39.5, 38.5), 3),
    }  # fmt: skip
    # which part of the drawing it is, where another one stands close to it
    only = {
        (1, "point, right"): pts(243, 60, 310, 60, 310, 160, 239, 160, 239, 141, 248, 126), (1, "point, middle"): pts(256, 88, 253, 118, 246, 130, 241, 160, 211, 160, 211, 138, 222, 118, 226, 104),
        (1, "point, small"): pts(151, 80, 177, 80, 182, 118, 184, 134, 184, 165, 155, 165, 153, 145, 151, 125), (1, "head, left"): pts(80, 65, 147, 65, 147, 104, 151, 128, 153.5, 140, 156, 165, 110, 165, 80, 130),
        (1, "head, middle"): pts(172, 50, 240, 50, 240, 96, 226, 103, 221, 120, 214, 137, 212, 165, 183, 165, 183, 122, 177, 98),
        (3, "head, left"): pts(70, 50, 146.5, 50, 146.5, 92, 154, 112, 165, 130, 171, 150, 171, 165, 110, 165, 70, 125), (3, "head, middle"): pts(147.5, 40, 220, 40, 220, 100, 203, 120, 200.5, 165, 171, 165, 170, 140, 158, 100, 147.5, 90),
        (5, "point, middle"): pts(200, 45, 256, 45, 256, 100, 240, 140, 196, 140, 196, 110), (5, "point, right"): pts(250, 60, 345, 60, 345, 105, 300, 128, 245, 140, 244, 118),
    }  # fmt: skip

    def put(v, a, b, by=1.0):
        """a drawn screw from where it lies in one drawing to where it lies in another"""
        (x0, y0, x1, y1), (u0, v0, u1, v1) = a, b
        t = np.arctan2(v1 - v0, u1 - u0) - np.arctan2(y1 - y0, x1 - x0)
        return (v - (x0, y0)) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) * by + (u0, v0)

    for name, (lies, wide, tex) in way.items():
        for source, (first, last) in ({1: (1, 2.0), tex: (2.0, 9)} if tex != 1 else {1: (1, 9)}).items():
            spot = blob(screws[source] * region(only[source, name]) * (region(np.r_[mouths[source], pts(SIZE, 60, SIZE, 0, 0, 0, 0, 60)]) > 0.5), lies[source][:2] if wide else np.array(lies[source][:2]) * 0.8 + np.array(lies[source][2:]) * 0.2)
            shape = measure.approximate_polygon(np.r_[spot, spot[:1]], 0.7)[:-1]
            axis = np.array(lies[source][2:], float) - lies[source][:2]
            axis /= np.linalg.norm(axis)
            # it goes on below where the drawing's bag begins: that stretch again, mirrored
            along, m = (shape - lies[source][:2]) @ axis, len(shape)
            low = along > along.max() - 13
            tri = mesh(outward(shape, 0.4), np.arange(m))
            across = (shape - lies[source][:2]) @ np.array([-axis[1], axis[0]])
            ends = [int(np.nonzero(low)[0][np.argmin(across[low])]), int(np.nonzero(low)[0][np.argmax(across[low])])]
            level = along[ends].min() - 3
            q = [shape[i] + axis * (level - along[i]) + np.array([-axis[1], axis[0]]) * (1.5 if across[i] < 0 else -1.5) for i in ends]
            tail = np.array([q[0], q[1], q[1] + axis * 34, q[0] + axis * 34])
            seen = np.r_[outward(shape, 0.4), q, [q[1] - axis * 34, q[0] - axis * 34]]
            base = np.r_[outward(shape, 0.4), tail]
            tri = np.r_[[(m, m + 1, m + 2), (m, m + 2, m + 3)], tri]
            tri = np.array([t if areas(base, np.array([t]))[0] > 0 else t[::-1] for t in tri])
            size = lambda k: wide[k - 1] / wide[source - 1] if wide else 1.0
            sets = {k: put(base, lies[source], lies[k], size(k)) for k in lies}
            sets["seen"] = seen
            pieces.append(Piece(f"screw, {name}" + ("" if first > 1 or tex == 1 else ", at rest"), tri, sets, [(sizes[k], k) for k in lies], [(float(first), TEX.get(source, source), "seen")], (first, last)))

    # at the neck the seventh drawing is cut a little inside its outline: there it is spread the furthest
    tight = marks[7].copy()
    waist = [*range(15, 21), *range(n - 9, n - 2)]
    tight[waist] = (outward(marks[7][:n], -2.5))[waist]
    pieces.append(keyed("bag", marks, n, net=(marks[2] + marks[7]) / 2, uv={7: tight}, hidden=range(14), holes=[np.arange(n, n + len(label))], grid=30, last=7, swaps={2: 1.5, 3: None, 4: None, 5: None, 6: None, 7: 2.5}))
    pieces.append(still("label", outward(label, 1)))

    # what pokes through: its point and the middle of its foot, or the spot in the side that it comes out of and goes back into
    pokes = {
        "poke, left": (3, {2: (106, 224), 3: (36, 220, 71, 224), 4: (113, 224)}), "poke, left again": (5, {4: (113, 205), 5: (42, 190, 74, 198), 6: (54, 212)}),
        "poke, right": (4, {3: (298, 205), 4: (324, 191, 290, 200), 5: (334, 178, 298, 190), 6: (291, 205)}), "poke, right below": (4, {3: (299, 255), 4: (338, 260, 301, 257), 5: (342, 262, 305, 257), 6: (289, 258)}),
    }  # fmt: skip
    for name, (source, lies) in pokes.items():
        x0, y0, x1, y1 = lies[source]
        spot = blob(screws[source] * region(pts(min(x0, x1) - 6, y0 - 22, max(x0, x1) + 8, y0 - 22, max(x0, x1) + 8, y0 + 24, min(x0, x1) - 6, y0 + 24)), ((x0 + x1) / 2, (y0 + y1) / 2))
        shape = outward(measure.approximate_polygon(np.r_[spot, spot[:1]], 0.6)[:-1], 0.4)
        sets = {k: put(shape, lies[source], v) if len(v) == 4 else np.array(v, float) + (shape - (x1, y1)) * 0.06 for k, v in lies.items()}
        keys = sorted(lies)
        pieces.append(Piece(name, mesh(shape, np.arange(len(shape))), sets, [(sizes[k], k) for k in keys], [(float(keys[0]), source, source)], (keys[0] + 0.04, keys[-1] - 0.04)))
    return pieces


def main():
    out = APP / "design/acts/rigs.json"
    was = json.loads(out.read_text()) if out.exists() else {"symbols": {}, "art": {}}
    names = sys.argv[1:] or list(RIGS)
    for name in names:
        make, still_pieces = RIGS[name]
        pieces = make()
        sound(name, pieces)
        was["symbols"][name] = {"still": still_pieces, "parts": [p.json(pieces) for p in pieces]}
        for path in [f"symbols/{name}.webp", *(f"acts/{name}_f{k}.webp" for k in range(2, 8))]:
            was["art"][path] = hashlib.sha256((ART / path).read_bytes()).hexdigest()[:16]
        print(name, ", ".join(f"{p.name} {len(next(iter(p.sets.values())))}/{len(p.tri)}" for p in pieces))
    order = [name for name in RIGS if name in was["symbols"]]
    # which state of the cutting all of them come from: told only when all of them were cut at once (flat_acts.mjs --check asks)
    here = [Path(__file__).with_name(name) for name in ("cut_acts.py", "cutlib.py")]
    by = hashlib.sha256(b"".join(f.read_bytes() for f in here)).hexdigest()[:16] if names == list(RIGS) else ""
    out.write_text(json.dumps({"size": SIZE, "rest": REST, "by": by, "symbols": {n: was["symbols"][n] for n in order}, "art": dict(sorted(was["art"].items()))}, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
