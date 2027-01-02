"""Skeleton maths for the gunslingers: limb bones that lie along the limb, and one virtual arm behind several drawings.

An arm pose is a picture of its own. What made the swaps show was that each picture had its own joints, so the elbow,
the wrist and the gun jumped. Here a move only describes ONE arm (where its elbow, wrist and gun are, as projected
angles and lengths) and every picture is posed onto it: bones turn to face the next joint and shorten along their own
length, which is what an arm turning toward or away from us looks like. Two pictures at the same moment therefore have
the same elbow, wrist and gun, and one can take over from the other on a single frame.

Limb bones use Spine's `noScale` inherit: a shortened upper arm moves the elbow but never squashes the forearm or hand.
"""
import math

import numpy as np

STATE = ("ua", "ul", "fa", "fl", "ga", "gl")  # upper arm, forearm, hand/gun: angle (image degrees, y down) + length (px)


def rotm(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[c, -s], [s, c]])


def wrap(d):
    return (d + 180.0) % 360.0 - 180.0


class LimbRig:
    """bones: (name, parent, (x, y) image px[, {"to": (x, y), "free": bool}]); `to` = the bone's own x axis points there"""

    def __init__(self, spec):
        self.spec = spec
        B = spec["bones"]
        self.names = [b[0] for b in B]
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.parent = [self.idx[b[1]] if b[1] else -1 for b in B]
        self.O = B[0][2]
        self.P = np.array([self.to_spine(b[2]) for b in B])
        self.theta, self.noscale = np.zeros(len(B)), [False] * len(B)
        for i, b in enumerate(B):
            opt = b[3] if len(b) > 3 else {}
            if "to" in opt:
                d = self.to_spine(opt["to"]) - self.P[i]
                self.theta[i] = math.degrees(math.atan2(d[1], d[0]))
            p = self.parent[i]
            self.noscale[i] = not opt.get("plain") and ("to" in opt or (p >= 0 and self.noscale[p]))
        self.setup_rot = np.array([wrap(self.theta[i] - (self.theta[p] if p >= 0 else 0)) for i, p in enumerate(self.parent)])
        self.local = np.array([rotm(-self.theta[p]) @ (self.P[i] - self.P[p]) if p >= 0 else self.P[i] for i, p in enumerate(self.parent)])
        self.back = [rotm(-t) for t in self.theta]

    def to_spine(self, p):
        return np.array([p[0] - self.O[0], self.O[1] - p[1]], float)

    def to_img(self, q):
        return np.stack([q[..., 0] + self.O[0], self.O[1] - q[..., 1]], -1)

    def one(self, i, c, A, T, ang):
        r = self.setup_rot[i] + c.get("rot", 0.0)
        Sc = np.diag([c.get("sx", 1.0), c.get("sy", 1.0)])
        lp = self.local[i] + (c.get("tx", 0.0), c.get("ty", 0.0))
        p = self.parent[i]
        if p < 0:
            A[i], T[i] = rotm(r) @ Sc, lp
        else:
            T[i] = A[p] @ lp + T[p]
            if self.noscale[i]:
                d = A[p] @ (math.cos(math.radians(r)), math.sin(math.radians(r)))
                d = d / max(1e-9, np.linalg.norm(d))
                A[i] = np.array([[d[0], -d[1]], [d[1], d[0]]]) @ Sc
            else:
                A[i] = A[p] @ rotm(r) @ Sc
        ang[i] = wrap(math.degrees(math.atan2(A[i][1, 0], A[i][0, 0])) - self.theta[i])

    def fk(self, ch):
        n = len(self.names)
        A, T, ang = np.zeros((n, 2, 2)), np.zeros((n, 2)), np.zeros(n)
        for i in range(n):
            self.one(i, ch.get(self.names[i], {}), A, T, ang)
        return A, T, ang

    def at(self, A, T, bone, p_img):
        """where a point painted at p_img has gone with `bone`"""
        i = self.idx[bone]
        return A[i] @ self.back[i] @ (self.to_spine(p_img) - self.P[i]) + T[i]

    def face(self, ch, A, T, ang, bone, toward, sx):
        """turn `bone` so that its x axis points along the world vector `toward`, scaled sx along it"""
        i = self.idx[bone]
        p = self.parent[i]
        d = np.linalg.solve(A[p], toward / max(1e-9, np.linalg.norm(toward)))
        c = ch.setdefault(bone, {})
        c["rot"] = wrap(math.degrees(math.atan2(d[1], d[0])) - self.setup_rot[i])
        c["sx"] = sx
        self.one(i, c, A, T, ang)


def polar(S, E, W, G):
    """joints painted in a picture -> the state of an arm whose shoulder is S"""
    out = []
    for a, b in ((S, E), (E, W), (W, G)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        out += [math.degrees(math.atan2(dy, dx)), math.hypot(dx, dy)]
    return dict(zip(STATE, out))


def vec(a, l):
    """image angle + length -> spine vector (y up)"""
    return np.array([math.cos(math.radians(a)), -math.sin(math.radians(a))]) * l


def solve_arm(rig, ch, A, T, ang, S_img, st, bones, seg, rides, hang=0.0):
    """pose one picture (three bones, painted lengths `seg`) on the virtual arm `st`. rides: weights of what carries
    the wrist besides the chest (a hand resting on the hip goes with the hips, one on the hat with the head)."""
    c = rig.idx["chest"]
    turn = ang[c]
    R = rotm(turn * (1 - hang))
    S = rig.at(A, T, "chest", S_img)
    fa, fl = st["fa"], st["fl"]
    if fl < 0:  # the hand has passed in front of the elbow: same line, other side
        fa, fl = fa + 180, -fl
    e0 = vec(st["ua"], st["ul"])
    w0 = e0 + vec(fa, fl)
    E, W = S + R @ e0, S + R @ w0
    gun = R @ vec(st["ga"], 1.0)
    s_img = np.array(rig.to_spine(S_img))
    for bone, w in rides.items():
        if w <= 0 or bone == "chest":
            continue
        i = rig.idx[bone]
        home = A[i] @ rig.back[i] @ (s_img + w0 - rig.P[i]) + T[i]
        move = (home - W) * w
        W = W + move
        E = E + move * .45
        gun = gun * (1 - w) + (rotm(ang[i]) @ vec(st["ga"], 1.0)) * w
    b1, b2, b3 = bones
    a = T[rig.idx[b1]] if False else rig.at(A, T, rig.names[rig.parent[rig.idx[b1]]], rig.to_img(rig.P[rig.idx[b1]]))
    rig.face(ch, A, T, ang, b1, E - a, float(np.linalg.norm(E - a)) / seg[0])
    rig.face(ch, A, T, ang, b2, W - E, max(.1, float(np.linalg.norm(W - E)) / seg[1]))
    rig.face(ch, A, T, ang, b3, gun, min(1.3, max(.68, st["gl"] / seg[2])))
