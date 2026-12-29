"""The boss's line throw (SPEC #14/#15, 2026-12-23): his upper arm comes off the crossed arms and flicks something away.
He was painted with his arms crossed and they cannot unfold (motions.py), so the raised arm is three whole drawings (Codex batch 8:
half way, pinched fingers, fingers snapped open), each with the piece of jacket and lower forearm it uncovers. They sit in one slot
over the lower forearm while `fore_over` is hidden.
* No seam: along its edge a drawing takes the weights of whatever lies under it there, and solves the rest between (harmonic, as in
  build_v6.py), so it breathes and leans with the jacket it continues.
* 12-25: what is swapped is the arm alone (`sleeve()` + `the_hand()`), hung on his own forearm bone, so it can travel to the next drawing instead of
  jumping there; the other sleeve's cuff it uncovers is one picture for all three (`flick_under`, slot of its own), it used to move 36 px at each swap.
* The thing he flicks is a picture of its own (slot `prop`): the hand is painted empty.
Runs between assemble.py and finalize.mjs:   /Applications/anaconda3/bin/python3 design/cast_v6/flick.py [mid=b hold=a out=c]
A picture that is not delivered yet is stood in for by its pose guide (timing tests only; finalize refuses to install that)."""
import json, sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parent / 'cast_v7/tools'))
import build_v6 as b6
from b2lib import despill
ORD = D.parent / 'cast_brief/inmates_1221/batch8'; OUT = D / 'out/prisoner'; SRC = D / 'src/prisoner'; W, H = b6.CANVAS
PICK = {'mid': 'b', 'hold': 'a', 'out': 'a'}                       # chosen candidates
STANDIN = False; PICK.update(a.split('=') for a in sys.argv[1:] if '=' in a)
BULGE = {'mid': 16, 'hold': 6, 'out': 6}                            # canvas px the raised elbow's outer edge goes out, so the resting sleeve under it does not show
CUFF = [(458, 520), (440, 600), (478, 620), (500, 545)]              # the raised sleeve's cuff in all three, canvas px
HEEL = {'mid': [(364, 545), (372, 572), (400, 584), (440, 588), (440, 550)], 'hold': [(378, 498), (380, 522), (402, 544), (424, 564), (446, 572), (446, 530)], 'out': [(400, 535), (420, 555), (445, 562), (445, 530)]}      # the shaded underside of the hand, too dark to be found as skin
LOWER = {'mid': [(480, 648), (562, 648), (566, 742), (480, 742)], 'hold': [(462, 638), (532, 638), (536, 742), (462, 742)], 'out': [(462, 638), (526, 638), (600, 690), (706, 700), (706, 736), (462, 742)]}      # the other sleeve's cuff, down to the arm's lower line
SEAM = (500, 540)      # canvas y
# the timing, frames of 60: hand up, fingers closed again, arms folded; and the forearm's turn (deg, + is up) while each drawing shows. Cuff to elbow they are painted
# at 10.2 (folded), 20.7 (mid), 22.5 (hold), 23.0 (out): where one ends the next begins at the same height
UP, CLOSE, FOLD = 6, 42, 47
TRAVEL = [[((0, 0), (3, 0), 'even'), ((3, 0), (6, 2.6), 'in')], [((6, -5.5), (9, 0), 'out')], [((9, 0), (17, 0), 'even')], [((17, 0), (35, 0), 'even'), ((35, 0), (42, -3.0), 'in')],
          [((42, -.7), (47, -6.2), 'on')], [((47, 4.3), (55, 0), 'out')]]
# the other hand, tucked under that arm: slips behind the sleeve as it lifts, comes out and lies down on it again after the arms are folded (deg at the wrist, - is down)
TUCK = -17
CELL = 14; UNDER = ('body', 'towel', 'arms_upper', 'fore_under')
# prop: long side in canvas px, its centre, turn (deg, picture's burnt end to the left); the thumb lies over it, so it is pinched and not stuck on
PROP = {'long': 50, 'turn': -8, 'at': (354, 474)}
THUMB = [(360, 478), (372, 474), (392, 480), (405, 492), (392, 506), (366, 496), (358, 486)]
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
layer = lambda n: np.asarray(Image.open(SRC / f'{n}.png').convert('RGBA'))
isbg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110)
rgb = lambda p: np.asarray(Image.open(p).convert('RGB'))


def down(col, al, P):
    """delivery px -> canvas px, premultiplied"""
    X0, Y0, X1, Y1 = P['crop']; pm = np.dstack([col.astype(np.float32) * (al[..., None] / 255.), al.astype(np.float32)]); o = np.zeros((H, W, 4), np.float32)
    s = np.stack([np.asarray(Image.fromarray(pm[..., c]).resize((X1 - X0, Y1 - Y0), Image.LANCZOS)) for c in range(4)], -1); o[Y0:Y1, X0:X1] = s; a = o[..., 3].clip(0, 255)
    return np.dstack([np.where(a[..., None] > .5, o[..., :3] * 255 / np.maximum(a[..., None], .5), 0).clip(0, 255), a])


def drawing(which):
    item = f'boss-flick-{which}'; P = json.load(open(ORD / 'pose.json'))[item]; inp = rgb(ORD / f'inputs/{item}-input.png')
    global STANDIN; f = ORD / f'delivery/{item}-{PICK[which]}.png'; got = f.exists()
    if not got: STANDIN = True; print('STAND-IN', which)
    dl = rgb(f if got else ORD / f'inputs/{item}-guide.png'); assert dl.shape == inp.shape
    gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80); cloth = ndi.binary_erosion(~isbg(inp) & ~isbg(dl) & ~gr, iterations=6); near = ndi.binary_dilation(gr, iterations=70) & cloth
    off = np.median(inp[near].astype(np.float32) - dl[near], 0); col, key = despill(np.where(isbg(dl)[..., None], dl, np.clip(dl + off, 0, 255)).astype(np.uint8)); A = down(col, key, P); raw = A.copy()
    hole = down(np.zeros_like(inp), gr * 255., P)[..., 3] > 127; bare = np.zeros((H, W), bool)
    for n in UNDER: bare |= layer(n)[..., 3] > 127
    f = layer('fore_under').astype(int); hand = (f[..., 3] > 60) & (np.mgrid[:H, :W][1] > 636) & (np.mgrid[:H, :W][0] < 625)      # the tucked hand's fingers on his sleeve: gone behind the raised arm, so its sleeve goes over all of them
    hole |= ndi.binary_dilation(hand, iterations=9)
    # soft where it meets the cloth it continues, whole where there is nothing under it (the elbow's own outline)
    # the raised hand and its cuff come whole, ink line and all, wherever the hole ended: the soft edge below falls on the coat round them
    fist = down(np.zeros_like(dl), 255. * the_hand(dl, key, P), P)[..., 3] / 255; cuff = Image.new('1', (W, H)); [ImageDraw.Draw(cuff).polygon(p, fill=1) for p in (CUFF, HEEL[which], LOWER[which])]; hole |= ndi.binary_dilation(fist > .5, iterations=16) | ndi.binary_dilation(np.asarray(cuff), iterations=10)
    w = step(ndi.distance_transform_edt(hole), 0, 7); w = np.where(ndi.binary_dilation(~bare, iterations=4) & hole, 1, w)
    # the open fingers reach the outline of his other shoulder: only the hand is taken there, the coat is the rig's own
    if which == 'out': w = w * step(np.mgrid[:H, :W][1], 350, 362)
    # the fist half way up: the shoulder crease drawn over it would stop short, the coat above it is whole already
    if which == 'mid': gy, gx = np.mgrid[:H, :W]; w = w * (1 - step(ndi.distance_transform_edt(fist < .5), 6, 16) * step(-gy, -500, -485) * step(-gx, -432, -418))
    w = np.maximum(w, fist); A[..., 3] *= w; A = out_a_bit(A, which)
    # right of the elbow the towel's loose end stays the rig's own (it swings, and every delivery drew it a little elsewhere); the magenta sliver between jacket and towel goes
    y, x = np.mgrid[:H, :W]; arm = out_a_bit(np.dstack([np.zeros((H, W, 3), np.float32), 255 * the_arm(dl, key, P)]), which)[..., 3] / 255; A[..., 3] *= 1 - (1 - arm) * step(x, 742, 748) * step(y, 560, 575)
    violet = np.minimum(A[..., 0], A[..., 2]) - A[..., 1]; A[..., 3] *= np.where((arm < .5) & (y > 640) | (fist < .3) & (x < 372) & (y < 470), 1 - step(violet, 4, 16), 1); A[A[..., 3] < 6] = 0
    A = tidy(A, which); l, n = ndi.label(A[..., 3] > 12, np.ones((3, 3))); z = ndi.sum(A[..., 3] > 12, l, range(1, n + 1)); A[l != 1 + int(np.argmax(z))] = 0; A[..., 1] = np.where(A[..., 3] < 250, np.minimum(A[..., 1], A[..., [0, 2]].max(-1)), A[..., 1])
    # the arm alone: sleeve and hand to the outside of their ink; up the sleeve it goes over into the resting one where both are painted alike
    fist = np.maximum(fist, outline(dl, HAND[which], P)); m = np.maximum(out_a_bit(np.dstack([np.zeros((H, W, 3), np.float32), 255 * outline(dl, SLEEVE[which], P)]).astype(np.float32), which)[..., 3] / 255, fist)
    # pinholes and nicks between skin and ink closed (the loops between the fingers are 400 px and more)
    m = np.maximum(m, ndi.grey_closing(m, size=(3, 3))); l, k = ndi.label(ndi.binary_fill_holes(m > .5) & (m <= .5)); z = ndi.sum(l > 0, l, range(1, k + 1)) if k else []; m[np.isin(l, [i + 1 for i, a in enumerate(z) if a < 120])] = 1
    # its outer line runs into the resting sleeve's own at the top (the deliveries drew it up to 5 px further out)
    rows = np.arange(SEAM[0], SEAM[1] + 9); edge = lambda q: np.array([np.interp(.5, [q[r, c + 1], q[r, c]], [c + 1, c]) for r in rows for c in [np.nonzero(q[r] >= .5)[0].max()]])
    gap = ndi.gaussian_filter1d(edge(m) - edge(layer('arms_upper')[..., 3] / 255.), 4, mode='nearest'); move = np.interp(y, rows, gap) * (1 - step(y, 535, 612)) * step(x, 690, 765)
    slide = lambda q: ndi.map_coordinates(q, [y, x + move], order=1)
    m = slide(m); arm = out_a_bit(raw, which); pm = [slide(arm[..., c] * arm[..., 3] / 255) for c in range(3)]; a = slide(arm[..., 3]); arm = np.dstack([np.where(a > .5, c * 255 / np.maximum(a, .5), 0).clip(0, 255) for c in pm] + [a])
    out = (layer('arms_upper')[..., 3] > 40) & (m < .5) & (x > 700) & (y > SEAM[1]); print(which, 'outer line moved', gap.round(1)[[0, 20, -1]], 'resting sleeve showing outside', int(out.sum()))
    arm[..., 3] *= m * np.where(x > 600, step(y, *SEAM), 1); arm[arm[..., 3] < 6] = 0
    # the painted ground's violet left in the ink of the fingertips
    v = np.maximum(np.minimum(arm[..., 0], arm[..., 2]) - arm[..., 1], 0); arm[..., 0] -= v; arm[..., 2] -= v
    # as bright as the arm it takes over from (the deliveries' cloth is 8 % darker than the resting sleeve, the hands 3 %): no blink at the swap
    arm[..., :3] = (arm[..., :3] * (1.085 - .055 * fist)[..., None]).clip(0, 255)
    # in the crook of the elbow a few px of the tucked hand's fingertips would look out: the towel painted there stays with the arm
    tips = layer('fore_under')[..., 3] > 8; tips &= (x > 610) & (y < 640) & (arm[..., 3] < 250); arm = np.where((ndi.binary_dilation(tips, iterations=3) & (arm[..., 3] < 250) & (raw[..., 3] > 250))[..., None], raw, arm)
    print(which, 'fingertips', int(tips.sum()), 'colour offset', off.round(1), 'px', int((arm[..., 3] > 0).sum()), 'pieces dropped', n - 1); return arm.round().astype(np.uint8), P, A, m, raw


def under(A, m, P):
    """what the raised arm uncovers: the other sleeve with its cuff and the shaded jacket over it, one picture for all three (from `out`, the highest arm), painted on a little way under the arm"""
    import cv2
    y, x = np.mgrid[:H, :W].astype(np.float32); (ex, ey), (fx, fy) = P['E'], P['F']; low = y > ey + (x - ex) * (fy - ey) / (fx - ex)
    near = ndi.binary_dilation(m > .02, iterations=1); keep = (A[..., 3] > 0) & ~near & low; hid = near & low & ndi.binary_dilation(keep & (A[..., 3] > 250), iterations=30)
    near_c = ndi.distance_transform_edt(~(keep & (A[..., 3] > 60)), return_distances=False, return_indices=True); col = A[near_c[0], near_c[1], :3]; pic = cv2.inpaint(col.round().astype(np.uint8), hid.astype(np.uint8), 5, cv2.INPAINT_TELEA)
    al = np.where(keep, A[..., 3], np.where(hid, 255., 0)) * (1 - step(x, 740, 747)) * step(y, 560, 588); al[al < 6] = 0
    return np.dstack([pic, al.round().astype(np.uint8)])


def out_a_bit(A, which):
    y, x = np.mgrid[:H, :W].astype(np.float32); d = BULGE[which] * step(x, 665, 765) * np.interp(y, [565, 600, 645, 700, 735], [0, .5, 1, 1, 0])
    pm = np.dstack([A[..., :3] * A[..., 3:] / 255, A[..., 3:]]).astype(np.float32); o = np.stack([ndi.map_coordinates(pm[..., c], [y, x - d], order=1) for c in range(4)], -1); a = o[..., 3]
    return np.dstack([np.where(a[..., None] > .5, o[..., :3] * 255 / np.maximum(a[..., None], .5), 0).clip(0, 255), a])


RIM = {'hold': [(772.2, 563), (773.2, 578), (773.6, 594), (773.4, 610), (772.2, 624)], 'out': [(772.2, 563), (771.8, 576), (770.8, 590), (768.6, 608)], 'mid': [(772.2, 563), (771.6, 578), (771.4, 594), (770.6, 608)]}      # the elbow's outer line, from the sleeve above down to where the delivery's own line is whole


def tidy(A, which):
    """12-23: the elbow's outer edge had bites and loose crumbs (the outline's watershed leaked there); hooks of the painted ground hung beside the jacket"""
    y, x = np.mgrid[:H, :W].astype(np.float32); pm = np.dstack([A[..., :3] * A[..., 3:] / 255, A[..., 3:]]).astype(np.float32); R = np.array(RIM[which])
    line = np.interp(y, R[:, 1], R[:, 0]); pm *= np.where((y > 555) & (y < R[-1, 1]) & (x > 745), np.clip(line + 2.9 - x, 0, 1), 1)[..., None]
    # cloth right up to that line, no thin places inside it
    near = ndi.distance_transform_edt(pm[..., 3] < 250, return_distances=False, return_indices=True); thin = (y > 575) & (y < R[-1, 1]) & (x > 752) & (x < line) & (pm[..., 3] < 250); pm = np.where(thin[..., None], pm[near[0], near[1]], pm)
    im = Image.new('L', (80 * 8, 90 * 8)); ImageDraw.Draw(im).line([((a - 730) * 8, (b - 550) * 8) for a, b in R], fill=255, width=38, joint='curve'); m = np.zeros((H, W), np.float32); m[550:640, 730:810] = np.asarray(im.resize((80, 90), Image.BOX)) / 255.
    pm = pm * (1 - m[..., None]) + np.array([6, 5, 4, 255], np.float32) * m[..., None]
    # a smooth outline below it: bumps and bites under 3 px go
    g = ndi.gaussian_filter((pm[..., 3] > 127).astype(np.float32), 2.4); al = np.clip((g - .5) * 5 + .5, 0, 1); k = step(x, 746, 750) * step(y, 600, 612); col = pm / np.maximum(pm[..., 3:], 1e-3) * 255
    near = ndi.distance_transform_edt(pm[..., 3] < 200, return_distances=False, return_indices=True); solid = col[near[0], near[1]]; solid[..., 3] = 255; smooth = np.where((pm[..., 3:] < 200), solid, col) * al[..., None]; pm = pm * (1 - k[..., None]) + smooth * k[..., None]
    pm *= np.where((x > 685) & (x < 699) & (y > 726), 0, 1)[..., None]
    a = pm[..., 3]; return np.dstack([np.where(a[..., None] > .5, pm[..., :3] * 255 / np.maximum(a[..., None], .5), 0).clip(0, 255), a.clip(0, 255)])


def the_hand(dl, key, P):
    """the raised hand with its ink line, in delivery px: skin grown from the wrist, then the dark line round it"""
    X0, Y0, _, _ = P['crop']; k = P['scale']; q = lambda v, o: int((v - o) * k); d = ndi.gaussian_filter(dl.astype(np.float32), (.8, .8, 0)); fx, fy = P['F']; y, x = np.mgrid[:key.shape[0], :key.shape[1]]
    skin = (d[..., 0] - d[..., 1] > 34) & (d[..., 0] - d[..., 2] > 55) & (key > 200) & (x < q(475, X0)) & (y > q(425, Y0)) & (y < q(600, Y0)); l, _ = ndi.label(ndi.binary_opening(skin, iterations=2)); near = l[q(fy, Y0) - 40:q(fy, Y0) + 40, q(fx, X0) - 60:q(fx, X0) + 10]; l = l == np.bincount(near[near > 0]).argmax()
    m = ndi.binary_closing(l, iterations=5) | l; holes = ndi.binary_fill_holes(m) & ~m; h, n = ndi.label(holes); z = ndi.sum(holes, h, range(1, n + 1)) if n else []; m |= np.isin(h, [i + 1 for i, a in enumerate(z) if a < 900])       # nails and highlights; the gaps between fingers stay gaps
    lum = d @ np.array([.299, .587, .114], np.float32); ink = ndi.binary_dilation(m, iterations=9) & (lum < 78); m = ndi.binary_closing(m | ink, iterations=2) & (key > 100); return ndi.gaussian_filter(m.astype(np.float32), .9)


# points on the ink round the raised sleeve, cuff to shoulder, delivery px (None: cut straight across the upper arm)
SLEEVE = {
 'mid': [(597,445),(640,463),(680,479),(703,490),(747,512),(797,525),(850,533),(893,553),(947,561),(1000,563),(999,550),(1030,493),(1060,430),(1100,343),None,(1250,350),(1270,460),(1263,573),(1233,680),(1200,730),(1147,797),(1107,830),(1053,845),(987,837),(920,817),(853,793),(787,760),(733,733),(680,703),(640,673),(607,652),(567,633),(530,613),(532,573),(550,520),(583,453)],
 'out': [(598,413),(633,430),(683,452),(690,463),(733,477),(767,500),(800,508),(827,519),(867,521),(897,540),(947,547),(1000,555),(1005,545),(1033,500),(1060,430),(1100,347),None,(1253,353),(1272,480),(1275,533),(1260,613),(1240,687),(1207,760),(1160,813),(1127,840),(1093,847),(1000,833),(920,810),(840,770),(767,730),(700,690),(653,650),(627,630),(613,625),(570,603),(528,579),(527,560),(537,513),(560,467),(587,423)],
 'hold': [(610,421),(653,437),(697,461),(747,490),(797,510),(867,530),(913,550),(960,555),(993,567),(993,555),(1013,520),(1050,467),(1100,360),None,(1260,367),(1281,480),(1280,553),(1267,647),(1240,720),(1193,793),(1147,847),(1100,870),(1040,860),(973,837),(880,790),(800,743),(720,703),(667,670),(627,637),(617,640),(573,620),(535,599),(537,553),(550,500),(580,450)]}
# the parts of the hand the skin colour does not find (its shaded underside, the two fingers behind): added to `the_hand()`
HAND = {'mid': [(578,450),(545,428),(522,398),(500,368),(484,357),(440,352),(410,348),(380,366),(362,372),(346,388),(345,400),(354,416),(349,430),(352,446),(360,458),(356,472),(360,490),(366,500),(366,515),(376,530),(400,540),(430,552),(460,559),(500,558),(528,568),None,(575,560),None,(600,470)],
 'out': [(450,466),(470,478),(490,490),(520,497),(538,512),None,(560,480),None,(545,430),None,(470,425)],
 'hold': [(402,384),(402,395),(408,415),(412,432),(422,442),(432,440),(445,452),(458,463),(470,460),(478,472),(488,488),(500,500),(520,510),(540,522),None,(570,480),None,(520,410),None,(450,375)]}


def outline(dl, points, P):
    """a painted part to the outside of its ink, canvas px 0..1: the darkest way between the points, then as wide as the ink is there (evened out along the line)"""
    from skimage.graph import route_through_array
    lum = ndi.gaussian_filter(dl.astype(np.float32) @ np.array([.299, .587, .114], np.float32), 1.2); lum[ndi.binary_dilation(isbg(dl), iterations=2)] = 255; cost = .02 + (lum / 255) ** 2; h, w = lum.shape
    def snap(x, y, r=7):
        q = lum[y - r:y + r + 1, x - r:x + r + 1] + .8 * np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]); i = np.unravel_index(np.argmin(q), q.shape); return y - r + i[0], x - r + i[1]
    path, prev, free = [], None, False
    for p in points + points[:1]:
        if p is None: free = True; continue
        q = snap(*p)
        if prev is not None: path += [prev, q] if free else route_through_array(cost, prev, q, fully_connected=True, geometric=True)[0]
        prev, free = q, False
    r = np.array(path, np.float32); c = np.stack([ndi.gaussian_filter1d(r[:, k], 3, mode='wrap') for k in (0, 1)], 1); t = np.gradient(c, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.maximum(np.hypot(*n.T), 1e-6)[:, None]
    inside = Image.new('L', (w, h)); ImageDraw.Draw(inside).polygon([(x, y) for y, x in c], fill=255); body = ndi.binary_fill_holes(np.asarray(inside) > 0)
    probe = (c + 6 * n).round().astype(int); n[body[probe[:, 0].clip(0, h - 1), probe[:, 1].clip(0, w - 1)]] *= -1; wide = np.full(len(c), 12.)
    for d in range(12, 0, -1): q = c + d * n; wide[ndi.map_coordinates(lum, q.T, order=1) > 66] = d - 1
    wide = ndi.gaussian_filter1d(ndi.median_filter(wide, 61, mode='wrap'), 12, mode='wrap').clip(2.5, 11); im = Image.new('L', (w * 2, h * 2)); g = ImageDraw.Draw(im); g.polygon([(2 * x, 2 * y) for y, x in c], fill=255)
    for (y, x), d in zip(c, wide): g.ellipse([2 * (x - d), 2 * (y - d), 2 * (x + d), 2 * (y + d)], fill=255)
    return down(np.zeros_like(dl), np.asarray(im.resize((w, h), Image.BOX)).astype(np.float32), P)[..., 3] / 255


def the_arm(dl, key, P):
    """the raised arm to the outside of its ink line, in canvas px: grown from strokes inside it until the line stops it"""
    from skimage.segmentation import watershed
    from skimage.draw import line
    X0, Y0, _, _ = P['crop']; k = P['scale']; q = lambda x, y: (int((x - X0) * k), int((y - Y0) * k)); mk = np.zeros(key.shape, np.int32); mk[ndi.binary_erosion(key < 20, iterations=2)] = 2; h, w = key.shape
    ex, ey = P['E']; fx, fy = P['F']; inner = [(735, 470), (ex - 30, ey - 18), ((ex + fx) / 2, (ey + fy) / 2), (fx, fy)]
    for v, strokes in ((1, [inner]), (2, [[(772, 745), (778, 780)], [(712, 748), (716, 780)], [(600, 748), (670, 756)]])):
        for t in strokes:
            for a, b in zip(t, t[1:]):
                (xa, ya), (xb, yb) = q(*a), q(*b); r, c = line(ya, xa, yb, xb); ok = (r >= 0) & (r < h) & (c >= 0) & (c < w); mk[r[ok], c[ok]] = v
    lum = ndi.gaussian_filter(dl.astype(np.float32) @ np.array([.299, .587, .114], np.float32), 1.0); lum[key < 40] = 255; m = watershed(255 - lum, mk) == 1
    m = ndi.binary_fill_holes(ndi.binary_opening(m, iterations=2)); m = ndi.binary_dilation(m, iterations=5) & (m | (lum < 70) | (key < 200)); return down(np.zeros_like(dl), 255. * ndi.gaussian_filter(m.astype(np.float32), 1.0), P)[..., 3] / 255


def under_weights(P, names):
    """weights of the topmost drawing that is solid at each point (nearest vertex where none is)"""
    out = np.zeros((len(P), len(names))); left = np.ones(len(P), bool)
    for n in reversed(UNDER):
        m = json.load(open(OUT / f'{n}.mesh.json')); M = {'verts': np.asarray(m['verts']), 'tris': np.asarray(m['tris']), 'W': np.load(OUT / f'{n}.weights.npy'), 'names': m['names'], 'box': m['box'], 'cell': CELLS[n]}
        z = left & (b6.alpha_at(layer(n)[..., 3], P) > 200)
        if z.any(): out[z] = b6.interp_weights(P[z], M, names); left[z] = False
    return out, ~left


def cell_of(n):
    v = np.asarray(json.load(open(OUT / f'{n}.mesh.json'))['verts']); d = np.diff(np.unique(v[:, 0])); return int(np.bincount(d.astype(int)).argmax())


CELLS = {n: cell_of(n) for n in UNDER}
rig = json.load(open(OUT / 'rig.json')); bones = rig['bones']; idx = [b['name'] for b in bones]; world = rig['cast']['world']; ox, oy = rig['cast']['origin']
rig['slots'] = [s for s in rig['slots'] if s['name'] not in ('flick_under', 'flick', 'prop')]; rig['cast']['layers'] = [l for l in rig['cast']['layers'] if not l['name'].startswith(('flick_', 'prop_'))]
b6.CHAIN_PARENT.update(towel1='chest', towel2='towel1')      # the swinging end of the towel counts as the jacket it hangs on
names = sorted({n for m in UNDER for n in json.load(open(OUT / f'{m}.mesh.json'))['names']} - {'towel1', 'towel2'}); att = rig['skins'][0]['attachments']; att['flick'] = {}
att['flick_under'] = {}; got = {w: drawing(w) for w in ('mid', 'hold', 'out')}; pics = {'under': (under(got['out'][2], got['out'][3], got['out'][1]), got['out'][1]), **{w: g[:2] for w, g in got.items()}}
for which, (A, P) in pics.items():
    al = A[..., 3]; V, T, box = b6.grid_mesh(al > 0, CELL); w0, on = under_weights(V, names); pairs = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [0, 2]]]), 1), axis=0)
    if which == 'under':
        depth = ndi.distance_transform_edt(al > 200); edge = on & (depth[np.clip(V[:, 1].astype(int), 0, H - 1), np.clip(V[:, 0].astype(int), 0, W - 1)] < 16)
    else:      # the arm: up the sleeve with the resting sleeve under it, from a third of the way to the wrist all forearm, the elbow solved between
        e, f = (np.array(P[k], float) for k in 'EF'); along = (V - e) @ (f - e) / ((f - e) @ (f - e)); fore = along > .34; top = (V[:, 1] < SEAM[1] + 14) & (along < .2) & on; w0[fore] = 0; w0[fore, names.index('foreArmR')] = 1; edge = fore | top
    # where the drawing underneath changes (sleeve to towel, sleeve to jacket) two neighbours asked for quite different weights and the cloth between them folded: let go of both, the solve runs through
    for _ in range(6 if which == 'under' else 0):
        jump = np.abs(w0[pairs[:, 0]] - w0[pairs[:, 1]]).sum(1) > .12; both = jump & edge[pairs[:, 0]] & edge[pairs[:, 1]]
        if not both.any(): break
        edge[pairs[both].ravel()] = False
    Wt = b6.harmonic(V, T, {int(i): w0[i] for i in np.nonzero(edge)[0]}, len(names))
    for _ in range(12):                                  # what the solve still leaves steep (corners at the rim) takes the mean of its neighbours
        steep = pairs[np.abs(Wt[pairs[:, 0]] - Wt[pairs[:, 1]]).sum(1) > .5].ravel()
        if not len(steep): break
        new = Wt.copy()
        for i in np.unique(steep): new[i] = Wt[np.r_[pairs[pairs[:, 0] == i, 1], pairs[pairs[:, 1] == i, 0], i]].mean(0)
        Wt = new
    print(which, 'pinned', int(edge.sum()), 'largest step between neighbours', round(float(np.abs(Wt[pairs[:, 0]] - Wt[pairs[:, 1]]).sum(1).max()), 2))
    x0, y0, x1, y1 = (int(b) for b in box); name = f'flick_{which}'; slot = 'flick_under' if which == 'under' else 'flick'; Image.fromarray(A[y0:y1, x0:x1]).save(OUT / f'{name}.png', optimize=True); verts = []
    for v in range(len(V)):
        w = Wt[v].copy(); w[w < .015] = 0; top = [k for k in np.argsort(-w)[:4] if w[k] > 0]; s = sum(w[k] for k in top); verts.append(len(top))
        for k in top:
            bw = world[names[k]]; c, sn = math.cos(math.radians(-bw['rot'])), math.sin(math.radians(-bw['rot'])); dx, dy = V[v][0] - ox - bw['x'], oy - V[v][1] - bw['y']
            verts += [idx.index(names[k]), round(c * dx - sn * dy, 3), round(sn * dx + c * dy, 3), round(float(w[k] / s), 4)]
    uvs = [round(q, 6) for x, y in V for q in ((x - x0) / (x1 - x0), (y - y0) / (y1 - y0))]
    att[slot][name] = {'type': 'mesh', 'path': name, 'width': x1 - x0, 'height': y1 - y0, 'uvs': uvs, 'triangles': T.ravel().tolist(), 'vertices': verts}
    ys, xs = np.nonzero(al > 16); rig['cast']['layers'].append({'name': name, 'crop': [x0, y0, x1 - x0, y1 - y0], 'inkBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]})
    json.dump({'names': names, 'verts': V.tolist(), 'tris': T.tolist(), 'box': [x0, y0, x1, y1]}, open(OUT / f'{name}.mesh.json', 'w')); np.save(OUT / f'{name}.weights.npy', Wt)
    if which == 'hold': tip = P['tip']
# the thing between his fingers: a small quad riding the forearm, like the hand
butt = D.parents[1] / 'static/assets/sprites/hardTimeFx/throw_butt.png'; STANDIN |= not butt.exists(); pic = Image.open(butt) if butt.exists() else Image.new('RGBA', (120, 40), (235, 120, 40, 255)); k = PROP['long'] / pic.width; pic = pic.convert('RGBa').resize((PROP['long'], round(pic.height * k)), Image.LANCZOS).convert('RGBA'); tip = PROP.get('at', tip)
# the thumb's share of the picture is cut away: pixel -> canvas is a turn about the prop's centre
yy, xx = np.mgrid[:pic.height, :pic.width]; t = math.radians(-PROP['turn']); px, py = xx + .5 - pic.width / 2, yy + .5 - pic.height / 2; cx, cy = tip[0] + math.cos(t) * px - math.sin(t) * py, tip[1] + math.sin(t) * px + math.cos(t) * py
mask = Image.new('L', (W * 4, H * 4)); ImageDraw.Draw(mask).polygon([(4 * a, 4 * b) for a, b in THUMB], fill=255); front = ndi.map_coordinates(np.asarray(mask.resize((W, H), Image.BOX)).astype(np.float32), [cy - .5, cx - .5], order=1) / 255
pic = np.asarray(pic).copy(); pic[..., 3] = (pic[..., 3] * (1 - front)).round(); pic = Image.fromarray(pic); pic.save(OUT / 'prop_butt.png', optimize=True)
c = world['foreArmR']; a = math.radians(-c['rot']); dx, dy = tip[0] - ox - c['x'], oy - tip[1] - c['y']
att['prop'] = {'prop_butt': {'path': 'prop_butt', 'x': round(math.cos(a) * dx - math.sin(a) * dy, 3), 'y': round(math.sin(a) * dx + math.cos(a) * dy, 3), 'rotation': round(PROP['turn'] - c['rot'], 3), 'width': pic.width, 'height': pic.height}}
hw = math.hypot(*pic.size) / 2; rig['cast']['layers'].append({'name': 'prop_butt', 'crop': [round(tip[0] - pic.width / 2), round(tip[1] - pic.height / 2), pic.width, pic.height], 'inkBox': [round(tip[0] - hw), round(tip[1] - hw), round(tip[0] + hw), round(tip[1] + hw)]})
at = [s['name'] for s in rig['slots']].index('fore_over'); rig['slots'][at:at + 1] = [{'name': 'flick_under', 'bone': 'root'}, rig['slots'][at], {'name': 'flick', 'bone': 'root'}, {'name': 'prop', 'bone': 'foreArmR'}]
rig['cast']['throw'] = {'clip': 'flick', 'at': .285, 'point': [round(tip[0]), round(tip[1])]}; rig['cast']['standIn'] = STANDIN
f = lambda k: round(k / 60 - .0025, 4); seq = [(UP, 'mid'), (9, 'hold'), (17, 'out'), (CLOSE, 'mid'), (FOLD, None)]
rig['animations']['flick']['slots'] = {'flick': {'attachment': [{'name': None}] + [{'time': f(k), 'name': n and f'flick_{n}'} for k, n in seq]},
    'flick_under': {'attachment': [{'name': None}, {'time': f(UP), 'name': 'flick_under'}, {'time': f(FOLD), 'name': None}]},
    'fore_over': {'attachment': [{'name': 'fore_over'}, {'time': f(UP), 'name': None}, {'time': f(FOLD), 'name': 'fore_over'}]},
    'prop': {'attachment': [{'name': None}, {'time': f(9), 'name': 'prop_butt'}, {'time': f(17), 'name': None}]}}
# the forearm: each drawing travels to where the next one is painted; at a swap the bone steps, so the cuff stays where it was
rot = []
for spans in TRAVEL:
    for (k0, v0), (k1, v1), ease in spans:
        t0, t1 = (0 if k0 == 0 else f(k0)), f(k1); (a1, b1), (a2, b2) = {'in': ((1 / 3, 0), (2 / 3, 1 / 3)), 'out': ((1 / 3, 2 / 3), (2 / 3, 1)), 'even': ((1 / 3, 1 / 3), (2 / 3, 2 / 3)), 'on': ((1 / 3, .26), (2 / 3, .58))}[ease]; key = {'time': t0, 'value': -v0, 'curve': [round(t0 + a1 * (t1 - t0), 5), round(-v0 - b1 * (v1 - v0), 4), round(t0 + a2 * (t1 - t0), 5), round(-v0 - b2 * (v1 - v0), 4)]}
        if rot and rot[-1]['time'] >= t0 - 1e-6: rot.pop()
        rot.append(key); rot.append({'time': t1, 'value': -v1, 'curve': 'stepped'})
    rot[-1]['time'] = round(rot[-1]['time'] - .0004, 5)      # the end of this drawing's stretch; the next one's first key is the swap itself
rot[-1].pop('curve'); rot[-1]['time'] = round(rot[-1]['time'] + .0004, 5)
rig['animations']['flick']['bones']['foreArmR'] = {'rotate': rot}
t = lambda k: 0 if k == 0 else f(k); seg = lambda k0, v0, k1, v1, e: {'time': t(k0), 'value': v0, 'curve': [round(q, 5) for q in (t(k0) + (t(k1) - t(k0)) / 3, v0 + (v1 - v0) * (0 if e == 'in' else 2 / 3), t(k0) + 2 * (t(k1) - t(k0)) / 3, v0 + (v1 - v0) * (1 / 3 if e == 'in' else 1))]}
rig['animations']['flick']['bones']['handL'] = {'rotate': [{'value': 0, 'curve': 'stepped'}, seg(2, 0, UP, TUCK / 2, 'in'), {'time': round(t(UP) - .0004, 5), 'value': TUCK / 2, 'curve': 'stepped'}, {'time': t(UP), 'value': TUCK, 'curve': 'stepped'}, seg(FOLD, TUCK, 57, 0, 'out'), {'time': t(57), 'value': 0}]}
(OUT / 'rig.json').write_text(json.dumps(rig)); print('flick on the rig', 'STAND-IN' if STANDIN else PICK, 'throw', rig['cast']['throw'])
