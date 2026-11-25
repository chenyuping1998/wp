"""Board backing + Prize Medallion value slip from the game's own painted parts (2026-11-24, after review 5.7
"Low quality assets" on v28; Stone 「照你的繼續做」). No new generated art.

The board was one flat cream square (sumoFrame/frame_bg.png) with the royals, Scatter, Wild and Medallion standing
on it bare, and the Medallion value sat in a code-drawn white pill. Now:
  sumoFrame/board_planks.png   charcoal-stained planks cut from the frame's painted posts (frame_edge.png), one seam
                               under every reel gutter; 700 x 1680 = 5 reels x 12 rows of 140, drawn bottom-anchored
                               behind the cells and masked to the visible rows (BoardFrame.svelte)
  sumoFrame/cell_well_{1,2,3}.png  one paper well per cell (frame_bg paper, ink rim, soft inner shade), 3 crops so a
                               board of them does not repeat; 210 px = 1.5x the 140 cell
  sumoSymbols/p_slip_{paper,copper,red}.png  the K plaque (l2_k.png) with its brushed K painted out in the plaque's own
                               paper, rope cut off, shadow baked in; tiers as before: < 10x paper, 10-99x copper,
                               >= 100x red (SackBadge.svelte); p_slip_wide.png = the Rikishi's value tag
Originals untouched (frame_bg.png stays on disk, no longer drawn).
    /Applications/anaconda3/bin/python3 design/build_board_wells_1124.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites'
INK = (40, 40, 40)
COPPER = (196, 125, 96)
RED = (178, 72, 52)
CELL = 140
rng = np.random.default_rng(1124)
frame = Image.open(SP / 'sumoFrame/frame_edge.png').convert('RGBA')
paper = Image.open(APP / 'design/_unused_static_1124/frame_bg.png').convert('RGBA')


def planks(w, h, tone=(86, 80, 74)):
    segs = []
    for x0, x1 in ((66, 138), (1144, 1213)):
        for y0, y1 in ((205, 532), (648, 1078)):
            segs.append(frame.crop((x0, y0, x1, y1)))
    pw = CELL // 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for x in range(0, w, pw):
        y = -int(rng.integers(0, 200))
        while y < h:
            s = segs[int(rng.integers(0, len(segs)))]
            if rng.random() < .5:
                s = s.transpose(Image.FLIP_TOP_BOTTOM)
            s = s.resize((pw + 4, round(s.height * (pw + 4) / s.width)), Image.LANCZOS)
            s = ImageEnhance.Brightness(s).enhance(float(rng.uniform(.93, 1.04)))
            im.alpha_composite(s, (x - 2, y))
            y += s.height - 3
    base = Image.new('RGBA', (w, h), (214, 196, 168, 255))
    base.alpha_composite(im)
    a = np.asarray(base).astype(float)
    lum = a[..., :3].mean(2, keepdims=True) / 255
    a[..., :3] = np.clip(np.array(tone)[None, None, :] * (0.35 + 0.9 * lum), 0, 255)
    a[..., 3] = 255
    # the seam between two planks, inked, on every cell edge and centre (cell edges = the gutters you see)
    out = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(out)
    for x in range(0, w + 1, pw):
        d.line([(x, 0), (x, h)], fill=(24, 22, 20, 255), width=2)
    return out


def well(size, crop_at, fill=(228, 220, 204)):
    K = 3
    S = size * K
    tex = paper.crop((crop_at[0], crop_at[1], crop_at[0] + 320, crop_at[1] + 320)).resize((S, S), Image.LANCZOS)
    t = np.asarray(tex).astype(float)
    t[..., :3] = t[..., :3] / t[..., :3].mean((0, 1)) * np.array(fill)
    t[..., 3] = 255
    tex = Image.fromarray(np.clip(t, 0, 255).astype(np.uint8))
    inset, rad = round(size * 4 / 140) * K, round(size * 7 / 140) * K
    m = Image.new('L', (S, S), 0)
    ImageDraw.Draw(m).rounded_rectangle([inset, inset, S - inset, S - inset], radius=rad, fill=255)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    im.paste(tex, (0, 0), m)
    # soft shade along the inside of the rim: the paper sits a little below the wood
    sh = Image.new('L', (S, S), 0)
    ImageDraw.Draw(sh).rounded_rectangle([inset, inset, S - inset, S - inset], radius=rad, outline=255, width=7 * K)
    sh = sh.filter(ImageFilter.GaussianBlur(4 * K))
    sh = Image.fromarray((np.asarray(sh) * (np.asarray(m) / 255) * .22).astype(np.uint8))
    im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (S, S), v) for v in INK], sh)))
    ImageDraw.Draw(im).rounded_rectangle([inset, inset, S - inset, S - inset], radius=rad, outline=INK + (255,),
                                         width=round(size * 2 / 140) * K)
    return im.resize((size, size), Image.LANCZOS)


def slip():
    a = np.array(Image.open(SP / 'sumoSymbols/l2_k.png').convert('RGBA')).astype(float)
    a = a[200:478, 34:480].copy()
    body = ndi.binary_fill_holes(a[..., 3] > 128)
    body = ndi.binary_opening(body, iterations=3)
    lum = a[..., :3].mean(2)
    dark = lum < 120
    lab, n = ndi.label(dark & ndi.binary_erosion(body, iterations=16))
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    core = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 400])
    keep = ndi.binary_erosion(body, iterations=13)
    region = ndi.binary_closing(ndi.binary_dilation(core, iterations=16) & keep, iterations=6) & keep
    ref = (lum > 200) & ndi.binary_erosion(body, iterations=20) & ~region
    med = np.median(a[..., :3][ref], axis=0)
    tex = np.array(paper.convert('RGB').crop((300, 300, 300 + a.shape[1], 300 + a.shape[0]))).astype(float)
    tex = tex / tex.mean((0, 1)) * med
    soft = ndi.gaussian_filter(region.astype(float), 2.5)
    a[..., :3] = a[..., :3] * (1 - soft[..., None]) + tex * soft[..., None]
    # the hanging rope: everything salmon in the top band, and anything above the plaque's top edge
    rgb = a[..., :3]
    salmon = (rgb[..., 0] - rgb[..., 2] > 45) & (a[..., 3] > 40)
    salmon[40:] = False
    salmon = ndi.binary_dilation(salmon, iterations=2)
    # where the rope crossed the top outline: refill from the nearest non-rope pixel, so the outline stays closed
    # (row by row, from the nearest clean column, so the outline's height and ink carry across the gap)
    for y in range(salmon.shape[0]):
        bad = np.where(salmon[y])[0]
        if not len(bad):
            continue
        good = np.where(~salmon[y])[0]
        near = good[np.abs(good[None, :] - bad[:, None]).argmin(1)]
        a[y, bad] = a[y, near]
    top = int(np.argmax((a[..., 3] > 128).sum(1) > a.shape[1] * .6))   # first row that is mostly plaque
    a[:max(0, top - 2), :, 3] = 0
    return a, med


def tinted(a, med, col):
    if col is None:
        return a.copy()
    b = a.copy()
    lum = b[..., :3].mean(2, keepdims=True) / med.mean()
    b[..., :3] = np.clip(np.array(col) * lum, 0, 255)
    # keep the ink outline ink: only the paper takes the colour
    ink = a[..., :3].mean(2) < 110
    b[ink, :3] = a[ink, :3]
    return b


def with_shadow(a, scale_w=300):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    h = round(im.height * scale_w / im.width)
    im = im.resize((scale_w, h), Image.LANCZOS)
    pad = 14
    out = Image.new('RGBA', (scale_w + pad, h + pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, INK + (0,))
    sh.putalpha(im.getchannel('A').point(lambda v: int(v * .5)))
    out.alpha_composite(sh, (8, 10))
    out.alpha_composite(im, (0, 0))
    return out


if __name__ == '__main__':
    planks(CELL * 5, CELL * 12).save(SP / 'sumoFrame/board_planks.png', optimize=True)
    for i, at in enumerate(((300, 300), (560, 420), (380, 700)), 1):
        well(210, at).save(SP / f'sumoFrame/cell_well_{i}.png', optimize=True)
    a, med = slip()
    for name, col in (('paper', None), ('copper', COPPER), ('red', RED)):
        img = with_shadow(tinted(a, med, col))
        img.save(SP / f'sumoSymbols/p_slip_{name}.png', optimize=True)
    print('slip size', img.size)
    # the Rikishi's collected-value tag (BanditCollect) is a wider slip: same plaque, three-sliced so the curled
    # corners and the ends keep their drawing and only the plain middle is lengthened (aspect 2.55)
    cap = 90
    h0, w0 = a.shape[:2]
    W2 = round(h0 * 2.55)
    mid = Image.fromarray(np.clip(a[:, cap:w0 - cap], 0, 255).astype(np.uint8)).resize((W2 - 2 * cap, h0), Image.LANCZOS)
    wide = np.zeros((h0, W2, 4))
    wide[:, :cap] = a[:, :cap]
    wide[:, cap:W2 - cap] = np.asarray(mid).astype(float)
    wide[:, W2 - cap:] = a[:, w0 - cap:]
    img = with_shadow(wide, scale_w=420)
    img.save(SP / 'sumoSymbols/p_slip_wide.png', optimize=True)
    print('wide slip size', img.size)
