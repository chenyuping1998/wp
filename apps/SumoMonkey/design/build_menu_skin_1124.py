"""Painted skin for the HTML panels (buy menu, pay table, settings, bet menu, auto spin, confirm), 2026-11-24, after
review 5.7 "Low quality assets" (the menus read as web forms: flat cream boxes, hairline rules, flat buttons).
Only the game's own painted parts, no new generated art:
  sumoUi/panel_frame.png   the board frame (sumoFrame/frame_edge.png) cropped to its painted edge and halved: wood
                           posts, iron corners, shimenawa + shide on top, rope at the foot. Used as a CSS border-image
                           (slice 84, see Modals.svelte), so it is the same housing as the reels.
  sumoUi/card_frame.png    the same frame at a third of that, posts only on all four sides (no shide/rope), for the
                           two buy cards inside the panel.
  sumoUi/panel_paper.jpg   the board's old paper (design/_unused_static_1124/frame_bg.png), the panel ground.
Buttons, chips and pay rows use the Prize Medallion slips (build_board_wells_1124.py) as border-images.
    /Applications/anaconda3/bin/python3 design/build_menu_skin_1124.py"""
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
OUT = SP / 'sumoUi'
frame = Image.open(SP / 'sumoFrame/frame_edge.png').convert('RGBA')
edge = frame.crop((56, 56, 1224, 1224))                      # the painted housing, 1168 square
# the panel's sides are repeated (border-image-repeat: round), so the salmon wrap half way down each post would
# repeat too: paint it over with the same post's plain wood from above it
ea = np.asarray(edge).copy()
for x0, x1 in ((0, 100), (1068, 1168)):
    ea[468:600, x0:x1] = ea[200:332, x0:x1]
edge = Image.fromarray(ea)
edge.resize((584, 584), Image.LANCZOS).save(OUT / 'panel_frame.png', optimize=True)

# card frame: wood posts on four sides + the iron corners, no shide or rope (it sits inside the big frame)
S = 1168
card = Image.new('RGBA', (S, S), (0, 0, 0, 0))
post = frame.crop((66, 205, 138, 1078))                      # left post above + below its wrap, as one strip
post = Image.fromarray(np.vstack([np.asarray(frame.crop((66, 205, 138, 532))), np.asarray(frame.crop((66, 648, 138, 1078)))]))
T = 72
side = post.resize((T, S), Image.LANCZOS)
card.alpha_composite(side, (10, 0))
card.alpha_composite(side.transpose(Image.FLIP_LEFT_RIGHT), (S - 10 - T, 0))
top = side.rotate(90, expand=True)
card.alpha_composite(top, (0, 10))
card.alpha_composite(top.transpose(Image.FLIP_TOP_BOTTOM), (0, S - 10 - T))
C = 150
for box, at in (((56, 56, 56 + C, 56 + C), (0, 0)), ((1224 - C, 56, 1224, 56 + C), (S - C, 0)),
                ((56, 1224 - C, 56 + C, 1224), (0, S - C)), ((1224 - C, 1224 - C, 1224, 1224), (S - C, S - C))):
    piece = frame.crop(box)
    # only the iron bracket itself: drop the rail/rope/post pixels the corner box also holds (the posts are drawn)
    a = np.asarray(piece).astype(int)
    iron = (np.abs(a[..., 0] - a[..., 2]) < 26) & (a[..., :3].mean(2) < 150) & (a[..., 3] > 0)
    from scipy import ndimage as ndi
    lab, n = ndi.label(ndi.binary_closing(iron, iterations=3))
    if n:
        sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
        keep = lab == (int(np.argmax(sizes)) + 1)
        keep = ndi.binary_fill_holes(ndi.binary_dilation(keep, iterations=4))
        b = a.copy(); b[..., 3] = np.where(keep, b[..., 3], 0)
        card.alpha_composite(Image.fromarray(b.astype(np.uint8)), at)
card.resize((390, 390), Image.LANCZOS).save(OUT / 'card_frame.png', optimize=True)

paper = Image.open(APP / 'design/_unused_static_1124/frame_bg.png').convert('RGB').crop((150, 150, 1130, 1130))
paper.resize((900, 900), Image.LANCZOS).save(OUT / 'panel_paper.jpg', quality=86)
# CSS slips (border-image): the Prize Medallion slip with its middle repainted plain, so a tall row or rules section
# can stretch the centre without smearing the plaque's grain strokes; the torn rim and curled corners stay drawn
from scipy import ndimage as ndi
ptex = np.asarray(Image.open(OUT / 'panel_paper.jpg').convert('RGB').resize((314, 201))).astype(float)
for src, dst in (('p_slip_paper.png', 'slip_css.png'), ('p_slip_copper.png', 'slip_css_copper.png')):
    a = np.asarray(Image.open(SP / 'sumoSymbols' / src).convert('RGBA')).astype(float)
    body = ndi.binary_fill_holes(a[..., 3] > 200)
    inner = ndi.binary_erosion(body, iterations=11)
    ref = inner & (a[..., :3].mean(2) > 120)
    med = np.median(a[..., :3][ref], axis=0)
    fill = ptex / ptex.mean((0, 1)) * med
    soft = ndi.gaussian_filter(inner.astype(float), 2)
    a[..., :3] = a[..., :3] * (1 - soft[..., None]) + fill * soft[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT / dst, optimize=True)
print('ok')
