"""HOT LAP drivers: the approved figures and their "part removed" plates -> layers for build_hotlap_cast.py.

The plates have no shift against the approved figure, so every cut follows the ink line: bare arms are flood-filled from
a seed up to the line that belongs to the clothes, gloves and props are taken by region. Arms lie BEHIND the clothes
(armhole in front) and are continued ~36 px underneath, so a shoulder can turn without a gap. Roxy's picture-left arm
crosses her body and lies in front. The two raised-arm plates came back smaller: fitted on the figure by its head.
usage: python design/hotlap_cast_layers.py [roxy jade]      out: cels/layers/hl_<who>/*.png (1024x1536 + PAD on top)
"""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

CELS = Path("E:/stake/proposals/HotLap地下賽車/cels"); TMP = Path("D:/AI-work/temp/hotlap/build")
PAD, CUT = 256, 1536          # room above the head for a raised arm
B = lambda n: np.asarray(Image.open(CELS / f"HL-{n}.png").convert("RGBA")).copy()
ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
grow = lambda m, r: cv2.dilate(m.astype(np.uint8), ell(r)) > 0
shrink = lambda m, r: cv2.erode(m.astype(np.uint8), ell(r)) > 0
close = lambda m, r: cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, ell(r)) > 0
def poly(pts, shape=(1536, 1024)): m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.int32(pts)], 1); return m > 0
def soft(m, s=.8): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
def skin(a): r, g, b = (a[..., i].astype(int) for i in range(3)); return (a[..., 3] > 200) & (r > 120) & (r - b > 25) & (r > g) & (r + g + b > 300)
def flood(ok, seeds):
    _, lab = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4); ids = {lab[y, x] for x, y in seeds} - {0}; return np.isin(lab, list(ids))
def biggest(m):
    _, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); return lab == 1 + int(np.argmax(st[1:, 4]))
def pale(a): r, g, b = (a[..., i].astype(int) for i in range(3)); return skin(a) & (g > .54 * r) & (b > .34 * r)
def layer(img, m, s=.8): o = img.copy(); o[..., 3] = (o[..., 3] * np.clip(soft(m, s), 0, 1)).astype(np.uint8); return o
def under(img, own, into, r):
    """continue the layer `own` r px below its neighbour: nearest own colour, taken 3 px inside so no ink line is carried"""
    core = shrink(own, 3); core = core & grow(pale(img), 1) & pale(img) if (core & pale(img)).sum() > 2000 else core; _, lab = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(core); lut = np.zeros((lab.max() + 1, 2), int); lut[lab[ys, xs]] = np.stack([ys, xs], 1); src = lut[lab]
    o = img.copy(); z = (shrink(into, 2) | into & grow(own, 3)) & grow(own, r) & ~own; fill = img[src[..., 0], src[..., 1]]; fill = cv2.GaussianBlur(fill, (0, 0), 2); o[z, :3] = fill[z, :3]; o[z, 3] = 255; return o, own | z
def fit_up(img, k, dx, dy):
    M = np.float32([[k, 0, dx], [0, k, dy + PAD]]); f = img.astype(np.float32); f[..., :3] *= f[..., 3:] / 255
    w = cv2.warpAffine(f, M, (1024, 1536 + PAD), flags=cv2.INTER_CUBIC); w[..., :3] /= np.maximum(w[..., 3:], 1) / 255; return w.clip(0, 255).astype(np.uint8)
def head_fit(up, ref, box):
    """scale and shift of the shrunken plate against the figure, from the head"""
    g = lambda a: cv2.cvtColor((a[..., :3] * (a[..., 3:] / 255.)).astype(np.uint8), cv2.COLOR_RGB2GRAY); x0, y0, x1, y1 = box; T, U = g(ref)[y0:y1, x0:x1], g(up); best = (-1,)
    for k in np.arange(1.06, 1.26, .005):
        R = cv2.resize(U, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR); r = cv2.matchTemplate(R, T, cv2.TM_CCOEFF_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
        if v > best[0]: best = (v, k, x0 - loc[0], y0 - loc[1])
    print("  raised plate fit", [round(float(v), 3) for v in best]); return best[1:]
def amber(a, box):
    """the iris came back greenish on some expressions: back to the approved amber"""
    x0, y0, x1, y1 = box; c = a[y0:y1, x0:x1, :3]; h = cv2.cvtColor(c, cv2.COLOR_RGB2HSV); m = (h[..., 0] > 24) & (h[..., 0] < 95) & (h[..., 1] > 45); h[m, 0] = 17; h[m, 1] = np.clip(h[m, 1].astype(int) + 40, 0, 235); a[y0:y1, x0:x1, :3] = cv2.cvtColor(h, cv2.COLOR_HSV2RGB); return a


def split(al, limb):
    """clothes keep their own ink line, everything thinner than a line that borders the bare arm goes with the arm"""
    rest = al & ~limb; core = biggest(cv2.morphologyEx(rest.astype(np.uint8), cv2.MORPH_OPEN, ell(4)) > 0); return rest & grow(core, 4)
def disc(x, y, r): yy, xx = np.mgrid[:1536, :1024]; return np.hypot(xx - x, yy - y) < r
def upto(x0, x1, y1): yy, xx = np.mgrid[:1536, :1024]; return (xx >= x0) & (xx <= x1) & (yy <= y1)


def roxy():
    A, N, S = B("A-roxy"), B("B-roxy-no-arms"), B("B-roxy-no-hair-back"); al = S[..., 3] > 30; L = {}
    # long hair: her own, right of the clip
    r, g, b = (A[..., i].astype(int) for i in range(3)); red = (r - b > 40) & (r > g * 1.7) & (r > 70) & (A[..., 3] > 60)
    reg = poly([(540, 60), (640, 40), (1024, 40), (1024, 440), (596, 440), (596, 332), (560, 302), (556, 250), (553, 212), (540, 150)]); hair = grow(biggest(close(red & reg, 2)), 3) & reg & (A[..., 3] > 8) & ~cv2.morphologyEx(pale(A).astype(np.uint8), cv2.MORPH_OPEN, ell(2)).astype(bool)
    thin = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, ell(2)) > 0; yy, xx = np.mgrid[:1536, :1024]; hair &= grow(thin, 2) | ~((yy > 375) & (xx > 645)); hair = close(hair, 1) & (A[..., 3] > 8)
    # picture-right arm, behind the suit: bare arm up to the strap, then sleeve, hand and helmet
    side = poly([(632, 458), (700, 440), (1024, 440), (1024, 1100), (700, 1100), (676, 800), (672, 640), (660, 560), (640, 500)])
    limb = close(flood(skin(S) & poly([(585, 215), (1024, 215), (1024, 480), (620, 480), (608, 400)]), [(632, 330), (655, 430)]), 3) | side & al; body = split(al, limb); arm_r = biggest(al & ~body)
    # picture-left arm, in front: skin inside its outline, glove and stick
    lim = poly([(120, 330), (292, 330), (345, 420), (366, 409), (374, 404), (383, 340), (389, 300), (390, 222), (470, 216), (492, 250), (488, 294), (470, 335), (461, 366), (446, 402), (430, 440), (412, 480), (380, 525), (300, 525), (120, 420)])
    sk = close(flood(skin(A) & (A[..., 2] > 55) & lim, [(430, 300), (350, 470)]), 3); arm_l = (grow(sk, 4) & lim | poly([(120, 80), (292, 80), (292, 372), (252, 410), (120, 410)])) & (A[..., 3] > 30) & ~((A[..., 0] > 170) & (A[..., 1] < .52 * A[..., 0]) & (np.mgrid[:1536, :1024][1] > 340))
    # the suit under both arms, and her back under the hair where the hair is thick enough to never show the join
    deep = soft(shrink(hair, 14), 3)[..., None]; img = (N * (1 - deep) + S * deep).astype(np.uint8); hollow = hair & ~grow(body, 1)
    bm = (img[..., 3] > 0) & ~hollow & ~(arm_r & grow(hair, 6)); bm = biggest(bm); L["body"] = layer(img, bm)
    o, w = under(S, arm_r, bm & disc(632, 300, 46), 60); L["arm_r"] = layer(o, w); L["arm_l"] = layer(A, arm_l, 1.0); L["hair"] = layer(A, hair)
    U = B("B-roxy-arm-raise"); k, dx, dy = head_fit(U, A, (380, 20, 600, 210)); r, g, b = (U[..., i].astype(int) for i in range(3))
    m = poly([(560, 0), (900, 0), (900, 270), (668, 290), (650, 385), (616, 350), (596, 290), (636, 180)]) & (U[..., 3] > 40); hr = (r - b > 40) & (r > g * 1.9) & (r > 60) & (r + g + b < 420) & poly([(560, 200), (606, 200), (618, 290), (668, 400), (560, 400)]); m = biggest(m & ~grow(hr, 4))
    up = fit_up(layer(U, m), k, dx, dy); own = up[..., 3] > 120; pipe = np.zeros((1536, 1024), np.uint8); cv2.line(pipe, (655, 195), (645, 285), 1, 62); cov = np.concatenate([np.zeros((PAD, 1024), bool), close(hair | bm, 14) & (pipe > 0)]); a = under_pad(up, own, cov, 90)
    L["arm_up"] = a; z = (close(hair | bm, 14) & upto(560, 700, 380) | (hair | bm) & upto(560, 700, 430)) & (shrink(hair, 2) | grow(bm, 6)) & (L["body"][..., 3] < 128) & (S[..., 3] > 128) & arm_r; L["body"][z] = S[z]
    return L, ((476, 134), (72, 80)), (420, 95, 510, 155), A
def under_pad(img, own, into, r):
    core = shrink(own, 3); core = core & grow(pale(img), 1) & pale(img) if (core & pale(img)).sum() > 2000 else core; _, lab = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.where(core); lut = np.zeros((lab.max() + 1, 2), int); lut[lab[ys, xs]] = np.stack([ys, xs], 1); src = lut[lab]
    low = np.arange(own.shape[0])[:, None] > ys.max() - 70; near = cv2.distanceTransform((~own).astype(np.uint8), cv2.DIST_L2, 5) < r; z = into & near & ~own & low; f = cv2.GaussianBlur(img[src[..., 0], src[..., 1]], (0, 0), 2); o = img.copy(); o[z, :3] = f[z, :3]; o[z, 3] = 255; return o


def jade():
    A, S, F = B("A-jade"), B("B-jade-no-ponytail"), B("B-jade-no-belt"); al = S[..., 3] > 30; L = {}
    wr = al & (poly([(290, 232), (445, 204), (445, 250), (402, 259), (300, 276)]) | poly([(110, 235), (180, 243), (222, 250), (236, 262), (238, 276), (205, 290), (190, 325), (110, 325)]) | poly([(574, 211), (604, 207), (625, 145), (775, 145), (775, 280), (640, 264), (617, 241)]))
    left = close(flood(skin(S) & poly([(300, 258), (432, 256), (440, 300), (425, 380), (385, 520), (270, 520)]), [(380, 300), (350, 430)]), 3) | poly([(150, 190), (310, 190), (310, 262), (330, 330), (334, 520), (150, 520)]) & al
    right = close(flood(skin(S) & poly([(628, 285), (900, 285), (900, 600), (560, 600), (612, 480), (668, 400), (640, 330)]), [(655, 330), (690, 520)]), 3) | poly([(690, 540), (1024, 540), (1024, 1100), (735, 1100), (735, 700), (690, 600)]) & al
    body = split(al, left | right | wr); body |= al & ~(left | right) & poly([(585, 238), (640, 268), (652, 284), (653, 296), (640, 312), (600, 300)]); body &= ~(grow(pale(S), 2) & poly([(656, 320), (700, 320), (700, 450), (660, 450)])); rest = al & ~body; la = rest & ~wr & (np.arange(1024) < 470); la = biggest(la); ra = biggest(rest & ~wr & (np.arange(1024) > 500)); wr &= rest; img = S.copy(); t = soft(grow(pale(S), 2) & body & poly([(360, 330), (402, 330), (402, 372), (388, 425), (360, 425)]), 1)[..., None]; img[..., :3] = (img[..., :3] * (1 - t) + np.array([36, 32, 34]) * t).astype(np.uint8)
    # gauge on its chain and the rag swing on their own; what is behind them comes from the plate without the belt
    r, g, b = (S[..., i].astype(int) for i in range(3)); gz = np.zeros((1536, 1024), np.uint8); cv2.ellipse(gz, (333, 656), (17, 21), 0, 0, 360, 1, -1); cv2.ellipse(gz, (328, 690), (8, 14), 0, 0, 360, 1, -1); cv2.circle(gz, (335, 727), 31, 1, -1); cv2.fillPoly(gz, [np.int32([(320, 748), (343, 756), (320, 814), (294, 806)])], 1); gauge = (gz > 0) & al & ~(pale(S) & (np.arange(1536)[:, None] > 752))
    orange = (r > 170) & (g < 150) & (b < 95) & (r - g > 70); rag = grow(biggest(close(orange & poly([(585, 650), (690, 650), (690, 850), (585, 850)]), 3)), 3) & al & ~pale(S)
    for m in (gauge, rag):
        z = grow(m, 9) & body; img[..., :3] = cv2.inpaint(img[..., :3], z.astype(np.uint8), 5, cv2.INPAINT_TELEA); t = (soft(grow(m, 7), 1.5) * (F[..., 3] > 200) * z)[..., None]; img[..., :3] = (img[..., :3] * (1 - t) + F[..., :3] * t).astype(np.uint8)
    t = soft(poly([(608, 805), (662, 805), (655, 880), (612, 868)]) & (F[..., 3] > 200) & body, 3)[..., None]; img[..., :3] = (img[..., :3] * (1 - t) + F[..., :3] * t).astype(np.uint8); body &= ~(grow(gauge, 6) & (F[..., 3] < 60) & (np.arange(1536)[:, None] > 748))
    L["pony"] = B("B-jade-ponytail-only")
    c0, c1 = 424, 602; wx = np.arange(1024); wr &= (wx <= c0) | (wx >= c1); W = layer(S, wr, .5)          # the shaft behind her neck
    (t0, b0), (t1, b1) = (224.8, 251.8), (210.5, 241); xs = np.arange(c0 - 3, c1 + 4)
    u = (xs - c0 + 4) / (c1 - c0 + 18); top, bot = t0 + (t1 - t0) * u, b0 + (b1 - b0) * u; yy = np.arange(1536, dtype=np.float32)[:, None]; v = (yy - top) / (bot - top); smp = lambda t, b, x: cv2.remap(S.astype(np.float32), np.full(v.shape, x, np.float32), (t + v * (b - t)).astype(np.float32), cv2.INTER_LINEAR)
    c = smp(t0, b0, c0 - 4) * (1 - u[None, :, None]) + smp(t1, b1, c1 + 14) * u[None, :, None]; c[..., 3] = 255 * np.clip(np.minimum(v, 1 - v) * (bot - top) + 1.5, 0, 1); q = W[:, xs]; z = ~wr[:, xs]; q[z] = c.clip(0, 255).astype(np.uint8)[z]; W[:, xs] = q; e = wr & (np.abs(wx - c0) < 4) | wr & (np.abs(wx - c1) < 4); W[e] = S[e]
    L["wrench"] = W; o, w = under(S, la, body & (disc(418, 318, 44) | grow(la, 7) & upto(380, 480, 420)), 60); L["arm_l"] = layer(o, w); o, w = under(S, ra, body & (disc(640, 332, 46) | grow(ra, 9) & upto(560, 700, 520)), 60); L["arm_r"] = layer(o, w)
    L["body"] = layer(img, body); L["gauge"] = layer(S, gauge); L["rag"] = layer(S, rag)
    T = B("B-jade-arm-throw"); t = close(flood(skin(T) & poly([(612, 270), (1024, 270), (1024, 420), (672, 420), (664, 360), (640, 320)]), [(720, 330)]), 3); t = biggest((T[..., 3] > 30) & (grow(t, 4) | poly([(772, 260), (1024, 260), (1024, 420), (772, 420)]))); o, w = under(T, t, body & disc(645, 318, 42), 60); L["arm_throw"] = layer(o, w)
    U = B("B-jade-arm-raise"); U[U[..., 3] < 170] = 0; k, dx, dy = head_fit(U, A, (400, 20, 580, 215))
    m = close(flood(skin(U) & poly([(250, 200), (360, 200), (460, 380), (440, 520), (380, 480), (260, 260)]), [(320, 280), (390, 400)]), 3); m = biggest((U[..., 3] > 30) & (grow(m, 4) | poly([(130, 0), (600, 0), (600, 112), (352, 130), (345, 232), (130, 232)])))
    up = fit_up(layer(U, m), k, dx, dy); own = up[..., 3] > 120; cov = np.concatenate([np.zeros((PAD, 1024), bool), body]); L["arm_up"] = under_pad(up, own, cov, 60)
    return L, ((490, 136), (80, 84)), None, A


for who in sys.argv[1:] or ("roxy", "jade"):
    L, face, eyes, A = dict(roxy=roxy, jade=jade)[who](); out = CELS / f"layers/hl_{who}"; out.mkdir(parents=True, exist_ok=True)
    pad = lambda a: np.concatenate([np.zeros((PAD, 1024, 4), np.uint8), a])
    yy, xx = np.mgrid[:1536, :1024]; (cx, cy), (rx, ry) = face; ring = np.clip((1.08 - np.hypot((xx - cx) / rx, (yy - cy) / ry)) / .1, 0, 1)
    for e, n in dict(half="eyes-half", closed="eyes-closed", smile="mouth-smile", joy="face-joy", wow="face-wow", focus="face-focus", wink="face-wink").items():
        f = B(f"B-{who}-{n}"); f = amber(f, eyes) if eyes else f; f[..., 3] = (f[..., 3] * ring).astype(np.uint8); L["f_" + e] = f
    f = np.array(L["body"]); f[..., 3] = (f[..., 3] * ring).astype(np.uint8); L["f_base"] = f          # the face she has on the body, for the changes (src/game/castFaces.ts)
    for n, a in L.items():
        if n != "arm_up": a = np.array(a); a[CUT:] = 0; L[n] = a; a = pad(a)
        Image.fromarray(a).save(out / f"{n}.png")
    # check: the layers put back together against the approved figure, and every layer by itself
    order = [n for n in ("pony", "wrench", "arm_l", "arm_r", "body", "gauge", "rag", "hair") if n in L]
    if who == "roxy": order = ["arm_r", "body", "arm_l", "hair"]
    c = Image.new("RGBA", (1024, 1536), (90, 150, 112, 255)); 
    for n in order: c.alpha_composite(Image.fromarray(L[n]))
    ref = Image.new("RGBA", (1024, 1536), (90, 150, 112, 255)); ref.alpha_composite(Image.fromarray(A)); d = np.abs(np.asarray(c)[:CUT, :, :3].astype(int) - np.asarray(ref)[:CUT, :, :3]).max(2); print(who, "px over 40:", int((d > 40).sum()))
    s = Image.new("RGB", (2120, 1200), (90, 150, 112)); s.paste(c.crop((100, 0, 940, 1000)).convert("RGB").resize((588, 700)), (0, 0)); s.paste(Image.fromarray(np.clip(d * 3, 0, 255).astype(np.uint8)).crop((100, 0, 940, 1000)).resize((420, 500)), (0, 700))
    for i, n in enumerate([n for n in L if n[:2] != "f_"]):
        a = L[n] if n == "arm_up" else np.concatenate([np.zeros((PAD, 1024, 4), np.uint8), L[n]]); im = Image.fromarray(a).crop((100, 60, 1024, 1300)).resize((375, 503)); s.paste(im, (595 + i % 4 * 380, i // 4 * 400 - (0 if i < 4 else 60)), im)
    s.save(TMP / f"lay_{who}.jpg", quality=90)
