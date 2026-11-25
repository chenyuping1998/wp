"""Review fix 2026-11-18 (5.7/9 "Low quality assets"): framed symbol cards.

Inputs  new-games/bounty-blade/art/2026-11-18-review-fix/picked/ (Codex raw, picked by Claude)
Outputs static/assets/sprites/bountyBlade/cards/card_<name>.png  — the card BACK (frame + ground),
        drawn under each symbol by components/SymbolCard.svelte; the object art stays a separate
        sprite so its idle acts move the object, not the card.
        static/assets/sprites/bountyBlade/symbols/L1..L4.png — brush letters (old code-drawn tags
        backed up to design/_backup_1118/).
        static/assets/sprites/bountyBlade/hud/board_panel.jpg — the indigo seigaiha cloth behind the reels.
        design/cards_1118_report.json — measurements (frame band, ladder).
Claude, 2026-11-18. Re-runnable: always reads picked/ and the backup.
"""
import json, os, shutil, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
PICK = os.path.join(APP, '../../../new-games/bounty-blade/art/2026-11-18-review-fix/picked')
SPR = os.path.join(APP, 'static/assets/sprites/bountyBlade')
OUT = os.path.join(SPR, 'cards')
BK = os.path.join(HERE, '_backup_1118')
os.makedirs(OUT, exist_ok=True)
os.makedirs(BK, exist_ok=True)

CW, CH = 640, 420  # card texture, 3:2-ish like the 224 x 147 cell (drawn at 0.965 x 0.95 of it)


def key_magenta(im):
    """Magenta #ff00ff -> transparent, with the magenta spill taken back out of the edge pixels."""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.minimum(r, b) - g  # 1 on pure magenta, ~0 on the palette
    alpha = 1.0 - np.clip((m - 0.18) / (0.62 - 0.18), 0, 1)
    M = np.array([1.0, 0.0, 1.0])
    al = np.clip(alpha, 1e-3, 1)[..., None]
    rgb = np.clip((a - (1 - al) * M) / al, 0, 1)
    out = np.dstack([rgb, alpha])
    return Image.fromarray((out * 255).round().astype(np.uint8))


def ink_bbox(im, thr=24):
    A = np.asarray(im)[..., 3] > thr
    ys, xs = np.where(A)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def band_width(frame):
    """Frame band thickness, px, from the opaque run along the middle row / column."""
    A = np.asarray(frame)[..., 3] > 128
    h, w = A.shape
    row = A[h // 2]
    col = A[:, w // 2]
    left = np.argmax(~row); right = np.argmax(~row[::-1])
    top = np.argmax(~col); bottom = np.argmax(~col[::-1])
    return dict(left=int(left), right=int(right), top=int(top), bottom=int(bottom))


def seigaiha(size, color, shade, scale):
    """Flat ground + a large faint overlapping-wave pattern in one darker step (drawn 3x, downsampled)."""
    W, H = size
    k = 3
    im = Image.new('RGB', (W * k, H * k), color)
    d = ImageDraw.Draw(im)
    R = scale * k
    for row in range(-1, int(H * k / (R * 0.5)) + 2):
        y = row * R * 0.5
        off = (row % 2) * R
        for col in range(-1, int(W * k / (R * 2)) + 2):
            x = col * R * 2 + off
            for i, rr in enumerate((R, R * 0.72, R * 0.44)):
                d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=shade, width=max(2, int(R * 0.07)))
            d.pieslice((x - R + R * 0.07, y - R + R * 0.07, x + R - R * 0.07, y + R - R * 0.07), 180, 360, fill=None)
    return im.resize((W, H), Image.LANCZOS)


def darker(c, f):
    return tuple(int(v * f) for v in c)


def build_card(frame, ground, rays=None):
    """frame: RGBA (keyed) at card size; ground: (rgb, shade_factor, motif) or rays spec."""
    W, H = frame.size
    bw = band_width(frame)
    inset = int(min(bw.values()) * 0.55)
    base = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if rays:
        col_a, col_b, n = rays
        g = Image.new('RGB', (W * 3, H * 3), col_a)
        d = ImageDraw.Draw(g)
        cx, cy, R = W * 1.5, H * 1.5, W * 3
        for i in range(n):
            if i % 2:
                a0 = i * 360 / n
                a1 = (i + 1) * 360 / n
                d.pieslice((cx - R, cy - R, cx + R, cy + R), a0, a1, fill=col_b)
        g = g.resize((W, H), Image.LANCZOS)
    else:
        rgb, f, motif = ground
        g = seigaiha((W, H), rgb, darker(rgb, f), motif) if motif else Image.new('RGB', (W, H), rgb)
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((inset, inset, W - inset, H - inset), radius=int(H * 0.05), fill=255)
    base.paste(g.convert('RGBA'), (0, 0), mask)
    # hard-edged cel shadow inside the frame along the top and left (the ground sits below the frame)
    sh = Image.new('L', (W, H), 0)
    sd = ImageDraw.Draw(sh)
    t = int(H * 0.055)
    sd.rectangle((inset, inset, W - inset, bw['top'] + t), fill=95)
    sd.rectangle((inset, inset, bw['left'] + t, H - inset), fill=95)
    sh = Image.fromarray(np.minimum(np.asarray(sh), np.asarray(mask)))
    ink = Image.new('RGBA', (W, H), (27, 26, 31, 255))
    base = Image.composite(Image.alpha_composite(base, Image.merge('RGBA', (*ink.split()[:3], sh))), base, mask)
    base = Image.alpha_composite(base, frame)
    return base, bw


def mean_L(im):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    w = a[..., 3] / 255.0
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return float((L * w).sum() / max(1, w.sum()))


def composite_card(card, art_path, ink_h_frac):
    """For the ladder only: the card with its object drawn as the game draws it."""
    c = card.copy()
    art = Image.open(art_path).convert('RGBA')
    x0, y0, x1, y1 = ink_bbox(art)
    crop = art.crop((x0, y0, x1, y1))
    h = int(CH * ink_h_frac)
    w = int(crop.width * h / crop.height)
    if w > CW * 0.86:
        w = int(CW * 0.86); h = int(crop.height * w / crop.width)
    crop = crop.resize((w, h), Image.LANCZOS)
    c.alpha_composite(crop, ((CW - w) // 2, (CH - h) // 2))
    return c


report = {}
# ── frames ────────────────────────────────────────────────────────────────────
def load_frame(name):
    im = key_magenta(Image.open(os.path.join(PICK, name)))
    return im.crop(ink_bbox(im, 128)).resize((CW, CH), Image.LANCZOS)


hi = load_frame('r1-card-frame-high.png')
lo = load_frame('r2-card-frame-low.png')
report['band_high'] = band_width(hi)
report['band_low'] = band_width(lo)

# ── grounds (flat colour + faint seigaiha one step darker). No vermilion on the
#    pay symbols; it is the feature colour. Brightness ladder (house-rules):
#    lows <= 80 < highs 95-130 < specials >= 140 < WILD >= 150 (mean L, card + art)
GROUNDS = {
    'H1': ((86, 128, 92), 0.9, 64),     # oni mask on bamboo green
    'H2': ((104, 132, 150), 0.9, 64),   # straw hat on steel blue
    'H3': ((176, 134, 70), 0.9, 64),    # sake flask on ochre
    'H4': ((70, 92, 140), 0.9, 64),     # rice balls on mid indigo
    'H5': ((52, 80, 96), 0.88, 64),      # koban on deep teal
    'L': ((34, 44, 78), 0.84, 56),        # letters on dark indigo
}
cards = {}
for name, g in GROUNDS.items():
    card, _ = build_card(hi if name.startswith('H') else lo, g)
    cards[name] = card
    card.save(os.path.join(OUT, f'card_{name}.png'), optimize=True)
# specials: rice paper with a gold sunburst; WILD: gold with a paper sunburst (brightest)
sp, _ = build_card(hi, None, rays=((232, 220, 196), (214, 176, 104), 28))
sp.save(os.path.join(OUT, 'card_SP.png'), optimize=True)
wd, _ = build_card(hi, None, rays=((242, 200, 100), (252, 236, 190), 28))
wd.save(os.path.join(OUT, 'card_W.png'), optimize=True)
cards['SP'] = sp
cards['W'] = wd

# ── letters ───────────────────────────────────────────────────────────────────
for L, sym in (('A', 'L1'), ('K', 'L2'), ('Q', 'L3'), ('J', 'L4')):
    dst = os.path.join(SPR, 'symbols', f'{sym}.png')
    bk = os.path.join(BK, f'{sym}.png')
    if not os.path.exists(bk):
        shutil.copy(dst, bk)
    im = key_magenta(Image.open(os.path.join(PICK, f'r{3 + "AKQJ".index(L)}-royal-{L}.png')))
    x0, y0, x1, y1 = ink_bbox(im)
    crop = im.crop((x0, y0, x1, y1))
    S = 384
    h = int(S * 0.8)
    w = int(crop.width * h / crop.height)
    if w > S * 0.9:
        w = int(S * 0.9); h = int(crop.height * w / crop.width)
    crop = crop.resize((w, h), Image.LANCZOS)
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    out.alpha_composite(crop, ((S - w) // 2, (S - h) // 2))
    out.save(dst, optimize=True)

# ── board panel ───────────────────────────────────────────────────────────────
panel = Image.open(os.path.join(PICK, 'r7-board-panel.png')).convert('RGB').resize((1680, 1102), Image.LANCZOS)
panel = Image.fromarray((np.asarray(panel).astype(np.float32) * 0.78).round().astype(np.uint8))
panel.save(os.path.join(SPR, 'hud', 'board_panel.jpg'), quality=88)
pa = np.asarray(panel.convert('L')).astype(np.float32)
blocks = pa[: 1102 // 8 * 8, : 1680 // 8 * 8].reshape(8, 1102 // 8, 8, 1680 // 8).mean(axis=(1, 3))
report['board_panel'] = {'meanL': float(pa.mean()), 'block_std': float(blocks.std())}

# ── brightness ladder on the composed cards ───────────────────────────────────
ladder = {}
for sym, card in (('H1', 'H1'), ('H2', 'H2'), ('H3', 'H3'), ('H4', 'H4'), ('H5', 'H5'),
                  ('L1', 'L'), ('L2', 'L'), ('L3', 'L'), ('L4', 'L'),
                  ('S', 'SP'), ('VS', 'SP'), ('FIRE', 'SP'), ('KILL', 'SP'), ('W', 'W')):
    frac = 0.62 if sym.startswith('L') else 0.78
    ladder[sym] = round(mean_L(composite_card(cards[card], os.path.join(SPR, 'symbols', f'{sym}.png'), frac)), 1)
report['ladder_meanL'] = ladder
json.dump(report, open(os.path.join(HERE, 'cards_1118_report.json'), 'w'), indent=1)
print(json.dumps(report, indent=1))
