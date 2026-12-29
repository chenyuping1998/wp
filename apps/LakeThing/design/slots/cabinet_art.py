#!/usr/bin/env python3
"""The pictures of the cabinet over the board and everything it is printed on: painted by new-games/lake-thing/art/s8/cabinet.py, whose own
pieces are cut out here one by one and put into their slots (design/slots/slots.py). They are the final ones, not greybox and not generated.

  /Applications/anaconda3/bin/python3 -B -W ignore design/slots/cabinet_art.py          writes them (then run build_slots.py)
  /Applications/anaconda3/bin/python3 -B -W ignore design/slots/cabinet_art.py --dry    says what it would write

  lake/*                  the parts, 400 px a cell; doors, irons, books and papers with RIM (0.01 cells) of nothing round them
  win/print_*             the cabinet on the sheet of a big win
  design/slots/walls/*    whole walls for the greybox pictures of the rules and the cards (placeholders.py wall_on), not in the game
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
sys.path.insert(0, str(HERE))
from placeholders import CARDS, RULES, wall_cell  # noqa: E402
from slots import SLOTS, WALL  # noqa: E402

S8 = APP.parents[2] / "new-games/lake-thing/art/s8"
OUT = APP / "static/assets/sprites/lake"
WALLS = HERE / "walls"
spec = importlib.util.spec_from_file_location("cabinet8", S8 / "cabinet.py")
K = importlib.util.module_from_spec(spec)
sys.modules["cabinet8"] = K
spec.loader.exec_module(K)
C = WALL["cells"]
CLEAR = (0, 0, 0, 0)


def at_unit(paint, unit):
    """cabinet.py paints at U px a cell; here at another"""
    old = K.U
    forget = lambda: [f.cache_clear() for f in vars(K).values() if hasattr(f, "cache_clear")]
    K.U = unit; forget()
    try: return paint()
    finally: K.U = old; forget()


def parts():
    """name of the slot below lake/ -> picture, at WALL["unit"] px a cell"""
    U, px = K.U, K.px
    white = lambda im: Image.merge("RGBA", [Image.new("L", im.size, 255)] * 3 + [im.getchannel("A")])
    def outline(hot):
        # one place: from its left edge to its right one, from `air` over its line down to the frame
        w = K.Wall(); x, y = w.xy(0, 1 + C["outline"]["air"]); im = K.outline(0, hot); return im.crop((x, y, x + U, y + px(1 + C["outline"]["air"])))
    def book():
        im, pad = K.manuals(K.BOOK_H); m = K.RIM; return im.crop((pad - m, pad - m, pad + px(K.BOOK_W) + m, pad + px(K.BOOK_H) + m))
    def stack(): return K.paint(U, px(K.GROW_MAX), K.L()["body"][0])
    return {
        # white: the code gives it the pencil of the wall it is on
        "outline": white(outline(False)), "outline_lit": outline(True),
        "cab_left": K.bodypart("L", "frame", K.FRAME)[0], "cab_mid": K.bodypart("M", "frame", K.FRAME)[0], "cab_right": K.bodypart("R", "frame", K.FRAME)[0],
        "base": K.bodypart("M", "base", K.BASE)[0], "leg": K.peg(1, K.LEG), "stack": stack(), "slice": K._slice(.1),
        "door": K.door("L", False), "door_lit": white(K.face()), "handle": K.iron("knob"),
        "hinge": K.iron("leaf"), "leaf": K.iron("free"), "holes": K.iron("hole"), "wedge": book(),
        "dowel": Image.open(K.PARTS + "/disc-blank.png").convert("RGBA").resize((px(K.DISC),) * 2, Image.LANCZOS),
        "stool": K.stool_art(), "tag": K.paper(K.TAG_W, K.TAG_NUM + 2 * K.TAG_PAD, 5), "label": K.paper(2, K.LABEL_H),
    }


def print_of(name, w=1200, h=480):
    """as the first page has it: put together right, no numbers. `gap`: the fourth section is not there; `endless`: no end, its left edge goes on
    where its right edge stops (sections 2 and 3 of six, three times)"""
    cell = w / 6 if name == "endless" else w * .94 / (6 + 2 * (K.SIDE_OUT + K.OVER))
    def paint():
        legs, body = K.Wall(), K.Wall()
        only = {"full": range(6), "gap": [i for i in range(6) if i != 3], "endless": [1, 2]}[name]
        for s in K.MIDLEGS: legs.mid(K.peg(), s, (K.LEG + .04) / 2) if s - 1 in only or s in only else None
        if name == "gap": legs.im.alpha_composite(K.outline(3, True))
        K.cabinet(body, 0, 5, [1] * 6, wrong=0, label=False, digits=False, joints=False, only=only)
        legs.im.alpha_composite(body.im)
        return legs.im, legs.xy(1, 0), legs.xy(0, 0)
    im, (x1, y), (x0, _) = at_unit(paint, 300)
    k = cell / 300
    out = Image.new("RGBA", (w, h), CLEAR)
    if name == "endless": im = im.crop((x1, 0, x1 + 600, im.height)); x0 = 0
    small = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    top = round(h / 2 + (K.LEG + K.BASE + K.FRAME + K.TOP) * cell / 2 - y * k)
    for n in range(3 if name == "endless" else 1): out.alpha_composite(small, (round(n * w / 3) if name == "endless" else round((w - 6 * cell) / 2 - x0 * k), max(0, top)), (0, max(0, -top)))
    return out


STEPS = ({0}, {0, 1}, {0, 2}, {0, 1, 2})


def steps(w=480, h=200):
    """the four pages of the leaf that turns between the rooms, side by side: one section, two, a section too far along with the pencil lines
    of what is missing, and the cabinet"""
    out = Image.new("RGBA", (w * len(STEPS), h), CLEAR)
    cell = w * .97 / (3 + 2 * (K.SIDE_OUT + K.OVER))
    for n, only in enumerate(STEPS):
        def paint():
            legs, body = K.Wall(), K.Wall()
            if n == 2: legs.im.alpha_composite(K.outline(1, True))
            for a, b in ((0, max(only)),) if n != 2 else ((0, 0), (2, 2)): K.cabinet(body, a, b, [1] * 6, wrong=0, label=False, digits=False, joints=False)
            legs.im.alpha_composite(body.im)
            return legs.im, legs.xy(0, 0)
        im, (x0, y) = at_unit(paint, 300)
        k = cell / 300
        small = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        page = Image.new("RGBA", (w, h), CLEAR)
        top = round(h / 2 + (K.LEG + K.BASE + K.FRAME + K.TOP) * cell / 2 - y * k)
        page.alpha_composite(small.crop((max(0, round(x0 * k - (w - 3 * cell) / 2)), max(0, -top), small.width, small.height)).crop((0, 0, w, h)), (0, max(0, top)))
        out.alpha_composite(page, (n * w, 0))
    return out


def wall(row, cell):
    """`row` of the tables in placeholders.py: its reels alone, twice its size, with as much beside them as there is before the pencil lines of the next place"""
    im = K.row(row["nums"], 2 * cell, state=row["state"], gap=row.get("gap", ()), quiet=row.get("quiet", ()), z=2)
    x = lambda reel: round((K.Wall.PAD + reel) * 2 * cell)
    side = round(.065 * 2 * cell)
    return im.crop((x(row["from"]) - side, 0, x(row["to"] + 1) + side, im.height))


def main():
    sizes = {slot.path: (slot.w, slot.h) for slot in SLOTS}
    made = {f"lake/{name}": im for name, im in at_unit(parts, WALL["unit"]).items()}
    made |= {f"win/print_{name}": print_of(name) for name in ("full", "gap", "endless")}
    made["fold/steps"] = steps()
    bad = 0
    for name, im in made.items():
        path, size = OUT / f"{name}.webp", sizes[f"{name}.webp"]
        if im.size != size: bad += 1; print(f"  FAIL {name}: {im.size}, the slot is {size}")
        elif "--dry" not in sys.argv: im.save(path, "WEBP", lossless=im.width * im.height < 60000, quality=94, method=6, exact=True)
    WALLS.mkdir(exist_ok=True)
    for name, row in {**{f"{card}_{n}": row for (card, n), row in RULES.items()}, **CARDS}.items():
        if "--dry" not in sys.argv: wall(row, wall_cell(name, row)).save(WALLS / f"{name}.webp", "WEBP", quality=92, method=6)
    print(f"{len(made)} pictures and {len(RULES) + len(CARDS)} walls {'not ' if '--dry' in sys.argv else ''}written, {bad} of the wrong size")
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
