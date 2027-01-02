"""VALKISS valkyries: the approved figures and their "part removed" plates -> layers for build_valkiss_cast.py.

Every 1024x1536 plate lies on the approved figure pixel for pixel, so the cuts are outlines drawn by hand on that figure.
An arm that changes pose is its own layer in front, and the body under it comes from the plate without arms. The hand on
the hip never leaves it: that arm keeps the body's own weights. Sigrun's long hair lies between her back and her right arm.
The raised arms and Freya's open arm came on smaller plates: fitted on the figure by the head.
usage: python design/valkiss_cast_layers.py [sigrun freya]      out: cels/layers/vk_<who>/*.png (canvas CW x 1536 + PAD)
"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

CELS = Path("E:/stake/proposals/Valkiss女武神/cels"); TMP = Path("D:/AI-work/temp/valkiss/build")
PAD, PX, CW = 512, 320, 1440          # room above the head for spear and shield, and left of her for an open arm
B = lambda n: np.asarray(Image.open(CELS / f"VK-{n}.png").convert("RGBA")).copy()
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
    """a smaller plate -> the big canvas (PX left of the figure, PAD above it)"""
    M = np.float32([[k, 0, dx + PX], [0, k, dy + PAD]]); f = img.astype(np.float32); f[..., :3] *= f[..., 3:] / 255
    w = cv2.warpAffine(f, M, (CW, 1536 + PAD), flags=cv2.INTER_CUBIC); w[..., :3] /= np.maximum(w[..., 3:], 1) / 255; return w.clip(0, 255).astype(np.uint8)
def head_fit(up, ref, box):
    """scale and shift of the shrunken plate against the figure, from the head"""
    g = lambda a: cv2.cvtColor((a[..., :3] * (a[..., 3:] / 255.)).astype(np.uint8), cv2.COLOR_RGB2GRAY); x0, y0, x1, y1 = box; T, U = g(ref)[y0:y1, x0:x1], g(up); best = (-1,)
    for k in np.arange(1.08, 1.32, .004):
        R = cv2.resize(U, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR); r = cv2.matchTemplate(R, T, cv2.TM_CCOEFF_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
        if v > best[0]: best = (v, k, x0 - loc[0], y0 - loc[1])
    print("  raised plate fit", [round(float(v), 3) for v in best]); return best[1:]
def amber(a, box):
    """the iris came back greenish on some expressions: back to the approved amber"""
    x0, y0, x1, y1 = box; c = a[y0:y1, x0:x1, :3]; h = cv2.cvtColor(c, cv2.COLOR_RGB2HSV); m = (h[..., 0] > 24) & (h[..., 0] < 95) & (h[..., 1] > 45); h[m, 0] = 17; h[m, 1] = np.clip(h[m, 1].astype(int) + 40, 0, 235); a[y0:y1, x0:x1, :3] = cv2.cvtColor(h, cv2.COLOR_HSV2RGB); return a



def mix(a, b, m, s=1.2):
    """picture a with b where m says so (premultiplied, soft edge)"""
    t = np.clip(soft(m, s), 0, 1)[..., None]; pa, pb = (np.concatenate([x[..., :3] * (x[..., 3:] / 255.), x[..., 3:].astype(float)], 2) for x in (a, b)); o = pa * (1 - t) + pb * t
    o[..., :3] /= np.maximum(o[..., 3:], 1) / 255; return o.clip(0, 255).astype(np.uint8)
def seam(l, line, w):
    """fade a layer out towards the body along a line in bare skin (the line's left side, walking down it, is kept)"""
    c = np.ones(l.shape[:2], np.uint8); cv2.polylines(c, [np.int32(line)], False, 0, 1); d = cv2.distanceTransform(c, cv2.DIST_L2, 5); l[..., 3] = (l[..., 3] * np.clip(d / w, 0, 1)).astype(np.uint8); return l


def sigrun():
    A, N, S, K, H, T, U = (B(n) for n in ("A-sigrun-v3", "B-sigrun-no-arms", "B-sigrun-no-hair-back", "B-sigrun-no-skirt", "B-sigrun-hair-only-full", "B-sigrun-arm-throw", "B-sigrun-arm-raise")); al = A[..., 3] > 20; L = {}
    eye = (482, 138, 562, 192)
    for a in (A, N, S, K, T): amber(a, eye)
    # spear arm: pauldron, sleeve, hand and the whole spear
    arm = poly([(468, 288), (478, 270), (495, 260), (515, 256), (545, 266), (563, 282), (574, 308), (578, 322), (562, 338), (553, 356), (545, 376), (538, 400), (527, 418), (500, 432), (465, 442), (452, 452), (440, 476), (400, 512), (330, 535), (262, 566), (262, 1536), (120, 1536), (120, 60), (270, 60), (270, 480), (330, 455), (345, 450), (372, 442), (396, 428), (412, 414), (430, 400), (424, 396), (432, 376), (426, 366), (440, 350), (446, 335), (442, 326), (452, 312)]) & al
    L["arm_l"] = layer(A, arm, .7)
    # long hair, right of the face: off the body onto its own layer, continued under the arm on her hip
    r, g, b = (A[..., i].astype(int) for i in range(3)); red = (r - b > 34) & (r > g * 1.62) & (r > 52)
    reg = poly([(596, 60), (740, 60), (880, 300), (880, 620), (690, 580), (655, 562), (612, 548), (606, 480), (632, 430), (650, 392), (652, 330), (645, 300), (628, 270), (622, 235), (612, 200), (606, 160), (590, 110)])
    armr = poly([(698, 304), (706, 304), (740, 340), (800, 395), (850, 440), (850, 520), (740, 612), (660, 612), (606, 560), (610, 540), (640, 536), (668, 540), (694, 556), (712, 520), (752, 466), (768, 462), (740, 440), (700, 412), (700, 396), (699, 350)]) & (S[..., 3] > 30)
    armr &= ~(poly([(690, 380), (775, 460), (712, 520), (694, 556), (668, 541), (640, 538), (650, 420)]) & ~skin(S) & (S[..., 3] < 200)); hr = close(red & reg & ~armr, 3) & reg & al & ~armr; hr = biggest(hr); c, _ = cv2.findContours(hr.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE), 0; f = hr.astype(np.uint8)
    for q, t in zip(c[0], c[1][0]):
        if t[3] >= 0 and cv2.contourArea(q) < 900: cv2.fillPoly(f, [q], 1)          # the gold beads of the braid
    hr = (f > 0) & ~armr
    h = layer(A, hr); z = grow(hr, 40) & armr & (H[..., 3] > 60); h = mix(h, H, z & ~hr, .8); L["hair"] = h
    body = mix(A, S, grow(hr, 3) & poly([(600, 60), (1024, 60), (1024, 700), (600, 640), (600, 300)]) | armr, 1.); body = mix(body, N, grow(arm, 3) & ~poly([(578, 200), (1024, 200), (1024, 640), (578, 640)]), 1.); body[poly([(240, 446), (424, 446), (430, 470), (432, 560), (240, 610)])] = 0; body[~biggest(body[..., 3] > 0)] = 0
    # the two tails of the skirt
    d = np.abs(A.astype(int) - K).max(2) > 46
    for n, p in dict(skirt_l=[(446, 582), (400, 580), (320, 1040), (375, 1040), (416, 900), (418, 760), (430, 670), (456, 620), (484, 590)], skirt_r=[(676, 584), (712, 588), (790, 800), (790, 1040), (738, 1040), (716, 900), (712, 700), (692, 634)]).items():
        m = biggest(cv2.morphologyEx(close(d & poly(p), 3).astype(np.uint8), cv2.MORPH_OPEN, ell(1)) > 0); m = close(grow(m, 1) & al, 4); L[n] = layer(A, m, .6); body = mix(body, K, grow(m, 4) & (np.arange(1536)[:, None] > 596), 1.)
    L["body"] = body; L["arm_r"] = layer(S, armr & (skin(S) | shrink(armr, 1)), .6)
    t = poly([(0, 240), (240, 240), (300, 306), (375, 305), (398, 288), (430, 280), (455, 271), (482, 260), (512, 256), (545, 264), (562, 282), (574, 308), (579, 324), (560, 345), (546, 362), (528, 372), (500, 370), (470, 366), (420, 367), (300, 386), (100, 405), (0, 405)]) & (T[..., 3] > 20); L["arm_throw"] = layer(T, t, .7)
    k, dx, dy = 1.1, 59, -447; m = poly([(120, 0), (330, 0), (330, 480), (345, 545), (350, 598), (366, 606), (385, 628), (420, 650), (452, 662), (467, 684), (470, 720), (462, 742), (448, 752), (420, 752), (395, 745), (360, 722), (335, 690), (300, 640), (280, 580), (268, 560), (268, 1536), (268, 1560), (120, 1560)], U.shape[:2]) & (U[..., 3] > 20)
    sp = m & (np.arange(U.shape[1])[None] < np.where((np.arange(U.shape[0]) > 404) & (np.arange(U.shape[0]) < 600), 270, 330)[:, None]); L["spear_up"] = fit_up(layer(U, sp & ~poly([(238, 340), (300, 340), (300, 402), (238, 402)], U.shape[:2]), .7), k, dx, dy); L["arm_up"] = fit_up(layer(U, m & ~sp | m & poly([(230, 338), (300, 338), (300, 404), (230, 404)], U.shape[:2]), .7), k, dx, dy); return L, ((520, 178), (60, 72)), A, ["body", "skirt_l", "skirt_r", "hair", "arm_r", "arm_l"]


def freya():
    A, N, S, K, P, O, U = (B(n) for n in ("A-freya-v2", "B-freya-no-arms", "B-freya-no-ponytail", "B-freya-no-skirt", "B-freya-ponytail-only", "B-freya-arm-open", "B-freya-arm-raise")); L = dict(pony=P)
    S = mix(A, S, poly([(0, 0), (470, 0), (470, 40), (430, 60), (398, 110), (398, 330), (372, 340), (350, 360), (334, 400), (331, 470), (330, 600), (330, 900), (0, 900)]), 2.); al = S[..., 3] > 20
    hand = [(335, 541), (350, 540), (378, 520), (396, 505), (418, 501), (440, 512), (441, 520), (432, 523), (453, 538), (455, 549), (447, 553), (447, 566), (433, 567), (429, 577), (410, 575), (386, 581), (371, 593), (345, 593), (322, 582)]
    la = (poly([(60, 180), (372, 246), (394, 250), (399, 290), (394, 330), (372, 330), (354, 353), (336, 384), (331, 420), (331, 470), (335, 541), (322, 582), (300, 640), (290, 900), (60, 900)]) | poly(hand)) & al
    ra = poly([(600, 252), (606, 290), (626, 316), (634, 328), (640, 350), (638, 385), (628, 402), (606, 413), (601, 430), (597, 470), (602, 545), (611, 590), (627, 620), (637, 680), (642, 750), (641, 830), (665, 860), (650, 1000), (740, 1260), (1024, 1260), (1024, 255)]) & al
    L["arm_l"] = seam(layer(S, la, .7), [(392, 244), (400, 290), (395, 331)], 9); L["arm_r"] = seam(layer(S, ra, .7), [(599, 250), (605, 291)], 7)
    # body: the plate without arms under them, minus the hair that hangs behind her there and minus the ink ring it drew round each shoulder
    n = N.copy(); r, g, b = (n[..., i].astype(int) for i in range(3)); keep = poly([(352, 262), (420, 240), (640, 240), (660, 300), (660, 1000), (300, 1000), (300, 660), (318, 610), (352, 560), (400, 520), (432, 460), (420, 420), (408, 400), (372, 352), (348, 330), (344, 290)]); n[~keep] = 0
    for p in ([(386, 262), (392, 300), (386, 340), (360, 352)], [(604, 268), (613, 300), (610, 324)]): z = np.zeros((1536, 1024), np.uint8); cv2.polylines(z, [np.int32(p)], False, 1, 13); n[..., :3] = cv2.inpaint(n[..., :3], z & (n[..., 3] > 0), 5, cv2.INPAINT_TELEA)
    body = mix(S, n, grow(la | ra, 3), 1.)
    d = close(np.abs(S.astype(int) - K).max(2) > 40, 4); p = poly([(476, 556), (500, 562), (534, 588), (566, 578), (590, 556), (590, 600), (569, 640), (558, 720), (553, 800), (554, 950), (561, 1070), (516, 1130), (506, 1120), (506, 1230), (456, 1304), (406, 1232), (410, 940), (428, 860), (440, 790), (462, 730), (490, 700), (488, 620)])
    m = biggest(cv2.morphologyEx((d & p & al).astype(np.uint8), cv2.MORPH_OPEN, ell(2)) > 0); front = poly([(478, 556), (536, 592), (588, 556), (572, 620), (556, 700), (549, 780), (549, 960), (556, 1066), (515, 1122), (472, 1062), (485, 960), (492, 760), (498, 650)]); m = close(m | front & al, 5) & al; L["skirt"] = layer(S, m, .7)
    low = np.arange(1536)[:, None] > 606; L["body"] = mix(body, K, grow(m, 2) & low, 1.)
    k, dx, dy = head_fit(U, A, (430, 45, 560, 205)); m = poly([(462, 648), (494, 612), (499, 590), (520, 560), (560, 540), (590, 480), (560, 420), (440, 380), (440, 0), (860, 0), (860, 420), (655, 470), (640, 560), (672, 640), (672, 980), (595, 980), (560, 860), (546, 800), (553, 762), (553, 735), (532, 712), (512, 696), (485, 672)], U.shape[:2]) & (U[..., 3] > 20)
    L["arm_up"] = fit_up(seam(layer(U, m, .7), [(460, 646), (486, 673)], 7), k, dx, dy)
    k, dx, dy = head_fit(O, A, (430, 45, 560, 205)); m = poly([(200, 170), (460, 170), (560, 180), (578, 238), (610, 236), (650, 228), (682, 214), (712, 206), (744, 212), (752, 250), (750, 288), (728, 296), (704, 281), (680, 291), (592, 293), (601, 340), (597, 420), (575, 500), (552, 560), (540, 690), (420, 690), (200, 300)], O.shape[:2]) & (O[..., 3] > 20)
    L["arm_open"] = fit_up(seam(layer(O, m, .7), [(744, 208), (753, 250), (750, 292)], 7), k, dx, dy); return L, ((492, 128), (64, 74)), A, ["pony", "body", "skirt", "arm_l", "arm_r"]


for who in sys.argv[1:] or ("sigrun", "freya"):
    L, face, A, order = dict(sigrun=sigrun, freya=freya)[who](); out = CELS / f"layers/vk_{who}"; out.mkdir(parents=True, exist_ok=True)
    yy, xx = np.mgrid[:1536, :1024]; (cx, cy), (rx, ry) = face; ring = np.clip((1.08 - np.hypot((xx - cx) / rx, (yy - cy) / ry)) / .1, 0, 1)
    for e, n in dict(half="eyes-half", closed="eyes-closed", smile="mouth-smile", joy="face-joy", wow="face-wow", focus="face-focus", wink="face-wink").items():
        f = B(f"B-{who}-{n}"); f = amber(f, (482, 138, 562, 192)) if who == "sigrun" else f; f[..., 3] = (f[..., 3] * ring).astype(np.uint8); L["f_" + e] = f
    f = np.array(L["body"]); f[..., 3] = (f[..., 3] * ring).astype(np.uint8); L["f_base"] = f          # the face she has on the body, for the changes (src/game/castFaces.ts)
    for n, a in list(L.items()):
        if a.shape[1] != CW: c = np.zeros((1536 + PAD, CW, 4), np.uint8); c[PAD:, PX:PX + 1024] = a; L[n] = a = c
        Image.fromarray(a).save(out / f"{n}.png", compress_level=1)
    bg = (90, 150, 112, 255); c = Image.new("RGBA", (CW, 1536 + PAD), bg)
    for n in order: c.alpha_composite(Image.fromarray(L[n]))
    ref = Image.new("RGBA", c.size, bg); ref.alpha_composite(Image.fromarray(A), (PX, PAD)); d = np.abs(np.asarray(c)[..., :3].astype(int) - np.asarray(ref)[..., :3]).max(2); print(who, "px over 40:", int((d > 40).sum()))
    s = Image.new("RGB", (2400, 1500), bg[:3]); box = (PX + 60, PAD, PX + 1024, PAD + 1300); s.paste(c.crop(box).convert("RGB").resize((560, 755)), (0, 0)); s.paste(Image.fromarray(np.clip(d * 3, 0, 255).astype(np.uint8)).crop(box).resize((540, 728)), (0, 760))
    for i, n in enumerate([n for n in L if n[:2] != "f_"]): im = Image.fromarray(L[n]).crop((0, 0, CW, 1850)).resize((580, 745)); im = Image.fromarray(L[n]).crop((60, 60, CW, 1850)).resize((455, 590)) if 1 else im; s.paste(im, (565 + i % 4 * 458, i // 4 * 740), im)
    s.save(TMP / f"lay_{who}.jpg", quality=90)
