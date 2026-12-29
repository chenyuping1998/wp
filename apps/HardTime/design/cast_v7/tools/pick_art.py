"""The pictures of the inmate pick screen and the bar's switch button (static/assets/sprites/hardTimePick/), from the same assembled drawings the rigs use.
Run again whenever one of them changes:   /Applications/anaconda3/bin/python3 -I design/cast_v7/tools/pick_art.py [prisoner digger bruiser]"""
import sys, os
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageChops
R = Path(__file__).resolve().parents[3]; O = R / 'static/assets/sprites/hardTimePick'
SRC = {'prisoner': ('design/cast_v6/src/prisoner/full.png', False), 'digger': ('design/cast_v7/digger/assembled.png', False), 'bruiser': ('design/cast_v7/bruiser/assembled.png', True)}      # mirrored: he faces the board
HEAD = {'prisoner': (164, 68, 209), 'digger': (190, 66, 196), 'bruiser': (288, 74, 236)}      # centre x, y and side of the bust square, in the card picture
for who in sys.argv[1:] or SRC:
    p, flip = SRC[who]; i = Image.open(R / p).convert('RGBA'); i = i.crop(i.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox()); i = ImageOps.mirror(i) if flip else i      # what can be seen: a few alpha-1 specks under his shoes once made him smaller and lifted him off the floor
    H = 960; w = round(i.width * H / i.height); c = Image.new('RGBA', (w + 8, H + 8), (0, 0, 0, 0)); c.paste(i.resize((w, H), Image.LANCZOS), (4, 4)); c.save(O / f'{who}.webp', quality=88, method=6)
    cx, cy, side = HEAD[who]; i = Image.open(O / f'{who}.webp').convert('RGBA'); b = Image.new('RGBA', (side, side), (0, 0, 0, 0)); b.paste(i, (side // 2 - cx, 4 - max(0, cy - side // 2 + 30)), i)
    b = b.resize((176, 176), Image.LANCZOS); g = Image.new('L', (176, 176), 255); d = ImageDraw.Draw(g)
    for y in range(130, 176): d.line((0, y, 176, y), fill=max(0, int(255 * (1 - (y - 130) / 42))))      # shoulders fade into the plate instead of ending on a cut
    b.putalpha(ImageChops.multiply(b.getchannel('A'), g)); b.save(O / f'{who}_head.webp', quality=90, method=6); print(who, c.size, os.path.getsize(O / f'{who}.webp'), os.path.getsize(O / f'{who}_head.webp'))
