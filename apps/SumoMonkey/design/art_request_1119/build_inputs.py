"""Reference inputs for the 2026-11-19 review art order (Codex generates only).

Writes design/art_request_1119/inputs/:
  plate_mg_1920.png / plate_fg_1920.png   current backdrops (what to edit)
  ctx_*.png                                crops of the backdrop, magenta box = where the object goes / its size
  guide_portrait.png                       1080x1920 layout guide: magenta = keep empty (board, cast, controls)
  cast_mg.png / cast_fg.png                current approved figures on ivory (identity + rest pose for key 1/8)
  ref_style.png                            board frame + premium symbols + BUY BONUS plank (material to match)
  ref_plaque_size.png                      the plaque canvas with the amount well the game needs
Re-runs safely; reads only game assets.
"""
from pathlib import Path
from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / 'inputs'
OUT.mkdir(exist_ok=True)
SPR = APP / 'static/assets/sprites'
MAG = (255, 0, 255)
IVORY = (239, 234, 220)

mg = Image.open(SPR / 'sumoBackground/bg_base.png').convert('RGB')
fg = Image.open(SPR / 'sumoBackground/bg_feature.png').convert('RGB')
mg.save(OUT / 'plate_mg_1920.png')
fg.save(OUT / 'plate_fg_1920.png')


def ctx(name, plate, crop, boxes):
    im = plate.crop(crop).copy()
    d = ImageDraw.Draw(im)
    for (x0, y0, x1, y1) in boxes:
        d.rectangle((x0 - crop[0], y0 - crop[1], x1 - crop[0], y1 - crop[1]), outline=MAG, width=6)
    im.save(OUT / f'ctx_{name}.png')


# plate coordinates measured on bg_base.png (1920x1080)
ctx('tassel', mg, (300, 0, 620, 360), [(380, 100, 470, 280)])               # roof-corner tassel (left; right is mirrored at x~1492)
ctx('lanterns', mg, (0, 220, 400, 540), [(10, 270, 330, 500)])              # balcony lantern row (left; right mirrored)
ctx('crowd', mg, (0, 440, 420, 720), [(0, 480, 340, 670)])                  # left balcony spectators
ctx('nobori', mg, (360, 240, 700, 960), [(470, 300, 552, 900)])             # tall banner between the BUY sign and the board
ctx('roofbeam', mg, (440, 0, 1480, 200), [(560, 60, 1360, 140)])            # sparrows perch / hop along this beam
ctx('shide', mg, (0, 0, 640, 200), [(20, 20, 600, 150)])                    # paper streamer garland across the top corner

# portrait guide (1080x1920): what the 390x844 game shows, scaled to the plate
g = Image.new('RGB', (1080, 1920), IVORY)
d = ImageDraw.Draw(g)
d.rectangle((120, 600, 960, 1290), fill=MAG)      # reels + frame
d.rectangle((560, 330, 1000, 600), fill=MAG)      # rikishi, waist-up above the frame (right)
d.rectangle((0, 1330, 1080, 1920), fill=MAG)      # bet controls (floor behind them stays quiet)
d.rectangle((0, 0, 1080, 90), outline=MAG, width=6)  # clock + logo strip (keep calm, no big shapes)
g.save(OUT / 'guide_portrait.png')

for c in ('mg', 'fg'):
    full = Image.open(APP / f'design/sumo_cast/{c}/full.png').convert('RGBA')
    bg = Image.new('RGBA', full.size, IVORY + (255,))
    bg.alpha_composite(full)
    bg.convert('RGB').save(OUT / f'cast_{c}.png')

# material reference: the painted frame, two premiums and the BUY plank
frame = Image.open(SPR / 'sumoFrame/frame_edge.png').convert('RGBA').resize((640, 640))
sheet = Image.new('RGBA', (1600, 700), IVORY + (255,))
sheet.alpha_composite(frame, (20, 30))
x = 700
for key in ('h1', 'h2'):
    p = next((q for q in (SPR / 'sumoSymbols').glob(f'{key}*.png')), None)
    if p:
        s = Image.open(p).convert('RGBA'); s.thumbnail((300, 300)); sheet.alpha_composite(s, (x, 60)); x += 320
buy = SPR / 'sumoUi/buybonus_plate.png'
if buy:
    b = Image.open(buy).convert('RGBA'); b.thumbnail((560, 240)); sheet.alpha_composite(b, (700, 420))
sheet.convert('RGB').save(OUT / 'ref_style.png')

# plaque well guide: 1600x900, amount well (ivory) must stay clean for runtime digits
pg = Image.new('RGB', (1600, 900), MAG)
d = ImageDraw.Draw(pg)
d.rectangle((330, 470, 1270, 700), fill=IVORY, outline=(40, 40, 40), width=4)
pg.save(OUT / 'ref_plaque_size.png')
print('inputs:', sorted(p.name for p in OUT.iterdir()))
