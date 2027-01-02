"""Midnight Bloom board frame (2026-12-20): batch-3 frame parts -> frame_bg / frame_edge (gbFrameBg / gbFrameEdge).

Geometry is code's (memory: generated frames never land the proportions): BoardFrame.svelte stretches both images
over the board x 1.28, so on this 1280 canvas the 5x5 board is the 1000 px square at 140..1140, 200 px a cell.
  frame_bg    velvet cell tile under every cell + a thin gilt divider between reels
  frame_edge  four corner pieces (top-left piece mirrored), top/bottom edge strips, side strips, crest on top
The bars' inner edge sits 6 px inside the board so no cell edge shows.
usage: python design/build_bloom_frame.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/MidnightBloom午夜花開/cels")
OUT = APP / "static/assets/sprites/bloomFrame"
OUT.mkdir(parents=True, exist_ok=True)
N, B0, CELL = 1280, 140, 200
INNER = B0 + 6


def src(code):
    for d in ("batch3_fixed", "batch3"):
        p = CELS / d / f"{code}.png"
        if p.exists():
            return Image.open(p).convert("RGBA")
    raise SystemExit(code)


def scaled(im, s):
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


# ---------------------------------------------------------------- cells
bg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
cell = src("B3-frame-cell").resize((CELL, CELL), Image.LANCZOS)
cell.putalpha(236)
for i in range(5):
    for j in range(5):
        bg.alpha_composite(cell, (B0 + i * CELL, B0 + j * CELL))
div = src("B3-frame-divider").crop((470, 0, 522, 1586))
div = div.resize((max(1, round(div.width * 1000 / div.height)), 1000), Image.LANCZOS)
for i in range(1, 5):
    bg.alpha_composite(div, (B0 + i * CELL - div.width // 2, B0))
bg.save(OUT / "frame_bg.webp", quality=92, method=6)

# ---------------------------------------------------------------- edge
edge = Image.new("RGBA", (N, N), (0, 0, 0, 0))
# sides: edge-v band at cols 340..453 -> 70 px, inner col on INNER
ev = src("B3-frame-edge-v")
sv = 70 / 113
evs = scaled(ev, sv)
x0 = INNER - round(453 * sv)
OUTER_X = x0 + round(340 * sv)          # outer edge of the side bars
OUTER_Y = INNER - 88                      # outer edge of the top bar
side = Image.new("RGBA", (N, N), (0, 0, 0, 0))
for y in range(0, N, evs.height):
    side.alpha_composite(evs, (x0, y))
side = side.crop((0, OUTER_Y + 20, N, N - OUTER_Y - 20))
edge.alpha_composite(side, (0, OUTER_Y + 20))
right = ImageOps.mirror(edge.crop((0, 0, N // 2, N)))
edge.alpha_composite(right, (N // 2, 0))
# top / bottom: edge-h band rows 15..248 -> 88 px, inner row on INNER
eh = Image.open(CELS / "batch3_fixed/B3-frame-edge-h.png").convert("RGBA")
sh = 88 / 233
ehs = scaled(eh, sh)
top = Image.new("RGBA", (N, ehs.height), (0, 0, 0, 0))
start = (N // 2) % ehs.width - ehs.width  # pattern centred
for x in range(start, N, ehs.width):
    top.alpha_composite(ehs, (x, 0))
y0 = INNER - round(248 * sh)
top = top.crop((OUTER_X + 20, 0, N - OUTER_X - 20, top.height))
edge.alpha_composite(top, (OUTER_X + 20, y0))
edge.alpha_composite(ImageOps.flip(top), (OUTER_X + 20, N - y0 - top.height))
# corners: top-left piece, top bar rows 66..208 -> 88 px, leg cols 45..158 -> 70 px; mirrored for the others
cr = src("B3-frame-corner").crop((0, 0, 460, 460))
sc = 0.62
crs = scaled(cr, sc)
cx, cy = INNER - round(158 * sc), INNER - round(208 * sc)
tl = Image.new("RGBA", (N, N), (0, 0, 0, 0))
tl.alpha_composite(crs, (cx, cy))
for im in (tl, ImageOps.mirror(tl), ImageOps.flip(tl), ImageOps.flip(ImageOps.mirror(tl))):
    edge.alpha_composite(im)
# crest on the top bar
crest = src("B3-frame-crest").crop((48, 60, 2002, 686))
crest = scaled(crest, 400 / crest.width)
edge.alpha_composite(crest, ((N - crest.width) // 2, max(0, y0 + 44 - crest.height // 2)))
edge.save(OUT / "frame_edge.webp", quality=92, method=6)

prev = Image.new("RGBA", (N, N), (70, 40, 70, 255))
prev.alpha_composite(bg)
prev.alpha_composite(edge)
prev.convert("RGB").resize((800, 800)).save("D:/stake-tmp/mb/b3/frame_preview.jpg", quality=88)
print("frame ok")
