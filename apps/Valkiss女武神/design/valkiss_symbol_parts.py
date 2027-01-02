"""VALKISS symbols: puts the part sheets (VK-E-*-parts) back onto the finished stills (VK-E-*).

The generator redraws each part at its own size, so every part is registered onto the still with an affine transform
(ECC on grey values, started from a rough box). Used by build_valkiss_symbols.py; run alone it writes a check sheet.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELS = Path("E:/stake/proposals/Valkiss女武神/cels")
TMP = Path("D:/AI-work/temp/valkiss/build")
N = 1254


def load(n):
    a = np.asarray(Image.open(CELS / f"VK-E-{n}.png").convert("RGBA")).astype(np.float32)
    a[a[..., 3] < 10] = 0
    return a


def pieces(n, seeds):
    """seeds: list of lists of component boxes' top-left corners (x, y) that make one part"""
    a = load(f"{n}-parts")
    k, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 60).astype(np.uint8))
    out = []
    for group in seeds:
        m = np.zeros(lab.shape, np.uint8)
        for sx, sy in group:
            i = min(range(1, k), key=lambda j: abs(st[j, 0] - sx) + abs(st[j, 1] - sy) + (1e6 if st[j, 4] < 1500 else 0))
            m |= (lab == i).astype(np.uint8)
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        out.append(a * m[..., None])
    return out


def box(a, lo=60):
    ys, xs = np.where(a[..., 3] > lo)
    return xs.min(), ys.min(), xs.max(), ys.max()


def fit(part, still, target, refine=True, affine=True, grow=0):
    """2x3 matrix taking part pixels onto the still, from a rough target box"""
    x0, y0, x1, y1 = box(part); X0, Y0, X1, Y1 = target
    sx, sy = (X1 - X0) / (x1 - x0), (Y1 - Y0) / (y1 - y0)
    M = np.array([[sx, 0, X0 - x0 * sx], [0, sy, Y0 - y0 * sy]], np.float32)
    if not refine:
        return M, 0
    q = .25
    def grey(a): return cv2.GaussianBlur(cv2.resize((a[..., :3].mean(2) * a[..., 3] / 255), None, fx=q, fy=q, interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    moved = warp(part, M)
    m = cv2.resize((moved[..., 3] > 128).astype(np.uint8), None, fx=q, fy=q, interpolation=cv2.INTER_NEAREST)
    W = np.eye(2, 3, dtype=np.float32)
    try:
        cc, W = cv2.findTransformECC(grey(moved), grey(still), W, cv2.MOTION_AFFINE, (3, 60, 1e-5), m, 5)
    except cv2.error:
        return M, -1
    # template(x) = image(W x): moved point x lies at W x on the still
    F = np.vstack([W, [0, 0, 1]]); F[:2, 2] /= q
    return (F @ np.vstack([M, [0, 0, 1]]))[:2].astype(np.float32), cc


def warp(a, M, size=N):
    p = a.copy(); p[..., :3] *= p[..., 3:] / 255
    p = cv2.warpAffine(p, M, (size, size), flags=cv2.INTER_AREA if M[0, 0] < 1 else cv2.INTER_CUBIC)
    al = p[..., 3:].clip(1, 255)
    p[..., :3] = p[..., :3] * 255 / al
    p[..., 3] = p[..., 3].clip(0, 255)
    return p.clip(0, 255)


def over(*layers):
    out = np.zeros((N, N, 4), np.float32)
    for l in layers:
        a = l[..., 3:] / 255
        out[..., :3] = out[..., :3] * (1 - a) + l[..., :3] * a
        out[..., 3:] = out[..., 3:] * (1 - a) + l[..., 3:]
    al = out[..., 3:].clip(1, 255)
    out[..., :3] = np.where(out[..., 3:] > 0, out[..., :3] * 255 / al, 0)
    return out.clip(0, 255)


def inset(b, l, t=None, r=None, d=None):
    t = l if t is None else t; r = l if r is None else r; d = t if d is None else d
    return b[0] + l, b[1] + t, b[2] - r, b[3] - d


# part name: (corner of its component on the part sheet, rough box on the still, refine); every group lists its pieces
PARTS = {
    "H1": {"wl": ([(19, 86)], (12, 31, 376, 1222), 1), "wr": ([(934, 86)], (880, 31, 1241, 1230), 1), "bowl": ([(336, 34)], (282, 157, 978, 711), 1), "guard": ([(357, 611)], (360, 575, 893, 1198), 1)},
    "H3": {"horn": ([(68, 10)], (20, 106, 1225, 822), 1), "cord": ([(103, 813)], (107, 508, 1135, 1162), 1)},
    "H4": {"liquid": ([(656, 661)], (282, 66, 956, 222), 0)},
    "S": {"dl": ([(102, 622)], (288, 245, 586, 1129), 1), "dr": ([(888, 622)], (665, 250, 956, 1129), 1), "light": ([(479, 634)], (230, 130, 1010, 1150), 0)},
    "W-sigrun": {"glass": ([(647, 19)], (92, 80, 1150, 1163), 0), "figure": ([(55, 591)], (286, 160, 1045, 960), 1),
                 "ring": ([(905, 601), (779, 644), (1010, 644), (1076, 752), (673, 754), (633, 871), (1097, 871), (676, 974), (1076, 975), (774, 1033), (1012, 1034), (904, 1062)], (82, 72, 1160, 1166), 1)},
    "W-freya": {"glass": ([(644, 20)], (92, 80, 1150, 1163), 0), "figure": ([(63, 616)], (290, 270, 910, 940), 1),
                "ring": ([(855, 622), (707, 689), (1005, 689), (642, 834), (1066, 834), (704, 984), (1007, 984), (854, 1061)], (100, 75, 1150, 1165), 1)},
    "L1": {"back": ([(536, 529)], None, 1), "metal": ([(27, 32)], (75, 165, 1168, 1048), 1)},
    "L2": {"back": ([(312, 564)], None, 1), "metal": ([(44, 34)], (157, 207, 1113, 1038), 1)},
    "L3": {"back": ([(575, 502)], None, 1), "metal": ([(37, 24)], (213, 172, 956, 910), 1), "tail": ([(645, 149)], (495, 665, 1091, 987), 1), "wl": ([(24, 687)], (25, 307, 220, 800), 1), "wr": ([(342, 687)], (1019, 307, 1223, 800), 1)},
    "L4": {"back": ([(261, 502)], None, 1), "metal": ([(46, 16)], (207, 157, 994, 1147), 1)},
    "L5": {"back": ([(595, 593)], None, 1), "metal": ([(242, 23)], (172, 251, 564, 956), 1), "metal2": ([(657, 23)], (517, 257, 1056, 962), 1)},
}
ORDER = {"H1": ("bowl", "guard", "wl", "wr"), "H3": ("horn", "cord"), "S": ("light", "dl", "dr"), "W-sigrun": ("glass", "ring", "figure"), "W-freya": ("glass", "ring", "figure")}


def registered(n):
    st = load(n); out = {"still": st}
    for (nm, (seeds, target, refine)), q in zip(PARTS[n].items(), pieces(n, [v[0] for v in PARTS[n].values()])):
        M, cc = fit(q, st, target or box(st), refine=bool(refine)); out[nm] = warp(q, M); out[nm + "_cc"] = cc
    return out


def check(n):
    cv2.setNumThreads(2); r = registered(n)
    c = over(*[r[k] for k in ORDER.get(n, ("back", "wl", "wr", "metal", "metal2", "tail", "liquid")) if k in r])
    return n, {k: round(float(v), 3) for k, v in r.items() if k.endswith("_cc")}, [Image.fromarray(a.astype(np.uint8)).resize((326, 326), Image.LANCZOS) for a in (r["still"], c)]


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    s = Image.new("RGB", (4 * 330, 6 * 330), (60, 62, 74))
    with ProcessPoolExecutor(5) as ex:
        for i, (n, cc, ims) in enumerate(ex.map(check, list(PARTS))):
            print(n, cc)
            for j, im in enumerate(ims): s.paste(im, ((i % 2) * 660 + j * 330, i // 2 * 330), im)
    s.save(TMP / "register.jpg", quality=88)
