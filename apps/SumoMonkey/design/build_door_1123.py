"""FG transition door + noren from the game's own painted parts (Stone 2026-11-23 「好」 to replacing the flat
transition doors; review 5.7 "Low quality assets"). The doors were one flat cream rectangle with a hairline rule
(sumoScene/door.png, left over from the Sushi Monkey print style) and the noren a row of flat cream tiles.

door.png (1400x1080, the LEFT door; its meeting stile is the right edge, TransitionAnimation mirrors it for the
right door): vertical planks cut from the board frame's painted posts (sumoFrame/frame_edge.png), the same frame
nine-sliced around them (iron corners, shimenawa + shide on top, rope at the foot), and half of the Prize Medallion
on the meeting stile, so the two doors close into one whole crest.
noren.png (1920x420): eight cloth strips cut from the painted nobori (salmon / ivory, each with its circle mon)
hanging from the painted shimenawa.
Originals are kept in design/_backup_door_1123/. Re-runs from the same sources (random seed fixed).
    /Applications/anaconda3/bin/python3 design/build_door_1123.py"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance
APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
OUT = SP / 'sumoScene'
BK = APP / 'design/_backup_door_1123'
BK.mkdir(exist_ok=True)
for n in ('door.png', 'noren.png'):
    if not (BK / n).exists():
        shutil.copyfile(OUT / n, BK / n)
rng = np.random.default_rng(1123)
frame = Image.open(SP / 'sumoFrame/frame_edge.png').convert('RGBA')
W, H = 1400, 1080

# ---- planks: segments of the two posts, above and below their salmon wrap
segs = []
for x0, x1 in ((66, 138), (1144, 1213)):
    for y0, y1 in ((205, 532), (648, 1078)):
        segs.append(frame.crop((x0, y0, x1, y1)))
PW = 80
door = Image.new('RGBA', (W, H), (0, 0, 0, 0))
x = 0
while x < W:
    y = -int(rng.integers(0, 200))
    while y < H:
        s = segs[int(rng.integers(0, len(segs)))]
        if rng.random() < .5: s = s.transpose(Image.FLIP_TOP_BOTTOM)
        if rng.random() < .5: s = s.transpose(Image.FLIP_LEFT_RIGHT)
        s = s.resize((PW, round(s.height * PW / s.width)), Image.LANCZOS)
        s = ImageEnhance.Brightness(s).enhance(float(rng.uniform(.93, 1.04)))
        door.alpha_composite(s, (x, y))
        # a butt joint, drawn: an ink line with a pale lip under it, so the grain change reads as two boards
        if 0 < y < H:
            j = Image.new('RGBA', (PW - 8, 4), (40, 40, 40, 200)); door.alpha_composite(j, (x + 4, y))
            l = Image.new('RGBA', (PW - 8, 2), (250, 240, 220, 120)); door.alpha_composite(l, (x + 4, y + 4))
        y += s.height - 3
    x += PW - 4
# a fill behind any seam pixel the posts leave transparent (their rounded ends)
base = Image.new('RGBA', (W, H), (214, 196, 168, 255)); base.alpha_composite(door); door = base

# ---- the frame, nine-sliced: corners as drawn, edges stretched along their length only
C = 150
def piece(box, size):
    return frame.crop(box).resize(size, Image.LANCZOS)
door.alpha_composite(piece((60, 200, 60 + 96, 1080), (96, H - 2 * C)), (0, C))                    # left post
door.alpha_composite(piece((1140, 200, 1140 + 96, 1080), (96, H - 2 * C)), (W - 96, C))          # right post (meeting stile)
door.alpha_composite(piece((200, 56, 1080, 56 + 110), (W - 2 * C, 110)), (C, 0))                 # top rail + shide
door.alpha_composite(piece((250, 1118, 1030, 1222), (W - 2 * C, 104)), (C, H - 104))             # foot rope
for box, at in (((56, 56, 56 + C, 56 + C), (0, 0)), ((1224 - C, 56, 1224, 56 + C), (W - C, 0)),
                ((56, 1224 - C, 56 + C, 1224), (0, H - C)), ((1224 - C, 1224 - C, 1224, 1224), (W - C, H - C))):
    door.alpha_composite(frame.crop(box), at)

# ---- half the Prize Medallion on the meeting stile
med = Image.open(SP / 'sumoSymbols/p.png').convert('RGBA')
D = 560
med = med.resize((D, D), Image.LANCZOS)
sh = Image.new('RGBA', med.size, (40, 40, 40, 0)); sh.putalpha(med.getchannel('A').point(lambda v: int(v * .35)))
door.alpha_composite(sh, (W - D // 2 + 10, H // 2 - D // 2 + 14))
door.alpha_composite(med, (W - D // 2, H // 2 - D // 2))
door = door.crop((0, 0, W, H))
door.save(OUT / 'door.png', optimize=True)

# ---- noren
NW, NH = 1920, 420
noren = Image.new('RGBA', (NW, NH), (0, 0, 0, 0))
cloth = [Image.open(SP / f'sumoV9/nobori_{c}.png').convert('RGBA').crop((33, 62, 186, 360)) for c in ('salmon', 'ivory')]
SWD, GAP = 230, 10
for i in range(8):
    c = cloth[i % 2].resize((SWD, NH - 26), Image.LANCZOS)
    noren.alpha_composite(c, (i * (SWD + GAP) + 5, 26))
rope = Image.open(SP / 'sumoV9/shide_rope.png').convert('RGBA')
# a slimmer rope: four short swags along the lintel, the strips' mon circles stay clear below it
RW = NW // 4 + 12
rope = rope.resize((RW, round(rope.height * RW / rope.width * .7)), Image.LANCZOS)
for k in range(4):
    noren.alpha_composite(rope, (k * (NW // 4) - 6, 0))
noren.save(OUT / 'noren.png', optimize=True)

# ---- preview: the shut doors (left + mirrored right) under the noren, at 1440x900
P = Image.new('RGB', (1440, 900), (60, 60, 60))
sc = max(900 / 1080, 720 / 1400)
d = door.resize((round(W * sc), round(H * sc)), Image.LANCZOS)
P.paste(d, (720 - d.width, 450 - d.height // 2), d)
dm = d.transpose(Image.FLIP_LEFT_RIGHT); P.paste(dm, (720, 450 - dm.height // 2), dm)
ns = max(1440 / 1920, 900 * .3 / 420); nr = noren.resize((round(NW * ns), round(NH * ns)), Image.LANCZOS)
P.paste(nr, (720 - nr.width // 2, 0), nr)
P.save(APP / 'design/qa/review_1123/door_preview.jpg', quality=88)
print('ok')
