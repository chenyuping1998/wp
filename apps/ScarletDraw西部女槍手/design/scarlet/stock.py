"""Delilah's rifle at rest: the butt goes BEHIND her shoulder, whole, and her own arm lies over it.

The picture of her at rest has the stock sliced off slantwise in front of her shoulder, with no butt and no shadow: it
looked stuck into her. So the wood is cut away there, a whole stock (from the picture with the rifle overhead) is fitted to the
same receiver and lies behind the body, and the bare shoulder with the sleeve below it comes from the picture where she
holds nothing. `make()` is called by build_cast.py and writes:
  rig_stock.png      whole stock on the resting rifle, darkening toward her shoulder; lies behind the body
  rig_stock_lv.png   the same on the rifle with its lever thrown open
  rig_stock_f.png    the same in full light, in front of her: while the rifle swings round to her cheek or up to her lips
  arm_free.png       shoulder, upper arm and upper sleeve, nothing in front of them (kept; delete it to cut it anew)
  rig_rifle_arm.png  the bare shoulder of it alone, rig_arm_rifle.png the sleeve with it
OFF is the old wood, cut from the resting rifle, OFF_LV from the one with the open lever.
"""
import json

import cv2
import numpy as np

import cast_layers as C

D = C.OUT / "delilah"
# three marks on the metal: tang screw, hammer root, muzzle   (overhead picture -> resting picture)
SCREW_UP, MUZZLE_UP = (546, 48), (877, 33.5)
SCREW, MUZZLE = (687, 383), (867, 195)
SCREW_LV, TURN_LV = (680, 400), 0.0                       # with the lever open the stock hangs a little lower on its hinge
WOOD_UP = [(394, 24), (488, 24), (540, 20), (552, 18), (562, 27), (562, 40), (556, 62), (534, 66), (520, 66), (488, 74), (424, 96), (392, 92)]

OFF = [(560, 372), (672, 372), (677.5, 373), (680.5, 380), (682, 390.5), (688, 392.5), (693.5, 391), (696.5, 396), (693, 404), (688, 411), (687, 424), (700, 470), (560, 470)]
OFF_LV = [(560, 386), (664, 387), (669, 389), (672.5, 394), (674, 403), (681, 405.5), (687, 403), (689, 409), (687, 414), (682, 426), (677, 440), (668, 455), (662, 468), (653, 480), (560, 480)]
SKIN = [(560, 340), (668, 340), (672, 430), (680, 436), (672, 456), (660, 478), (646, 502), (560, 502)]


def load(n):
    a = cv2.imdecode(np.fromfile(D / n, np.uint8), -1).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


def save(n, a):
    """premultiplied, on the padded canvas -> file + box"""
    ys, xs = np.where(a[..., 3] > .01)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    c = a[y0:y1, x0:x1].copy()
    c[..., :3] /= np.maximum(c[..., 3:], 1e-4)
    cv2.imencode(".png", (c.clip(0, 1) * 255).round().astype(np.uint8))[1].tofile(D / n)
    return dict(x=int(x0 - C.PX), y=int(y0 - C.PY), w=int(x1 - x0), h=int(y1 - y0))


def poly(pts, blur=.8):
    m = np.zeros((C.CH, C.CW), np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(pts) + (C.PX, C.PY))], 255)
    return cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32) / 255


def whole_stock(box, screw, turn=0.0):
    b = box["arm_up"]
    im = load("arm_up.png")
    big = np.zeros((C.CH, C.CW, 4), np.float32)
    big[C.PY + b["y"]:C.PY + b["y"] + b["h"], C.PX + b["x"]:C.PX + b["x"] + b["w"]] = im
    big *= poly(WOOD_UP)[..., None]
    u, v = np.subtract(MUZZLE_UP, SCREW_UP), np.subtract(MUZZLE, SCREW)
    k = np.hypot(*v) / np.hypot(*u)
    a = np.arctan2(v[1], v[0]) - np.arctan2(u[1], u[0]) + np.radians(turn)
    R = k * np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    p, q = np.array(SCREW_UP) + (C.PX, C.PY), np.array(screw) + (C.PX, C.PY)
    out = cv2.warpAffine(big, np.float32(np.column_stack([R, q - R @ p])), (C.CW, C.CH), flags=cv2.INTER_AREA)
    return out, a


def shade(a, screw=SCREW):
    """the wood darkens toward her: the shoulder and hat brim keep the light off it"""
    yy, xx = np.indices(a.shape[:2])
    along = ((xx - C.PX - screw[0]) * -.69 + (yy - C.PY - screw[1]) * .72)
    k = 1 - .6 * np.clip((along - 24) / 30, 0, 1)
    o = a.copy()
    o[..., :3] *= (k[..., None] * np.float32([1.0, .97, .96]))
    return o


def free_arm():
    base = C.read("B-delilah-no-arms")
    p = C.register("B-delilah-no-rifle", base)
    edge = [(604, 384), (622, 387), (638, 394), (650, 406), (658, 420), (664, 440), (674, 437), (690, 448), (712, 464), (709, 490), (716, 560), (716, 770),
            (692, 770), (640, 640), (642, 592), (612, 579), (610, 570), (620, 536), (636, 508), (652, 482), (654, 462), (645, 440), (630, 410), (612, 392)]
    a = C.cut(p, edge, 4)
    yy, xx = np.indices((C.CH, C.CW))
    x, y = xx - C.PX, yy - C.PY
    t = np.clip((x - 606 - .42 * np.clip(y - 384, 0, 60)) / 16, 0, 1)
    a *= np.where(y < 452, t * t * (3 - 2 * t), 1)[..., None].astype(np.float32)
    return a


def make(box):
    """-> {name: box}"""
    warm = np.float32([1.22, 1.06, .98, 1])           # the wood of the two pictures differs a little (BGR order: see below)
    warm = warm[[2, 1, 0, 3]]
    a, b = [(whole_stock(box, s, t)[0] * warm).clip(0, 1) for s, t in ((SCREW, 0.0), (SCREW_LV, TURN_LV))]
    out = {"stock": save("rig_stock.png", shade(a)), "stock_f": save("rig_stock_f.png", a), "stock_lv": save("rig_stock_lv.png", shade(b, SCREW_LV))}
    keep = D / "arm_free.json"
    if not (D / "arm_free.png").exists() or not keep.exists():
        keep.write_text(json.dumps(save("arm_free.png", free_arm())), encoding="utf-8")
    b = json.loads(keep.read_text(encoding="utf-8"))
    im = load("arm_free.png")
    m = poly(SKIN, 1.2)[C.PY + b["y"]:C.PY + b["y"] + b["h"], C.PX + b["x"]:C.PX + b["x"] + b["w"]]
    big = np.zeros((C.CH, C.CW, 4), np.float32)
    big[C.PY + b["y"]:C.PY + b["y"] + b["h"], C.PX + b["x"]:C.PX + b["x"] + b["w"]] = im * m[..., None]
    out["rifle_arm"] = save("rig_rifle_arm.png", big)
    out["arm_free"] = b
    return out


if __name__ == "__main__":
    print(make(json.loads((D / "layers.json").read_text(encoding="utf-8"))["layers"]))
