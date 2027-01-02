"""HOT LAP board props and effect cels (2026-12-26): HL-F -> static/assets/sprites/bloomFx.

  potion_2/3/5   nitro bottle, trimmed onto a square (BloomBoardLayer draws it square, label on the round plate)
  hl_track       one cell of the two tyre tracks, blended so it repeats up a reel
  hl_scorch      scorched corner frame of a sticky WILD
  hl_burn_plate  plate behind the Full Burn multiplier
  hl_lane        red light lane rebuilt to one reel by five cells from the top bar and the rails
  hl_flame, hl_nitro, hl_sparks, hl_smoke   4x4 cel atlases, 192 px a cell (src/game/hotLapCels.ts)
  hl_burnout, hl_overheat     same format, from the redrawn -v2 plates (HOTLAP_補圖單_1.md)
  hl_exhaust     the left flame of bigwin-v2 alone, 4x4 cells of 250x336; the right one is its mirror (ExhaustBurst)
usage: python design/build_hotlap_fx.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

APP = Path(__file__).resolve().parents[1]
CELS = Path("E:/stake/proposals/HotLap地下賽車/cels")
OUT = APP / "static/assets/sprites/bloomFx"
TMP = Path("D:/AI-work/temp/hotlap/build")
load = lambda n: Image.open(CELS / f"HL-F-{n}.png").convert("RGBA")


def rs(im, w, h):
    return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")


def solid(im, lo=110, grow=3):
    """largest solid object with its soft rim; the haze round it goes"""
    a = np.asarray(im).copy()
    _, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > lo).astype(np.uint8))
    keep = cv2.dilate((lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((grow, grow), np.uint8))
    al = np.clip((a[..., 3].astype(np.float32) - 60) / 170, 0, 1) * 255
    a[..., 3] = np.where(keep > 0, al, 0).astype(np.uint8)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


save = lambda im, n, q=92: im.save(OUT / f"{n}.webp", quality=q, method=4)
sheet = Image.new("RGBA", (1500, 900), (60, 62, 74, 255))

# ---------------------------------------------------------------- bottles
for i, v in enumerate((2, 3, 5)):
    b = solid(load(f"bottle-{v}")); b = b.crop(b.getbbox())
    N = 320; k = (N - 8) / b.height
    b = rs(b, b.width * k, b.height * k)
    q = Image.new("RGBA", (N, N)); q.alpha_composite(b, ((N - b.width) // 2, 4))
    save(q, f"potion_{v}"); sheet.alpha_composite(q.resize((200, 200)), (i * 210, 0))
    if v == 2:
        a = np.asarray(q); print("bottle", b.size, "of", N)

# ---------------------------------------------------------------- tyre tracks: a repeating cell
t = np.asarray(load("tracks")).astype(np.float32)
cols = np.where((t[..., 3] > 120).sum(0) > 200)[0]; x0, x1 = cols.min() - 14, cols.max() + 15
t = t[:, x0:x1]
row = (t[200:1000, :, :3].mean(2) * t[200:1000, :, 3] / 255)
row = row - row.mean(0)
best = min(range(300, 460), key=lambda p: float(np.abs(row[:-p] - row[p:]).mean()))
w = t.shape[1]
y0, B = 240, 60
P = t.copy(); P[..., :3] *= P[..., 3:] / 255
tile = P[y0:y0 + best].copy()
r = np.linspace(0, 1, B)[:, None, None]
tile[-B:] = tile[-B:] * (1 - r) + P[y0 - B:y0] * r   # its last rows become the rows before its first
al = tile[..., 3:].clip(1, 255); tile[..., :3] = (tile[..., :3] * 255 / al).clip(0, 255)
tr = Image.fromarray(tile.round().astype(np.uint8))
print("track period", best, "width", w)
# the tile covers a whole number of cells: 1 cell = one period, track pair width .62 cell
S = 200
q = Image.new("RGBA", (S, S)); q.alpha_composite(rs(tr, S * .66, S), (round(S * .17), 0)); save(q, "hl_track")
for i in range(3):
    sheet.alpha_composite(q, (660, i * 200))

# ---------------------------------------------------------------- scorch
sc = load("scorch"); a = np.asarray(sc).copy(); a[a[..., 3] < 14] = 0; sc = Image.fromarray(a); print("scorch", sc.getbbox())
sc = sc.crop(sc.getbbox()); sc = rs(sc, 256, 256); save(sc, "hl_scorch"); sheet.alpha_composite(sc, (0, 220))

# ---------------------------------------------------------------- burn plate
bp = solid(load("burn-plate")); bp = bp.crop(bp.getbbox()); bp = rs(bp, 400, 400 * bp.height / bp.width); save(bp, "hl_burn_plate"); print("plate", bp.size)
sheet.alpha_composite(bp, (0, 500))

# ---------------------------------------------------------------- red light lane, 1 reel x 5 cells
ln = solid(load("redlight-lane"), 150); box = (214, 10, 908, 1050); ln = ln.crop(box)
W, H = 220, 1040; k = W / ln.width
ln = rs(ln, W, ln.height * k)
top = ln.crop((0, 0, W, 90)); rail = ln.crop((0, 90, W, 300))
# bottom: the top bar turned over, its lamp replaced by the plain bar between lamp and corner
bot = ImageOps.flip(top)
lane = Image.new("RGBA", (W, H))
lane.paste(rs(rail, W, H - 180), (0, 90)); lane.paste(top, (0, 0)); lane.paste(bot, (0, H - 90))
save(lane, "hl_lane"); sheet.alpha_composite(lane.resize((176, 832)), (900, 20))

# ---------------------------------------------------------------- cels
def cels(name):
    im = np.asarray(load(f"cel-{name}")).astype(np.float32); n = im.shape[0] / 4
    im[..., :3] *= im[..., 3:] / 255
    fr = [im[round(r * n):round((r + 1) * n), round(c * n):round((c + 1) * n)] for r in range(4) for c in range(4)]
    out = []
    for f in fr:
        f = f.copy()
        # cell-border bleed from the neighbour and the generator's faint haze
        e = np.ones(f.shape[:2], np.float32); m = 8
        ramp = np.clip(np.arange(f.shape[1]) / m, 0, 1); e *= np.minimum(ramp, ramp[::-1])[None]
        ramp = np.clip(np.arange(f.shape[0]) / m, 0, 1); e *= np.minimum(ramp, ramp[::-1])[:, None]
        soft = np.clip((f[..., 3] - 10) / 18, 0, 1)
        out.append(cv2.resize(f * (e * soft)[..., None], (192, 192), interpolation=cv2.INTER_AREA))
    return out


def atlas(fr, out):
    A = np.zeros((768, 768, 4), np.float32)
    for i, f in enumerate(fr): A[i // 4 * 192:i // 4 * 192 + 192, i % 4 * 192:i % 4 * 192 + 192] = f
    al = A[..., 3:].clip(1, 255); A[..., :3] = (A[..., :3] * 255 / al).clip(0, 255)
    im = Image.fromarray(A.round().astype(np.uint8)); save(im, out, 90)
    return im


fl = cels("flame-loop")
# 14 and 15 jump back to the first pose: dissolve 13 into 0 instead
fl[14] = fl[13] * .67 + fl[0] * .33; fl[15] = fl[13] * .33 + fl[0] * .67
base = [np.where(f[..., 3].sum(1) > 255)[0].max() for f in fl]; print("flame foot rows", base)
# the drawn feet end in a straight line: feather them so a flame never shows a cut edge
fl = [f * np.clip((max(base) + 1 - np.arange(192)) / 16, 0, 1)[:, None, None] ** 1.3 for f in fl]
f1 = atlas(fl, "hl_flame"); sheet.alpha_composite(f1.resize((384, 384)), (1100, 0))
for n, o in (("nitro-jet", "hl_nitro"), ("sparks", "hl_sparks"), ("tyre-smoke", "hl_smoke")):
    im = atlas(cels(n), o)
    if n != "sparks": sheet.alpha_composite(im.resize((384, 384)), (1100 if n == "nitro-jet" else 480, 400 if n == "nitro-jet" else 500))
# ---------------------------------------------------------------- redrawn cels
for n, o in (("burnout-v2", "hl_burnout"), ("overheat-v2", "hl_overheat")):
    fr = cels(n); im = atlas(fr, o); sheet.alpha_composite(im.resize((300, 300)), (0 if o == "hl_burnout" else 310, 560))
    if o == "hl_burnout":
        f = fr[8][..., 3]; foot = f[150:176].sum(0); L, R = foot[:96], foot[96:]; xs = np.arange(96)
        c = lambda v: float((v * xs).sum() / v.sum()); print("burnout columns at", round(c(L) / 192, 3), round((c(R) + 96) / 192, 3), "foot", round(np.where(f.sum(1) > 255)[0].max() / 192, 3))
raw = np.asarray(load("cel-bigwin-v2")).astype(np.float32); n = raw.shape[0] / 4; CW, CH, SW, SH = 104, 140, 250, 336
A = np.zeros((SH * 4, SW * 4, 4), np.float32); roots = []
for i in range(16):
    x, y = round(i % 4 * n), round(i // 4 * n) + 84; f = raw[y:y + CH, x:x + CW].copy()
    f[..., :3] *= f[..., 3:] / 255; f *= np.clip((f[..., 3:] - 14) / 26, 0, 1)      # the haze round the flame goes
    # the pipe mouth (bright right end of the flame) wanders from cell to cell: pin it to one place
    band = f[72:106, :, :3].mean(2).max(0); root = int(np.where(band > 90)[0].max()); roots.append(root); f = np.roll(f, CW - 10 - root, axis=1)
    f *= np.clip((np.arange(CH)[::-1] - 14) / 12, 0, 1)[:, None, None]
    ramp = np.clip(np.arange(CW) / 5, 0, 1); f *= np.minimum(ramp, ramp[::-1])[None, :, None]
    ramp = np.clip(np.arange(CH) / 6, 0, 1); f *= np.minimum(ramp, ramp[::-1])[:, None, None]
    f = cv2.resize(f, (SW, SH), interpolation=cv2.INTER_CUBIC); f = f + .6 * (f - cv2.GaussianBlur(f, (0, 0), 2.4))
    f = f.clip(0, 255); f[..., :3] = np.minimum(f[..., :3], f[..., 3:]); A[i // 4 * SH:i // 4 * SH + SH, i % 4 * SW:i % 4 * SW + SW] = f
al = A[..., 3:].clip(1, 255); A[..., :3] = (A[..., :3] * 255 / al).clip(0, 255)
im = Image.fromarray(A.round().astype(np.uint8)); print("exhaust roots", roots); save(im, "hl_exhaust", 90); sheet.alpha_composite(im.resize((223, 300)), (620, 560))
# the bank of tyre smoke that covers the feature entry (BloomFeatureEntry): the fullest cel, large
im = load("cel-tyre-smoke"); n = im.width / 4; im = im.crop((3, round(2 * n), round(n) - 3, round(3 * n))); save(rs(im.crop(im.getbbox()), 480, 340), "magic_smoke", 88)
sheet.convert("RGB").save(TMP / "fx_out.jpg", quality=90)
