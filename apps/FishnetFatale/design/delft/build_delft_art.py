"""Delft Tulips theme art -> the game's asset files (same names and sizes the game loads today).

Source of truth: /Users/stone/stake-engine/new-games/delft-tulips/art/2026-11-25-delft-batch1 (symbols/ composited by
tools/build_symbols.py, board/, keyed/) and later batch 2. Replaces the Plumed Altar builders in design/art1112 for the
files it writes (they still exist for reference; do not run them, they would put the Aztec art back).

    /Applications/anaconda3/bin/python3 design/delft/build_delft_art.py [step ...]
    steps: symbols gems board logo ui burst backgrounds bloom plates bigwin_props cards scenes (default: all)

Interim (batch 2 not in yet): the frame-by-frame acts frames/{h1..h4,s}_f2-f7.webp are the new still tiles (the act
plays but nothing in the drawing changes, rather than showing the old Aztec drawings); s_open = s.
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

APP = Path(__file__).resolve().parents[2]
B1 = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/2026-11-25-delft-batch1')
SPR = APP / 'static/assets/sprites'
SYM, ART = SPR / 'dragonSymbols', SPR / 'dragonArt'
GEO_PATH = APP / 'src/game/artGeometry.json'
HULLS_PATH = APP / 'design/dragon-symbols-manifest.json'
FONT = str(APP / 'static/fonts/Ultra.ttf')
INK = (27, 34, 48)
CREAM = (246, 243, 234)


def hull(im):
    a = np.array(im.getchannel('A')) > 16
    pts = cv2.convexHull(np.argwhere(a)[:, ::-1].astype(np.int32)).reshape(-1, 2)
    return [[float(x), float(y)] for x, y in pts]


def load_json(p):
    return json.loads(p.read_text()) if p.exists() else {}


def save_png(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, optimize=True)


# ------------------------------------------------------------------ symbols
def bake_scatter_word(im):
    """SCATTER on the medallion's own (empty) red ribbon: find the ribbon (red, lower third), set the word in Ultra,
    cream with a dark ink edge, centred on the ribbon's middle band and fitted to its width."""
    a = np.array(im).astype(int)
    H = a.shape[0]
    red = (a[..., 3] > 200) & (a[..., 0] > 150) & (a[..., 1] < 90) & (a[..., 2] < 90)
    red[: int(H * 0.55)] = False
    lab, n = ndi.label(red)
    big = lab == 1 + int(np.argmax(ndi.sum(red, lab, range(1, n + 1))))
    ys, xs = np.where(big)
    # the ribbon's flat middle: columns where it is tallest
    cols = np.bincount(xs, minlength=a.shape[1])
    mid = np.where(cols >= 0.8 * cols.max())[0]
    x0, x1 = mid.min(), mid.max()
    rows = ys[(xs >= x0) & (xs <= x1)]
    y0, y1 = np.percentile(rows, 8), np.percentile(rows, 92)
    K = 4
    big_im = im.resize((im.width * K, im.height * K), Image.LANCZOS)
    d = ImageDraw.Draw(big_im)
    size = int((y1 - y0) * 0.72 * K)
    font = ImageFont.truetype(FONT, size)
    while d.textlength('SCATTER', font=font) > (x1 - x0) * 0.86 * K:
        size -= 2; font = ImageFont.truetype(FONT, size)
    d.text(((x0 + x1) / 2 * K, (y0 + y1) / 2 * K), 'SCATTER', font=font, anchor='mm', fill=CREAM + (255,),
           stroke_width=max(2, size // 12), stroke_fill=INK + (255,))
    return big_im.resize(im.size, Image.LANCZOS)


def symbols():
    hulls = load_json(HULLS_PATH)
    for n in ('h1', 'h2', 'h3', 'h4', 'l1', 'l2', 'l3', 'l4', 'l5'):
        im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
        assert im.size == (512, 462), (n, im.size)
        save_png(im, SYM / f'{n}.png')
        hulls[n.upper()] = {'hull': hull(im), 'source': f'dragonSymbols/{n}.png'}
    s = Image.open(B1 / 'symbols' / 's.png').convert('RGBA')
    # fill the 512 tile like the old Scatter (its ribbon was separate; here it is part of the medallion)
    box = s.getbbox(); s = s.crop(box)
    k = 460 / max(s.size)        # 11-26: 470 left the cell by 0.3 % at the top in the idle lift (check_symbol_idle)
    s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS)
    tile = Image.new('RGBA', (512, 512)); tile.alpha_composite(s, ((512 - s.width) // 2, (512 - s.height) // 2))
    tile = bake_scatter_word(tile)
    save_png(tile, SYM / 's.png')
    hulls['S'] = {'hull': hull(tile), 'source': 'dragonSymbols/s.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    # 11-26: the frame acts (frames/<n>_f2..f7) and s_open come from batch 2 (art/2026-11-26-delft-batch2/tools/
    # build_acts.py --game), registered to these tiles; the interim still copies are no longer written here (a full
    # run of this script would have put the stills back over the drawings). Re-run build_acts after changing a tile.
    print('symbols: 9 tiles, s with SCATTER set on its ribbon (frame acts + s_open: batch 2 build_acts.py --game)')


# ------------------------------------------------------------------ gems (tulip bulbs)
def bulb_body(a):
    """centre x, centre y and half-width of the bulb body (the widest part of the lower 65 %)"""
    al = a[..., 3] >= 128
    ys = np.where(al.any(1))[0]
    top, bot = ys.min(), ys.max()
    widths = al.sum(1)
    lower = np.arange(top + int(0.35 * (bot - top)), bot + 1)
    wmax = widths[lower].max()
    body = lower[widths[lower] >= 0.55 * wmax]
    cy = (body.min() + body.max()) / 2
    row = al[int(body[np.argmax(widths[body])])]
    xs = np.where(row)[0]
    return (xs.min() + xs.max()) / 2, cy, wmax / 2


def gems():
    geo = load_json(GEO_PATH)
    hulls = load_json(HULLS_PATH)
    for n in ('pearl_blank', 'pearl_t1', 'pearl_t2', 'pearl_t3', 'pearl_t4', 'pearl_t5'):
        im = Image.open(B1 / 'symbols' / f'{n}.png').convert('RGBA')
        a = np.array(im)
        cx, cy, r = bulb_body(a)
        s = 150 / r
        top = np.where((a[..., 3] > 16).any(1))[0].min()
        # keep the flower inside the sprite: body centre at (256, 300), shrink if the tip would leave the top
        if 300 - (cy - top) * s < 6:
            s = 294 / (cy - top)
        big = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        out = Image.new('RGBA', (512, 512)); out.alpha_composite(big, (round(256 - cx * s), round(300 - cy * s)))
        save_png(out, ART / f'{n}.png')
        if n == 'pearl_blank':
            hulls['M'] = {'hull': hull(out), 'source': 'dragonArt/pearl_blank.png'}
    HULLS_PATH.write_text(json.dumps(hulls, indent=1) + '\n')
    geo['pearlT5Heart'] = 0.5
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    print('gems: 6 bulbs, body centre (256, 300) r 150')


# ------------------------------------------------------------------ board
def frame_geometry(im):
    a = np.array(im)[..., 3]
    H, W = a.shape
    clear = a < 128
    lab, n = ndi.label(clear)
    hole = lab == lab[H // 2, W // 2]
    ys, xs = np.where(hole)
    l, t, r, b = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return {'width': W, 'height': H, 'hole': {'left': l, 'top': t, 'right': r, 'bottom': b},
            'slice': {'left': l + 8, 'right': W - r + 8, 'top': t + 8, 'bottom': H - b + 8}}


def board():
    geo = load_json(GEO_PATH)
    for k, src in (('mg', B1 / 'board' / 'frame-mg-a-65.png'), ('fg', B1 / 'board' / 'frame-fg-a-65.png')):
        im = Image.open(src).convert('RGBA')
        save_png(im, ART / f'frame_{k}.png')
        geo['frame'][k] = frame_geometry(im)
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    well_mg = Image.open(B1 / 'keyed' / 'well-mg-a.png').convert('RGB').resize((1200, 1000), Image.LANCZOS)
    well_mg.save(ART / 'well_mg.jpg', quality=90)
    well_fg = Image.open(B1 / 'board' / 'well_fg_regrid.png').convert('RGB').resize((1200, 1000), Image.LANCZOS)
    well_fg.save(ART / 'well_fg.jpg', quality=90)
    print('board: frames', {k: geo['frame'][k]['hole'] for k in ('mg', 'fg')}, 'wells 1200x1000')


STEPS = {'symbols': symbols, 'gems': gems, 'board': board}

# ------------------------------------------------------------------ logo and UI plates
COBALT = (31, 78, 156)
K1 = B1 / 'keyed'


def fit(im, size, margin=0.0):
    im = im.crop(im.getbbox())
    W, H = size
    k = min(W * (1 - 2 * margin) / im.width, H * (1 - 2 * margin) / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', size); out.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2))
    return out


def three_slice(im, size, cap=0.22):
    """stretch the middle of a horizontal plaque, keep both ends (corner ornaments) as drawn"""
    im = im.crop(im.getbbox())
    W, H = size
    k = H / im.height
    im = im.resize((max(1, round(im.width * k)), H), Image.LANCZOS)
    c = int(im.width * cap)
    left, right, mid = im.crop((0, 0, c, H)), im.crop((im.width - c, 0, im.width, H)), im.crop((c, 0, im.width - c, H))
    out = Image.new('RGBA', size)
    out.alpha_composite(left, (0, 0)); out.alpha_composite(right, (W - c, 0))
    out.alpha_composite(mid.resize((W - 2 * c, H), Image.LANCZOS), (c, 0))
    return out


def logo():
    em = Image.open(K1 / 'logo-emblem-b.png').convert('RGBA')
    tile = fit(em, (1200, 450), 0.01)
    a = np.array(tile).astype(int)
    cream = (a[..., 3] > 200) & (a[..., :3].min(-1) > 215)
    lab, n = ndi.label(cream)
    plate = lab == 1 + int(np.argmax(ndi.sum(cream, lab, range(1, n + 1))))
    ys, xs = np.where(plate)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    K = 3
    big = tile.resize((1200 * K, 450 * K), Image.LANCZOS)
    d = ImageDraw.Draw(big)
    size = int((y1 - y0) * 0.5 * K)
    font = ImageFont.truetype(FONT, size)
    while d.textlength('DELFT TULIPS', font=font) > (x1 - x0) * 0.82 * K:
        size -= 2; font = ImageFont.truetype(FONT, size)
    d.text(((x0 + x1) / 2 * K, (y0 + y1) / 2 * K), 'DELFT TULIPS', font=font, anchor='mm', fill=COBALT + (255,),
           stroke_width=max(2, size // 22), stroke_fill=INK + (255,))
    save_png(big.resize((1200, 450), Image.LANCZOS), ART / 'logo.png')
    print('logo: emblem b + DELFT TULIPS (Ultra, cobalt) on its cream plate')


def lit(im, k=1.12):
    a = np.array(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * k + 8, 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def ui():
    save_png(fit(Image.open(K1 / 'loader-ring-a.png').convert('RGBA'), (256, 256), 0.02), ART / 'loader.png')
    save_png(three_slice(Image.open(K1 / 'ticker-b.png').convert('RGBA'), (652, 146)), ART / 'ticker.png')
    save_png(three_slice(Image.open(K1 / 'bar-strip-a.png').convert('RGBA'), (2048, 370), 0.12), ART / 'bar_strip.png')
    b = fit(Image.open(K1 / 'button-a.png').convert('RGBA'), (512, 512), 0.01)
    save_png(b, ART / 'button.png'); save_png(lit(b), ART / 'button_lit.png')
    bb = fit(Image.open(K1 / 'buybonus-a.png').convert('RGBA'), (640, 640), 0.02)
    save_png(bb, ART / 'buybonus.png'); save_png(lit(bb), ART / 'buybonus_lit.png')
    # win frame: a thin gold frame with cobalt corner tulips cut from the shared card frame
    card = Image.open(B1 / 'keyed' / 'frame-card-b.png').convert('RGBA')
    save_png(fit(card, (256, 256), 0.0).resize((256, 256), Image.LANCZOS), ART / 'win_frame.png')
    print('ui: loader, ticker, bar strip, button(+lit), buy bonus(+lit), win frame')


def burst():
    """the old 12-frame burst (design/art1112 build_final_art.burst: flash, shock ring, puff, chips flying out),
    fed with the Delft porcelain shards and tulip petals and without the obsidian-glass recolour"""
    sys.path.insert(0, str(APP / 'design' / 'art1112'))
    import build_final_art as bfa
    bfa.keyed = lambda item: Image.open(K1 / 'burst-shards-a.png').convert('RGBA')
    bfa.obsidian_glass = lambda p: p
    bfa.burst()
    print('burst: 12 frames from the Delft shards and petals')


STEPS.update({'logo': logo, 'ui': ui, 'burst': burst})

# ------------------------------------------------------------------ backdrops (batch 1 F, picks in 收圖紀錄.md)
# All coordinates are on the game's 1920x1080 backdrop (BACKGROUND_SIZE). backgroundScene.ts places the props at the
# numbers printed here (keep the two in step: BG_LAYOUT below is the one list).
BGD, BGP = SPR / 'dragonBackground', ART / 'bg'
PAPER_MG, PAPER_FG = (248, 243, 235), (251, 246, 239)
BG_LAYOUT = {
    'mg_sails_hub': (1777, 471), 'mg_sails_radius': 96,     # 118 put two painted blade tips at the right screen edge at 4:3 (v22 QA)
    'mg_tulips_right': (1592, 1080, 330),       # left x, bottom y, width (baked into the plate, still)
    'fg_window_glass': [(0, 470), (170, 470), (170, 648), (0, 684)],
}


def keyed(n):
    return Image.open(K1 / f'{n}.png').convert('RGBA')


def plate(n):
    return np.array(Image.open(K1 / f'{n}.png').convert('RGB').resize((1920, 1080), Image.LANCZOS)).astype(np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def fade_right(a, paper, x0=1360, x1=1580, k=0.36):
    """cast-reads-off-background: the strip the cast stands on goes toward paper (a gradient in the plate, no panel)"""
    f = (k * smoothstep(x0, x1, np.arange(a.shape[1], dtype=np.float32)))[None, :, None]
    a[..., :3] = a[..., :3] * (1 - f) + np.array(paper, np.float32) * f
    return a


def round_inner_end(im, side, R=None):
    """the clumps' grass strip runs into the canvas edge on the inner side: end it in a quarter circle, inked"""
    a = np.array(im).copy()
    H, W = a.shape[:2]
    col = a[:, -1, 3] if side == 'r' else a[:, 0, 3]
    ya = int(np.where(col > 0)[0].min())
    R = R or (H - ya)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (W - 1 - xx) if side == 'r' else xx              # distance from the inner edge
    cy = ya + R
    inside = (yy >= cy) | ((u - R) ** 2 + (yy - cy) ** 2 <= R * R) | (u >= R)
    keep = a[..., 3] > 0
    cut = keep & ~inside
    a[cut] = 0
    edge = (a[..., 3] > 0) & ndi.binary_dilation(cut, iterations=5)
    a[edge, :3] = INK
    a[edge, 3] = 255
    return Image.fromarray(a)


def backgrounds():
    L = BG_LAYOUT
    s = keyed('mg-sails-b')                      # gold hub like the painted cap knob; hub at the canvas centre
    sa = np.array(s)[..., 3]
    gold = (sa > 200) & (np.array(s)[..., 0] > 180) & (np.array(s)[..., 1] > 140) & (np.array(s)[..., 2] < 100)
    hy, hx = [float(v.mean()) for v in np.where(gold)]
    half = int(max(hx - 0, s.width - hx, hy, s.height - hy))
    sq = Image.new('RGBA', (2 * half, 2 * half)); sq.alpha_composite(s, (int(round(half - hx)), int(round(half - hy))))
    sq = sq.crop((half - 600, half - 600, half + 600, half + 600)).resize((512, 512), Image.LANCZOS)   # hub = centre
    sails_tile = sq                              # 512, hub at the centre, blade tip 247 px from it
    # ---- MG plate: canal houses left, windmill and bulb field right (pick a)
    m = plate('bg-mg-base-a')
    water = np.array((149, 205, 242), np.float32)
    # the regenerated plate left the canal's right side as a straight diagonal cut into the paper (where the
    # dropped foreground tulips were): the water now ends on a gentle near-vertical bank under the bridge pier
    from scipy.interpolate import PchipInterpolator
    edge = PchipInterpolator([800, 830, 900, 1000, 1080], [604, 603, 598, 590, 585])
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    ex = np.where(yy >= 800, edge(np.clip(yy, 800, 1080)), -1)
    lum = m.mean(-1)
    cov = np.clip(ex - xx + 0.5, 0, 1) * (yy >= 800) * (lum > 120)
    m = m * (1 - cov[..., None]) + water * cov[..., None]
    # right of the bank, what the old diagonal left between water and paper goes back to paper
    right = (yy >= 800) & (xx > ex + 0.5) & (xx < 700) & (lum > 120)
    m[right] = PAPER_MG
    # the right foreground clump is still (it stands behind the cast's feet): baked into the plate
    lx, by, w = L['mg_tulips_right']
    tr = round_inner_end(keyed('mg-tulips-right-a'), 'l')
    tr = tr.crop(tr.getbbox()); tr = tr.resize((w, round(tr.height * w / tr.width)), Image.LANCZOS)
    can = Image.fromarray(m.clip(0, 255).astype(np.uint8)).convert('RGBA')
    # the windmill's sails, still (11-26 QA: turning, they swept behind the broker's bulb hand, arm and torso at 16:9 -
    # 1,300-2,800 px every sample - and only loose blade tips showed at 4:3; cast-reads-off-background). Painted on
    # the cap knob in their X pose, faded with the rest of the cast strip below.
    hx, hy = L['mg_sails_hub']; k = L['mg_sails_radius'] / 247
    st = sails_tile.resize((round(512 * k), round(512 * k)), Image.LANCZOS)
    can.alpha_composite(st, (round(hx - st.width / 2), round(hy - st.height / 2)))
    can.alpha_composite(tr, (lx, by - tr.height))
    m = fade_right(np.array(can.convert('RGB')).astype(np.float32), PAPER_MG)
    Image.fromarray(m.clip(0, 255).astype(np.uint8)).save(BGD / 'bg_base.jpg', quality=92)
    # canal outline (where the ripples show): water-coloured pixels below the quay, left of the bank, traced to a
    # polygon for backgroundScene.ts (src/game/bgLayout.json)
    mm = np.abs(np.array(Image.open(BGD / 'bg_base.jpg')).astype(int) - water.astype(int)).max(-1) < 26
    mm &= (yy >= 760) & (xx < 640)
    mm = ndi.binary_opening(mm, iterations=2)
    lab, n = ndi.label(mm)
    mm = lab == 1 + int(np.argmax(ndi.sum(mm, lab, range(1, n + 1))))
    cs, _ = cv2.findContours(mm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    canal = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 2.0, True).reshape(-1, 2)
    (BGP / 'mg_water_mask.png').unlink(missing_ok=True)
    (BGP / 'mg_sails.png').unlink(missing_ok=True)
    # ---- MG props

    # ripples: the white marks of water b only (its blue band is darker than the painted canal)
    w = np.array(keyed('mg-water-b')).astype(np.float32)
    wl = w[..., :3].mean(-1)
    alpha = np.clip((wl - 200) / 40, 0, 1) * (w[..., 3] / 255)
    rip = np.zeros_like(w); rip[..., :3] = 255; rip[..., 3] = alpha * 235
    rip = Image.fromarray(rip.astype(np.uint8)); rip = rip.crop(rip.getbbox())
    save_png(rip.resize((1100, round(rip.height * 1100 / rip.width)), Image.LANCZOS), BGP / 'mg_water.png')
    b = keyed('mg-boat-b'); b = b.crop(b.getbbox()); save_png(b.resize((400, round(b.height * 400 / b.width)), Image.LANCZOS), BGP / 'mg_boat.png')
    for n, src, wd in (('mg_cloud_1', 'mg-cloud-1-b', 1400), ('mg_cloud_2', 'mg-cloud-2-b', 1200)):
        c = keyed(src); c = c.crop(c.getbbox()); save_png(c.resize((wd, round(c.height * wd / c.width)), Image.LANCZOS), BGP / f'{n}.png')
    tl = round_inner_end(keyed('mg-tulips-left-a'), 'r'); tl = tl.crop(tl.getbbox())
    save_png(tl.resize((600, round(tl.height * 600 / tl.width)), Image.LANCZOS), BGP / 'mg_tulips_left.png')

    # ---- FG plate: the painter's studio (pick a)
    f = fade_right(plate('bg-fg-base-a'), PAPER_FG, k=0.3)
    Image.fromarray(f.clip(0, 255).astype(np.uint8)).save(BGD / 'bg_free.jpg', quality=92)
    # window bars over the boat that passes outside: the thick ink of the glazing bars in the lower panes
    fa = np.array(Image.open(BGD / 'bg_free.jpg')).astype(np.float32)
    ink = fa.mean(-1) < 90
    thick = ndi.binary_dilation(ndi.binary_opening(ink, structure=np.ones((3, 3)), iterations=2), iterations=1)
    gl = Image.new('L', (1920, 1080)); ImageDraw.Draw(gl).polygon(L['fg_window_glass'], fill=255)
    near = ndi.binary_dilation(np.array(gl) > 0, iterations=14)
    bars = thick & near
    ov = np.zeros((1080, 1920, 4), np.uint8); ov[bars, :3] = fa[bars].astype(np.uint8); ov[bars, 3] = 255
    save_png(Image.fromarray(ov).crop((0, 440, 200, 700)), BGP / 'fg_window_bars.png')
    for n, src, wd in (('fg_vase_tulips', 'fg-vase-tulips-a', 360), ('fg_paper', 'fg-paper-a', 320), ('fg_boat', 'fg-boat-a', 200)):
        c = keyed(src); c = c.crop(c.getbbox()); save_png(c.resize((wd, round(c.height * wd / c.width)), Image.LANCZOS), BGP / f'{n}.png')
    lay = {k: v for k, v in L.items()}
    lay['mg_canal'] = [[int(x), int(y)] for x, y in canal]
    (APP / 'src/game/bgLayout.json').write_text(json.dumps(lay, indent=None) + '\n')
    print('canal polygon', len(canal), 'points')
    print('backgrounds: bg_base (bank fixed, right clump baked, cast side faded), bg_free; props sails/water/boat/'
          'clouds/tulips-left, fg vase tulips/paper/boat/window bars; layout', json.dumps(L))


STEPS['backgrounds'] = backgrounds



# ------------------------------------------------------------------ bulb landing blooms (batch 2 B)
B2 = Path('/Users/stone/stake-engine/new-games/delft-tulips/art/2026-11-26-delft-batch2')
BLOOM_PICK = {'t1': 'a', 't2': 'a', 't3': 'a', 't4': 'a', 't5': 'a'}


def bloom():
    """the bulb lands and blooms: blank (pearl_blank) -> f2 split skin + shoot, squashed -> f3 stem and bud, skin
    taking the tier's colours -> the tier bulb (pearl_tN). Writes dragonArt/bloom/tN_f2.png, tN_f3.png in the
    bulbs' own tile geometry (512, body centre (256, 300) r 150, the same shrink rule as gems())."""
    sys.path.insert(0, str(B2 / 'tools'))
    import importlib
    ba = importlib.import_module('build_acts')
    out_dir = ART / 'bloom'; out_dir.mkdir(exist_ok=True)

    def place(fr, s, cx, cy):
        im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))
        big = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        out = Image.new('RGBA', (512, 512)); out.alpha_composite(big, (round(256 - cx * s), round(300 - cy * s)))
        return out

    for t, v in BLOOM_PICK.items():
        rgb = np.asarray(Image.open(B2 / 'delivery' / f'bloom-{t}-{v}.png').convert('RGB'))
        fs = ba.split4(ba.key_magenta(rgb))
        u8 = [np.clip(f, 0, 255).astype(np.uint8) for f in fs]
        c1x, c1y, r1 = bulb_body(u8[0]); s1 = 150 / r1
        c4x, c4y, r4 = bulb_body(u8[3]); s4 = 150 / r4
        top4 = np.where(u8[3][..., 3] > 16)[0].min()
        if 300 - (c4y - top4) * s4 < 6:
            s4 = 294 / (c4y - top4)
        # f2: the dormant bulb's scale, standing on the same ground as f1 (the squash keeps its roots down)
        bot1 = np.where(u8[0][..., 3] > 16)[0].max(); bot2 = np.where(u8[1][..., 3] > 16)[0].max()
        xs2 = np.where(u8[1][..., 3] > 128)[1]
        f2 = place(fs[1], s1, (xs2.min() + xs2.max()) / 2, c1y + (bot2 - bot1))
        c3x, c3y, _ = bulb_body(u8[2])
        f3 = place(fs[2], s4, c3x, c3y)
        save_png(f2, out_dir / f'{t}_f2.png'); save_png(f3, out_dir / f'{t}_f3.png')
    print('bloom: 5 tiers x f2/f3 (blank and final are pearl_blank / pearl_tN)')


STEPS['bloom'] = bloom



# ------------------------------------------------------------------ feature plates (batch 2 C): the game writes on them
PLATE_PICK = {'total-1': 'a', 'total-2': 'a', 'total-3': 'a', 'total-4': 'a', 'fs-counter': 'a', 'fs-intro': 'a', 'fs-outro': 'a',
              'banner-big': 'a', 'banner-superwin': 'a', 'banner-mega': 'a', 'banner-epic': 'b', 'banner-max': 'b',
              'coin': 'a', 'wreath': 'a'}


def _acts():
    sys.path.insert(0, str(B2 / 'tools'))
    import importlib
    return importlib.import_module('build_acts')


def plate_keyed(item):
    ba = _acts()
    rgb = np.asarray(Image.open(B2 / 'delivery' / f'{item}-{PLATE_PICK[item]}.png').convert('RGB'))
    a = ba.key_magenta(rgb)
    ys, xs = np.where(a[..., 3] > 8)
    return Image.fromarray(np.clip(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 0, 255).astype(np.uint8))


def white_well(im):
    """the empty Delft-white panel the game writes on: (cx, cy, w, h) in the image's pixels"""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    wh = (a[..., 3] > 200) & (rgb.min(-1) > 215) & (rgb.max(-1) - rgb.min(-1) < 30)
    lab, n = ndi.label(wh)
    m = lab == 1 + int(np.argmax(ndi.sum(wh, lab, range(1, n + 1))))
    ys, xs = np.where(m)
    return (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2, xs.max() - xs.min() + 1, ys.max() - ys.min() + 1


def socket_hole(im):
    """the round socket's empty inside (transparent, not open to the outside): centre and radius"""
    a = np.asarray(im)[..., 3] < 60
    lab, n = ndi.label(a)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    best = max((i for i in range(1, n + 1) if i not in border), key=lambda i: (lab == i).sum())
    ys, xs = np.where(lab == best)
    return xs.mean(), ys.mean(), float(np.sqrt(len(xs) / np.pi))


def fit_canvas(im, size):
    W, H = size
    k = min(W / im.width, H / im.height)
    r = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new('RGBA', size); ox, oy = (W - r.width) // 2, (H - r.height) // 2
    out.alpha_composite(r, (ox, oy))
    return out, k, ox, oy


def plates():
    geo = load_json(GEO_PATH)
    # TOTAL plaques: scaled so the white well is 150 px tall (MedusaThrow maps well.h to its WELL_H)
    tot = []
    for i in range(1, 5):
        im = plate_keyed(f'total-{i}')
        cx, cy, w, h = white_well(im)
        k = 150 / h
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        cx, cy, w, h = white_well(im)
        hx, hy, hr = socket_hole(im)
        save_png(im, ART / f'total_{i}.png')
        tot.append({'width': im.width, 'height': im.height, 'well': {'x': round(cx, 1), 'y': round(cy, 1), 'w': round(float(w), 1), 'h': 150.0},
                    'window': {'x': round(hx, 1), 'y': round(hy, 1), 'r': round(hr, 1)}})
    geo['total'] = tot
    # free-spins counter: the 512x320 sprite FreeSpinCounter.svelte expects; title over count inside the white well
    out, k, ox, oy = fit_canvas(plate_keyed('fs-counter'), (512, 320))
    cx, cy, w, h = white_well(out)
    y0 = cy - h / 2
    geo['fsCounter'] = {'title': {'x': round(cx / 512, 4), 'y': round((y0 + 0.30 * h) / 320, 4), 'w': round(0.86 * w / 512, 4), 'h': round(0.24 * h / 320, 4)},
                        'count': {'x': round(cx / 512, 4), 'y': round((y0 + 0.68 * h) / 320, 4), 'w': round(0.86 * w / 512, 4), 'h': round(0.36 * h / 320, 4)}}
    save_png(out, ART / 'fs_counter.png')
    # free-game in / out panels: 1280x692 (FreeSpinAnimation's 1706x922 aspect), the well as fractions
    for item, key, fn in (('fs-intro', 'fsIntro', 'fs_intro.png'), ('fs-outro', 'fsOutro', 'fs_outro.png')):
        out, k, ox, oy = fit_canvas(plate_keyed(item), (1280, 692))
        cx, cy, w, h = white_well(out)
        geo[key] = {'x': round(cx / 1280, 4), 'y': round(cy / 692, 4), 'w': round(w / 1280, 4), 'h': round(h / 692, 4)}
        save_png(out, ART / fn)
    # big-win title plaques: 1500 wide, text centred in the well (textY = offset of the well centre from the plaque centre)
    bn = geo.get('banners', {})
    for k2 in ('big', 'superwin', 'mega', 'epic', 'max'):
        item = f'banner-{k2}'
        if not (B2 / 'delivery' / f'{item}-{PLATE_PICK[item]}.png').exists():
            print('  (not delivered yet)', item); continue
        im = plate_keyed(item)
        im = im.resize((1500, round(im.height * 1500 / im.width)), Image.LANCZOS)
        cx, cy, w, h = white_well(im)
        bn[k2] = {'width': 1500, 'height': im.height, 'textY': round((cy - im.height / 2) / im.height, 4),
                  'textHeight': round(h / im.height, 4), 'textWidth': round(w / 1500, 4)}
        save_png(im, ART / f'banner_{k2}.png')
    geo['banners'] = bn
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')
    print('plates: total 1-4', [(t['width'], t['height']) for t in tot], 'fsCounter', geo['fsCounter'], 'fsIntro', geo['fsIntro'],
          'fsOutro', geo['fsOutro'], 'banners', {k: (v['height'], v['textY']) for k, v in bn.items()})


STEPS['plates'] = plates


def bigwin_props():
    """big-win coin (the guilder) and the Delft tulip plate that turns behind the title (replaces the sun wheel);
    the plate's centre also makes the transition portals (a hole cut in its plain white middle)"""
    (ART / 'bigwin').mkdir(exist_ok=True)
    coin = plate_keyed('coin')
    save_png(fit(coin, (512, 512), 0.01), ART / 'bigwin' / 'coin.png')
    if (B2 / 'delivery' / f"wreath-{PLATE_PICK['wreath']}.png").exists():
        w = fit(plate_keyed('wreath'), (896, 896), 0.0)
        save_png(w, ART / 'bigwin' / 'sunwheel.png')
        portals(w)
    else:
        print('  (wreath not delivered yet)')
    print('bigwin props: coin', '+ plate + portals' if (ART / 'bigwin' / 'sunwheel.png').exists() else '')


def portals(plate):
    """TransitionAnimation grows a ring from nothing to past the screen corners (artGeometry portal: 1014x1024, hole
    centre (507, 512), r 256), and draws smaller copies of it inside: the WHOLE plate must show as a disc (transparent
    outside). The Delft plate fills the canvas (r 505); the hole cuts through the inner ends of its tulip ring and a
    14 px cobalt rim with an ink line is drawn round the cut, so the opening reads as the plate's own inner edge."""
    geo = load_json(GEO_PATH)
    pl = plate.crop(plate.getbbox())
    k = 1010 / max(pl.size)
    pl = pl.resize((round(pl.width * k), round(pl.height * k)), Image.LANCZOS)
    for name in ('portal_in', 'portal_out'):
        can = Image.new('RGBA', (1014, 1024))
        can.alpha_composite(pl, (round(507 - pl.width / 2), round(512 - pl.height / 2)))
        arr = np.asarray(can).astype(np.float32)
        yy, xx = np.mgrid[0:1024, 0:1014]
        d = np.hypot(xx - 507, yy - 512)
        arr[..., 3] *= np.clip((d - 256) / 2, 0, 1)
        rim = (d >= 256) & (d < 270)
        arr[rim, :3] = COBALT; arr[rim, 3] = 255
        ink = (d >= 270) & (d < 275)
        arr[ink, :3] = INK; arr[ink, 3] = 255
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(ART / f'{name}.png', optimize=True)
    geo['portal'] = {'in': {'width': 1014, 'height': 1024, 'hole': {'x': 507.0, 'y': 512.0, 'rx': 256.0, 'ry': 256.0}},
                     'out': {'width': 1014, 'height': 1024, 'hole': {'x': 507.0, 'y': 512.0, 'rx': 256.0, 'ry': 256.0}}}
    GEO_PATH.write_text(json.dumps(geo, indent=1) + '\n')


STEPS['bigwin_props'] = bigwin_props


CARD_PICK = {'buy-fg': 'a', 'buy-super': 'a', 'intro-1': 'a', 'intro-2': 'a', 'intro-3': 'a'}


def cards():
    """buy-menu cards (full-bleed pictures, ModalBuyBonus shows a band of each as its ticket scene) and the three
    loading-screen feature cards (960x720, FeatureIntro; the numbers it writes on card 2/3 are placed by
    geometry.card2/card3, re-measured by hand when the art changes)"""
    for item, fn in (('buy-fg', 'buy_fg.jpg'), ('buy-super', 'buy_super.jpg')):
        src = B2 / 'delivery' / f'{item}-{CARD_PICK[item]}.png'
        if not src.exists():
            print('  (not delivered yet)', item); continue
        Image.open(src).convert('RGB').resize((640, 960), Image.LANCZOS).save(ART / fn, quality=90)
    for i in (1, 2, 3):
        src = B2 / 'delivery' / f'intro-{i}-{CARD_PICK[f"intro-{i}"]}.png'
        if not src.exists():
            print('  (not delivered yet)', f'intro-{i}'); continue
        im = Image.open(src).convert('RGB')
        # 1536x1024 (3:2) -> 960x720 (4:3): crop the sides evenly
        w = round(im.height * 4 / 3); x0 = (im.width - w) // 2
        im.crop((x0, 0, x0 + w, im.height)).resize((960, 720), Image.LANCZOS).save(ART / f'intro_{i}.jpg', quality=90)
    print('cards: buy_fg/buy_super.jpg, intro_1-3.jpg (whatever has been delivered)')


STEPS['cards'] = cards


SCENE_PICK = {'big': 'a', 'super': 'a', 'mega': 'a', 'epic': 'b', 'max': 'a'}   # epic a: dark navy water (G2)


def scenes():
    """full-screen big-win scenes, one per tier: 1536x1024 delivery cropped to 16:9 around the middle, 1920x1080"""
    (ART / 'bigwin').mkdir(exist_ok=True)
    for k, v in SCENE_PICK.items():
        src = B2 / 'delivery' / f'scene-{k}-{v}.png'
        if not src.exists():
            print('  (not delivered yet)', src.name); continue
        im = Image.open(src).convert('RGB')
        h = round(im.width * 9 / 16); y0 = (im.height - h) // 2
        im.crop((0, y0, im.width, y0 + h)).resize((1920, 1080), Image.LANCZOS).save(ART / 'bigwin' / f'scene_{k}.jpg', quality=90)
    print('scenes: bigwin/scene_*.jpg (whatever has been delivered)')


STEPS['scenes'] = scenes

if __name__ == '__main__':
    for st in (sys.argv[1:] or list(STEPS)):
        STEPS[st]()
