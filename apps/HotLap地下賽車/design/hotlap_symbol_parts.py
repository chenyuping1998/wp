"""HOT LAP symbols: puts the part sheets (HL-E-*-parts) back onto the finished stills (HL-E-*).

The generator redraws each part at its own size, so every part is registered onto the still with an affine transform
(ECC on grey values, started from a rough box). Used by build_hotlap_symbols.py; run alone it writes a check sheet.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELS = Path("E:/stake/proposals/HotLap地下賽車/cels")
TMP = Path("D:/AI-work/temp/hotlap/build")
N = 1254
LETTERS = ("L1", "L2", "L3", "L4", "L5")


def load(n):
    a = np.asarray(Image.open(CELS / f"HL-E-{n}.png").convert("RGBA")).astype(np.float32)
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


def registered(n):
    st = load(n); b = box(st)
    out = {"still": st}
    if n in LETTERS:
        seeds = {"L1": ([(212, 586)], [(616, 29)], [(16, 33)]), "L2": ([(620, 36)], [(286, 666)], [(14, 50)]),
                 "L3": ([(16, 631)], [(747, 695)], [(24, 44)], [(749, 261)]), "L4": ([(200, 622)], [(524, 65), (689, 174)], [(28, 60)]),
                 "L5": ([(24, 735)], [(646, 744), (930, 844)], [(195, 115)], [(521, 116)])}[n]
        p = pieces(n, seeds)
        T = {"L1": [b, (150, 212, 1068, 1045), (108, 236, 1052, 1064)],
             "L2": [b, (86, 236, 1090, 1058), (84, 234, 1096, 1056)],
             "L3": [b, (290, 310, 1180, 1070), (82, 186, 1110, 1040), (526, 700, 1170, 1088)],
             "L4": [b, (90, 200, 1130, 1036), (80, 196, 1130, 1030)],
             "L5": [b, (80, 250, 1200, 1040), (90, 264, 545, 1010), (452, 270, 1170, 1030)]}[n]
        names = ["back", "neon", "metal", "tail" if n == "L3" else "metal2"]
        for nm, q, t in zip(names, p, T):
            M, cc = fit(q, st, t, refine=nm != "neon")
            out[nm] = warp(q, M); out[nm + "_cc"] = cc
    elif n == "H3":
        p = pieces(n, [[(40, 25)], [(688, 291)], [(635, 631)]])
        M, cc = fit(p[0], st, b); out["shell"] = warp(p[0], M); out["shell_cc"] = cc
        M, cc = fit(p[1], st, (118, 430, 1092, 834)); out["visor"] = warp(p[1], M); out["visor_cc"] = cc
        M, cc = fit(p[2], st, (150, 300, 1080, 1000), refine=False); out["liner"] = warp(p[2], M)
    elif n == "H4":
        p = pieces(n, [[(7, 9)], [(645, 51)], [(134, 692)], [(798, 698)]])
        for nm, q, t in zip(("tyre", "rim", "disc", "caliper"), p, (b, (82, 130, 945, 1140), (260, 300, 760, 970), (650, 300, 850, 920))):
            M, cc = fit(q, st, t, refine=nm in ("tyre", "rim", "caliper")); out[nm] = warp(q, M); out[nm + "_cc"] = cc
    elif n in ("W-roxy", "W-jade"):
        if n == "W-roxy":
            p = pieces(n, [[(12, 16)], [(643, 33)], [(641, 633)], [(65, 661)]]); T = (b, inset(b, 55), inset(b, 72), (228, 262, 1090, 1010))
        else:
            p = pieces(n, [[(29, 14)], [(661, 42)], [(614, 630)], [(74, 644)]]); T = (b, inset(b, 58), inset(b, 92, 92, 92, 92), (198, 300, 880, 1010))
        for nm, q, t in zip(("bezel", "glass", "ring", "figure"), p, T):
            M, cc = fit(q, st, t, refine=nm in ("bezel", "figure")); out[nm] = warp(q, M); out[nm + "_cc"] = cc
    return out


ORDER = {"H3": ("liner", "shell", "visor"), "H4": ("tyre", "disc", "caliper", "rim"), "W-roxy": ("glass", "ring", "bezel", "figure"), "W-jade": ("glass", "ring", "bezel", "figure")}
def check(n):
    cv2.setNumThreads(2)
    r = registered(n)
    c = over(*[r[k] for k in ORDER.get(n, ("back", "neon", "metal", "metal2", "tail")) if k in r])
    ims = [Image.fromarray(a.astype(np.uint8)).resize((326, 326), Image.LANCZOS) for a in (r["still"], c)]
    return n, {k: round(float(v), 3) for k, v in r.items() if k.endswith("_cc")}, ims


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    s = Image.new("RGB", (4 * 330, 5 * 330), (60, 62, 74))
    with ProcessPoolExecutor(5) as ex:
        for i, (n, cc, ims) in enumerate(ex.map(check, ["H3", "H4", "W-roxy", "W-jade", *LETTERS])):
            print(n, cc)
            for j, im in enumerate(ims):
                s.paste(im, ((i % 2) * 660 + j * 330, i // 2 * 330), im)
    s.save(TMP / "register.jpg", quality=88)
