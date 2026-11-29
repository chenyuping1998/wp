"""The feature card's scroll rods (2026-11-08), cut from the board frame's own art.

Same three-piece rod as Mummy Mayhem (cap, stretched shaft, cap), in this game's
hardware: the frame's copper pipe is the shaft, turned horizontal, and its
steel pipe clamp is the end cap.

Writes static/assets/sprites/voltUi/intro_rod_cap.webp and intro_rod_mid.webp.
Run with the system python (numpy, Pillow).
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FRAME = ROOT / 'static/assets/sprites/voltFrame/frame_edge.webp'
OUT = ROOT / 'static/assets/sprites/voltUi'
im = Image.open(FRAME).convert('RGBA')

# the straight run of pipe (measured: copper columns 40..73, rows 520..800)
mid = im.crop((40, 520, 74, 800)).rotate(90, expand=True)
mid.save(OUT / 'intro_rod_mid.webp', quality=92)

# the clamp (measured: columns 29..98, rows 381..426), turned the same way and
# centred on a square canvas, because the runtime draws the cap square
clamp = im.crop((29, 381, 99, 427)).rotate(90, expand=True)
S = max(clamp.size)
cap = Image.new('RGBA', (S, S), (0, 0, 0, 0))
cap.alpha_composite(clamp, ((S - clamp.width) // 2, (S - clamp.height) // 2))
cap.save(OUT / 'intro_rod_cap.webp', quality=92)
print('mid', mid.size, 'cap', cap.size)
