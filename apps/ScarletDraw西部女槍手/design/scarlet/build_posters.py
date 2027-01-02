"""Bounty posters by face value: SD-E-B-1..3 -> scarlet/symbols/b1..b3.webp (384). Prints where the prize band sits (cell fractions)."""
from common import *
BAND = {1: (.5, .715), 2: (.5, .71), 3: (.37, .72)}      # fraction of the source picture, read off the art
for n in (1, 2, 3):
    im = trim(src(f"E-B-{n}"))
    k = 372 / max(im.size)
    im = scaled(im, k)
    out = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
    out.alpha_composite(im, ((384 - im.width) // 2, (384 - im.height) // 2))
    save(out, f"symbols/b{n}.webp", 92)
    print(n, im.size)
