#!/usr/bin/env python3
"""Lines where the pieces of a nine-slice meet, on the screenshots of seams.mjs: is there a row or a column that is lighter or darker than what is on both sides of it?

  python3 design/qa_tools/seams.py <folder> [--worst 12]      exit 1 when one is off by more than SEEN levels of 255 along more than half of a piece,
                                                             or when the flat colours under a piece stand out beyond it

Measured where the piece is plain: only where 3 px further on, both ways, the paint is the same.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

#: levels of 255, of the channel that shows it most. The grain of the paper itself is at 1 to 2
SEEN = 2.5
AWAY = 3
#: how far from where the pieces meet a line may fall, device px
NEAR = 2
#: a pixel is another one without the flat colours: levels; and how many of them a piece may have
OTHER, SOME = 12, 3


def lines_of(picture, piece, k):
    """[which line, worst step along it] for the four lines of a piece; None where there is not enough plain paint"""
    h, w = picture.shape[:2]
    x0, y0, x1, y1 = piece["x"] * k, piece["y"] * k, (piece["x"] + piece["width"]) * k, (piece["y"] + piece["height"]) * k
    top, right, bottom, left = (v * k for v in piece["frame"])
    for side, at, (a, b), across in (("top", y0 + top, (x0, x1), 0), ("foot", y1 - bottom, (x0, x1), 0), ("left", x0 + left, (y0, y1), 1), ("right", x1 - right, (y0, y1), 1)):
        paint = picture if across == 0 else picture.transpose(1, 0, 2)
        high, long = paint.shape[:2]
        a, b = max(0, int(a) + 4), min(long, int(b) - 4)
        worst = (0.0, 0)
        for line in range(int(np.floor(at)) - NEAR, int(np.ceil(at)) + NEAR + 1):
            if line - AWAY < 0 or line + AWAY >= high or b - a < 12:
                continue
            here, up, down = (paint[n, a:b].astype(float) for n in (line, line - AWAY, line + AWAY))
            plain = np.abs(up - down).max(-1) <= 4
            if plain.sum() < 0.25 * (b - a) or plain.sum() < 10:
                continue
            step = np.median((here - (up + down) / 2)[plain], axis=0)
            size = step[np.abs(step).argmax()]
            if abs(size) > abs(worst[0]):
                worst = (float(size), line)
        yield side, worst


def stand_out(folder, name, pieces, k):
    """[piece, pixels] that are not the same with and without the flat colours"""
    with_, flat = (np.asarray(Image.open(folder / f"{name}.{which}.png").convert("RGB")).astype(int) for which in ("with", "flat"))
    other = np.abs(with_ - flat).max(-1) > OTHER
    for piece in pieces:
        x0, y0 = max(0, int(piece["x"] * k)), max(0, int(piece["y"] * k))
        box = other[y0:int((piece["y"] + piece["height"]) * k) + 1, x0:int((piece["x"] + piece["width"]) * k) + 1]
        if box.sum() > SOME:
            yield piece["what"], int(box.sum())


def main():
    folder = Path(sys.argv[1])
    show = int(sys.argv[sys.argv.index("--worst") + 1]) if "--worst" in sys.argv else 12
    found, looked, out, whole = [], 0, [], 0
    for told in sorted(folder.glob("*.json")):
        name = told.stem
        k = float(name.rsplit("@", 1)[1])
        picture = np.asarray(Image.open(folder / f"{name}.bare.png").convert("RGB"))
        pieces = json.loads(told.read_text())
        if (folder / f"{name}.flat.png").exists():
            whole += len(pieces)
            out += [(name, what, count) for what, count in stand_out(folder, name, pieces, k)]
        for piece in pieces:
            for side, (size, line) in lines_of(picture, piece, k):
                looked += 1
                found.append((abs(size), size, name, piece["what"], side, line))
    found.sort(reverse=True)
    bad = [one for one in found if one[0] > SEEN]
    for _, size, name, what, side, line in found[:max(show, 0)]:
        print(f"{'SEAM ' if abs(size) > SEEN else '     '}{size:+6.1f}  {name}  {what} {side} (px {line})")
    print(f"seams: {looked} lines looked at, {len(bad)} seen{'' if bad else '. OK'}")
    for name, what, count in out:
        print(f"OUT   {name}  {what}: {count} px of the flat colours under it stand out")
    if whole:
        print(f"flat colours: {whole} pieces looked at, {len(out)} with something standing out{'' if out else '. OK'}")
    by = {}
    for one in bad:
        by.setdefault((one[3], one[4]), set()).add(one[2].rsplit("@", 1)[1])
    for (what, side), where in sorted(by.items()):
        print(f"  {what} {side}: at {', '.join(sorted(where, key=float))}")
    return 1 if bad or out else 0


if __name__ == "__main__":
    sys.exit(main())
