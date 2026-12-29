"""Painted frame for the HTML panels (buy menu, pay table, rules, settings, auto spin, buy confirm, bet list), 2026-12-09.
Stone 「面板＋背景都改」: every panel hangs in the studio rack the reels sit in, as Sumo Monkey's panels hang in its
reel housing (11-24, passed review 12-03). Only the game's painted parts, no new generated art:
  ssPanel/panel_frame.webp  the rack (staticShiftUi1104/board_frame.png): its rounded screwed corner, and for the edges
                            the plain hatched steel of the side rails (above the VU meters), mirrored end to end so the
                            repeats meet; an ink line closes the inside. The rack's own speakers, nameplate, VU meters
                            and faders are left out: a CSS border-image repeats each edge (round), and they would repeat.
    /Applications/anaconda3/bin/python3 design/build_panel_frame_1209.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
SRC = APP / 'design/frame_src_png/board_frame.png'
OUT = APP / 'static/assets/sprites/ssPanel/panel_frame.webp'
rack = Image.open(SRC).convert('RGBA')
B = 118                     # the side rail's width (its inner ink at x=118 / 1521)
S = 760                     # the assembled square
strip = rack.crop((0, 176, B, 346))          # left rail, plain hatched steel above the VU meter
L = S - 2 * B
tiles = []
n = int(np.ceil(L / strip.height))
for i in range(n):
    tiles.append(np.asarray(strip if i % 2 == 0 else strip.transpose(Image.FLIP_TOP_BOTTOM)))
left = Image.fromarray(np.vstack(tiles)[:L])
out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
out.alpha_composite(left, (0, B))
out.alpha_composite(left.transpose(Image.FLIP_LEFT_RIGHT), (S - B, B))
top = left.rotate(-90, expand=True)          # outer ink (the rail's left side) turns to the top
out.alpha_composite(top, (B, 0))
out.alpha_composite(top.transpose(Image.FLIP_TOP_BOTTOM), (B, S - B))
# corners: the side rail running on up (plain steel), the outer ink closed along its top, and only the rack's own
# rounded corner with its screw laid over it (a larger crop of the rack's corner brings in the speaker's rim, the red
# lamp or a knob's edge)
W, H = rack.size
base = strip.crop((0, 0, B, B)).copy()
bd = ImageDraw.Draw(base)
bd.rectangle((0, 0, B - 1, 5), fill=(21, 25, 31, 255))
C = 66
screw = rack.crop((0, 0, C, C))
corner = base.copy()
corner.alpha_composite(screw, (0, 0))
out.alpha_composite(corner, (0, 0))
out.alpha_composite(corner.transpose(Image.FLIP_LEFT_RIGHT), (S - B, 0))
out.alpha_composite(corner.transpose(Image.FLIP_TOP_BOTTOM), (0, S - B))
out.alpha_composite(corner.transpose(Image.ROTATE_180), (S - B, S - B))
# the inner ink line all round (the rack's own is 5-6 px)
d = ImageDraw.Draw(out)
d.rectangle((B - 6, B - 6, S - B + 5, S - B + 5), outline=(21, 25, 31, 255), width=6)
out = out.resize((S // 2, S // 2), Image.LANCZOS)
out.save(OUT, quality=90, method=6)
print(OUT, out.size, 'slice', B // 2)
