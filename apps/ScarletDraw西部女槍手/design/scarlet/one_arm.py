"""One gun arm each, from the first frame to the last: no second drawing of it ever takes over.

Scarlett stands with her back to us, so her left hand shows its BACK. The pictures she came with had the fingertips on
our side (a right hand). The right grip is on her card (SD-B-card-scarlett, the hand by her cheek): mirrored it is her left
hand seen from behind. It is turned onto her hanging arm and the barrel drawn out to the length it has in the other pictures.
  rig_arm_gun.png   shoulder, sleeve and forearm, the skin run on a little under the glove
  rig_gun_hand.png  glove, fingers and revolver, one piece

Delilah's rifle is a card with two sides. At rest we see its right side and her fingers round it (rifle_rest, as before); level
it shows the left side with the back of her glove. It is turned about its own length, and only while it is edge-on does one
side give way to the other (castMotion.ts does that from the bone's scaleY), like a coin.
  rig_gun_b.png     the rifle from the left, whole (the front hand painted out, the stock from the overhead picture)
  rig_hand_b.png    the glove on its grip
`make(who, box)` is called by build_cast.py; it returns {layer: box}. The joints it fixes are in WRIST / B_*.
"""
import cv2
import numpy as np

import cast_layers as C
from stock import poly, save

WRIST = (304, 752)                     # Scarlett's, where the cuff closes
CARD_WRIST, CARD_K, CARD_TURN = (133, 741), .485, 201.5
BARREL = (232, 384, 1.34)              # card rows that are only barrel, and how much longer they get
CARD = [(0, 180), (226, 180), (240, 520), (226, 560), (216, 600), (200, 660), (176, 700), (179, 738), (176, 757), (130, 751), (100, 772), (84, 772), (70, 690), (0, 690)]

B_K = .84                              # the level rifle is drawn larger than the one on her shoulder
B_WRIST = (486, 368)                   # in the aiming picture
B_TO = (560, 500)                      # where that wrist is put on the canvas (anywhere: the bone goes along)


def b_point(p):
    return tuple((np.array(p, float) - B_WRIST) * B_K + B_TO)


B_MUZZLE = b_point((-16, 335))


def canvas(im, box):
    big = np.zeros((C.CH, C.CW, 4), np.float32)
    big[C.PY + box["y"]:C.PY + box["y"] + box["h"], C.PX + box["x"]:C.PX + box["x"] + box["w"]] = im
    return big


def layer(who, name, box):
    a = cv2.imdecode(np.fromfile(C.OUT / who / f"{name}.png", np.uint8), -1).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return canvas(a, box[name])


def put(im, src, dst, k, turn):
    """scaled k and turned (degrees, clockwise on screen) so that the point src lands on dst"""
    r = np.radians(turn)
    R = k * np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
    M = np.column_stack([R, np.array(dst, float) + (C.PX, C.PY) - R @ np.array(src, float)])
    big = cv2.GaussianBlur(im, (0, 0), .36 / k) if k < .7 else im   # no shimmer when it is made smaller
    return cv2.warpAffine(big, np.float32(M), (C.CW, C.CH), flags=cv2.INTER_CUBIC).clip(0, 1), M


def largest(a):
    n, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > .02).astype(np.uint8), connectivity=8)
    a[lab != 1 + int(np.argmax(st[1:, 4]))] = 0
    return a


def scarlett(box):
    out = {}
    arm = layer("scarlett", "arm_gun_rest", box)
    yy, xx = np.indices(arm.shape[:2]).astype(np.float32)
    x, y = xx - C.PX, yy - C.PY
    d = np.float32([-.392, .920])                      # down the forearm
    s = (x - WRIST[0]) * d[0] + (y - WRIST[1]) * d[1]
    keep = arm * np.clip(-10 - s, 0, 1)[..., None]
    # the skin runs on under the glove, a little narrower, so that the wrist can bend
    t = np.maximum(s + 11, 0)
    q = (x - WRIST[0]) * -d[1] + (y - WRIST[1]) * d[0]  # across
    wide = 1 + .006 * t
    sx = WRIST[0] + d[0] * (-12 - t * .12) - d[1] * q * wide
    sy = WRIST[1] + d[1] * (-12 - t * .12) + d[0] * q * wide
    more = cv2.remap(arm, sx + C.PX, sy + C.PY, cv2.INTER_LINEAR) * (np.clip(s + 12, 0, 1) * np.clip(24 - s, 0, 1) * (np.abs(q) < 30))[..., None]
    out["arm_gun"] = save_in("scarlett", "arm_gun", largest(C.over(more, keep)))

    card = C.read("B-card-scarlett")[:, ::-1].copy()
    m = np.zeros(card.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(CARD)], 255)
    card *= (cv2.GaussianBlur(m, (0, 0), .8).astype(np.float32) / 255)[..., None]
    a, b, k = BARREL
    grow = int((b - a) * (k - 1))
    h, w = card.shape[:2]
    rows = np.arange(h + grow, dtype=np.float32)
    src = np.where(rows < a, rows, np.where(rows < a + (b - a) * k, a + (rows - a) / k, rows - grow))
    lean = (187 - 172) / (440 - 215)                   # the barrel stands a little askew: the drawn-out part follows its line
    mx = np.arange(w, dtype=np.float32)[None] + ((src - (rows - grow)) * -lean)[:, None]
    card = cv2.remap(card, mx.astype(np.float32), np.repeat(src[:, None], w, 1).astype(np.float32), cv2.INTER_CUBIC).clip(0, 1)
    hand, M = put(card, (CARD_WRIST[0], CARD_WRIST[1] + grow), WRIST, CARD_K, CARD_TURN)
    # the card is lit for a close-up; the same light as the rest of her
    hand[..., :3] *= np.float32([.98, .95, .97])
    muzzle = M @ np.array([172 - grow * lean, 214, 1.0]) - (C.PX, C.PY)
    out["gun_hand"] = save_in("scarlett", "gun_hand", hand) | {"tip": [float(v) for v in muzzle]}
    return out


def delilah(box):
    out = {}
    aim = layer("delilah", "arms_aim", box)
    yy, xx = np.indices(aim.shape[:2]).astype(np.float32)
    x, y = xx - C.PX, yy - C.PY
    gun = aim * poly([(-30, 310), (306, 310), (416, 310), (420, 340), (430, 342), (430, 380), (404, 382), (354, 382), (346, 357.5), (230, 357.5), (134, 352.5), (122, 352.5), (-30, 345)], .5)[..., None]
    # the front hand is painted out with the wood and the barrel just behind it
    span = 78.0
    from_x = x + np.where(x < 137, 0, np.ceil(np.maximum(215 - x, 0) / span) * span)
    from_x = np.where(x >= 215, x, from_x)
    from_y = y - (from_x - x) * .0135
    clean = cv2.remap(aim, from_x + C.PX, from_y + C.PY, cv2.INTER_LINEAR) * poly([(138, 318), (216, 318), (216, 357.2), (138, 355.6)], .5)[..., None]
    k = (np.clip((x - 137) / 3, 0, 1) * np.clip((217 - x) / 3, 0, 1))[..., None]
    gun = gun * (1 - k) + clean * k
    # the stock of the overhead picture, mirrored and drawn out
    up = layer("delilah", "arm_up", box)
    u = 556 - (x - 398) * .757
    v = 44 + (y - 340 - (x - 398) * .06) / 1.02
    wood = cv2.remap(up * poly([(388, 15), (488, 15), (520, 24), (545, 20), (562, 27), (562, 60), (534, 67), (488, 76), (424, 98), (388, 98)], .6)[..., None], u + C.PX, v + C.PY, cv2.INTER_CUBIC).clip(0, 1)
    wood[..., :3] *= np.float32([.9, .93, 1.05])
    wood = np.dstack([np.minimum(wood[..., :3], wood[..., 3:]), wood[..., 3]])
    gun = C.over(wood, gun)
    hand = aim * poly([(382, 356), (396, 345), (410, 341), (413, 332), (428, 325), (446, 329), (458, 336), (470, 348), (486, 350), (500, 354), (512, 361), (506, 378), (494, 399), (478, 393), (452, 396), (428, 388), (418, 377), (404, 370), (386, 372), (379, 364)], .7)[..., None]
    for name, im in (("gun_b", gun), ("hand_b", hand)):
        im = largest(im)
        src = np.array(B_WRIST) + (C.PX, C.PY)
        out[name] = save_in("delilah", name, put(im, src, B_TO, B_K, 0)[0])
    return out


def save_in(who, name, a):
    """stock.save writes into Delilah's folder"""
    import stock
    was, stock.D = stock.D, C.OUT / who
    try:
        return save(f"rig_{name}.png", a)
    finally:
        stock.D = was


def make(who, box):
    return {"scarlett": scarlett, "delilah": delilah}[who](box)


if __name__ == "__main__":
    import json
    TMP = C.TMP
    for who in ("scarlett", "delilah"):
        box = json.loads((C.OUT / who / "layers.json").read_text(encoding="utf-8"))["layers"]
        new = make(who, box)
        print(who, new)
        S = np.full((C.CH, C.CW, 4), .42, np.float32)
        S[..., 3] = 1
        for n in new:
            S = C.over(S, layer(who, f"rig_{n}", {f"rig_{n}": new[n]}))
        x0, y0, x1, y1 = (180, 380, 560, 1040) if who == "scarlett" else (60, 440, 760, 580)
        c = S[y0 + C.PY:y1 + C.PY, x0 + C.PX:x1 + C.PX, :3]
        cv2.imencode(".jpg", cv2.resize((c * 255).clip(0, 255).astype(np.uint8), None, fx=1.7, fy=1.7, interpolation=cv2.INTER_CUBIC), [1, 93])[1].tofile(TMP / f"one_{who}.jpg")
