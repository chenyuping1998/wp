"""Scarlet Draw gameplay props (2026-12-20): batch-3 art cut for the board features and the hostess pick.

  vine_root / vine_seg / vine_top   one board cell tall each (Scarlett's vines: base-game climb, free-spin spread)
  potion_2 / potion_3 / potion_5    Delilah's potions; the blank label takes the value, drawn by the game
  splash                            the potion's splash as it lands
  sticky_ring                       the vine wreath round a sticky Wild (free spins)
  moonlock                          the moonlight column over a reel held for the Moon Respin
  card_frame                        the hostess pick card; portrait_<h> the two hostesses for it

usage: python design/build_bloom_fx.py   ->  static/assets/sprites/bloomFx/*.webp
"""
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
C = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
OUT = APP / "static/assets/sprites/bloomFx"
OUT.mkdir(parents=True, exist_ok=True)


def src(name):
    for d in ("batch3_fixed", "batch3"):
        p = C / d / f"B3-{name}.png"
        if p.exists():
            return Image.open(p).convert("RGBA")
    raise FileNotFoundError(name)


def save(im, name, height=None, width=None, q=90):
    im = im.crop(im.getbbox())
    if height:
        im = im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS)
    elif width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    im.save(OUT / f"{name}.webp", quality=q, method=6)
    print(f"{name:12s} {im.size}")


# vines: the strips are full height; one cell = 256 px tall
for n in ("vine-root", "vine-seg", "vine-top"):
    save(src(f"fx-{n}"), n.replace("-", "_"), height=256)
for v in (2, 3, 5):
    save(src(f"fx-potion-{v}"), f"potion_{v}", width=192)
save(src("fx-splash"), "splash", width=320)
save(src("fx-sticky-ring"), "sticky_ring", width=320)
save(src("fx-moonlock"), "moonlock", height=768)
save(src("ui-card-frame"), "card_frame", width=512)
for h in ("scarlett", "delilah"):
    # 12-20: Scarlett's layered figure has no upper right thigh (between the pelvis layer's fade and the stocking);
    # the fixed copy fills it from the approved poster art, aligned at scale .656 (design/source/portraits/)
    fixed = APP / "design/source/portraits" / f"{h}_restack_thigh_fixed.png"
    im = Image.open(fixed if fixed.exists() else C / "final" / h / "_restack.png").convert("RGBA")
    # head to hips: the card shows the upper 62% of the figure
    box = im.getbbox()
    im = im.crop((0, box[1], im.width, box[1] + round((box[3] - box[1]) * .62)))
    im.resize((round(im.width * 520 / im.height), 520), Image.LANCZOS).save(OUT / f"portrait_{h}.webp", quality=90, method=6)
    print(f"portrait_{h}")
