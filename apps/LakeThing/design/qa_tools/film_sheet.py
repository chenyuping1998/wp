#!/usr/bin/env python3
"""One contact sheet of the pictures acts_film.mjs has cut: all of them, numbered, with how much each differs from the one before, and under them the
largest of these steps at three times the size, before and after. Prints the steps.

    film_sheet.py <folder with 0.png ... and sheet.json> <out.png>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HEAD, LINE = 22, 14


def main(folder, out):
    told = json.loads((folder / "sheet.json").read_text())
    pictures = [Image.open(folder / f"{i}.png").convert("RGB") for i in range(len(told["tags"]))]
    small = [np.asarray(im.resize((120, 120), Image.BOX)).astype(int) for im in pictures]
    steps = [round(float(np.abs(b - a).mean()), 1) for a, b in zip(small, small[1:])]
    top = []
    for i in sorted(range(len(steps)), key=lambda i: -steps[i]):
        if len(top) < told["close"] and all(abs(i - k) > 2 for k in top):
            top.append(i)
    top.sort()
    tile, across, near = told["tile"], told["across"], told["near"]
    down = round(tile * pictures[0].height / pictures[0].width)
    rows = -(-len(pictures) // across)
    foot = HEAD + rows * (down + LINE)
    sheet = Image.new("RGB", (max(tile * across, near * len(top)), foot + (2 * (near + LINE) if top else 0)), "white")
    d = ImageDraw.Draw(sheet)
    d.text((6, 6), told["title"], fill="black")
    for i, (im, tag) in enumerate(zip(pictures, told["tags"])):
        x, y = i % across * tile, HEAD + i // across * (down + LINE)
        sheet.paste(im if im.size == (tile, down) else im.resize((tile, down), Image.LANCZOS), (x, y + LINE))
        d.text((x + 4, y + 2), f"{i} {tag}" + (f" d{steps[i - 1]}" if i else ""), fill=(190, 30, 10) if i in top or i - 1 in top else "black")
    for n, i in enumerate(top):
        for m, k in enumerate((i, i + 1)):
            x, y = n * near, foot + m * (near + LINE)
            sheet.paste(pictures[k].resize((near, near), Image.LANCZOS), (x, y + LINE))
            d.text((x + 4, y + 2), f"3x: {k}, {'after' if m else 'before'} a step of {steps[i]}", fill="black")
    sheet.save(out)
    print(json.dumps(steps))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
