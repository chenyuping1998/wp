"""The bet bar from the game's own painted parts (Stone 2026-11-24 picked 「照示意換」 on 選項_下注列_1124.jpg; review
5.7 diagnosis item 1: flat cream strip with a black rule, generic icons, dot-matrix digits). No new generated art.
  sumoUi/bar_beam.png          the board frame's posts laid flat into one beam, plank joints drawn, the frame's iron
                               corner brackets at both ends (uiTheme sprites.bar, barSpriteSlice 150)
  sumoUi/bar_cell.png          the Prize Medallion slip (plain middle, sumoUi/slip_css.png) three-sliced to 3.2:1 for the
                               readouts (sprites.barCell + barCellPlates, a shared opt-in flag)
  sumoUi/button_medallion.png  the Prize Medallion plate as every round control (sprites.button)
  sumoUi/button_medallion_on.png  the same with a copper centre: a toggle that is ON (sprites.buttonActive)
  sumoUi/spin_medallion.png    the plate with a copper centre for Spin (sprites.bet); the arrows stay the drawn white
    /Applications/anaconda3/bin/python3 design/build_bar_beam_1124.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
OUT = SP / 'sumoUi'
COPPER = (196, 125, 96)
rng = np.random.default_rng(11241)
frame = Image.open(SP / 'sumoFrame/frame_edge.png').convert('RGBA')

# ── beam ────────────────────────────────────────────────────────────────────
W, H = 3000, 200
segs = [frame.crop((66, 205, 138, 532)), frame.crop((66, 648, 138, 1078)),
        frame.crop((1144, 205, 1213, 532)), frame.crop((1144, 648, 1213, 1078))]
beam = Image.new('RGBA', (W, H), (0, 0, 0, 0))
PH = H // 2                                            # two planks, one above the other: ~1.4x the post, not 2.8x
for row in range(2):
    x = -int(rng.integers(0, 400))
    while x < W:
        s = segs[int(rng.integers(0, len(segs)))]
        if rng.random() < .5:
            s = s.transpose(Image.FLIP_TOP_BOTTOM)
        s = s.rotate(90, expand=True)                  # the post's long side now runs along the beam
        s = s.resize((round(s.width * PH / s.height), PH), Image.LANCZOS)
        s = ImageEnhance.Brightness(s).enhance(float(rng.uniform(.94, 1.03)))
        beam.alpha_composite(s, (x, row * PH))
        if 0 < x < W:                                  # a butt joint, inked, with a pale lip
            d = ImageDraw.Draw(beam)
            d.line([(x, row * PH + 8), (x, row * PH + PH - 8)], fill=(40, 40, 40, 210), width=3)
            d.line([(x + 3, row * PH + 10), (x + 3, row * PH + PH - 10)], fill=(250, 240, 220, 110), width=2)
        x += s.width - 4
# fill any gap the posts' rounded ends leave, under the wood
under = Image.new('RGBA', (W, H), (0, 0, 0, 0))
ImageDraw.Draw(under).rectangle([0, 10, W, H - 10], fill=(214, 196, 168, 255))
under.alpha_composite(beam)
beam = under


def iron(box, size):
    """only the bracket: the largest dark, neutral piece in the corner box. 11-25: found at the source's own size and
    OPENED first, so the post's thin ink outlines hanging off it (they read as torn strips once small) drop out; then
    grown 3 px to take the plate's pale rim back, and only then reduced to `size`."""
    from scipy import ndimage as ndi
    pc = frame.crop(box)
    a = np.asarray(pc).astype(int)
    dark = (np.abs(a[..., 0] - a[..., 2]) < 26) & (a[..., :3].mean(2) < 150) & (a[..., 3] > 0)
    dark = ndi.binary_closing(dark, iterations=2)
    dark = ndi.binary_opening(dark, structure=np.ones((3, 3)), iterations=4)
    lab, n = ndi.label(dark)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    keep = ndi.binary_fill_holes(lab == (int(np.argmax(sizes)) + 1))
    keep = ndi.binary_dilation(keep, iterations=3)
    soft = ndi.gaussian_filter(keep.astype(float), .8)
    b = a.copy()
    b[..., 3] = (b[..., 3] * soft).astype(int)
    return Image.fromarray(b.astype(np.uint8)).resize((size, size), Image.LANCZOS)


C = 150
# 11-25 (Stone: 「UI Bar這樣讓按鈕都看不到了」; house rule D7, controls never on the end caps): the brackets were 132 of
# the beam's 200, so top and bottom met and covered the whole end — the menu and turbo discs sat on iron. Now 76: two
# corner pieces, as in the mock Stone picked, with plain wood between them where the end controls sit.
S = 76
caps = {'tl': (56, 56, 56 + C, 56 + C), 'tr': (1224 - C, 56, 1224, 56 + C),
        'bl': (56, 1224 - C, 56 + C, 1224), 'br': (1224 - C, 1224 - C, 1224, 1224)}
# 11-25: with the small brackets the beam's ends show — close them with the same ink edge the planks have, and a pale lip
_d = ImageDraw.Draw(beam)
for _x in (0, W - 6):
    _d.rectangle([_x, 6, _x + 5, H - 7], fill=(40, 40, 40, 255))
_d.line([(7, 10), (7, H - 11)], fill=(250, 240, 220, 120), width=2)
_d.line([(W - 9, 10), (W - 9, H - 11)], fill=(250, 240, 220, 120), width=2)
beam.alpha_composite(iron(caps['tl'], S), (0, 0))
beam.alpha_composite(iron(caps['bl'], S), (0, H - S))
beam.alpha_composite(iron(caps['tr'], S), (W - S, 0))
beam.alpha_composite(iron(caps['br'], S), (W - S, H - S))
beam.save(OUT / 'bar_beam.png', optimize=True)

# ── readout slip, 3.2:1 ─────────────────────────────────────────────────────
slip = np.asarray(Image.open(OUT / 'slip_css.png').convert('RGBA')).astype(float)
h0, w0 = slip.shape[:2]
cap = 70
W2 = round(h0 * 3.2)
mid = Image.fromarray(slip[:, cap:w0 - cap].astype(np.uint8)).resize((W2 - 2 * cap, h0), Image.LANCZOS)
cell = np.zeros((h0, W2, 4))
cell[:, :cap] = slip[:, :cap]
cell[:, cap:W2 - cap] = np.asarray(mid).astype(float)
cell[:, W2 - cap:] = slip[:, w0 - cap:]
Image.fromarray(np.clip(cell, 0, 255).astype(np.uint8)).save(OUT / 'bar_cell.png', optimize=True)

# ── medallion plates ────────────────────────────────────────────────────────
plate = Image.open(SP / 'sumoSymbols/p.png').convert('RGBA')


def medallion(size, copper):
    p = plate.resize((size, size), Image.LANCZOS)
    if copper:
        # copper over the plain paper centre only (its own paper pixels), so the ring's ink and flowers stay
        a = np.asarray(p).astype(float)
        yy, xx = np.mgrid[:size, :size]
        r = np.hypot(xx - size / 2, yy - size / 2)
        centre = (r < size * .232) & (a[..., :3].mean(2) > 170)
        lum = a[..., :3].mean(2, keepdims=True) / 232
        tint = np.clip(np.array(COPPER) * lum, 0, 255)
        a[..., :3] = np.where(centre[..., None], tint, a[..., :3])
        p = Image.fromarray(a.astype(np.uint8))
    return p


# 11-25: these plates are no longer shipped (their paper face was 0.45 of the button, the icons landed on the black
# floral ring — Stone 「UI Bar這樣讓按鈕都看不到了」); the bar uses design/build_bar_buttons_1125.py. Kept for the record.
OLD = APP / 'design/_unused_static_1125'
OLD.mkdir(exist_ok=True)
medallion(256, False).save(OLD / 'button_medallion.png', optimize=True)
medallion(256, True).save(OLD / 'button_medallion_on.png', optimize=True)
medallion(512, True).save(OLD / 'spin_medallion.png', optimize=True)
print('ok', beam.size, (W2, h0))
