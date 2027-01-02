"""What hangs from the two gunslingers, cut out of the picture of the body so that it can swing on its own.

Painted in one piece with her, a ribbon or a strip of leather can only drag the skin round it along. Here each becomes a
layer of its own (cels/cast/<who>/rig_<name>.png) and what it covered is painted back in underneath (rig_body.png): skin
runs on smoothly from its surroundings, leather in the shade of the fringe, nothing where there was nothing behind it.
At rest layer over body is the original picture to the pixel (checked at the end). build_cast.py hangs them on springs.

usage: python design/scarlet/trims.py   -> the layers + a check sheet (found / underneath / both)
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SRC = Path("E:/stake/proposals/ScarletDraw西部女槍手/cels/cast")
TMP = Path("D:/AI-work/temp/sd-play/v")

red = lambda r, g, b: (r > 45) & (g < .47 * r)  # noqa: E731
gold = lambda r, g, b: (r > 120) & (g > .6 * r) & (b < .5 * r)  # noqa: E731
silver = lambda r, g, b: (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 46) | (r < 105)  # noqa: E731
lace = lambda r, g, b: (g > .675 * r) | (r < 95)  # noqa: E731
blue = lambda r, g, b: (b > .8 * r) | ((r + g + b) < 190)  # noqa: E731
paint = lambda r, g, b: np.ones_like(r, bool)  # noqa: E731

# name: outline, which paint inside it, what was behind (outline of the solid part, None = solid wherever the body is),
#       how that is painted in, how far the join reaches
TRIMS = {
    "scarlett": {
        "chaps_l": dict(poly=[(396, 812), (409, 822), (409, 860), (410, 1000), (409, 1036), (406, 1072), (393, 1082), (386, 1081), (375, 1083), (370, 1118), (360, 1118), (354, 1150), (347, 1176),
                              (342, 1200), (337, 1222), (334, 1246), (338, 1256), (354, 1262), (358, 1280), (360, 1300), (346, 1316), (300, 1316), (300, 1120), (340, 900), (372, 850), (392, 846)],
                        paint=lambda r, g, b: ~(red(r, g, b) & (r > 95) & (g < .4 * r)),
                        behind=[(404, 800), (401, 850), (400, 1000), (393, 1040), (378, 1084), (368, 1112), (357, 1150), (350, 1180), (343, 1205), (336, 1240), (341, 1256), (356, 1264), (361, 1300), (362, 1330), (480, 1330), (480, 800)], fill="leather", grow=2),
        "chaps_r": dict(poly=[(649, 822), (662, 815), (668, 850), (704, 850), (735, 920), (730, 1340), (676, 1340), (661, 1302), (661, 1268), (651, 1267), (647, 1197), (635, 1197), (635, 1164), (626, 1164), (622, 1168), (612, 1167),
                              (612, 1095), (604, 1094), (609, 1060), (616, 1028), (625, 1004), (634, 984), (641, 964), (646, 948), (650, 930)],
                        paint=lambda r, g, b: ~(red(r, g, b) & (r > 95) & (g < .4 * r)),
                        behind=[(560, 800), (655, 800), (657, 900), (658, 1000), (662, 1100), (660, 1200), (660, 1245), (667, 1268), (669, 1289), (650, 1297), (648, 1340), (560, 1340)], fill="leather", grow=2),
        "holster_l": dict(poly=[(354, 724), (392, 724), (393, 750), (390, 800), (389, 838), (384, 852), (374, 859), (362, 858), (356, 800)], paint=lambda r, g, b: red(r, g, b) | gold(r, g, b) | (r + g + b < 120),
                          behind=[(393, 715), (480, 715), (480, 900), (398, 900), (393, 850)], fill="leather", grow=1),
        "holster_r": dict(poly=[(665, 744), (668, 736), (690, 724), (722, 716), (712, 800), (700, 864), (672, 862), (668, 840), (666, 800)], paint=lambda r, g, b: red(r, g, b) | gold(r, g, b) | (r < 140),
                          behind=[(560, 715), (661, 715), (665, 760), (663, 850), (658, 900), (560, 900)], fill="leather", grow=1),
        "bow": dict(poly=[(463, 397), (512, 397), (512, 514), (470, 514), (436, 480), (452, 410)], paint=red, behind=None, fill="skin", grow=7, close=25, keep=[(430, 300), (520, 300), (520, 404), (430, 404)], stay=[(440, 509), (458, 510), (474, 518), (522, 532), (560, 520), (560, 570), (440, 570)]),
        "tie": dict(poly=[(500, 549), (552, 549), (558, 600), (556, 634), (500, 634)], paint=red, behind=None, fill="skin", grow=7, close=25, keep=[(490, 480), (570, 480), (570, 556), (490, 556)], stay=[(400, 636), (600, 636), (600, 700), (400, 700)]),
    },
    "delilah": {
        "charm_a": dict(poly=[(598, 681), (611, 684), (619, 730), (622, 742), (628, 764), (619, 780), (607, 770), (607, 742), (602, 722)], also=[(612, 745), (617, 745), (618, 754), (614, 754)], paint=silver, behind=None, fill="cloth", grow=4, keep=[(590, 640), (640, 640), (640, 690), (590, 690)]),
        "charm_b": dict(poly=[(613, 681), (623, 678), (634, 728), (640, 742), (635, 757), (626, 746), (621, 738), (621, 724)], paint=silver, behind=None, fill="cloth", grow=4, keep=[(590, 640), (640, 640), (640, 687), (590, 687)]),
        "lace_l": dict(poly=[(397, 726), (414, 720), (415, 818), (403, 816), (403, 768), (397, 791), (386, 788), (393, 758)], paint=lace, behind=None, fill="skin", grow=9, close=13, keep=[(370, 690), (430, 690), (430, 732), (400, 734), (370, 745)]),
        "lace_r": dict(poly=[(674, 722), (682, 718), (696, 742), (699, 792), (692, 842), (682, 842), (676, 796), (673, 764)], paint=paint, behind=[(500, 640), (672, 640), (673, 760), (671, 842), (500, 842)], fill="skin", grow=1),
        "scarf": dict(poly=[(506, 372), (540, 374), (560, 374), (592, 360), (592, 380), (574, 424), (560, 422), (512, 390)], paint=lambda r, g, b: ~((r > 185) & (g < .78 * r)), behind=None, fill="skin", grow=4, inside=[(500, 330), (596, 330), (594, 380), (574, 424), (560, 423), (500, 386)],
                      keep=[(480, 300), (610, 300), (590, 376), (581, 386), (568, 404), (558, 406), (524, 385), (500, 382)]),
    },
}


# what the shadow of a cut piece left behind: painted over, no layer of its own
MEND = {
    "delilah": {
        "_hem": dict(poly=[(613, 736), (633, 733), (633, 743), (613, 745)], paint=lambda r, g, b: r > -1, behind=None, fill="cloth", grow=1),
        "_thigh": dict(poly=[(604, 756), (616, 748), (628, 746), (638, 747), (641, 756), (634, 787), (608, 787)], paint=lambda r, g, b: r > -1, behind=None, fill="skin", grow=1),
    },
}


def poly_mask(shape, pts, off, blur=0.0):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(pts) - off)], 255)
    return (cv2.GaussianBlur(m, (0, 0), blur) if blur else m).astype(np.float32) / 255


def spread(rgb, known):
    """the unknown part filled from its surroundings as a soap film would: coarse to fine"""
    levels = [(rgb * known[..., None], known.astype(np.float32))]
    while min(levels[-1][1].shape) > 2:
        c, w = levels[-1]
        levels.append((cv2.pyrDown(c), cv2.pyrDown(w)))
    c, w = levels[-1]
    out = c / np.maximum(w[..., None], 1e-4)
    for c, w in levels[-2::-1]:
        up = cv2.resize(out, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_LINEAR)
        k = np.clip(w, 0, 1)[..., None]
        out = np.where(w[..., None] > 1e-3, c / np.maximum(w[..., None], 1e-3), 0) * k + up * (1 - k)
    for _ in range(60):
        out = np.where(known[..., None] > .5, rgb, cv2.blur(out, (5, 5)))
    return out


def cut(who, body_file="body.png"):
    """-> {name: box} ; writes rig_body.png and rig_<name>.png"""
    src = SRC / who
    b = json.loads((src / "layers.json").read_text(encoding="utf-8"))["layers"]["body"]
    off = (b["x"], b["y"])
    im = np.asarray(Image.open(src / body_file).convert("RGBA")).astype(np.float32)
    base = im.copy()
    boxes = {}
    for name, t in {**TRIMS[who], **MEND.get(who, {})}.items():
        rgb, al = base[..., :3], base[..., 3]
        soft = cv2.GaussianBlur(rgb, (0, 0), .7)
        m = (poly_mask(al.shape, t["poly"], off) > .5) & t["paint"](*np.moveaxis(soft, 2, 0)) & (al > 4)
        if "also" in t:
            m |= poly_mask(al.shape, t["also"], off) > .5
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        m[np.isin(lab, [i for i in range(1, n) if st[i, 4] < 30])] = 0
        if t["fill"] == "leather":
            m = cv2.dilate(m, np.ones((3, 3)))
        edge = np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8), 0, 1)
        edge[al <= 0] = 0
        piece = im.copy()
        piece[..., 3] = im[..., 3] * edge
        # underneath
        wide = cv2.morphologyEx(np.pad(m, 30), cv2.MORPH_CLOSE, np.ones((t["close"],) * 2))[30:-30, 30:-30] if "close" in t else m
        hole = cv2.dilate(wide, np.ones((2 * t["grow"] + 1,) * 2)) > 0
        solid = np.ones(al.shape, bool) if t["behind"] is None else poly_mask(al.shape, t["behind"], off) > .5
        if t["fill"] == "skin":
            r, g, b_ = np.moveaxis(soft, 2, 0)
            known = (al > 250) & ~hole & (r > 150) & (g > .5 * r) & (b_ < .75 * r)  # skin, and nothing else
            if "inside" in t:
                known &= poly_mask(al.shape, t["inside"], off) < .5
            under = spread(rgb, known)
        elif t["fill"] == "leather":
            r, g, b_ = np.moveaxis(soft, 2, 0)
            known = (al > 250) & ~hole & solid & (r < 125) & (r - b_ < 42)        # her leather, not its lit rim or her skin
            under = spread(rgb, known)
            under = under * .72
        else:
            hide = (hole | (al < 250)).astype(np.uint8) * 255
            under = cv2.inpaint(np.clip(rgb, 0, 255).astype(np.uint8), hide, 4, cv2.INPAINT_NS).astype(np.float32)
        h = np.clip(cv2.GaussianBlur((cv2.dilate(m, np.ones((3, 3))) if t["fill"] != "leather" else m).astype(np.float32), (0, 0), 1.0 if t["fill"] != "leather" else .6), 0, 1)
        if t["fill"] != "leather":
            h = np.clip(cv2.GaussianBlur(cv2.dilate(wide, np.ones((2 * t["grow"] - 1,) * 2)).astype(np.float32), (0, 0), 2.0), 0, 1) * (al > 0)
        h = np.maximum(h, m.astype(np.float32))
        if "keep" in t:  # where it is tied on it never leaves its place: the picture stays as it was
            h *= 1 - poly_mask(al.shape, t["keep"], off, 2.0)
        if "stay" in t:
            h *= 1 - poly_mask(al.shape, t["stay"], off, .6)
        s = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), .8)
        a2 = np.where(solid | (s > .02), np.maximum(al * s, al * (1 - h)) if t["behind"] is not None else al, al * (1 - h))
        if t["behind"] is not None:
            a2 = al * (1 - h) + np.where(al > 0, 255, 0) * h * s
            a2 = np.minimum(a2, 255)
        base[..., :3] = rgb * (1 - h[..., None]) + under * h[..., None]
        base[..., 3] = a2
        if name[0] == "_":
            continue
        Image.fromarray(np.clip(piece, 0, 255).astype(np.uint8)).save(src / f"rig_{name}.png")
        boxes[name] = dict(b)
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(src / "rig_body.png")
    return boxes


def over(a, b):
    k = b[..., 3:] / 255
    al = k + a[..., 3:] / 255 * (1 - k)
    return np.dstack([(b[..., :3] * k + a[..., :3] * a[..., 3:] / 255 * (1 - k)) / np.maximum(al, 1e-3), al * 255])


def sheet(who, body_file):
    src = SRC / who
    read = lambda f: np.asarray(Image.open(src / f).convert("RGBA")).astype(np.float32)  # noqa: E731
    was, under = read(body_file), read("rig_body.png")
    both, only = under.copy(), np.zeros_like(under)
    for n in TRIMS[who]:
        both, only = over(both, read(f"rig_{n}.png")), over(only, read(f"rig_{n}.png"))
    grey = np.full_like(was, 120)
    grey[..., 3] = 255
    d = np.abs(over(grey, was) - over(grey, both))[..., :3].max(2)
    print(who, "at rest against the original: max", round(float(d.max())), "over 12:", int((d > 12).sum()), "px")
    Image.fromarray(np.hstack([over(grey, x)[..., :3] for x in (was, under, only, both)]).clip(0, 255).astype(np.uint8)).save(TMP / f"trim_{who}.png")


if __name__ == "__main__":
    for w, f in (("scarlett", "body.png"), ("delilah", "body.png")):
        cut(w, f)
        sheet(w, f)
