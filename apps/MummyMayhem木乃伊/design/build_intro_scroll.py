"""The feature card's scroll rods (2026-11-08), cut from the board frame's own art.

The loading-screen feature cards unroll like the scrolls in the 11-08 capture.
Rather than painting a new prop, the rod is the frame's sandstone: its bottom
corner block (a carved scarab) is the end cap, its bottom plate the shaft.
Drawn in three pieces (cap, stretched shaft, cap) so one rod fits any card width.

Writes static/assets/sprites/mummyUi/intro_rod_cap.webp and intro_rod_mid.webp.
Run with the system python (numpy, Pillow).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
FRAME = ROOT / 'static/assets/sprites/mummyFrame/frame_edge.webp'
OUT = ROOT / 'static/assets/sprites/mummyUi'
im = Image.open(FRAME).convert('RGBA')

# the bottom-left corner block, isolated from the beams running into it by an octagon
CX, CY, HALF, CH = 96, 1194, 80, 26
S = HALF * 2 + 8
crop = im.crop((CX - S // 2, CY - S // 2, CX + S // 2, CY + S // 2))
mask = Image.new('L', (S * 4, S * 4), 0)
c, h, k = S * 2, HALF * 4, CH * 4
ImageDraw.Draw(mask).polygon([(c - h + k, c - h), (c + h - k, c - h), (c + h, c - h + k), (c + h, c + h - k),
                              (c + h - k, c + h), (c - h + k, c + h), (c - h, c + h - k), (c - h, c - h + k)], fill=255)
mask = mask.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
a = np.array(crop)
a[:, :, 3] = (a[:, :, 3].astype(np.float32) * (np.array(mask).astype(np.float32) / 255)).astype(np.uint8)
Image.fromarray(a, 'RGBA').save(OUT / 'intro_rod_cap.webp', quality=92)

# the shaft: the plain middle of the bottom plate, full height, stretched at runtime
arr = np.array(im)
col = np.where(arr[1080:1280, 630, 3] > 128)[0] + 1080
top, bot = int(col.min()), int(col.max()) + 1
mid = im.crop((470, top, 790, bot))
mid.save(OUT / 'intro_rod_mid.webp', quality=92)
print('cap', S, 'mid', mid.size, 'plate rows', top, bot)

sheet = Image.new('RGBA', (900, 200), (30, 44, 52, 255))
cap = Image.open(OUT / 'intro_rod_cap.webp').convert('RGBA').resize((130, 130))
m = mid.resize((640, 96))
sheet.alpha_composite(m, (130, 52)); sheet.alpha_composite(cap, (40, 35)); sheet.alpha_composite(cap, (730, 35))
sheet.convert('RGB').save(r'C:/Users/cheny/AppData/Local/Temp/claude/93444acf5105f337/3131005f-e3b9-43c7-b6eb-9339791fb628/scratchpad/compintro/rod.jpg')
