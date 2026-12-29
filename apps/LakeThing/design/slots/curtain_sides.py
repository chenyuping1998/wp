"""The three drawings of the curtain (scenes/day_curtain1-3), measured for the mesh that bends one into the next.

  python3 design/slots/curtain_sides.py            writes src/game/curtainSides.ts
  python3 design/slots/curtain_sides.py --check    the file is what these pictures give, and the change from one drawing to the next is not seen

Of each drawing: its left side, its right side and its foot, POINTS points apiece, evenly along the line, shares of the picture. The program puts the
same net into all three (components/SceneLife.svelte) and shows the drawing that is nearest, so where one takes over from the other both have one outline.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
OUT = APP / "src/game/curtainSides.ts"
POINTS = 17
#: px that the net stands outside the painted edge, so that it never cuts it
CLEAR = 3
#: how much of the outline two drawings may differ by in the moment they change places: share of the area of both, and px of the 304 px wide picture
DIFFERS, PX = 0.03, 5


def alpha(n):
    return np.asarray(Image.open(APP / f"static/assets/sprites/lake/scenes/day_curtain{n}.webp").convert("RGBA"))[..., 3].astype(float)


def along(points, count=POINTS):
    points = np.asarray(points, float)
    way = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    at = np.linspace(0, way[-1], count)
    return np.stack([np.interp(at, way, points[:, i]) for i in (0, 1)], 1)


def sides(a):
    """the outline, walked from the upper left corner round to the upper right one, cut at the two corners of the foot"""
    full = ndi.gaussian_filter(np.pad(a, 12), 1.6) > 118
    lab, n = ndi.label(full)
    full = lab == 1 + np.argmax(ndi.sum(full, lab, range(1, n + 1)))
    full = ndi.binary_dilation(full, iterations=CLEAR)
    edge = full & ~ndi.binary_erosion(full)
    # Moore walk, clockwise in the picture's own sense
    ys, xs = np.nonzero(edge)
    at = start = min(zip(ys, xs))
    ring, came = [at], (0, -1)
    around = [(0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1)]
    while True:
        i = around.index(came)
        for j in range(1, 9):
            dy, dx = around[(i + j) % 8]
            if full[at[0] + dy, at[1] + dx]:
                back = around[(i + j - 1) % 8]
                at = (at[0] + dy, at[1] + dx)
                came = (back[0] - dy, back[1] - dx)
                came = tuple(int(np.clip(v, -1, 1)) for v in came)
                break
        if at == start or len(ring) > 6000:
            break
        ring.append(at)
    ring = np.array([(x - 12, y - 12) for y, x in ring], float)
    H, W = a.shape
    ring = np.clip(ring, 0, (W, H))
    near = lambda x, y: int(np.argmin(np.hypot(ring[:, 0] - x, ring[:, 1] - y)))
    top = ring[ring[:, 1] < 0.05 * H]
    left_top, right_top = near(top[:, 0].min(), 0.03 * H), near(top[:, 0].max(), 0.03 * H)
    # the corners of the foot: as far to the lower left, and to the right (with a little of down), as the cloth goes
    low = ring[:, 1] > 0.8 * H
    foot_left = int(np.argmax(np.where(low, ring[:, 1] - 1.2 * ring[:, 0], -1e9)))
    far = ring[:, 0] + 0.35 * ring[:, 1]
    foot_right = int(np.argmax(far))

    def walk(i, j):
        """the shorter way round between two of its points"""
        n = len(ring)
        one, two = [ring[(i + k) % n] for k in range((j - i) % n + 1)], [ring[(i - k) % n] for k in range((i - j) % n + 1)]
        return np.array(one if len(one) <= len(two) else two)
    # the net begins at the picture's upper edge: the gathers are on it as well
    ring[left_top, 1] = ring[right_top, 1] = 0
    return [along(walk(left_top, foot_left)) / (W, H), along(walk(right_top, foot_right)) / (W, H), along(walk(foot_left, foot_right)) / (W, H)]


def net(left, right, foot, across=POINTS):
    """the same net as the program's: POINTS rows and columns, between its sides"""
    v = np.linspace(0, 1, len(left))[:, None, None]
    u = np.linspace(0, 1, across)[None, :, None]
    f = np.stack([np.interp(np.linspace(0, 1, across), np.linspace(0, 1, len(foot)), foot[:, i]) for i in (0, 1)], 1)[None]
    top = left[0] * (1 - u) + right[0] * u
    ruled = left[:, None] * (1 - u) + right[:, None] * u
    return ruled + v * (f - (left[-1] * (1 - u) + right[-1] * u)) + (1 - v) * (top - (left[0] * (1 - u) + right[0] * u))


def pulled(own, wanted, shape, room=10):
    """for every px of the page (`room` px more on every side) the px of the picture that is seen there when its net is pulled to `wanted`; -99: none.
    Triangle by triangle, as the program's mesh is drawn"""
    H, W = shape
    out = np.full((H + 2 * room, W + 2 * room, 2), -99.)
    to, of = wanted * (W, H) + room, own * (W, H)
    for r in range(own.shape[0] - 1):
        for c in range(own.shape[1] - 1):
            for corners in (((r, c), (r, c + 1), (r + 1, c)), ((r, c + 1), (r + 1, c + 1), (r + 1, c))):
                t, o = np.array([to[i] for i in corners]), np.array([of[i] for i in corners])
                x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
                x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, (W + 2 * room, H + 2 * room))
                m = np.array([t[1] - t[0], t[2] - t[0]]).T
                if x1 <= x0 or y1 <= y0 or abs(np.linalg.det(m)) < 1e-6:
                    continue
                y, x = np.mgrid[y0:y1, x0:x1]
                k = np.stack([x - t[0][0], y - t[0][1]], -1) @ np.linalg.inv(m).T
                on = (k[..., 0] >= -1e-6) & (k[..., 1] >= -1e-6) & (k.sum(-1) <= 1 + 1e-6)
                out[y0:y1, x0:x1][on] = (o[0] + k @ np.array([o[1] - o[0], o[2] - o[0]]))[on]
    return out


def drawn(a, own, wanted):
    """its outline when its net is pulled to `wanted`"""
    q = pulled(own, wanted, a.shape)
    return ndi.map_coordinates(a, [q[..., 1], q[..., 0]], order=1) > 128


def main():
    pictures = [alpha(n) for n in (1, 2, 3)]
    all_ = [sides(a) for a in pictures]
    rows = [[[[round(float(v), 4) for v in p] for p in line] for line in one] for one in all_]
    text = "// Written by design/slots/curtain_sides.py from scenes/day_curtain1-3: do not edit by hand.\n"
    text += "type Line = readonly (readonly [number, number])[];\n"
    text += "/** of each drawing of the curtain: its left side, its right side, its foot; points evenly along them, shares of the picture */\n"
    text += "export const CURTAIN_SIDES: readonly { readonly left: Line; readonly right: Line; readonly foot: Line }[] = [\n"
    line = lambda ps: "[" + ", ".join(f"[{x}, {y}]" for x, y in ps) + "]"
    text += "".join(f"\t{{ left: {line(l)}, right: {line(r)}, foot: {line(f)} }},\n" for l, r, f in rows) + "];\n"
    bad = 0
    nets = [net(*one) for one in all_]
    for n in (0, 1):
        half = (nets[n] + nets[n + 1]) / 2
        a, b = drawn(pictures[n], nets[n], half), drawn(pictures[n + 1], nets[n + 1], half)
        ea, eb = a ^ ndi.binary_erosion(a), b ^ ndi.binary_erosion(b)
        off = np.percentile(np.r_[ndi.distance_transform_edt(~eb)[ea], ndi.distance_transform_edt(~ea)[eb]], 98)
        share = (a ^ b).sum() / (a | b).sum()
        ok = share <= DIFFERS and off <= PX
        bad += not ok
        print(f"  curtain {n + 1} to {n + 2}: outlines differ by {share:.1%}, {off:.1f} px{'' if ok else '  FAIL'}")
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text() == text
        if not same:
            print("  FAIL", OUT.name, "is not what the pictures give: run it without --check")
        return 1 if bad or not same else 0
    OUT.write_text(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
