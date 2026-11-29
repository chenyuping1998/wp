# Fang Frenzy UI v2: every plate rebuilt from the game's own painted art (2026-11-28).
#
# Review said "low quality assets / inconsistent art style": the v1 UI (build_fang_ui.mjs) was
# flat resvg vectors next to painted symbols. v2 keeps every canvas size and content box the
# layouts were tuned to, and takes every surface from art already in the game:
#   stone bricks + velvet inlay + bat corners  <- fangFrame/frame_edge.png (the reel frame)
#   silver bezel ring, ruby pendant, moon face  <- fangIntro/moon_body_v1.png
#   bat wing                                    <- fangIntro/wing_left_v1.png
#   velvet                                      <- fangIntro/curtain_left_v1.png
#   castle wall stone                           <- fangIntro/castle_loading_far_v1.png
# Code only decides geometry (9-slice, polar warps) and bevel light on small metal shapes.
# Writes fangUi/*_v2.webp and repoints src/game/assets.ts. v1 files are kept.
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SP = os.path.join(ROOT, 'static/assets/sprites')
OUT = os.path.join(SP, 'fangUi')
FONT = os.path.join(ROOT, 'static/fonts/LilitaOne.ttf')
PREVIEW = sys.argv[1] if len(sys.argv) > 1 else None

def load(rel):
    return Image.open(os.path.join(SP, rel)).convert('RGBA')

FRAME = load('fangFrame/frame_edge.png')          # 1254 sq
MOON = load('fangIntro/moon_body_v1.png')          # 1254 sq
WING = load('fangIntro/wing_left_v1.png')          # 1254 sq
CURTAIN = load('fangIntro/curtain_left_v1.png')    # 724 x 2172
WALL = load('fangIntro/castle_loading_far_v1.png') # 1672 x 941

MOON_C = (619.5, 508.5); MOON_BEZEL = (364.0, 431.0); MOON_R = 430.0
LIGHT = np.array([-0.45, -0.65, 0.62]); LIGHT = LIGHT / np.linalg.norm(LIGHT)  # moon window: upper left

def arr(im): return np.asarray(im).astype(np.float32) / 255.0
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

def sample(src, xs, ys):
    """Bilinear sample an RGBA float array at float coords (premultiplied to avoid dark fringes)."""
    h, w = src.shape[:2]
    pm = src.copy(); pm[..., :3] *= pm[..., 3:4]
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 2); y0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
    fx = np.clip(xs - x0, 0, 1)[..., None]; fy = np.clip(ys - y0, 0, 1)[..., None]
    c = (pm[y0, x0] * (1 - fx) * (1 - fy) + pm[y0, x0 + 1] * fx * (1 - fy)
         + pm[y0 + 1, x0] * (1 - fx) * fy + pm[y0 + 1, x0 + 1] * fx * fy)
    out = c.copy(); a = c[..., 3:4]
    out[..., :3] = np.where(a > 1e-4, c[..., :3] / np.maximum(a, 1e-4), 0)
    return out

def over(dst, src, x=0, y=0):
    dst.alpha_composite(src, (int(round(x)), int(round(y))))

def blur(a, r): return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255

# ---------------------------------------------------------------- materials
def velvet(w, h, dark='#140b1c', tint='#4e2050', polar=None, gain=1.0):
    """Curtain folds recoloured. polar=(cx,cy,r0,r1,pleats) maps folds radially (fan pleats)."""
    lum = VELVET_LUM
    lum3 = np.dstack([lum, lum, lum, np.ones_like(lum)])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sh, sw = lum.shape
    if polar:
        cx, cy, r0, r1, pleats = polar[:5]; phase = polar[5] if len(polar) > 5 else 0.0
        ang = np.arctan2(yy - cy, xx - cx); rad = np.hypot(xx - cx, yy - cy)
        u = (((ang - phase) / (2 * np.pi)) % 1.0) * pleats % 1.0 * (sw - 2)
        v = np.clip((rad - r0) / max(1, r1 - r0), 0, 1) * (sh - 2)
        L = sample(lum3, u, v)[..., 0]
    else:
        k = (sh - 2) / h
        L = sample(lum3, (xx * k) % (sw - 2), yy * k)[..., 0]
    L = np.clip(L * gain, 0, 1) ** 1.25
    d, t = hexc(dark), hexc(tint)
    rgb = d + (t - d) * L[..., None]
    return np.dstack([rgb, np.ones((h, w), np.float32)])

def _velvet_lum():
    """The hanging lower drape of the intro curtain (fully opaque, vertical folds), mirrored so it tiles."""
    a = arr(CURTAIN.crop((24, 1330, 226, 2090)))
    lum = a[..., :3].mean(2)
    lo, hi = np.percentile(lum, [2, 99])
    lum = np.clip((lum - lo) / (hi - lo), 0, 1)
    return np.concatenate([lum, lum[:, ::-1]], axis=1)
VELVET_LUM = _velvet_lum()

def stone(w, h, gain=.85):
    src = WALL.crop((520, 170, 1140, 560)).resize((w, h), Image.LANCZOS)
    a = arr(src); a[..., :3] *= gain; a[..., 3] = 1
    return a

def bevel_metal(mask, radius, lo='#1f1a2e', mid='#8a92ab', hi='#f4f7fc', spec=1.0):
    """Shade a 0..1 mask as polished silver lit from the moon window (upper left)."""
    hgt = blur(mask, radius)
    gy, gx = np.gradient(hgt * radius * 2.2)
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    d = np.clip((n * LIGHT).sum(2), 0, 1)
    s = d ** 2.2
    c0, c1, c2 = hexc(lo), hexc(mid), hexc(hi)
    rgb = np.where(s[..., None] < .5, c0 + (c1 - c0) * (s[..., None] * 2), c1 + (c2 - c1) * (s[..., None] * 2 - 1))
    rgb = rgb + spec * (d ** 40)[..., None] * .6
    return np.dstack([np.clip(rgb, 0, 1), mask])

def poly_mask(w, h, pts, ss=4):
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255

def disc_mask(w, h, cx, cy, r, ss=4):
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).ellipse([(cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss], fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255

# ---------------------------------------------------------------- cut parts
FA = arr(FRAME)
def brick_tile():
    """Top edge of the reel frame between the bat corners, cut at brick joints so it tiles."""
    strip = FA[56:140, 300:960]
    lum = strip[8:48, :, :3].mean((0, 2))
    joints = [i for i in range(3, len(lum) - 3) if lum[i] == lum[i - 3:i + 4].min() and lum[i] < np.median(lum) * .8]
    a, b = joints[0], joints[-1]
    return strip[:, a:b]
BRICK = brick_tile()   # outer (brick) side is row 0, velvet + silver lip at the bottom

def _moon_cut(keep_pendant):
    a = arr(MOON).copy()
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    r = np.hypot(xx - MOON_C[0], yy - MOON_C[1])
    inside = np.clip(MOON_R - 3.5 - r, 0, 1)
    if keep_pendant: inside = np.maximum(inside, (yy > MOON_C[1] + 300) & (np.abs(xx - MOON_C[0]) < 170))
    a[..., 3] *= inside
    return img(a)

def moon_face(size, pendant=False):
    box = (190, 79, 1050, 939 if not pendant else 1170)
    im = _moon_cut(pendant).crop(box)
    k = size / 860
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)

def pendant(width):
    a = arr(MOON).copy()   # only what hangs below the bezel
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    a[..., 3] *= np.clip(np.hypot(xx - MOON_C[0], yy - MOON_C[1]) - 446, 0, 1) * (np.abs(xx - MOON_C[0]) < 112)
    im = img(a).crop((455, 968, 775, 1170)); im = im.crop(im.getbbox()); k = width / im.width
    return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)

def wing(length, flip=False):
    bb = WING.getbbox(); im = WING.crop(bb); k = length / im.width
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im

# ---------------------------------------------------------------- the reel frame as a 9-slice
FB = FRAME.getbbox()               # painted extent incl. bat ears
OUTER = (48, 58, 1206, 1196)       # the stone's outer edge (bats overhang it)
C = 300                            # corner cut: bats and corner crosses fit inside

def frame9(canvas, box, s):
    x0, y0, x1, y1 = box
    def part(cx0, cy0, cx1, cy1, w=None, h=None):
        im = FRAME.crop((cx0, cy0, cx1, cy1))
        return im.resize((max(1, round(w if w else im.width * s)), max(1, round(h if h else im.height * s))), Image.LANCZOS)
    ox, oy = OUTER[0] * s, OUTER[1] * s   # src image origin offset from the stone edge
    cs = C * s
    L = x0 - ox; T = y0 - oy             # where the source (0,0) lands
    R = x1 + (1254 - OUTER[2]) * s; B = y1 + (1254 - OUTER[3]) * s
    def edge(horizontal, cut, length):
        need = length / s
        if horizontal:
            src = FRAME.crop((C, cut[0], 1254 - C, cut[1]))
        else:
            src = FRAME.crop((cut[0], C, cut[1], 1254 - C))
        span = src.width if horizontal else src.height
        tiles = []
        got = 0
        while got < need:
            take = min(span, need - got)
            off = (span - take) / 2
            tiles.append(src.crop((off, 0, off + take, src.height)) if horizontal else src.crop((0, off, src.width, off + take)))
            got += take
        full = Image.new('RGBA', (round(need), src.height) if horizontal else (src.width, round(need)))
        p = 0
        for t in tiles:
            full.paste(t, (round(p), 0) if horizontal else (0, round(p))); p += t.width if horizontal else t.height
        return full.resize((round(length), round(src.height * s)) if horizontal else (round(src.width * s), round(length)), Image.LANCZOS)
    wlen = (R - L) - 2 * cs; hlen = (B - T) - 2 * cs
    if wlen > 0:
        over(canvas, edge(True, (0, C), wlen), L + cs, T)
        over(canvas, edge(True, (1254 - C, 1254), wlen), L + cs, B - cs)
    if hlen > 0:
        over(canvas, edge(False, (0, C), hlen), L, T + cs)
        over(canvas, edge(False, (1254 - C, 1254), hlen), R - cs, T + cs)
    over(canvas, part(0, 0, C, C), L, T)
    over(canvas, part(1254 - C, 0, 1254, C), R - cs, T)
    over(canvas, part(0, 1254 - C, C, 1254), L, B - cs)
    over(canvas, part(1254 - C, 1254 - C, 1254, 1254), R - cs, B - cs)

def inner_shadow(w, h, mask, r, strength=.75):
    inv = 1 - mask
    sh = blur(inv, r) * mask
    return np.dstack([np.zeros((h, w, 3), np.float32), np.clip(sh * strength * 1.6, 0, strength)])

def plate(w, h, box, s, dark='#140b1c', tint='#4a1f4f', moonlight=.18):
    """Velvet-backed board inside the painted reel frame."""
    x0, y0, x1, y1 = box
    inset = 52 * s
    can = Image.new('RGBA', (w, h))
    m = np.zeros((h, w), np.float32)
    m[int(y0 + inset):int(y1 - inset), int(x0 + inset):int(x1 - inset)] = 1
    vel = velvet(w, h, dark, tint); vel[..., 3] = m
    # cool moonlight from the upper left, falling off across the board
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.clip(1 - np.hypot((xx - x0) / (w * .9), (yy - y0) / (h * 1.1)), 0, 1) ** 2 * moonlight
    vel[..., :3] += g[..., None] * hexc('#9bcbd7')
    over(can, img(vel))
    over(can, img(inner_shadow(w, h, m, max(6, 34 * s))))
    frame9(can, box, s)
    return can

# ---------------------------------------------------------------- lettering
def title(text, max_w, max_h, top='#f6f9fc', mid='#b6bfd4', low='#6f6890', bottom='#dbe8ee', stroke='#1c1226', glow=None):
    size = int(max_h)
    while True:
        f = ImageFont.truetype(FONT, size)
        bb = f.getbbox(text, stroke_width=int(size * .07))
        if bb[2] - bb[0] <= max_w and bb[3] - bb[1] <= max_h or size < 12: break
        size -= 2
    sw = int(size * .07); pad = int(size * .4)
    W = bb[2] - bb[0] + pad * 2; H = bb[3] - bb[1] + pad * 2
    def mask(stroke_w):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255, stroke_width=stroke_w, stroke_fill=255)
        return np.asarray(m).astype(np.float32) / 255
    fill_m, stroke_m = mask(0), mask(sw)
    yy = np.linspace(0, 1, H)[:, None, None] * np.ones((1, W, 1))
    ty = (yy - pad / H) / max(1e-3, (H - 2 * pad) / H)
    stops = [(0, hexc(top)), (.45, hexc(mid)), (.62, hexc(low)), (1, hexc(bottom))]
    rgb = np.zeros((H, W, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        k = np.clip((ty - a) / (b - a), 0, 1)
        sel = (ty >= a) & (ty <= b)
        rgb = np.where(sel, ca + (cb - ca) * k, rgb)
    rgb = np.where(ty < 0, hexc(top), np.where(ty > 1, hexc(bottom), rgb))
    # bevel highlight on the letter faces
    met = bevel_metal(fill_m, max(2, size * .035), '#000000', '#808080', '#ffffff', spec=.6)
    rgb = np.clip(rgb * (.72 + .5 * met[..., :3].mean(2, keepdims=True)), 0, 1)
    out = np.zeros((H, W, 4), np.float32)
    shadow = blur(stroke_m, size * .05)
    sh = np.roll(shadow, int(size * .06), axis=0)
    base = np.dstack([np.broadcast_to(hexc('#0b0610'), (H, W, 3)), sh * .85])
    out = base
    if glow:
        gm = blur(stroke_m, size * .18) * .9
        gl = np.dstack([np.broadcast_to(hexc(glow), (H, W, 3)), gm])
        out = comp(gl, out)
    st = np.dstack([np.broadcast_to(hexc(stroke), (H, W, 3)), stroke_m])
    out = comp(out, st)
    out = comp(out, np.dstack([rgb, fill_m]))
    return img(out)

def comp(dst, src):
    a = src[..., 3:4]; b = dst[..., 3:4]
    oa = a + b * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * b * (1 - a)) / np.maximum(oa, 1e-5)
    return np.dstack([rgb, oa[..., 0]])

def put_center(can, im, cx, cy): over(can, im, cx - im.width / 2, cy - im.height / 2)

# ---------------------------------------------------------------- ornaments
def crest(can, cx, cy, tier):
    """Tier medallion on the top rail: ruby -> moon -> winged moon."""
    # no wings here: the top rail leaves ~60px of air, and wings hanging lower read as a moustache
    if tier >= 4:
        for side in (-1, 1):
            p = pendant(52); put_center(can, p, cx + side * 104, cy + 4)
    if tier >= 2:
        size = {2: 108, 3: 124, 4: 136}[tier]
        m = moon_face(size, pendant=tier >= 3)
        over(can, m, cx - m.width / 2, max(0, cy - size / 2 - 4))
    elif tier == 1:
        p = pendant(74); put_center(can, p, cx, cy + 6)

TIERS = [  # name, label, crest tier, title colours, glow
    ('big', 'BIG WIN', 0, ('#f6f9fc', '#b6bfd4', '#6f6890', '#dbe8ee'), None),
    ('super', 'SUPER WIN', 1, ('#eefcff', '#9bcbd7', '#4f6c86', '#cfe3e8'), '#2f6f7f'),
    ('mega', 'MEGA WIN', 2, ('#ffe8ee', '#f08aa4', '#8f2948', '#ffc2d0'), '#8f2948'),
    ('epic', 'EPIC WIN', 3, ('#fff6d4', '#ffd34e', '#b06a1c', '#ffe9a8'), '#b3203a'),
    ('max', 'MAX WIN', 4, ('#fff6d4', '#ffd34e', '#b3203a', '#ffe9a8'), '#e83c5c'),
]

def banner(name, label, tier, cols, glow):
    w, h = 1280, 720
    box = (round(w * .031) + 6, round(h * .056) + 8, round(w * .969) - 6, round(h * .949) - 4)
    can = plate(w, h, box, .5, tint=['#3d1d4a', '#2a3550', '#4c1a33', '#4c1a33', '#5a1426'][tier])
    # recessed well for the rolling amount (Win.svelte: centre .73, width .68)
    ww, wh = w * .70, h * .27; wx, wy = (w - ww) / 2, h * .73 - wh / 2
    m = np.zeros((h, w), np.float32); m[int(wy):int(wy + wh), int(wx):int(wx + wh * 0 + ww)] = 1
    m = blur(m, 3)
    well = np.dstack([np.broadcast_to(hexc('#0a0610'), (h, w, 3)), m * .72])
    over(can, img(well)); over(can, img(inner_shadow(w, h, m, 14, .9)))
    ring =np.clip(blur(m, 4) * 1.0 - m, 0, 1) * 3
    over(can, img(bevel_metal(np.clip(ring, 0, 1), 2.5)))
    # brick divider between the title band and the well
    div = BRICK[:, :]
    strip = img(div).resize((int(w * .74), int(BRICK.shape[0] * .32)), Image.LANCZOS)
    over(can, strip, (w - strip.width) / 2, h * .535)
    t = title(label, w * .62, h * .25, *cols, glow=glow)
    put_center(can, t, w / 2, h * .335)
    crest(can, w / 2, box[1] + 10, tier)
    return can

def framed(w, h, box_frac, s, label=None, label_h=.42, tint='#4a1f4f', crest_tier=-1, label_y=.5):
    box = (round(w * box_frac[0]), round(h * box_frac[1]), round(w * box_frac[2]), round(h * box_frac[3]))
    s = min(s, (box[3] - box[1]) / 610, (box[2] - box[0]) / 610)   # two corners must fit
    can = plate(w, h, box, s, tint=tint)
    if label:
        t = title(label, (box[2] - box[0]) * .72, (box[3] - box[1]) * label_h)
        put_center(can, t, w / 2, box[1] + (box[3] - box[1]) * label_y)
    if crest_tier >= 0: crest(can, w / 2, box[1] + 10, crest_tier)
    return can

# ---------------------------------------------------------------- wheels
def polar_grid(w, h, cx, cy):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.hypot(xx - cx, yy - cy), np.arctan2(yy - cy, xx - cx)

def brick_ring(w, h, cx, cy, r0, r1, a0=-np.pi, a1=np.pi, inward_velvet=True):
    """The reel frame's brick strip bent round a circle (outer side = brick tops)."""
    rad, ang = polar_grid(w, h, cx, cy)
    sh, sw = BRICK.shape[:2]
    k = (r1 - r0) / sh                     # strip scale
    rm = (r0 + r1) / 2
    circ = rm * (a1 - a0) / k
    tiles = max(1, round(circ / sw))
    u = ((ang - a0) / (a1 - a0) * tiles % 1.0) * (sw - 2)
    v = (r1 - rad) / (r1 - r0) * (sh - 2)
    out = sample(BRICK, u, np.clip(v, 0, sh - 2))
    inside = (rad >= r0 - .5) & (rad <= r1 + .5) & (ang >= a0) & (ang <= a1)
    edge = np.clip(np.minimum(rad - r0 + 1, r1 + 1 - rad), 0, 1)
    out[..., 3] *= inside * edge
    return out

def bezel_ring(w, h, cx, cy, r0, r1):
    """The moon pendant's silver bezel, resampled to any radius (light stays upper left)."""
    rad, ang = polar_grid(w, h, cx, cy)
    rs = MOON_BEZEL[0] + (rad - r0) / (r1 - r0) * (MOON_BEZEL[1] - MOON_BEZEL[0])
    # skip the bottom of the bezel, where the ruby pendant hangs from it
    gap = .42
    t = (ang - np.pi / 2) % (2 * np.pi)
    sa = np.pi / 2 + gap + t * (2 * np.pi - 2 * gap) / (2 * np.pi)
    out = sample(arr(MOON), MOON_C[0] + np.cos(sa) * rs, MOON_C[1] + np.sin(sa) * rs)
    edge = np.clip(np.minimum(rad - r0 + 1, r1 + 1 - rad), 0, 1)
    out[..., 3] *= edge
    return out

def stud(can, x, y, r):
    s = int(r * 2 + 8); m = disc_mask(s, s, s / 2, s / 2, r)
    over(can, img(bevel_metal(m, r * .6, '#3b3550', '#b0b7cb', '#ffffff')), x - s / 2, y - s / 2)

LEVEL_VELVET = ['#2a6878', '#5b2d82', '#8f2948', '#9a6a12']   # frost, dusk, blood, full moon
LEVEL_RIM = ['#9bcbd7', '#ac7bd3', '#e67391', '#ffd34e']

def moon_disc(level):
    S = 1024; cx = cy = 512; R = 500
    rad, ang = polar_grid(S, S, cx, cy)
    seg = np.pi / 6
    rel = (ang + np.pi / 2 + seg / 2) % (2 * np.pi)
    idx = (rel // seg).astype(int)
    tint = LEVEL_VELVET[level - 1]
    vel = velvet(S, S, '#120a18', tint, polar=(cx, cy, 120, R, 12, -np.pi / 2 - np.pi / 12), gain=1.05)
    deep = velvet(S, S, '#0b0610', tint, polar=(cx, cy, 120, R, 12, -np.pi / 2 - np.pi / 12), gain=.55)
    rgb = np.where((idx % 2 == 0)[..., None], vel[..., :3], deep[..., :3])
    if level < 4:   # segment 0 (top) is LEVEL UP: lit velvet in the next level's colour
        hot = velvet(S, S, '#2a1424', LEVEL_RIM[level], polar=(cx, cy, 120, R, 12, -np.pi / 2 - np.pi / 12), gain=1.15)[..., :3]
        rgb = np.where((idx == 0)[..., None], hot, rgb)
    # each wedge darkens toward the rim and its edges (depth between spokes)
    within = (rel % seg) / seg
    edge = np.clip(np.minimum(within, 1 - within) * 9, 0, 1) ** .6
    rgb = rgb * (.62 + .38 * edge[..., None]) * (1 - .25 * np.clip((rad - 380) / 120, 0, 1))[..., None]
    a = np.clip(R + .5 - rad, 0, 1)
    out = np.dstack([rgb, a])
    can = img(out)
    # silver spokes on the segment boundaries
    sp = np.zeros((S, S), np.float32)
    for i in range(12):
        t = -np.pi / 2 + (i + .5) * seg; nx, ny = -np.sin(t), np.cos(t); hw = 6
        p0 = (cx + np.cos(t) * 112, cy + np.sin(t) * 112); p1 = (cx + np.cos(t) * 498, cy + np.sin(t) * 498)
        sp = np.maximum(sp, poly_mask(S, S, [(p0[0] + nx * hw * .6, p0[1] + ny * hw * .6), (p1[0] + nx * hw, p1[1] + ny * hw),
                                             (p1[0] - nx * hw, p1[1] - ny * hw), (p0[0] - nx * hw * .6, p0[1] - ny * hw * .6)]))
    shadow = np.dstack([np.zeros((S, S, 3), np.float32), np.roll(blur(sp, 5), 5, axis=0) * .6])
    over(can, img(shadow)); over(can, img(bevel_metal(sp, 3)))
    # hub socket (the hub sprite covers r<82; the socket shows round it)
    over(can, img(bezel_ring(S, S, cx, cy, 96, 126)))
    return can

def moon_ring():
    S = 1200; cx = cy = 600
    can = img(brick_ring(S, S, cx, cy, 504, 584))
    over(can, img(bezel_ring(S, S, cx, cy, 578, 598)))
    for i in range(12):
        t = -np.pi / 2 + (i + .5) * np.pi / 6
        stud(can, cx + np.cos(t) * 548, cy + np.sin(t) * 548, 12)
    return can

def needle():
    w, h = 280, 760
    pts = [(140, 10), (236, 262), (176, 236), (164, 618), (206, 708), (140, 748), (74, 708), (116, 618), (104, 236), (44, 262)]
    m = poly_mask(w, h, pts)
    can = Image.new('RGBA', (w, h))
    sh = np.dstack([np.zeros((h, w, 3), np.float32), np.roll(np.roll(blur(m, 6), 8, 0), 5, 1) * .55])
    over(can, img(sh)); over(can, img(bevel_metal(m, 11)))
    gem = pendant(104).transpose(Image.ROTATE_180)
    over(can, gem, 140 - gem.width / 2, 92)
    return can

def hub():
    S = 300; can = Image.new('RGBA', (S, S))
    m = moon_face(292); over(can, m, (S - m.width) / 2, (S - m.height) / 2)
    return can

def bat_arch():
    w, h = 1600, 860; cx, cy = 800, 860
    can = Image.new('RGBA', (w, h))
    rad, ang = polar_grid(w, h, cx, cy)
    band = (rad >= 572) & (rad <= 724)
    vel = velvet(w, h, '#0e0714', '#4c1a33', polar=(cx, cy, 572, 724, 64), gain=1.0)
    vel[..., :3] *= (.55 + .45 * np.clip(1 - np.abs(rad - 648) / 76, 0, 1))[..., None]
    vel[..., 3] = band * np.clip(np.minimum(rad - 571, 725 - rad), 0, 1)
    over(can, img(vel))
    m = band.astype(np.float32)
    over(can, img(inner_shadow(w, h, blur(m, 1), 16, .85)))
    over(can, img(brick_ring(w, h, cx, cy, 718, 798)))
    over(can, img(bezel_ring(w, h, cx, cy, 548, 576)))
    for a in np.linspace(np.pi + .12, 2 * np.pi - .12, 9):
        stud(can, cx + np.cos(a) * 758, cy + np.sin(a) * 758, 9)
    return can

def crest_plate():
    S = 640; cx = cy = 320
    can = Image.new('RGBA', (S, S))
    rad, _ = polar_grid(S, S, cx, cy)
    vel = velvet(S, S, '#120a1a', '#5a2a66', polar=(cx, cy, 0, 260, 16), gain=1.1)
    vel[..., :3] *= (1 - .45 * np.clip(rad / 260, 0, 1) ** 2)[..., None]
    vel[..., 3] = np.clip(262 - rad, 0, 1)
    over(can, img(vel))
    over(can, img(inner_shadow(S, S, np.clip(262 - rad, 0, 1), 22, .8)))
    over(can, img(bezel_ring(S, S, cx, cy, 252, 300)))
    return can

def spin_button(lit):
    S = 420; can = Image.new('RGBA', (S, S))
    if lit:
        rad, _ = polar_grid(S, S, S / 2, S / 2)
        g = np.clip(1 - rad / 205, 0, 1) ** 1.6
        over(can, img(np.dstack([np.broadcast_to(hexc('#ffe9a8'), (S, S, 3)), g * .55])))
    lw = wing(112); rw = wing(112, flip=True)
    over(can, lw, S / 2 - 98 - lw.width + 14, S / 2 - lw.height * .8)
    over(can, rw, S / 2 + 98 - 14, S / 2 - rw.height * .8)
    m = moon_face(206); over(can, m, (S - m.width) / 2, (S - m.height) / 2)
    if lit:
        a = arr(can); a[..., :3] = np.clip(a[..., :3] * 1.18 + .04, 0, 1); can = img(a)
    return can

def pointer():
    w, h = 180, 240; can = Image.new('RGBA', (w, h))
    p = pendant(170); over(can, p, (w - p.width) / 2, h - p.height)
    stem = poly_mask(w, h, [(80, 4), (100, 4), (104, h - p.height + 10), (76, h - p.height + 10)])
    out = Image.new('RGBA', (w, h)); over(out, img(bevel_metal(stem, 3))); over(out, can)
    return out

# ---------------------------------------------------------------- build
def save(im, name):
    im.save(os.path.join(OUT, name + '_v2.webp'), quality=90, alpha_quality=95, method=6)
    return name + '_v2.webp'

def main():
    m = {}
    for name, label, tier, cols, glow in TIERS:
        key = {'big': 'gbWinBannerBig', 'super': 'gbWinBannerSuperwin', 'mega': 'gbWinBannerMega', 'epic': 'gbWinBannerEpic', 'max': 'gbWinBannerMax'}[name]
        m[key] = save(banner(name, label, tier, cols, glow), 'banner_' + name)
    m['gbFsSign'] = save(framed(1280, 1000, (.03, .11, .97, .94), .78, crest_tier=3), 'free_spins_sign')
    m['gbFsPanel'] = save(framed(1280, 966, (.03, .09, .97, .94), .72, crest_tier=1), 'free_spins_panel')
    m['gbUiTicker'] = save(framed(1280, 220, (.02, .08, .98, .94), .3), 'ticker')
    m['gbUiBuyBonus'] = save(framed(640, 256, (.03, .1, .97, .92), .3), 'buy_panel')
    m['gbUiBuyBonusStone'] = save(framed(640, 640, (.04, .06, .96, .94), .5), 'buy_stone')
    lit = framed(640, 640, (.04, .06, .96, .94), .5, tint='#7a2a4a'); m['gbUiBuyBonusStoneLit'] = save(lit, 'buy_stone_lit')
    m['mummySunTitle'] = save(framed(1280, 320, (.02, .1, .98, .92), .4, 'MOON WHEEL', .5), 'moon_title')
    m['mummyLevelUp'] = save(framed(1000, 420, (.03, .1, .97, .9), .45, 'LEVEL UP', .48, tint='#5a1426'), 'moon_level_up')
    for lv in range(1, 5): m['mummySunDisc%d' % lv] = save(moon_disc(lv), 'moon_disc_%d' % lv)
    m['mummySunRing'] = save(moon_ring(), 'moon_ring')
    m['mummySunNeedle'] = save(needle(), 'moon_needle')
    m['mummySunHub'] = save(hub(), 'moon_hub')
    m['mummyArch'] = save(bat_arch(), 'bat_arch')
    m['mummyPlate'] = save(crest_plate(), 'bat_crest')
    m['mummyButton'] = save(spin_button(False), 'bat_button')
    m['mummyButtonLit'] = save(spin_button(True), 'bat_button_lit')
    m['mummyPointer'] = save(pointer(), 'bat_fang_pointer')
    path = os.path.join(ROOT, 'src/game/assets.ts')
    src = open(path, encoding='utf8').read()
    for key, file in m.items():
        rx = re.compile(r"(\b" + key + r":\s*\{[^}]*?new URL\(\s*['\"])([^'\"]+)(['\"])", re.S)
        if not rx.search(src): raise SystemExit('asset missing: ' + key)
        src = rx.sub(lambda mm: mm.group(1) + '../../assets/sprites/fangUi/' + file + mm.group(3), src, count=1)
    open(path, 'w', encoding='utf8', newline='').write(src)
    print('built', len(m), 'v2 UI textures')

if __name__ == '__main__':
    only = os.environ.get('ONLY')
    if only:   # quick preview of one part: ONLY=banner_epic
        fn = {'disc': lambda: moon_disc(3), 'ring': moon_ring, 'arch': bat_arch, 'crest': crest_plate, 'needle': needle,
              'button': lambda: spin_button(True), 'pointer': pointer, 'sign': lambda: framed(1280, 1000, (.03, .11, .97, .94), .78, crest_tier=3),
              'title': lambda: framed(1280, 320, (.02, .1, .98, .92), .4, 'MOON WHEEL', .5)}
        t = [x for x in TIERS if 'banner_' + x[0] == only]
        im = banner(*t[0]) if t else fn[only]()
        im.save(PREVIEW)
    else:
        main()
