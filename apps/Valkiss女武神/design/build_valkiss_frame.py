"""VALKISS board frame (2026-12-27): VK-D parts -> frame_bg / frame_edge.

BoardFrame.svelte stretches both over the board x 1.28: on this 1280 canvas the 5x5 board is the 1000 px square at 140..1140.
One quarter is the winged corner continued by the plain edge strips to the middle of each side, then mirrored: every join
lies on a mirror line. usage: python design/build_valkiss_frame.py
"""
import numpy as np
from PIL import Image, ImageOps
from vk_art import TMP, load, rs, save, solid, trim

N, B0, CELL, S = 1280, 140, 200, .32
INNER = B0 + 5
bg = Image.new("RGBA", (N, N)); a = np.asarray(rs(load("D-cell"), CELL, CELL)).astype(np.float32); a[..., :3] = a[..., :3] * 1.45 + 5; a[..., 3] = 240
cell = Image.fromarray(a.clip(0, 255).astype(np.uint8))
for i in range(25): bg.alpha_composite(cell, (B0 + i % 5 * CELL, B0 + i // 5 * CELL))
div = rs(load("D-divider").crop((488, 20, 505, 1566)), 6, 1000); a = np.asarray(div).astype(np.float32); a[..., :3] *= .74; div = Image.fromarray(a.astype(np.uint8))
for i in range(1, 5): bg.alpha_composite(div, (B0 + i * CELL - 3, B0))
save(bg, "bloomFrame/frame_bg", 92)

# corner bars, source pixels: top bar y 82..265, side bar x 40..230. The strips carry the same profile, 167/168 px across.
cr = solid(load("D-corner"), 150); X0, Y0 = INNER - 230 * S, INNER - 265 * S
W, H = round((N / 2 - X0) / S) + 2, round((N / 2 - Y0) / S) + 2
big = Image.new("RGBA", (W, H))
eh = solid(load("D-edge-h")); eh = eh.crop((4, eh.getbbox()[1], 2168, eh.getbbox()[3])); eh = rs(eh, eh.width * 1.096, 183)
ev = solid(load("D-edge-v")); ev = ev.crop((ev.getbbox()[0], 4, ev.getbbox()[2], 1770)); ev = rs(ev, 190, ev.height * 1.13)
J = 70
# the strips take the exact position and thickness the corner's own bars have where they meet
al = np.asarray(cr)[..., 3] > 128; ex = np.where(al[1150:1235].mean(0) > .5)[0]; ey = np.where(al[:, 1190:1245].mean(1) > .5)[0]; ex, ey = ex[ex < 300], ey[ey < 330]
vx, vw, hy, hh = int(ex[0]), int(ex[-1] - ex[0] + 1), int(ey[0]), int(ey[-1] - ey[0] + 1); print("bars", vx, vw, hy, hh, "strips", eh.size, ev.size)
def tight(im, axis):
    m = (np.asarray(im)[..., 3] > 128).mean(axis) > .5; k = np.where(m)[0]; return im.crop((0, k[0], im.width, k[-1] + 1)) if axis == 1 else im.crop((k[0], 0, k[-1] + 1, im.height))
eh = tight(eh, 1); eh = rs(eh, eh.width, hh); ev = tight(ev, 0); ev = rs(ev, vw, ev.height)
def ramp(im, axis):
    a = np.asarray(im).copy(); r = np.clip(np.arange(a.shape[1 - axis]) / J, 0, 1); a[..., 3] = (a[..., 3] * (r[None] if axis == 0 else r[:, None])).astype(np.uint8); return Image.fromarray(a)
c = cr.crop((0, 0, 1246, 1238)); big.alpha_composite(c, (0, 0))
big.alpha_composite(ramp(eh, 0).crop((0, 0, W - 1170, hh)), (1170, hy)); big.alpha_composite(ramp(ev, 1).crop((0, 0, vw, H - 1160)), (vx, 1160))
q = Image.new("RGBA", (N // 2, N // 2)); piece = rs(big, W * S, H * S); q.paste(piece, (round(X0), round(Y0)))
left = Image.new("RGBA", (N // 2, N)); left.paste(q, (0, 0)); left.paste(ImageOps.flip(q), (0, N // 2))
edge = Image.new("RGBA", (N, N)); edge.paste(left, (0, 0)); edge.paste(ImageOps.mirror(left), (N // 2, 0))
crest = trim(solid(load("D-crest"), 120)); CW = 436; crest = rs(crest, CW, CW * crest.height / crest.width)
edge.alpha_composite(crest, ((N - CW) // 2, max(0, 158 - crest.height))); save(edge, "bloomFrame/frame_edge", 93)
p = Image.new("RGBA", (N, N), (150, 120, 100, 255)); p.alpha_composite(bg); p.alpha_composite(edge); p.convert("RGB").save(TMP / "frame.jpg", quality=90)
