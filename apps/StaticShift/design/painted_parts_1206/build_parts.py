"""Static Shift painted parts (2026-12-06) — replace the three code-drawn frames
(check_review_tags 'border effects': SymbolWinAnim, Anticipation, FreeSpinCounter)
with images composited ONLY from the game's own painted art:

  win_frame_hi.png / win_frame_lo.png  the symbol cards' own frames (frame_hi / frame_lo) relit amber,
                                       the studio's ON-AIR lamp colour, worn while a card wins
  fs_ticket.png / fs_ticket_top.png    the Bonus channel card (card_bonus) with its tape deck painted out
                                       by the card's own paper, nine-sliced to the counter's 280x224 (2x);
                                       the top-rung twin has the console metal relit amber
  vu_on.png / vu_off.png               one VU lamp cut from card_bonus (lit) and the same lamp dark
  tease_rail.png                       card_bonus's left VU column + knob as a full-reel-height rail (2x)
  tease_frame.png                      frame_hi relit amber, nine-sliced to one reel (140 x 560, 2x)
  tease_wash.png                       the cell card paper tinted amber, one reel, for the pulsing wash

Mirror of the geometry: src/components/{SymbolWinAnim,Anticipation,FreeSpinCounter}.svelte name these sizes.
    /Applications/anaconda3/bin/python3 design/painted_parts_1206/build_parts.py
"""
from pathlib import Path
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[2]
SP = APP / 'static/assets/sprites'
OUT = SP / 'staticShiftUi1206'; OUT.mkdir(exist_ok=True)
AMBER = np.array([231, 170, 83], float) / 255  # 0xe7aa53, the game's amber

def load(p): return Image.open(SP / p).convert('RGBA')

def relight(im, keep_ink=0.22, gain=1.12):
    """Recolour light/mid pixels to amber keeping the painted shading (ink lines stay ink).
    The shading is normalised over the non-ink pixels, so a cream frame and an indigo frame both
    come out the same lamp amber (gain sets how hot the brightest paint gets)."""
    a = np.asarray(im).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3:]
    lum = (rgb @ np.array([0.299, 0.587, 0.114]))[..., None]
    body = (lum[..., 0] > keep_ink + 0.1) & (al[..., 0] > 0.5)
    lo, hi = np.percentile(lum[..., 0][body], [5, 97]) if body.any() else (0.3, 0.9)
    ln = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
    tinted = np.clip(AMBER * (0.62 + 0.5 * ln * gain) + (ln ** 4) * 0.12, 0, 1)
    w = np.clip((lum - keep_ink) / 0.18, 0, 1)  # ink (dark) stays as painted
    out = rgb * (1 - w) + tinted * w
    return Image.fromarray((np.concatenate([out, al], -1) * 255).round().astype(np.uint8), 'RGBA')

def nine(src, box, border, size):
    """nine-slice src.crop(box) with borders (l,t,r,b) to size (w,h)."""
    im = src.crop(box); W, H = im.size; l, t, r, b = border; tw, th = size
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    xs = [(0, l, 0, l), (l, W - r, l, tw - r), (W - r, W, tw - r, tw)]
    ys = [(0, t, 0, t), (t, H - b, t, th - b), (H - b, H, th - b, th)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if sx1 > sx0 and sy1 > sy0 and dx1 > dx0 and dy1 > dy0:
                out.alpha_composite(im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
    return out

# 1) win frames ------------------------------------------------------------------------------------------
for n in ('hi', 'lo'):
    relight(load(f'staticShiftSymbols1113/frame_{n}.png')).save(OUT / f'win_frame_{n}.png')

# 2) Bonus channel card without its tape deck ----------------------------------------------------------------
card = load('staticShiftUi/card_bonus.png')  # 640x420
a = np.asarray(card).copy()
# the tape deck sits at x 230-406, y 122-282: paint it out with the clean paper right above it (y 42-119, under
# the octagon's top ink) and right below it (y 286-375, above the bottom ink), same columns, cross-faded at the seam
DECK = (226, 119, 410, 285)
src = np.asarray(card).astype(float)
top_band = src[42:119, DECK[0]:DECK[2]]
bot_band = src[286:375, DECK[0]:DECK[2]]
H = DECK[3] - DECK[1]
fill = np.concatenate([top_band, bot_band], 0)[:H]
seam, F = top_band.shape[0], 12
for i in range(-F, F):  # soften the join: blend each row with its mirror across the seam
    r = seam + i
    if 0 <= r < H:
        t = (i + F) / (2 * F)
        fill[r] = top_band[min(seam - 1, seam - 1 - abs(i))] * (1 - t) + bot_band[min(bot_band.shape[0] - 1, abs(i))] * t if i < 0 else fill[r]
a[DECK[1]:DECK[3], DECK[0]:DECK[2]] = fill.round().astype(np.uint8)
clean = Image.fromarray(a, 'RGBA')
clean.save(Path(__file__).resolve().parent / '_card_clean_check.png')  # debug, not shipped
# nine-slice to the counter: 280x224 game units at 2x; columns (VU + knob) and the octagon corners kept whole
BORDER = (100, 62, 100, 62)
ticket = nine(clean, (0, 0, 640, 420), BORDER, (560, 448))
ticket.save(OUT / 'fs_ticket.png')
# top rung: the console metal relit amber, paper and lamps as painted
metal = np.asarray(ticket).astype(float) / 255
rgb = metal[..., :3]
blue = (rgb[..., 2] - rgb[..., 0] > 0.08) & (rgb[..., 2] > 0.35) & ~((rgb[..., 0] > 0.7) & (rgb[..., 1] > 0.7))
lav = (rgb[..., 0] > 0.72) & (rgb[..., 1] > 0.70) & (rgb[..., 2] > 0.80)
mask = blue & ~lav
lit = np.asarray(relight(ticket, keep_ink=0.18, gain=1.18)).astype(float) / 255
out = metal.copy(); out[mask] = lit[mask]
Image.fromarray((out * 255).round().astype(np.uint8), 'RGBA').save(OUT / 'fs_ticket_top.png')

# 3) VU lamps -------------------------------------------------------------------------------------------------
# left column lamps: x 33-54, pitch ~19 from y 91 (orange at the top, green at the bottom); take a green one
lamp = card.crop((31, 241, 57, 264))  # one green lamp with its dark socket
lamp.save(OUT / 'vu_on.png')
la = np.asarray(lamp).astype(float); la[..., :3] = la[..., :3] * 0.22 + np.array([22, 25, 31]) * 0.78
Image.fromarray(la.round().astype(np.uint8), 'RGBA').save(OUT / 'vu_off.png')

# 4) (no rail: the reels sit edge to edge, a rail beside one would cover its neighbours)

# 5) tease frame + wash ------------------------------------------------------------------------------------------
fh = relight(load('staticShiftSymbols1113/frame_hi.png'), gain=1.2)
nine(fh, (0, 0, 512, 512), (40, 40, 40, 40), (280, 1120)).save(OUT / 'tease_frame.png')
cc = load('staticShiftUi1104/cell_card.png')  # lavender paper card 280x280
paper = cc.crop((30, 30, 250, 250)).resize((280, 1120), Image.LANCZOS)
pa = np.asarray(paper).astype(float) / 255
lum = (pa[..., :3] @ np.array([0.299, 0.587, 0.114]))[..., None]
lo, hi = np.percentile(lum, [3, 99.5])
ln = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)  # bring the paper grain out before tinting
pa[..., :3] = np.clip(AMBER * (0.84 + 0.24 * ln), 0, 1)
Image.fromarray((pa * 255).round().astype(np.uint8), 'RGBA').save(OUT / 'tease_wash.png')
print('wrote', sorted(p.name for p in OUT.iterdir()))
