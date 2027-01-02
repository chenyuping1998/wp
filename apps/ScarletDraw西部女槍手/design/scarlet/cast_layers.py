"""Cut the two gunslingers' art (proposal cels SD-*) into rig layers.

Every pose picture is the same woman redrawn with her arms somewhere else. Each is registered onto the arms-less
picture (SIFT + similarity), then only the arm that moved is cut out of it: a rough outline by hand below, refined by
GrabCut, so the sleeve edge follows the paint. Body, hat, hair and legs always come from the arms-less picture.
Coordinates are the base picture's pixels (1024 x 1536); layers may reach outside it.

usage: python design/scarlet/cast_layers.py [scarlett|delilah ...]   -> cels/cast/<who>/<layer>.png + layers.json
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

CELS = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels")
OUT = CELS / "cast"
TMP = Path("D:/AI-work/temp/sd-play/v")
PX, PY = 420, 460
CW, CH = 1024 + PX + 360, 1536 + PY


def read(n):
    a = cv2.imdecode(np.fromfile(CELS / f"SD-{n}.png", np.uint8), -1).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


def pad(a):
    o = np.zeros((CH, CW, 4), np.float32)
    o[PY:PY + a.shape[0], PX:PX + a.shape[1]] = a
    return o


def grey(a):
    return (np.clip(a[..., :3].mean(2) + (1 - a[..., 3]) * .45, 0, 1) * 255).astype(np.uint8)


def over(a, b):
    """b over a, premultiplied"""
    return b + a * (1 - b[..., 3:])


def register(n, base, box=None):
    p = read(n)
    sift = cv2.SIFT_create(6000)
    m0, m1 = [(a[..., 3] > .5).astype(np.uint8) * 255 for a in (base, p)]
    if box:
        k = np.zeros_like(m0)
        k[box[1]:box[3], box[0]:box[2]] = 255
        m0 = m0 & k
    k0, d0 = sift.detectAndCompute(grey(base), m0)
    k1, d1 = sift.detectAndCompute(grey(p), m1)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d0, k=2) if a.distance < .72 * b.distance]
    A, inl = cv2.estimateAffinePartial2D(np.float32([k1[m.queryIdx].pt for m in good]),
                                         np.float32([k0[m.trainIdx].pt for m in good]), ransacReprojThreshold=2.5)
    A = A.copy()
    A[:, 2] += (PX, PY)
    print(f"  {n}: {int(inl.sum())}/{len(good)} matches, scale {A[0, 0]:.3f}")
    return cv2.warpAffine(p, A, (CW, CH), flags=cv2.INTER_CUBIC).clip(0, 1)


def soft(mask, r):
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), r)


def cut(pose, poly, grab=7, feather=.8, seam=None):
    """pose pixels inside the outline; `grab`: how far GrabCut may move it; seam [(x, y, r)]: soft discs (skin joins)"""
    m = np.zeros((CH, CW), np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(poly) + (PX, PY))], 1)
    if grab:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grab + 1,) * 2)
        gc = np.full((CH, CW), cv2.GC_BGD, np.uint8)
        gc[cv2.dilate(m, k) > 0] = cv2.GC_PR_BGD
        gc[m > 0] = cv2.GC_PR_FGD
        gc[cv2.erode(m, k) > 0] = cv2.GC_FGD
        rgb = ((pose[..., :3] + (1 - pose[..., 3:]) * np.float32([.2, .55, .2])) * 255).clip(0, 255).astype(np.uint8)
        ys, xs = np.where(m)
        y0, y1, x0, x1 = max(0, ys.min() - 30), ys.max() + 30, max(0, xs.min() - 30), xs.max() + 30
        g2 = gc[y0:y1, x0:x1].copy()
        cv2.grabCut(rgb[y0:y1, x0:x1].copy(), g2, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        m = np.zeros_like(m)
        m[y0:y1, x0:x1] = ((g2 == cv2.GC_FGD) | (g2 == cv2.GC_PR_FGD)).astype(np.uint8)
        # no crumbs, no pinholes
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        for i in range(1, n):
            if st[i, 4] < max(900, st[1:, 4].max() * .03):
                m[lab == i] = 0
    a = soft(m, feather)
    for x, y, r in seam or []:
        d = np.hypot(*(np.indices((CH, CW))[::-1] - np.array([x + PX, y + PY])[:, None, None])) / r
        t = np.clip((1.6 - d) / .8, 0, 1)
        a = a * (1 - t) + np.minimum(a, soft(m, r * .45)) * t
    return pose * np.minimum(1, a)[..., None]


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


FACES = {"half": "eyes-half", "closed": "eyes-closed", "smile": "mouth-smile", "joy": "face-joy", "wink": "face-wink",
         "wow": "face-wow", "focus": "face-focus"}


def faces(who, base, centre, rx, ry):
    """expressions: the face only, soft at its rim, colour-matched to the base so nothing jumps when one fades in"""
    B = pad(base)
    yy, xx = np.indices((CH, CW))
    d = np.sqrt(((xx - PX - centre[0]) / rx) ** 2 + ((yy - PY - centre[1]) / ry) ** 2)
    rim = np.clip((1 - d) / .22, 0, 1)
    rim = rim * rim * (3 - 2 * rim)
    ring = (d > .8) & (d < 1.1) & (B[..., 3] > .9)
    out = {}
    for k, n in FACES.items():
        p = register(f"B-{who}-{n}", base, (int(centre[0] - rx * 2), int(centre[1] - ry * 2), int(centre[0] + rx * 2), int(centre[1] + ry * 2)))
        gain = (B[ring][:, :3].mean(0) / np.maximum(.02, p[ring][:, :3].mean(0))).clip(.85, 1.18)
        p = np.dstack([(p[..., :3] * gain).clip(0, 1), p[..., 3]])
        out[f"face_{k}"] = p * (rim * B[..., 3])[..., None]
    return out


def scarlett():
    who = "scarlett"
    base = read("B-scarlett-no-arms")
    A, aim, up, hat, rec = [register(n, base) for n in (
        "A-scarlett-v2", "B-scarlett-arm-aim", "B-scarlett-arm-raise", "B-scarlett-arm-hat", "B-scarlett-arm-recoil")]
    L = {}
    body = pad(base)
    # the second revolver stays in its holster (the arms-less picture lost it)
    gun = cut(A, [(652, 742), (664, 700), (688, 690), (700, 660), (732, 664), (734, 700), (712, 706), (704, 742), (690, 770), (662, 770)], 4)
    L["body"] = body
    L["holstered"] = gun
    L["arm_gun_rest"] = cut(A, [(449, 404), (425, 424), (410, 455), (402, 480), (396, 500), (380, 528), (362, 552), (364, 576),
                                (344, 606), (347, 618), (330, 645), (318, 676), (300, 700), (200, 800), (190, 1010), (240, 1010),
                                (330, 830), (385, 705), (400, 652), (415, 642), (442, 634), (486, 584), (489, 556), (478, 528),
                                (466, 512), (452, 490), (442, 466), (440, 436)], 4, seam=[(440, 420, 14)])
    L["arm_gun_aim"] = cut(aim, [(448, 384), (400, 389), (365, 393), (320, 396), (200, 396), (-260, 330), (-260, 460), (190, 470), (286, 476),
                                 (292, 500), (318, 515), (352, 534), (385, 546), (412, 540), (404, 506), (446, 528), (498, 566),
                                 (497, 540), (480, 520), (468, 508), (454, 490), (443, 467), (446, 440), (449, 400)], 4, seam=[(440, 420, 14)])
    # she fires into the air: the arm passes behind hat and hair, so this layer hangs behind the body
    raised = cut(up, [(425, 372), (408, 330), (400, 250), (380, 60), (360, -300), (240, -300), (260, 60), (320, 240), (335, 372), (370, 392)], 3)
    L["arm_gun_up"] = raised
    L["jacket_up"] = cut(up, [(418, 448), (424, 430), (452, 500), (478, 520), (492, 560), (484, 572), (452, 562), (422, 545)], 3)
    L["arm_hip"] = cut(A, [(575, 586), (577, 505), (584, 460), (598, 433), (625, 421), (624, 403), (662, 408), (684, 442), (702, 470), (746, 540),
                           (746, 604), (722, 642), (690, 662), (655, 652), (604, 650), (585, 642), (578, 616), (590, 597), (620, 606),
                           (624, 592)], 3)
    L["arm_hat"] = cut(hat, [(566, 404), (590, 363), (640, 378), (652, 377), (690, 374), (700, 340), (690, 306), (660, 300), (636, 262), (648, 236),
                             (620, 216), (640, 200), (712, 214), (740, 290), (800, 370), (800, 440), (712, 470), (708, 530), (590, 524),
                             (594, 480), (602, 446), (584, 428)], 3, seam=[(578, 395, 18), (584, 424, 10)])
    L["arm_second"] = cut(rec, [(572, 592), (574, 505), (580, 478), (600, 456), (625, 450), (609, 418), (622, 416), (656, 454), (662, 492),
                                (700, 470), (690, 380), (760, 260), (860, 250), (800, 420), (740, 520), (690, 590), (640, 600), (614, 594)], 3)
    L.update(faces(who, base, (556, 268), 50, 60))
    order = ["arm_gun_up", "jacket_up", "body", "holstered", "face_*", "arm_gun_rest", "arm_gun_aim", "arm_hip", "arm_hat", "arm_second"]
    poses = {"rest": (A, ["arm_gun_rest", "arm_hip"]), "aim": (aim, ["arm_gun_aim", "arm_hip"]), "up": (up, ["arm_gun_up", "jacket_up", "arm_hip"]),
             "hat": (hat, ["arm_gun_rest", "arm_hat"]), "second": (rec, ["arm_gun_rest", "arm_second"])}
    return L, order, poses


def delilah():
    who = "delilah"
    base = read("B-delilah-no-arms")
    A, aim, up, blow, lever, nob = [register(n, base) for n in (
        "A-delilah-v2", "B-delilah-arm-aim", "B-delilah-arm-raise", "B-delilah-arm-blow", "B-delilah-arm-lever", "B-delilah-no-braid")]
    B = pad(base)
    L = {}
    # the braid is its own layer, cut out of the arms-less picture; under it the body comes from the picture without one
    braid = [(452, 318), (450, 350), (441, 360), (445, 385), (443, 405), (438, 440), (431, 470), (430, 500), (436, 520), (440, 548), (440, 556),
             (405, 570), (405, 582), (420, 588), (398, 608), (404, 625), (418, 618), (410, 645), (400, 653), (425, 652), (450, 630), (452, 596),
             (470, 592), (473, 585), (466, 556), (462, 545), (470, 520), (471, 490), (474, 460), (480, 430), (494, 400), (497, 385), (506, 375),
             (504, 345), (498, 335), (480, 318)]
    strand = cut(B, braid, 4)
    yy, xx = np.indices((CH, CW))
    yy, xx = yy - PY, xx - PX
    strand = strand * np.clip((yy - 322) / 22, 0, 1)[..., None]
    edge = [(470, 330), (520, 330), (530, 400), (530, 600), (500, 612), (452, 612), (462, 592), (476, 572), (470, 556), (452, 525), (436, 490), (425, 452),
            (416, 436), (420, 366), (450, 358)]
    under = cut(nob, edge, 0, .9)
    hole = np.zeros((CH, CW), np.uint8)
    cv2.fillPoly(hole, [np.int32(np.array(braid) + (PX, PY))], 1)
    hole = soft(cv2.dilate(hole, np.ones((9, 9), np.uint8)), 1.2) * np.clip((yy - 352) / 8, 0, 1)
    hole = hole * (1 - ((yy > 606) & (xx > 452 - (yy - 606) * .6)))  # the tail over the shorts stays painted on them
    body = B * (1 - hole[..., None]) + under * hole[..., None]
    L["body"] = body
    L["braid"] = strand
    hip = [(446, 362), (420, 366), (395, 380), (370, 402), (345, 402), (308, 430), (300, 470), (255, 510), (205, 590), (205, 760), (350, 760), (352, 640),
           (372, 668), (400, 672), (446, 690), (456, 686), (482, 672), (486, 640), (478, 622), (440, 618), (400, 636), (380, 626), (350, 590),
           (405, 604), (440, 556), (452, 520), (462, 470), (452, 430)]
    L["arm_hip"] = cut(nob, hip, 4, seam=[(440, 385, 16)])
    L["hand_hip"] = cut(nob, [(338, 590), (352, 600), (385, 628), (430, 614), (470, 612), (486, 640), (484, 676), (456, 690), (400, 676), (366, 668), (330, 630)], 3)
    rifle = [(640, 404), (652, 452), (664, 436), (652, 478), (634, 520), (616, 556), (606, 578), (642, 592), (640, 640), (700, 760), (800, 760),
             (800, 400), (900, 120), (840, 140), (700, 300), (670, 350), (656, 392)]
    L["arm_rifle"] = cut(A, rifle, 4)
    L["arm_lever"] = cut(lever, rifle, 4)
    L["arms_aim"] = cut(aim, [(-80, 290), (-80, 360), (180, 380), (230, 440), (240, 540), (340, 620), (400, 540), (436, 500), (470, 510), (446, 470),
                              (448, 436), (456, 412), (476, 392), (494, 400), (512, 416), (540, 428), (556, 452), (628, 462), (630, 500), (652, 600),
                              (690, 580), (744, 500), (740, 400), (738, 350), (700, 318), (650, 322), (636, 352), (614, 356), (560, 350),
                              (480, 340), (440, 320), (400, 312), (300, 308)], 3)
    L["arm_up"] = cut(up, [(584, 372), (602, 336), (612, 310), (606, 296), (634, 280), (646, 120), (640, 60), (400, 90), (400, -40), (880, -40), (880, 40),
                           (690, 60), (690, 280), (704, 320), (716, 430), (700, 560), (640, 600), (630, 500), (634, 440), (622, 410), (606, 388)], 4,
                      seam=[(600, 380, 12)])
    L["arm_blow"] = cut(blow, [(392, 334), (420, 332), (474, 352), (482, 376), (462, 396), (452, 420), (446, 470), (436, 510), (432, 566), (400, 600),
                               (340, 760), (262, 660), (300, 500), (322, 440), (376, 424), (386, 380), (416, 362)], 4, seam=[(400, 390, 10)])
    L.update(faces(who, base, (500, 290), 54, 58))
    order = ["body", "face_*", "arm_hip", "arm_rifle", "arm_lever", "arm_up", "braid", "hand_hip", "arm_blow", "arms_aim"]
    poses = {"rest": (A, ["arm_hip", "hand_hip", "arm_rifle", "braid"]), "aim": (aim, ["arms_aim", "braid"]), "up": (up, ["arm_up", "arm_hip", "hand_hip", "braid"]),
             "blow": (blow, ["arm_blow", "arm_rifle", "braid"]), "lever": (lever, ["arm_hip", "hand_hip", "arm_lever", "braid"])}
    return L, order, poses


def build(who):
    print(who)
    L, order, poses = {"scarlett": scarlett, "delilah": delilah}[who]()
    out = OUT / who
    out.mkdir(parents=True, exist_ok=True)
    full, info = [], {}
    for o in order:
        full += sorted(k for k in L if k.startswith("face_")) if o == "face_*" else [o]
    for k in full:
        a = L[k]
        ys, xs = np.where(a[..., 3] > .01)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        c = a[y0:y1, x0:x1].copy()
        c[..., :3] = np.where(c[..., 3:] > 0, c[..., :3] / np.maximum(c[..., 3:], 1e-4), 0)
        cv2.imencode(".png", (c.clip(0, 1) * 255).round().astype(np.uint8))[1].tofile(out / f"{k}.png")
        info[k] = dict(x=int(x0 - PX), y=int(y0 - PY), w=int(x1 - x0), h=int(y1 - y0))
    (out / "layers.json").write_text(json.dumps(dict(order=full, layers=info), indent=1), encoding="utf-8")
    # check sheet: each pose put back together (top) against the picture it came from (bottom)
    cols = []
    for p, (src, use) in poses.items():
        c = np.zeros_like(src)
        for k in full:
            if k in use or k in ("body", "holstered"):
                c = over(c, L[k])
        v = [cv2.resize(((i[..., :3] + (1 - i[..., 3:]) * .42).clip(0, 1) * 255).astype(np.uint8)[120:1260, 130:1330], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for i in (c, src)]
        cols.append(np.vstack(v))
    cv2.imencode(".jpg", np.hstack(cols), [1, 90])[1].tofile(TMP / f"cast_{who}.jpg")
    f = []
    for k in [None] + [k for k in full if k.startswith("face_")]:
        c = L["body"] if k is None else over(L["body"], L[k])
        y, x = (PY + 150, PX + 430)
        f.append(((c[..., :3] + (1 - c[..., 3:]) * .42).clip(0, 1) * 255).astype(np.uint8)[y:y + 230, x:x + 230])
    cv2.imencode(".jpg", np.hstack(f), [1, 92])[1].tofile(TMP / f"face_{who}.jpg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["scarlett", "delilah"]:
        build(w)
