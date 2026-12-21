"""2026-12-19: separate hands for the two monkeys whose hands are in the picture in front of the body
(H1 hand on the chest, H2 clasped hands), and their gold Wild redraws.
Writes, in design/qa_symbols/cuts:
  <src>_hand.png        the hand(s) alone, hard-edged, pixels copied from the drawing
  <src>_under.png       the body with the hand removed and the hoodie filled in behind it
  <src>_under_blink.png the same with the eyes closed (cut_blink.close_eyes)
hand over under == the original drawing exactly (checked below), so the rest pose does not change.
The mask is found on the colour drawing (the hand is the skin-coloured area around the seeds, plus its ink
outline) and reused on the gold redraw, which shares the geometry. Usage: python cut_hands.py [--sheet out.png]"""
import sys, numpy as np, cv2
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
ART = Path(__file__).resolve().parents[2] / 'static/assets/artBriefSymbols'
# outputs stay out of static/ (and so out of the build) until the rigs use them
OUT = Path(__file__).resolve().parent / 'cuts'
HANDS = {
    # id: (box, seeds inside the skin, hoodie sample points for the fill)
    'h1': ((236, 330, 375, 448), [(310, 380), (340, 365), (290, 410)]),
    'h2': ((212, 392, 352, 486), [(270, 420), (300, 460), (250, 440)]),
}

def hand_mask(color, box, seeds):
    rgb = color[..., :3].astype(int); lum = rgb.mean(-1); solid = color[..., 3] > 200
    x0, y0, x1, y1 = box; inbox = np.zeros(lum.shape, bool); inbox[y0:y1, x0:x1] = True
    ref = np.median(np.array([rgb[y, x] for x, y in seeds]), 0)
    skin = (np.abs(rgb - ref).sum(-1) < 60) & inbox & solid
    k, lab, _, _ = cv2.connectedComponentsWithStats(skin.astype(np.uint8))
    ids = {lab[y, x] for x, y in seeds} - {0}
    sk = np.isin(lab, list(ids)).astype(np.uint8)
    # the finger lines are ink inside the hand: close them in, then fill any enclosed hole
    sk = cv2.morphologyEx(sk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    flood = sk.copy(); h, w = sk.shape; ff = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(flood, ff, (0, 0), 1)
    sk = sk | (1 - flood)
    # its outline: the ink band around it, plus the anti-aliased pixels between ink and hoodie
    ring = cv2.dilate(sk, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool) & ~sk.astype(bool) & inbox
    ink = ring & (lum < 150)
    band = cv2.dilate((sk.astype(bool) | ink).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ring & (lum < 175)
    m = sk.astype(bool) | ink | band
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool) & solid
    return m

def fill_under(img, m):
    a = img.copy(); rgb = a[..., :3].astype(int); lum = rgb.mean(-1)
    ring = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) & ~m & (a[..., 3] > 200) & (lum > 110)
    # the hoodie behind: the most common non-ink colour around the hand (coarse histogram mode, then its mean)
    q = (rgb[ring] // 24); keys = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
    vals, counts = np.unique(keys, return_counts=True); mode = vals[counts.argmax()]
    fabric = rgb[ring][keys == mode].mean(0)
    grow = m  # only under the hand: outside it the body must stay the drawing
    a[grow, :3] = fabric.astype(np.uint8); a[grow, 3] = 255
    # blend the fill's rim into the hoodie's own shading
    rim = (cv2.dilate(grow.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~cv2.erode(grow.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool))
    ip = cv2.inpaint(cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR), (rim & grow).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    a[rim & grow, :3] = cv2.cvtColor(ip, cv2.COLOR_BGR2RGB)[rim & grow]
    return a

import cut_blink
sheet = []
for cid, (box, seeds) in HANDS.items():
    color = np.array(Image.open(ART / f'{cid}_body.png').convert('RGBA'))
    m = hand_mask(color, box, seeds)
    for src in (f'{cid}_body', f'w_{cid}_subject'):
        img = np.array(Image.open(ART / f'{src}.png').convert('RGBA'))
        hand = np.zeros_like(img); hand[m] = img[m]
        under = fill_under(img, m)
        # exact recombination
        comp = under.copy(); comp[m] = img[m]
        assert np.array_equal(comp, img), f'{src}: hand over under != original'
        cut_blink.EYES_CUR = cut_blink.EYES[cid]
        eyes = cut_blink.openings(color)
        under_blink = cut_blink.close_eyes(under, eyes)
        Image.fromarray(hand).save(OUT / f'{src}_hand.png', optimize=True)
        Image.fromarray(under).save(OUT / f'{src}_under.png', optimize=True)
        Image.fromarray(under_blink).save(OUT / f'{src}_under_blink.png', optimize=True)
        print(src, 'hand px', int(m.sum()), 'bbox', cv2.boundingRect(m.astype(np.uint8)))
        sheet.append((src, img, hand, under))
if '--sheet' in sys.argv:
    out = sys.argv[sys.argv.index('--sheet') + 1]; tiles = []
    for src, img, hand, under in sheet:
        cid = src.split('_')[1] if src.startswith('w_') else src.split('_')[0]
        x0, y0, x1, y1 = HANDS[cid][0]; x0 -= 20; y0 -= 20; x1 += 20; y1 = min(512, y1 + 20)
        row = []
        for im in (img, hand, under):
            bg = Image.new('RGBA', (512, 512), (60, 60, 70, 255)); bg.alpha_composite(Image.fromarray(im))
            row.append(bg.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 2, (y1 - y0) * 2), Image.LANCZOS))
        tiles.append(row)
    W = max(r[0].width for r in tiles); H = sum(r[0].height for r in tiles)
    o = Image.new('RGB', (W * 3, H)); y = 0
    for r in tiles:
        for i, t in enumerate(r): o.paste(t.convert('RGB'), (i * W, y))
        y += r[0].height
    o.save(out)
