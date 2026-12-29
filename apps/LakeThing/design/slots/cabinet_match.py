"""Gate: the cabinet as the GAME draws it, part by part against the drawings it was decided on (new-games/lake-thing/art/s8).

  node design/qa_tools/cabinet_shots.mjs --out <folder>        the game's walls, one px to one, 59 px a reel (needs `pnpm dev`)
  python3 -B -W ignore design/slots/cabinet_match.py <folder> [--prove]

Every door, knob, hinge, screw hole, dowel, ×, number, label, leg, board, stool, tag and the books are looked for by their colour near the
place that src/game/cabinet.ts gives them, in both pictures. The middle of each may be 1 px off (a board: its edges), and there has to be as much of
it. The wall of six is held to the picture people were asked about, art/s8/pick/two.png, all the others to what art/s8/cabinet.py draws.
Letters are smoothed a little differently by the two, so they may be half as thick again; and what is only 3 or 4 px large here is drawn softer by a
graphics card than by cabinet.py, so of that half is enough. Nothing else may be a third more or a quarter less.

--prove: spoiled on purpose, does it notice?
"""
import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")
ART = Path(__file__).resolve().parents[5] / "new-games/lake-thing/art/s8"
if not (ART / "cabinet.py").exists():
    raise SystemExit("cabinet match: art/s8 is not on this machine, nothing to compare with")
spec = importlib.util.spec_from_file_location("cabinet8", ART / "cabinet.py")
K = importlib.util.module_from_spec(spec)
sys.modules["cabinet8"] = K
spec.loader.exec_module(K)

FAR, SIZE, LETTERS, SMALL = 1, (.75, 1.33), (.66, 1.5), (.44, 1.5)
rgb = lambda text: np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)], float)
#: what a part is painted in, and how far from that a px still counts
WOOD, PANEL, RED, INK, DISC, BROWN, DARK, PAPER, PLUS = "#ecbf7c", "#e9ba74", "#e8583f", "#2b1b20", "#f0a08e", "#a34f2c", "#7a331f", "#fdf9ee", "#e8583f"


class Shot:
    """a picture of the wall, with where its first reel and the frame's upper edge are and how wide a reel is"""

    def __init__(self, im, x, y, cell):
        self.px, self.x, self.y, self.cell = np.asarray(im.convert("RGB"), float), x, y, cell

    def window(self, x, up, w, h):
        """the px round a place (cells; `up` from the frame's edge), where their middles are, px from there, and how much of each is in the window"""
        cx, cy = self.x + x * self.cell, self.y - up * self.cell
        w, h = w * self.cell, h * self.cell
        x0, x1, y0, y1 = max(0, int(cx - w)), int(np.ceil(cx + w)), max(0, int(cy - h)), int(np.ceil(cy + h))
        part = self.px[y0:y1, x0:x1]
        ys, xs = np.mgrid[y0:y0 + part.shape[0], x0:x0 + part.shape[1]]
        xs, ys = xs + .5 - cx, ys + .5 - cy
        return part, xs, ys, np.clip(w + .5 - np.abs(xs), 0, 1) * np.clip(h + .5 - np.abs(ys), 0, 1)

    def blob(self, place, colours, reach, ground=None):
        """the middle of what has one of these colours there, and how much of it there is. On a `ground`: by how far a px is on its way from that to
        the colour, so that something small counts as much when it is drawn softer"""
        part, xs, ys, share = self.window(*place)
        if ground:
            way = rgb(colours[0]) - rgb(ground)
            weight = np.clip((part - rgb(ground)) @ way / (way @ way), 0, 1)
            weight = np.where(weight < .12, 0, weight)
        else:
            weight = np.clip(1.5 - np.min([np.linalg.norm(part - rgb(c), axis=2) for c in colours], axis=0) / reach, 0, 1)
        weight = weight * share
        some = weight.sum()
        return (((xs * weight).sum() / some, (ys * weight).sum() / some) if some > .5 else (0, 0)), some

    def edge(self, place, axis, way):
        """how far a board reaches that way, px from the place: from inside it as many px as have its colour. `axis` 0: to a side, 1: up or down"""
        part, xs, ys, _ = self.window(*place)
        weight = np.clip(1.5 - np.min([np.linalg.norm(part - rgb(c), axis=2) for c in (BROWN, DARK, "#8a3c23")], axis=0) / 60, 0, 1)
        along, line = weight.mean(axis=axis), (ys[:, 0] if axis else xs[0])
        return line[0] - .5 + along.sum() if way > 0 else line[-1] + .5 - along.sum()

    def rim(self, place, axis, way):
        """the same of a slip of paper, whatever the wall behind it looks like: between what is at one end of the window and at the other"""
        part, xs, ys, _ = self.window(*place)
        along, line = part.mean(axis=(axis, 2)), (ys[:, 0] if axis else xs[0])
        inner, outer = (along[0], along[-1]) if way > 0 else (along[-1], along[0])
        much = np.clip((along - outer) / (inner - outer), 0, 1).sum()
        return line[0] - .5 + much if way > 0 else line[-1] + .5 - much


def drawn(wall, state=None, nums=None):
    """the same wall out of cabinet.py, on a plain wall"""
    cell, state = wall["cell"], state or wall["state"]
    im = K.row([n or None for n in nums or wall["nums"]], cell, state, gap=wall.get("gap", ()), quiet=wall.get("quiet", ()))
    ground = Image.new("RGBA", im.size, tuple(wall["wall"]) + (255,))
    ground.alpha_composite(im)
    return Shot(ground, K.Wall.PAD * cell, K.Wall.HIGH * cell, cell)


def approved():
    """the upper half of pick/two.png: looks.py `two` puts the row at its corner, on the wall and the frame's rim"""
    with Image.open(ART / "pick/two.png") as im:
        top = im.convert("RGB")
    cell, row = 59, K.row([2, 3, 2, 4, 10, 3], 59)
    own, seen = np.asarray(row, float), np.asarray(top.crop((0, 0) + row.size), float)
    solid = own[..., 3] == 255
    if np.abs(own[..., :3] - seen)[solid].mean() > .5:
        raise SystemExit("cabinet match: pick/two.png is not what art/s8/cabinet.py draws any more")
    return Shot(top, K.Wall.PAD * cell, K.Wall.HIGH * cell, cell)


def parts(wall):
    """what there is on this wall: name, where its middle is supposed to be (cells) and how far round it to look, its colours"""
    nums, state, quiet = [n or None for n in wall["nums"]], wall["state"], wall.get("quiet", ())
    low = state == "grow"
    leg, base, stack, up, top = K.height(state, nums)
    middle = K.number_up(state, nums)
    out = []
    add = lambda name, x, y, w, h, colours, reach=46, letters=False, ground=None, small=False: out.append(dict(name=name, place=(x, y, w, h), look=(colours, reach, ground), much=SMALL if small else LETTERS if letters else SIZE))
    table = {1: ((.051, -.095, -17.5), (.044, -.053, -13)), 2: ((.08, -.07, -90), (.08, -.01, -90)), 4: ((.1, -.12, -4.5), (.1, -.106, -4))}
    knobs, holes = {1: (.334, -.12), 2: (.334, 0), 4: (.334, -.1)}, {1: (.231, .159), 2: (.231, .159, -.159, -.231), 4: (-.165, -.265)}
    for a, b in K.runs(nums):
        if a == b:
            side = K.stool_side(a)
            if a in quiet:
                continue
            add(f"stool {a + 1}", a + .5, .3, .47, .1, [WOOD, BROWN, DARK, "#cf9a4e"], 60)
            add(f"tag {a + 1}", a + .5, K.TAG_FOOT + .2, .42, .21, [PAPER], 26)
            add(f"tag's figure {a + 1}", a + .5, K.TAG_FOOT + .2, .4, .18, [INK], letters=True, ground=PAPER)
            for x in (.16, .74):
                add(f"stool's leg {a + 1} at {x}", a + .5 + (x + .05 - .5) * .9 * side, .1, .13, .08, [DARK, "#5c2718"], 60)
            continue
        for i in range(a, b + 1):
            side, dim = 1 if i < 3 else -1, i in quiet
            wood, knob = (["#a08f77", "#a69377"], "#826360") if dim else ([WOOD, "#e9ba74", "#f3cc8c"], BROWN)
            x, y, turn = table[i][low] if i in table else (0, 0, 0)
            sin, cos = np.sin(np.radians(turn)), np.cos(np.radians(turn))
            on = lambda u, v: (i + .5 + side * (x + u * cos - v * sin), middle + y + u * sin + v * cos)
            half = (.31, .4) if i == 2 else (.4, .31)
            add(f"door {i + 1}", i + .5 + side * x, middle + y, half[0] + .02, half[1] + .02, wood, 30)
            if i in table and not stack:
                # a corner of its own: how far it is turned
                for u, v in ((.33, -.25), (-.33, -.25)):
                    add(f"door {i + 1} at its corner {u}, {v}", *on(u + .05 * np.sign(u), v + .05 * np.sign(v)), .1, .1, wood, 30)
            add(f"knob {i + 1}", *on(*knobs.get(i, (.334, .2))), .064, .064, [knob, DARK] if not dim else [knob, "#725862"], 34, small=True)
            for v in holes.get(i, ()):
                if not dim:
                    add(f"screw hole {i + 1} at {v}", *on(-.372, v), .034, .034, [INK], ground=PANEL, small=True)
            for v in (K.HINGE_AT if hasattr(K, "HINGE_AT") else ((.195, -.195) if i not in (2, 4) else (.225, -.225))):
                add(f"hinge {i + 1} at {v}", i + .5 - side * .409, middle + v, .085, .1, [RED], 40)
            if i > a:
                add(f"dowel {i}/{i + 1}", i, middle, .125, .125, [DISC, "#d98a78"], 40)
                add(f"× {i}/{i + 1}", i, middle, .09, .09, [INK], letters=True, ground=DISC)
            wide = K.narrow(K.figure(str(nums[i]), K.px(max(K.NUM_H, K.NUM_MIN / wall["cell"]))), K.px(K.NUM_W if i not in table else K.NUM_W_BAD)).width / K.U
            add(f"number {i + 1}", i + .5, middle, wide / 2 + .025, .19, [INK], letters=True, ground=PANEL if not dim else "#9e8d76")
            if i == 0 and state != "x":
                add("books", .105, leg / 2, .17, leg / 2, ["#8fb068", "#6f9450", PAPER], 60, small=True)
        if any(i not in quiet for i in range(a, b + 1)):
            wide = K.figure(f"{int(np.prod(nums[a:b + 1])):,}×", K.px(max(K.NUM_H, K.NUM_MIN / wall["cell"]) * K.LABEL_NUM / K.NUM_H)).width / K.U
            half, mid = max(.475, wide / 2 + .15), (a + b + 1) / 2
            for name, x, y, w, h, axis, way in (("top", mid, up + .5, .3, .07, 1, -1), ("left", mid - half, up + .24, .07, .1, 0, -1), ("right", mid + half, up + .24, .07, .1, 0, 1)):
                out.append(dict(name=f"label {a + 1}-{b + 1}, {name}", place=(x, y, w, h), edge=(axis, way), by="rim"))
            add(f"label's figure {a + 1}-{b + 1}", (a + b + 1) / 2, up - .02 + .24, wide / 2 + .04, .21, [INK], letters=True, ground=PAPER)
        for x, name in ([(b + 1 - .065, "right")] + ([(a + .065, "left")] if a else []) + [(s, str(s)) for s in K.MIDLEGS if a < s <= b]):
            add(f"leg {name} of {a + 1}-{b + 1}", x, leg / 2 - .01, .11, leg / 2 - .012, [DARK, "#5c2718"], 50, small=low)
        for name, x, y, w, h, axis, sign in (("top", b + .97, up, .08, .06, 1, -1), ("left end", a, up - .05, .1, .02, 0, -1), ("right end", b + 1, up - .05, .1, .02, 0, 1), ("foot", b + .7, leg, .1, .06, 1, 1)):
            out.append(dict(name=f"{name} of {a + 1}-{b + 1}", place=(x, y, w, h), edge=(axis, sign)))
        if stack:
            deep = min(K.GROW_SHOW, max(n for n in nums) - 1)
            for i in range(a, b + 1):
                if nums[i] > 1 and i not in table:
                    laid = min(K.GROW_SHOW, nums[i] - 1) / deep * stack
                    add(f"slices {i + 1}", i + .5, leg + base + laid / 2, .4, max(.02, laid / 2), ["#ecbf7c", "#f3cc8c"], 60)
    for (_, b), (a, _) in zip(K.runs(nums), K.runs(nums)[1:]):
        x = (b + 1 + a) / 2
        if any(p["name"].startswith("label") for p in out) and any(r[0] < r[1] and (r[1] == b or r[0] == a) for r in K.runs(nums)):
            add(f"plus at {x}", x, .16 + .09 + .66 + .11 - .02 + .26, .16, .16, [PLUS], 50, letters=True)
    return out


def compare(name, wall, shot, other):
    """[(part, how far off, how much of it)] of all, and what is wrong"""
    rows, wrong = [], []
    for part in parts(wall):
        if "edge" in part:
            a, b = (getattr(s, part.get("by", "edge"))(part["place"], *part["edge"]) for s in (shot, other))
            off, share = abs(a - b), 1
            fits = off <= FAR
        else:
            (a, some), (b, much) = (s.blob(part["place"], *part["look"]) for s in (shot, other))
            off, share = float(np.hypot(a[0] - b[0], a[1] - b[1])), some / max(much, .5) * (other.cell / shot.cell) ** 2
            low, high = part["much"]
            fits = off <= FAR and low <= share <= high and much > 1
        rows.append((part["name"], off, share, f"{a - b:+.2f}" if "edge" in part else f"{a[0] - b[0]:+.2f} {a[1] - b[1]:+.2f}"))
        if not fits:
            wrong.append(f"{name}: {part['name']} is {off:.2f} px off, {share:.2f} of it")
    return rows, wrong


def load(folder):
    walls, shots = json.loads((folder / "wall.json").read_text()), {}
    for name, wall in walls.items():
        with Image.open(folder / f"{name}.png") as im:
            shots[name] = im.convert("RGB")
        wall["wall"] = shots[name].getpixel((round(wall["x"] / 2), round(wall["y"] - wall["cell"])))
        # the board's frame begins right under a door that hangs low, and its colour is near that of its wood; cabinet.py draws no frame
        if name != "six":
            shots[name].paste(wall["wall"], (0, round(wall["y"]), *shots[name].size))
    return walls, shots


def main():
    folder = Path(next(a for a in sys.argv[1:] if not a.startswith("--")))
    walls, shots = load(folder)
    seen = lambda name, im=None: (lambda w: Shot(im or shots[name], w["x"], w["y"], w["cell"]))(walls[name])
    want = {name: approved() if name == "six" and abs(wall["cell"] - 59) < .1 else drawn(wall) for name, wall in walls.items()}
    if "--prove" in sys.argv:
        return prove(walls, shots, seen, want)
    wrong, count, worst = [], 0, (0, "")
    for name, wall in walls.items():
        rows, bad = compare(name, wall, seen(name), want[name])
        wrong += bad
        count += len(rows)
        far = max(rows, key=lambda row: row[1])
        worst = max(worst, (far[1], f"{name}: {far[0]}"))
        print(f"  {name:>9}: {len(rows)} parts, {far[1]:.2f} px at the most ({far[0]})" + (f", {len(bad)} WRONG" if bad else ""))
        if "--all" in sys.argv:
            print("\n".join(f"             {part:<36} {off:5.2f} px  {share:5.2f}  {way}" for part, off, share, way in rows))
    print("\n".join(wrong[:60]))
    print(f"cabinet match: {len(walls)} walls, {count} parts, the furthest {worst[0]:.2f} px off ({worst[1]}): " + ("OK" if not wrong else f"{len(wrong)} WRONG"))
    return bool(wrong)


def prove(walls, shots, seen, want):
    six, cell = walls["six"], walls["six"]["cell"]

    def moved(name, x, up, w, h, dx, dy):
        """a piece of the picture cut out and put down that many px further"""
        wall, im = walls[name], shots[name].copy()
        at = [round(v) for v in (wall["x"] + (x - w) * cell, wall["y"] - (up + h) * cell, wall["x"] + (x + w) * cell, wall["y"] - (up - h) * cell)]
        im.paste(im.crop(at), (at[0] + dx, at[1] + dy))
        return im

    def painted(name, x, up, r, colour):
        wall, im = walls[name], shots[name].copy()
        cx, cy = wall["x"] + x * cell, wall["y"] - up * cell
        ImageDraw.Draw(im).rectangle([cx - r * cell, cy - r * cell, cx + r * cell, cy + r * cell], fill=colour)
        return im

    middle = K.number_up("main", six["nums"])
    shut = painted("six", .834, middle + .2, .062, PANEL)
    ImageDraw.Draw(shut).ellipse([six["x"] + .834 * cell - 5, six["y"] - (middle + .2) * cell - 3, six["x"] + .834 * cell + 1, six["y"] - (middle + .2) * cell + 3], fill=BROWN)
    cases = [
        ("the third door hangs 2 px lower", "six", seen("six", moved("six", 2.58, middle - .07, .3, .39, 0, 2)), want["six"]),
        ("a knob 2 px further in", "six", seen("six", shut), want["six"]),
        ("a hinge is missing", "six", seen("six", painted("six", 5.91, middle + .195, .09, "#a34f2c")), want["six"]),
        ("a leg is missing", "six", seen("six", painted("six", 4, .07, .08, tuple(six["wall"]))), want["six"]),
        ("the numbers 1.5 px to the right", "six", Shot(shots["six"], six["x"] - 1.5, six["y"], cell), want["six"]),
        ("the last wall of the row is drawn for another reel's number", "six", seen("six"), drawn(six, nums=[2, 3, 2, 4, 10, 8])),
        ("TALLER THAN THE DOOR with the doors of the main game", "bigStart", seen("bigStart"), drawn({**walls["bigStart"], "nums": [1] * 6}, state="main")),
        ("the wrong height of slices", "bigGrown", seen("bigGrown"), drawn(walls["bigGrown"], nums=[3, 1, 2, 1, 6, 4])),
        ("a door that has no part in it is lit", "hold", seen("hold"), drawn({**walls["hold"], "quiet": [1]})),
        ("a stool that hangs over the other way", "gap", seen("gap", mirrored(shots["gap"], walls["gap"], 1)), want["gap"]),
    ]
    missed = 0
    for what, name, shot, other in cases:
        bad = compare(name, walls[name], shot, other)[1]
        missed += not bad
        print(f"  {'caught' if bad else 'MISSED'}  {what}" + (f": {bad[0]}" if bad else ""))
    print(f"cabinet match, spoiled on purpose: {len(cases) - missed} of {len(cases)} caught")
    return bool(missed)


def mirrored(im, wall, reel):
    im = im.copy()
    at = [round(v) for v in (wall["x"] + reel * wall["cell"], wall["y"] - .9 * wall["cell"], wall["x"] + (reel + 1) * wall["cell"], wall["y"])]
    im.paste(im.crop(at).transpose(Image.FLIP_LEFT_RIGHT), at[:2])
    return im


if __name__ == "__main__":
    sys.exit(main())
