"""Engine behind build_hotlap_cast.py: mesh weights, key and spring helpers, grid meshes, skeleton maths, atlas packing.
Springs are driven by the keyed body motion plus a looping breeze, simulated at 120 Hz and baked to 30 fps keys, so the
game needs no physics and every play is the same."""
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

FPS, SIM = 30, 120


def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- weights (vertex image coords -> {bone: w})
def W_rigid(b):
    return lambda P: {b: np.ones(len(P))}


def W_band(stops, axis=1):
    """stops [(coord, bone)] in increasing coord; full weight at each stop, smooth blend between."""
    def f(P):
        y = P[:, axis]
        out = {}
        for i, (yy, b) in enumerate(stops):
            w = np.zeros(len(P))
            if i == 0:
                w = np.where(y <= yy, 1.0, 0.0)
            if i == len(stops) - 1:
                w = np.maximum(w, np.where(y >= yy, 1.0, 0.0))
            if i > 0:
                y0 = stops[i - 1][0]
                m = (y > y0) & (y <= yy)
                w = np.where(m, ss((y - y0) / (yy - y0)), w)
            if i < len(stops) - 1:
                y1 = stops[i + 1][0]
                m = (y > yy) & (y < y1)
                w = np.where(m, 1 - ss((y - yy) / (y1 - yy)), w)
            out[b] = out.get(b, 0) + w
        return out
    return f


def W_chain(pts, bones, band=30.0, parent=None, lead=40.0):
    """bones[i] owns segment pts[i]->pts[i+1]; weights blend +-band around interior joints along the arc.
    With a parent, the first `lead` px of the chain (and anything before its start) fade in from the parent."""
    pts = np.asarray(pts, float)
    segs = len(pts) - 1
    assert len(bones) == segs
    L = np.linalg.norm(pts[1:] - pts[:-1], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(L)])

    def f(P):
        n = len(P)
        best = np.full(n, 1e18)
        s = np.zeros(n)
        for i in range(segs):
            a, d = pts[i], pts[i + 1] - pts[i]
            t = ((P - a) @ d) / (d @ d)
            t = np.clip(t, -np.inf if i == 0 else 0.0, np.inf if i == segs - 1 else 1.0)
            q = a + t[:, None] * d
            dist = ((P - q) ** 2).sum(1)
            m = dist < best
            best[m] = dist[m]
            s[m] = cum[i] + t[m] * L[i]
        F = [np.ones(n)] + [ss((s - cum[j] + band) / (2 * band)) for j in range(1, segs)] + [np.zeros(n)]
        out = {}
        for i, b in enumerate(bones):
            out[b] = out.get(b, 0) + (F[i] - F[i + 1])
        if parent:
            g = ss(s / lead)
            for b in list(out):
                out[b] = out[b] * g
            out[parent] = out.get(parent, 0) + (1 - g)
        return out
    return f


def W_blob(base, blobs, envelope):
    """blobs [(bone, (cx, cy), (rx, ry))]: weight 1 at the centre falling to 0 at the ellipse edge."""
    def f(P):
        out = base(P)
        limit = envelope(P)
        ws = []
        for b, (cx, cy), (rx, ry) in blobs:
            r = np.sqrt(((P[:, 0] - cx) / rx) ** 2 + ((P[:, 1] - cy) / ry) ** 2)
            ws.append((b, (1 - ss(r)) * limit))
        tw = sum(w for _, w in ws)
        k = np.where(tw > 1, 1 / np.maximum(tw, 1e-9), 1.0)
        for b in out:
            out[b] = out[b] * (1 - np.minimum(tw, 1))
        for b, w in ws:
            out[b] = out.get(b, 0) + w * k
        return out
    return f


def W_split(fa, fb, x0, x1, axis=0):
    """fa below x0, fb above x1 (along axis), blended between."""
    def f(P):
        g = ss((P[:, axis] - x0) / (x1 - x0))
        a, b = fa(P), fb(P)
        out = {}
        for k, v in a.items():
            out[k] = out.get(k, 0) + v * (1 - g)
        for k, v in b.items():
            out[k] = out.get(k, 0) + v * g
        return out
    return f


# ---------------------------------------------------------------- motion helpers
def S(t, period, ph=0.0):
    return math.sin(2 * math.pi * t / period + ph)


def C(t, period, ph=0.0):
    return math.cos(2 * math.pi * t / period + ph)


def K(t, keys):
    """Catmull-Rom through (time, value) keys, held flat outside."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            vp = keys[i - 1][1] if i > 0 else v0
            vn = keys[i + 2][1] if i + 2 < len(keys) else v1
            tp = keys[i - 1][0] if i > 0 else t0 - (t1 - t0)
            tn = keys[i + 2][0] if i + 2 < len(keys) else t1 + (t1 - t0)
            u = (t - t0) / (t1 - t0)
            m0 = (v1 - vp) / (t1 - tp) * (t1 - t0)
            m1 = (vn - v0) / (tn - t0) * (t1 - t0)
            if (v0 - vp) * (v1 - v0) <= 0:  # turning point: flat tangent, no overshoot
                m0 = 0.0
            if (v1 - v0) * (vn - v1) <= 0:
                m1 = 0.0
            u2, u3 = u * u, u * u * u
            return (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v1 + (u3 - u2) * m1
    return keys[-1][1]


def breath(t, period=2.0):
    return 0.5 - 0.5 * C(t, period)


def load_rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def grid_mesh(alpha, step):
    """Vertices on a step-px lattice over every cell that holds paint (grown one cell)."""
    H, W = alpha.shape
    ys, xs = np.where(alpha > 8)
    x0, y0 = (xs.min() // step - 1) * step, (ys.min() // step - 1) * step
    x1, y1 = (xs.max() // step + 2) * step, (ys.max() // step + 2) * step
    nx, ny = (x1 - x0) // step, (y1 - y0) // step
    pad = np.zeros((y1 - y0, x1 - x0), np.uint8)
    sx0, sy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(W, x1), min(H, y1)
    pad[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = alpha[sy0:sy1, sx0:sx1] > 8
    cells = pad.reshape(ny, step, nx, step).max(axis=(1, 3)).astype(np.uint8)
    cells = cv2.dilate(cells, np.ones((3, 3), np.uint8))
    vid = -np.ones((ny + 1, nx + 1), int)
    verts, tris = [], []

    def v(i, j):
        if vid[j, i] < 0:
            vid[j, i] = len(verts)
            verts.append((x0 + i * step, y0 + j * step))
        return vid[j, i]

    for j in range(ny):
        for i in range(nx):
            if not cells[j, i]:
                continue
            a, b, c, d = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)
            if (i + j) % 2:
                tris += [a, b, c, a, c, d]
            else:
                tris += [a, b, d, b, c, d]
    verts = np.array(verts, float)
    crop = dict(x=int(verts[:, 0].min()), y=int(verts[:, 1].min()))
    crop["w"] = int(verts[:, 0].max()) - crop["x"]
    crop["h"] = int(verts[:, 1].max()) - crop["y"]
    return verts, np.array(tris, int).reshape(-1, 3), crop


# ---------------------------------------------------------------- skeleton math (spine coords: y up, origin at root)
class Rig:
    def __init__(self, spec):
        self.spec = spec
        self.names = [b[0] for b in spec["bones"]]
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.parent = [self.idx[b[1]] if b[1] else -1 for b in spec["bones"]]
        ox, oy = spec["bones"][0][2]
        self.O = (ox, oy)
        self.P = np.array([self.to_spine(b[2]) for b in spec["bones"]])  # setup world positions
        self.local = np.array([self.P[i] - (self.P[p] if p >= 0 else 0) for i, p in enumerate(self.parent)])

    def to_spine(self, p):
        return np.array([p[0] - self.O[0], self.O[1] - p[1]], float)

    def to_img(self, q):
        return np.stack([q[..., 0] + self.O[0], self.O[1] - q[..., 1]], -1)

    def fk(self, ch):
        """ch: {bone: dict(rot, tx, ty, sx, sy)} -> world A (n,2,2), t (n,2), angle (n) in degrees."""
        n = len(self.names)
        A = np.zeros((n, 2, 2))
        T = np.zeros((n, 2))
        ang = np.zeros(n)
        for i in range(n):
            c = ch.get(self.names[i], {})
            r = math.radians(c.get("rot", 0.0))
            R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
            Sc = np.diag([c.get("sx", 1.0), c.get("sy", 1.0)])
            lp = self.local[i] + np.array([c.get("tx", 0.0), c.get("ty", 0.0)])
            p = self.parent[i]
            if p < 0:
                A[i] = R @ Sc
                T[i] = lp
                ang[i] = c.get("rot", 0.0)
            else:
                A[i] = A[p] @ R @ Sc
                T[i] = A[p] @ lp + T[p]
                ang[i] = ang[p] + c.get("rot", 0.0)
        return A, T, ang


def merge(a, b):
    out = {k: dict(v) for k, v in a.items()}
    for k, v in b.items():
        d = out.setdefault(k, {})
        for f, x in v.items():
            d[f] = d.get(f, 0.0) + x
    return out


# ---------------------------------------------------------------- whole-body helpers (2026-12-27)
REST = dict(sx=1.0, sy=1.0)


def lerp(a, b, e):
    """channels a -> b by e (0..1); a channel only one of them has moves from / to rest"""
    out = {}
    for n in {**a, **b}:
        ca, cb = a.get(n, {}), b.get(n, {})
        out[n] = {k: ca.get(k, REST.get(k, 0.0)) * (1 - e) + cb.get(k, REST.get(k, 0.0)) * e for k in {**ca, **cb}}
    return out


def into(fn, nxt, dur, span):
    """The last `span` seconds of a move become the next move already running towards its start, so the hand-over
    keeps both the pose and the speed. nxt must be periodic (it is asked for times before 0)."""
    return lambda t: lerp(fn(t), nxt(t - dur), float(ss((t - dur + span) / span)))


def overlap(fn, dur, lead=.05, drag=.06):
    """The body does not move in one block: the hips start a move, waist, chest and head follow. The arms keep their
    own times (the props leave the hand on a fixed frame). Everyone starts and ends together."""
    late = dict(hips=-lead, waist=-lead * .4, chest=0.0, head=drag)

    def f(t):
        g = float(ss(t / .16) * ss((dur - t) / .3))
        out = dict(fn(t))
        for b, d in late.items():
            c = fn(min(max(t + (-d) * g, 0.0), dur)).get(b)
            if c is not None:
                out[b] = c
        h = fn(min(max(t + lead * .4 * g, 0.0), dur)).get("hips", {})
        w = dict(out.get("waist", {}))
        w["rot"] = w.get("rot", 0.0) - .4 * h.get("rot", 0.0)  # the spine curves against the pelvis
        out["waist"] = w
        return out
    return f


def ring(t, at, amp, f=1.9, damp=4.2):
    """a small settle after a stop: starts at 0 speed-matched, dies out within a second"""
    u = t - at
    return amp * math.sin(2 * math.pi * f * u) * math.exp(-damp * u) * float(ss(u / .12)) if u > 0 else 0.0


def weight(t, period=8.0, hold=1.7):
    """-1..1: stands on one leg, passes over, stands on the other - rests on each side instead of swinging"""
    return math.tanh(hold * math.sin(2 * math.pi * t / period)) / math.tanh(hold)


def inhale(t, period=8.0, n=3):
    """0..1, n breaths per period: in quicker than out, every breath a little different"""
    p = 2 * math.pi * n * t / period
    return (.5 - .5 * math.cos(p + .45 * math.sin(p))) * (1 + .14 * math.sin(2 * math.pi * t / period + 1.1))


def stand(t, side=1.0, transfer=None):
    """The resting body both drivers share: weight from leg to leg, then waist, chest, shoulders and head in turn, each
    a little later; ribs and shoulders breathe on top. side: which way she leans first."""
    w = transfer if transfer is not None else lambda d: side * weight(t - d)
    b, bl, br = inhale(t), inhale(t - .10), inhale(t - .16)
    return dict(
        hips=dict(tx=18 * w(0), ty=4.8 * (.5 - w(0) ** 2), rot=1.65 * w(.04)),
        waist=dict(tx=-5 * w(.13), rot=-1.4 * w(.16)),
        chest=dict(tx=-6 * w(.22), rot=-.95 * w(.30) - .28 * b, ty=5.4 * b, sy=1 + .009 * b),
        neck=dict(rot=.25 * w(.42)),
        head=dict(rot=.7 * w(.55) + .55 * S(t, 8, -2.1) + .3 * bl, ty=.5 * bl),
        shoulderL=dict(rot=.9 * w(.38) + .55 * bl, ty=1.5 * bl),
        shoulderR=dict(rot=.8 * w(.44) - .55 * br, ty=1.3 * br))


def simulate(rig, spec, anim):
    """Keyed channels + springs -> per-frame channels at FPS."""
    dur, fn, loop = anim["dur"], anim["fn"], anim["loop"]
    springs = spec["springs"]
    order = [n for n in rig.names if n in springs]
    tips = spec["tips"]
    child_of = {}
    for i, p in enumerate(rig.parent):
        if p >= 0:
            child_of.setdefault(rig.names[p], rig.names[i])
    seg = {}
    for n in order:
        if springs[n]["kind"] != "rot":
            continue
        a = rig.P[rig.idx[n]]
        nxt = child_of.get(n)
        b = rig.P[rig.idx[nxt]] if nxt in springs else rig.to_spine(tips[n])
        d = b - a
        seg[n] = (d / np.linalg.norm(d), np.linalg.norm(d))
    state = {n: dict(x=np.zeros(2) if springs[n]["kind"] == "trans" else 0.0,
                     v=np.zeros(2) if springs[n]["kind"] == "trans" else 0.0, hist=[]) for n in order}
    warm = anim.get("warm")  # a move that grows out of a loop starts with the springs that loop has at its seam
    cycles = 3 if loop else 2 if warm else 1
    dt = 1.0 / SIM
    steps = int(round(dur * SIM))
    frames = []
    for cyc in range(cycles):
        for s in range(steps + (1 if cyc == cycles - 1 else 0)):
            t = s * dt
            base = (warm if warm and cyc == 0 else fn)(min(t, dur))
            ch = {k: dict(v) for k, v in base.items()}
            for n in order:
                st = state[n]
                d = ch.setdefault(n, {})
                if springs[n]["kind"] == "trans":
                    m = float(np.linalg.norm(st["x"]))
                    o = st["x"] * (springs[n]["max"] * math.tanh(m / springs[n]["max"]) / m if m > 1e-9 else 0.0)
                    d["tx"] = d.get("tx", 0.0) + o[0]
                    d["ty"] = d.get("ty", 0.0) + o[1]
                    stretch = 1 + springs[n]["squash"] * o[1]
                    d["sy"] = d.get("sy", 1.0) * stretch
                    d["sx"] = d.get("sx", 1.0) / stretch
                else:
                    d["rot"] = d.get("rot", 0.0) + springs[n]["max"] * math.tanh(st["x"] / springs[n]["max"])
            A, T, ang = rig.fk(ch)
            if cyc == cycles - 1 and s % (SIM // FPS) == 0:
                frames.append(ch)
            for n in order:
                sp, st = springs[n], state[n]
                i = rig.idx[n]
                p = rig.parent[i]
                anchor = A[p] @ rig.local[i] + T[p]
                pang = ang[p]
                st["hist"].append((anchor, pang))
                if len(st["hist"]) > 3:
                    st["hist"].pop(0)
                if len(st["hist"]) < 3:
                    continue
                (a0, g0), (a1, g1), (a2, g2) = st["hist"]
                acc = (a2 - 2 * a1 + a0) / dt ** 2
                alpha = (g2 - 2 * g1 + g0) / dt ** 2
                w = 2 * math.pi * sp["f"]
                if sp["kind"] == "trans":
                    local_acc = np.linalg.solve(A[p], acc)
                    f = -w * w * st["x"] - 2 * sp["z"] * w * st["v"] - np.asarray(sp["g"]) * local_acc
                    st["v"] = st["v"] + f * dt
                    st["x"] = st["x"] + st["v"] * dt

                else:
                    d0, L = seg[n]
                    r = math.radians(pang + st["x"])
                    dw = np.array([math.cos(r) * d0[0] - math.sin(r) * d0[1], math.sin(r) * d0[0] + math.cos(r) * d0[1]])
                    perp = np.array([-dw[1], dw[0]])
                    period = dur if loop or warm else 2.0
                    wind = sp["wind"] * math.sin(2 * math.pi * t / period * max(1, round(period / 2.0)) + sp["ph"])
                    if period >= 6:  # a breeze is not a metronome
                        wind = .75 * wind + .5 * sp["wind"] * math.sin(2 * math.pi * 3 * t / period + 1.6 * sp["ph"] + .8)
                        # A gust travels down each chain. Match idle and its alternate at the seam.
                        phase = 2 * math.pi * t / period
                        wind *= .87 + .33 * math.sin(phase + .8) + .18 * math.sin(2 * phase - .5)
                        wind += .18 * sp["wind"] * math.sin(9 * phase + 1.8 * sp["ph"])
                    rest = wind - sp.get("gravity", 0.0) * pang
                    f = (-w * w * (st["x"] - rest) - 2 * sp["z"] * w * st["v"]
                         - sp["g"] * float(acc @ perp) / L * 180 / math.pi - sp["gr"] * alpha)
                    st["v"] = st["v"] + f * dt
                    st["x"] = float(st["x"] + st["v"] * dt)
    # the last cycle's frames; a loop ends on its first frame exactly
    if loop:
        frames[-1] = frames[0]
    return frames


# ---------------------------------------------------------------- atlas
def pack_atlas(src, crops, out, name, scale, pad=2):
    """One page, as small as it fits (MaxRects, best short side fit). The mascot-rig shelf packer put the tall
    body on a shelf of its own and spilled Roxy onto a 2048x2048 page; every page is decoded at start (iPhone 12
    memory budget), so a 1024x1024 page saves 12 MB. Edges bleed into the padding like pack.py."""
    parts = []
    for L, c in crops.items():
        im = Image.open(src / c["file"]).convert("RGBA")
        part = Image.new("RGBA", (c["w"], c["h"]), (0, 0, 0, 0))
        part.paste(im.crop((c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"])), (0, 0))
        w, h = max(1, round(c["w"] * scale)), max(1, round(c["h"] * scale))
        parts.append((L, part.resize((w, h), Image.LANCZOS)))
    parts.sort(key=lambda t: -max(t[1].size))

    def try_pack(W, H):
        free = [(0, 0, W, H)]
        placed = []
        for L, im in parts:
            w, h = im.width + 2 * pad, im.height + 2 * pad
            best = None
            for fx, fy, fw, fh in free:
                if w <= fw and h <= fh:
                    key = (min(fw - w, fh - h), max(fw - w, fh - h))
                    if best is None or key < best[0]:
                        best = (key, fx, fy)
            if best is None:
                return None
            _, x, y = best
            placed.append((L, im, x + pad, y + pad))
            nf = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    nf.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    nf.append((fx, fy, x - fx, fh))
                if x + w < fx + fw:
                    nf.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy:
                    nf.append((fx, fy, fw, y - fy))
                if y + h < fy + fh:
                    nf.append((fx, y + h, fw, fy + fh - y - h))
            free = [r for r in nf if not any(r != q and q[0] <= r[0] and q[1] <= r[1] and
                                             q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3] for q in nf)]
        return placed

    sizes = sorted({(w, h) for w in (512, 1024, 2048) for h in (512, 1024, 2048)}, key=lambda t: (t[0] * t[1], t[0]))
    for W, H in sizes:
        placed = try_pack(W, H)
        if placed:
            break
    else:
        raise SystemExit(f"{name}: parts do not fit one 2048x2048 page")
    page = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = [f"{name}.png", f"size:{W},{H}", "format:RGBA8888", "filter:Linear,Linear", "repeat:none", "pma:false"]
    for L, im, x, y in sorted(placed, key=lambda t: t[0]):
        page.paste(im.resize((im.width + 2 * pad, im.height + 2 * pad), Image.NEAREST), (x - pad, y - pad))
        page.paste(im, (x, y))
        lines += [L, f"bounds:{x},{y},{im.width},{im.height}"]
    page.save(out / f"{name}.png")
    (out / f"{name}.atlas").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"atlas {name}: {len(placed)} regions on {W}x{H}")


