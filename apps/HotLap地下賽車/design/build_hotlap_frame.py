"""HOT LAP board frame (2026-12-26): HL-D parts -> frame_bg / frame_edge (gbFrameBg / gbFrameEdge) + crest lamp light.

BoardFrame.svelte stretches both over the board x 1.28: on this 1280 canvas the 5x5 board is the 1000 px square at
140..1140, 200 px a cell. The corner piece has arms long enough to reach the middle of every side, so the whole frame is
that one piece mirrored: every join lies on a mirror line and is continuous (the separate edge strips are a round tube,
a different profile, and do not repeat end to end). The right half swaps its red and blue channels: orange key light on
Roxy's side, blue on Jade's, as on the crest.
usage: python design/build_hotlap_frame.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/HotLap地下賽車/cels")
OUT = APP / "static/assets/sprites/bloomFrame"
TMP = Path("D:/AI-work/temp/hotlap/build")
N, B0, CELL = 1280, 140, 200
INNER = B0 + 6
src = lambda n: Image.open(CELS / f"HL-D-{n}.png").convert("RGBA")


def clean(im, lo=150):
    """keep the solid object and its antialiased rim; drop the generator's haze"""
    a = np.asarray(im).copy()
    n, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > lo).astype(np.uint8))
    solid = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    near = cv2.dilate(solid, np.ones((3, 3), np.uint8))
    al = np.clip((a[..., 3].astype(np.float32) - 90) / (235 - 90), 0, 1) * 255
    a[..., 3] = np.where(near > 0, al, 0).astype(np.uint8)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


def rs(im, w, h):
    return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")


# ---------------------------------------------------------------- cells
bg = Image.new("RGBA", (N, N))
cell = rs(src("cell"), CELL, CELL)
cell.putalpha(240)
for i in range(5):
    for j in range(5):
        bg.alpha_composite(cell, (B0 + i * CELL, B0 + j * CELL))
div = rs(src("divider").crop((482, 0, 511, 1586)), 11, 1000)
div = Image.merge("RGBA", [c.point(lambda v: int(v * .72)) for c in div.split()[:3]] + [div.getchannel("A")])
for i in range(1, 5):
    bg.alpha_composite(div, (B0 + i * CELL - 5, B0))
bg.save(OUT / "frame_bg.webp", quality=92, method=6)

# ---------------------------------------------------------------- frame
S = 0.45  # top bar 160 px -> 72, side bar 110 px -> 50; larger and the gusset plates eat the corner cells
cr = clean(src("corner"))
X0, Y0 = INNER - 160 * S, INNER - 212 * S
need_x, need_y = round((N / 2 - X0) / S), round((N / 2 - Y0) / S)
# reach the middle of the side by stretching a plain stretch of brushed metal, so no scratch is mirrored onto itself
def reach(im, a, b, need, axis):
    if axis == 1:
        im = im.transpose(Image.TRANSPOSE)
    out = Image.new("RGBA", (need, im.height))
    out.paste(im.crop((0, 0, a, im.height)), (0, 0))
    out.paste(im.crop((a, 0, b, im.height)).convert("RGBa").resize((need - a, im.height), Image.LANCZOS).convert("RGBA"), (a, 0))
    return out.transpose(Image.TRANSPOSE) if axis == 1 else out
cr = reach(cr, 720, 1000, need_x, 0)
cr = reach(cr, 800, 1040, need_y, 1)
q = Image.new("RGBA", (N // 2, N // 2))
piece = rs(cr, N / 2 - round(X0), N / 2 - round(Y0))
q.paste(piece, (round(X0), round(Y0)))
edge = Image.new("RGBA", (N, N))
left = Image.new("RGBA", (N // 2, N))
left.paste(q, (0, 0)); left.paste(ImageOps.flip(q), (0, N // 2))
edge.paste(left, (0, 0)); edge.paste(ImageOps.mirror(left), (N // 2, 0))
a = np.asarray(edge).astype(np.float32)
t = np.clip((np.arange(N) - 560) / 160, 0, 1); t = (t * t * (3 - 2 * t))[None, :, None]
a[..., :3] = a[..., :3] * (1 - t) + a[..., 2::-1] * t
edge = Image.fromarray(a.round().astype(np.uint8))

# ---------------------------------------------------------------- crest, its five lamps are the red lights
crest = clean(src("crest"), 120)
bb = crest.getbbox(); crest = crest.crop(bb)
CW = 430; k = CW / crest.width
cx, cy = (N - CW) // 2, 156 - round(crest.height * k)
edge.alpha_composite(rs(crest, CW, crest.height * k), (cx, cy))
edge.save(OUT / "frame_edge.webp", quality=93, method=6)
# lamp glass centres, found as the five dark discs of the source
g = np.asarray(crest.convert("L")).astype(np.uint8)
g = cv2.medianBlur(g, 9)
c = cv2.HoughCircles(g[: int(crest.height * .52)], cv2.HOUGH_GRADIENT, 1, 180, param1=80, param2=24, minRadius=85, maxRadius=125)
pts = sorted((c[0] if c is not None else []), key=lambda p: p[0])
print("crest at", cx, cy, "lamps (1280 canvas):", [(round(cx + x * k, 1), round(cy + y * k, 1), round(r * k, 1)) for x, y, r in pts])
prev = Image.new("RGBA", (N, N), (70, 72, 84, 255)); prev.alpha_composite(bg); prev.alpha_composite(edge)
prev.convert("RGB").save(TMP / "frame_preview.jpg", quality=90)
