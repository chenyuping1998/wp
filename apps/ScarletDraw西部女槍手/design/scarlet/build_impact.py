"""What flies and breaks when something heavy hits the board: 16 chips cut out of the game's own art (wood of the sign, paper of
the posters, nail, brass, leather) and the split the blow leaves in the wall. Read by components/Debris.svelte, BoardCracks.svelte.
usage: python design/scarlet/build_impact.py"""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from common import APP, save

ART = APP / "static/assets/sprites/scarlet"
CELL = 96
rnd = random.Random(7)


def art(name):
    return Image.open(ART / name).convert("RGBA")


def shard(im, box, w, h, kind):
    """a broken piece w x h px (in a cell of CELL) out of `box` of a picture, lit along its upper edge"""
    k = 4
    x0, y0, x1, y1 = box
    sw, sh = min(x1 - x0, round(w * 1.9)), min(y1 - y0, round(h * 1.9))
    x, y = rnd.randint(x0, x1 - sw), rnd.randint(y0, y1 - sh)
    tex = im.crop((x, y, x + sw, y + sh)).resize((w * k, h * k), Image.LANCZOS)
    m = Image.new("L", tex.size, 0)
    W, H = tex.size
    if kind == "wood":                                               # long, torn across the grain at both ends
        top = [(W * (.10 + .80 * i / 5), H * rnd.uniform(.02, .24)) for i in range(6)]
        low = [(W * (.90 - .80 * i / 5), H * rnd.uniform(.72, .98)) for i in range(6)]
        pts = [(0, H * rnd.uniform(.3, .6)), *top, (W, H * rnd.uniform(.35, .65)), (W * .86, H * .55), *low, (W * .13, H * .62)]
    elif kind == "paper":                                            # a torn strip: one straight edge, one ragged
        pts = [(W * .04, H * .1), (W * .55, 0), (W, H * .22), (W * .8, H * .5), (W * .9, H * .8), (W * .6, H * .66), (W * .42, H), (W * .25, H * .7), (0, H * .8)]
    else:
        n = 9
        pts = [(W / 2 + W / 2 * rnd.uniform(.62, 1) * math.cos(a), H / 2 + H / 2 * rnd.uniform(.62, 1) * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n))]
    ImageDraw.Draw(m).polygon(pts, fill=255)
    a = np.asarray(tex).astype(np.float32)[..., :3]
    edge = np.asarray(m).astype(np.float32) / 255
    up = np.clip(edge - np.asarray(ImageChops.offset(m, 0, k * 2)).astype(np.float32) / 255, 0, 1)
    down = np.clip(edge - np.asarray(ImageChops.offset(m, 0, -k * 2)).astype(np.float32) / 255, 0, 1)
    light = np.array([255, 222, 160] if kind != "leather" else [214, 130, 82], np.float32)
    a = a * (1.22 if kind == "wood" else 1.05)
    a = a * (1 - .55 * down[..., None])
    a = a + (light - a) * .6 * up[..., None]
    if kind == "paper":                                              # curled: the far half turns from the light
        a = a * (1.0 - .5 * np.linspace(0, 1, W)[None, :, None] ** 1.5)
    out = Image.fromarray(np.dstack([np.clip(a, 0, 255), edge * 255]).astype(np.uint8), "RGBA")
    return out.resize((w, h), Image.LANCZOS)


sign, tally, poster = art("ui/fs_sign.webp"), art("play/tally.webp"), art("symbols/b1.webp")
WOOD, PAPER, HIDE = (300, 460, 1050, 660), (70, 225, 310, 320), (66, 200, 106, 480)
cells = [shard(sign, WOOD, w, h, "wood") for w, h in ((88, 17), (76, 22), (64, 15), (52, 20), (40, 13), (84, 12), (34, 17))]
cells += [shard(poster, PAPER, w, h, "paper") for w, h in ((44, 20), (30, 26), (34, 14))]
nail = poster.crop((174, 4, 218, 52)).resize((176, 192), Image.LANCZOS)   # head and shank only, not the paper behind it
m = Image.new("L", nail.size, 0)
ImageDraw.Draw(m).ellipse((14, 2, 156, 66), fill=255)
ImageDraw.Draw(m).polygon([(62, 40), (110, 40), (98, 150), (86, 188), (76, 150)], fill=255)
nail.putalpha(ImageChops.multiply(nail.getchannel("A"), m))
nail = nail.resize((44, 48), Image.LANCZOS)
cells += [nail]
for cx, cy in ((189, 288), (792, 288)):                              # the rivets of the brass field
    r = 24
    c = tally.crop((cx - r, cy - r, cx + r, cy + r)).resize((34, 34), Image.LANCZOS)
    m = Image.new("L", (136, 136), 0)
    ImageDraw.Draw(m).ellipse((6, 6, 130, 130), fill=255)
    c.putalpha(m.resize((34, 34), Image.LANCZOS))
    cells += [c]
cells += [shard(art("play/noon_lane.webp"), HIDE, w, h, "leather") for w, h in ((21, 40), (21, 28), (18, 46))]
sheet = Image.new("RGBA", (CELL * 4, CELL * 4), (0, 0, 0, 0))
for i, c in enumerate(cells):
    sheet.alpha_composite(c, (i % 4 * CELL + (CELL - c.width) // 2, i // 4 * CELL + (CELL - c.height) // 2))
save(sheet, "fx/chips.webp", 90)

# ---- the split: arms run out from the blow, fork, and break into a few crossing pieces
N = 1536
mask = Image.new("L", (N, N), 0)
pen = ImageDraw.Draw(mask)


def arm(x, y, a, length, width, fork=True):
    """one split: long straight pieces that jink left and right, tapering to nothing, forking forwards"""
    done, side = 0, rnd.choice((-1, 1))
    while done < length:
        step = min(length - done + 1, N * rnd.uniform(.035, .085))
        b = a + side * rnd.uniform(.12, .5)
        side = -side
        nx, ny = x + math.cos(b) * step, y + math.sin(b) * step
        w0, w1 = width * (1 - done / length) ** .9, width * max(0, 1 - (done + step) / length) ** .9
        px, py = -math.sin(b), math.cos(b)
        pen.polygon([(x + px * w0, y + py * w0), (nx + px * w1, ny + py * w1), (nx - px * w1, ny - py * w1), (x - px * w0, y - py * w0)], fill=255)
        done += step
        if fork and .12 < done / length < .75 and rnd.random() < .55:
            arm(nx, ny, b + side * rnd.uniform(.45, .8), (length - done) * rnd.uniform(.35, .7), w1 * .7, False)
        x, y = nx, ny


angles = [2 * math.pi * (i + rnd.uniform(-.28, .28)) / 9 for i in range(9)]
for a in angles:
    arm(N / 2, N / 2, a, N * rnd.choice((.24, .33, .44)) * rnd.uniform(.9, 1.1), N * .0115)
for i, a in enumerate(angles):                                       # pieces knocked out round the blow, between two arms
    b = angles[(i + 1) % 9] + (2 * math.pi if i == 8 else 0)
    r = N * rnd.uniform(.07, .15)
    if rnd.random() < .75:
        p = [(N / 2 + math.cos(u) * q, N / 2 + math.sin(u) * q) for u, q in ((a, r), ((a + b) / 2, r * .86), (b, r * 1.08), ((a + b) / 2, r * .86 - N * .012))]
        pen.polygon(p, fill=255)
g = np.asarray(mask.resize((512, 512), Image.LANCZOS)).astype(np.float32) / 255
lit = np.clip(np.roll(np.roll(g, 2, 0), 1, 1) - g, 0, 1)               # the lower lip of the split catches the lamps
soft = np.asarray(mask.resize((512, 512), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255
rgb = np.zeros((512, 512, 3), np.float32) + np.array([10, 3, 2], np.float32)
rgb = rgb + (np.array([214, 132, 74], np.float32) - rgb) * lit[..., None]
alpha = np.clip(np.maximum(g, lit * .85) + .45 * soft * (1 - g), 0, 1)
save(Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA"), "fx/split.webp", 88)
