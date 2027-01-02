"""The caddie's bones, what every part follows, and the drawing order. Every point is in px of source/putt/cast/fg.png."""
from face_fg import CANVAS, K, TRAVEL
from rig_mg import inside

PAGE = (2048, 1024)
TEXEL = 1.4
TAIL = [(585, 1010), (596, 1050), (612, 1088), (636, 1126), (664, 1158), (700, 1185), (745, 1203), (790, 1206), (835, 1191), (880, 1161), (912, 1125), (930, 1090), (936, 1050), (926, 1005), (902, 975), (878, 967), (850, 976),
        (829, 1000), (823, 1030), (836, 1054), (855, 1061), (874, 1050)]
SH_L, EL_L, WR_L = (322, 604), (284, 832), (162, 820)
SH_R, EL_R, WR_R = (604, 580), (668, 780), (690, 984)
FIST = (95, 795)
HEAD = (436, 478)
EYE_L, EYE_R = (297, 324), (371, 323)
KNEE = {'L': (392, 1176), 'R': (578, 1196)}
ANKLE = {'L': (408, 1378), 'R': (628, 1384)}

BONES = [
    dict(name='root'),
    dict(name='hip', parent='root', at=(428, 950)),
    dict(name='belly', parent='hip', at=(428, 836)),
    dict(name='chest', parent='belly', at=(424, 706)),
    dict(name='neck', parent='chest', at=(428, 560)),
    dict(name='head', parent='neck', at=HEAD),
    dict(name='clavL', parent='chest', at=(390, 580), to=SH_L),
    dict(name='upperArmL', parent='clavL', at=SH_L, to=EL_L),
    dict(name='shoulderL', parent='clavL', at=SH_L, rot='upperArmL'),
    dict(name='foreArmL', parent='upperArmL', at=EL_L, to=WR_L),
    dict(name='elbowL', parent='upperArmL', at=EL_L, rot='foreArmL'),
    dict(name='handL', parent='foreArmL', at=WR_L, to=FIST),
    dict(name='wristL', parent='foreArmL', at=WR_L, rot='handL'),
    # the flag: its pole turns in the fist, the cloth comes after
    dict(name='club', parent='handL', at=(85, 800), to=(66, 440)),
    dict(name='flag1', parent='club', at=(78, 566), to=(160, 566)),
    dict(name='flag2', parent='flag1', at=(160, 566), to=(262, 572)),
    dict(name='clavR', parent='chest', at=(490, 562), to=SH_R),
    dict(name='upperArmR', parent='clavR', at=SH_R, to=EL_R),
    dict(name='shoulderR', parent='clavR', at=SH_R, rot='upperArmR'),
    dict(name='foreArmR', parent='upperArmR', at=EL_R, to=WR_R),
    dict(name='elbowR', parent='upperArmR', at=EL_R, rot='foreArmR'),
    dict(name='handR', parent='foreArmR', at=WR_R, to=(692, 1110)),
    dict(name='wristR', parent='foreArmR', at=WR_R, rot='handR'),
    dict(name='fingersR', parent='handR', at=(698, 1046), to=(690, 1130)),
    dict(name='thumbR', parent='handR', at=(628, 1010), to=(620, 1080)),
    dict(name='footL', parent='root', at=ANKLE['L']),
    dict(name='footR', parent='root', at=ANKLE['R']),
    dict(name='kneeL', parent='root', at=KNEE['L']),
    dict(name='kneeR', parent='root', at=KNEE['R']),
    dict(name='thighL', parent='hip', at=(372, 1016), to=KNEE['L']),
    dict(name='thighR', parent='hip', at=(520, 1016), to=KNEE['R']),
    dict(name='shinL', parent='footL', at=ANKLE['L'], to=KNEE['L']),
    dict(name='shinR', parent='footR', at=ANKLE['R'], to=KNEE['R']),
    # what hangs from his shoulder
    dict(name='bag', parent='chest', at=(604, 536)),
    dict(name='clubs', parent='bag', at=(700, 480), to=(760, 200)),
    dict(name='towel1', parent='bag', at=(802, 560), to=(818, 700)),
    dict(name='towel2', parent='towel1', at=(818, 700), to=(834, 820)),
    dict(name='towel3', parent='towel2', at=(834, 820), to=(846, 940)),
    dict(name='tail1', parent='hip', at=(612, 1088), to=(700, 1185)),
    dict(name='tail2', parent='tail1', at=(700, 1185), to=(835, 1191)),
    dict(name='tail3', parent='tail2', at=(835, 1191), to=(930, 1090)),
    dict(name='tail4', parent='tail3', at=(930, 1090), to=(902, 975)),
    dict(name='tail5', parent='tail4', at=(902, 975), to=(823, 1030)),
    dict(name='face', parent='head', at=HEAD),
    dict(name='eyes', parent='head', at=(335, 325)),
    dict(name='nose', parent='head', at=(308, 370)),
    dict(name='muzzle', parent='head', at=(345, 425)),
    dict(name='jaw', parent='head', at=(345, 480)),
    dict(name='browL', parent='head', at=(287, 250)),
    dict(name='browR', parent='head', at=(383, 238)),
    dict(name='earL', parent='head', at=(258, 340)),
    dict(name='earR', parent='head', at=(520, 390)),
    dict(name='cap', parent='head', at=(420, 215)),
    dict(name='pom', parent='cap', at=(330, 120), to=(300, 55)),
    dict(name='gaze', parent='eyes', at=(335, 325)),
    dict(name='pupL', parent='eyes', at=EYE_L),
    dict(name='pupR', parent='eyes', at=EYE_R),
    dict(name='blink', parent='eyes', at=(335, 325)),
    dict(name='lidL', parent='eyes', at=EYE_L),
    dict(name='lidR', parent='eyes', at=EYE_R),
    dict(name='shadow', parent='root', at=(500, 1548)),
]
FACE_SHARE = dict(eyes=.82, nose=1.2, muzzle=1.0, jaw=.9, browL=.8, browR=.8, cap=.22, earL=-.34, earR=-.34)
CONSTRAINTS = (
    [dict(kind='follow', name=f'half {h}', bones=[h], target=t, rotate=.5) for h, t in
     (('shoulderL', 'upperArmL'), ('shoulderR', 'upperArmR'), ('elbowL', 'foreArmL'), ('elbowR', 'foreArmR'), ('wristL', 'handL'), ('wristR', 'handR'))]
    + [dict(kind='follow', name=f'{b} with the face', bones=[b], target='face', x=s, y=s) for b, s in FACE_SHARE.items()]
    # the far eye is the narrower one: its pupil has less room
    + [dict(kind='follow', name=f'{b} looks', bones=[b], target='gaze', x=k, y=1) for b, k in (('pupL', .55), ('pupR', 1))]
    + [dict(kind='follow', name=f'{b} shuts', bones=[b], target='blink', x=0, y=TRAVEL[b[-1]] / 291.8) for b in ('lidL', 'lidR')]
    + [dict(kind='follow', name=f'knee{s} half way to the {t}', bones=[f'knee{s}'], target=t if t == 'hip' else f'foot{s}', x=.5, y=.5) for s in 'LR' for t in ('hip', 'foot')]
    + [dict(kind='ik', name=f'{b}{s} to the knee', bones=[f'{b}{s}'], target=f'knee{s}', compress=True, stretch=True) for s in 'LR' for b in ('thigh', 'shin')]
)
SLOTS = [(n, 'shadow' if n == 'shadow' else 'root', None if n in ('mouth', 'mouthWas', 'eyes', 'eyesWas') else n, {}) for n in
         ('shadow', 'tail', 'bag', 'legR', 'legL', 'body', 'armR', 'armL', 'eyeback', 'pupilL', 'pupilR', 'lidL', 'lidR', 'head', 'mouth', 'mouthWas', 'eyes', 'eyesWas')]


def build(np, cv2, load, ORIG, FACE, Field, Weights, smoothstep, along, region, grow, shrink, mesh, spline):
    poly = lambda Q, pts: inside(np, Q, pts)
    disc = lambda Q, c, r: np.hypot(Q[..., 0] - c[0], Q[..., 1] - c[1]) < r

    # ── the body ─────────────────────────────────────────────────────────────
    body = load('body')
    F = Field(body[..., 3] > 8, ORIG, 6)
    X, Y = F.XY[..., 0], F.XY[..., 1]
    torso = F.solve([(Y > 888, (0, 0, 0)), (abs(Y - 790) < 6, (1, 0, 0)), ((Y < 690) & (Y > 590) & (X > 350) & (X < 505), (1, 1, 0)), ((Y < 505) & (X > 390) & (X < 470), (1, 1, 1))], 5)
    arm = F.solve([(poly(F.XY, [(300, 560), (330, 560), (326, 610), (328, 660), (300, 660)]), (1, 0)), (poly(F.XY, [(505, 505), (545, 505), (540, 600), (508, 600)]), (0, 1)),
                   ((abs(X - 425) < 50) | (Y > 760), (0, 0))], 4)
    hem = F.solve([((X < 410) & (Y > 1070), (1, 0)), ((X > 446) & (Y > 1070), (0, 1)), (Y < 960, (0, 0)), (disc(F.XY, (425, 1000), 24), (0, 0))], 4)

    def w_body(P, Q):
        t, a, h = F.at(torso, P), F.at(arm, P), F.at(hem, P)
        w = Weights(hip=1 - t[:, 0], belly=t[:, 0] * (1 - t[:, 1]), chest=t[:, 0] * t[:, 1] * (1 - .7 * t[:, 2]), neck=t[:, 0] * t[:, 1] * .7 * t[:, 2])
        w.share(.7 * a[:, 0], {'clavL': 1})
        w.share(.5 * a[:, 1], {'clavR': 1})
        w.share(.5 * h[:, 0], {'thighL': 1})
        w.share(.5 * h[:, 1], {'thighR': 1})
        return w
    mesh('body', 'body', body, ORIG, 26, w_body)

    # ── the bag, its clubs, its towel ────────────────────────────────────────
    bag = load('bag')
    B = Field(bag[..., 3] > 8, ORIG, 6)
    X, Y = B.XY[..., 0], B.XY[..., 1]
    bf = B.solve([((Y < 440), (1, 0)), (poly(B.XY, [(560, 540), (640, 480), (780, 540), (770, 1110), (560, 1110)]), (0, 0)), (poly(B.XY, [(800, 590), (840, 590), (910, 830), (872, 960), (800, 960), (790, 700)]), (0, 1))], 3)

    def w_bag(P, Q):
        v = B.at(bf, P)
        w = Weights(bag=np.ones(len(P)))
        w.share(v[:, 0], {'clubs': 1})
        t = v[:, 1]
        k2, k3 = smoothstep(Q[:, 1], 640, 760), smoothstep(Q[:, 1], 770, 880)
        w.share(t, {'towel1': 1})
        m = w.pop('towel1')
        w['towel1'], w['towel2'], w['towel3'] = m * (1 - k2), m * k2 * (1 - k3), m * k2 * k3
        return w
    mesh('bag', 'bag', bag, ORIG, 24, w_bag)

    # ── the arms ─────────────────────────────────────────────────────────────
    for s, SH, EL, WR, tip, pin, e0, e1, r0, r1 in (('L', SH_L, EL_L, WR_L, (60, 792), [(300, 540), (345, 555), (338, 600), (312, 606)], 110, 88, 74, 44),
                                                    ('R', SH_R, EL_R, WR_R, (690, 1130), [(560, 500), (640, 500), (636, 556), (596, 566), (562, 590)], 78, 74, 56, 50)):
        im = load(f'arm{s}')
        A = Field(im[..., 3] > 8, ORIG, 5)
        path = [SH, EL, WR, tip]
        S = along(path, A.XY.reshape(-1, 2))[0].reshape(A.XY.shape[:2])
        s1 = np.hypot(EL[0] - SH[0], EL[1] - SH[1])
        s2 = s1 + np.hypot(WR[0] - EL[0], WR[1] - EL[1])
        X, Y = A.XY[..., 0], A.XY[..., 1]
        if s == 'L':                                   # the flag stands beside the sleeve: near in space, far along the arm
            S = np.where((X < np.interp(Y, [588, 604, 640, 722], [294, 262, 236, 190])) & (Y < 722), 999, S)
        u = A.solve([(poly(A.XY, pin), 0), ((S > 120) | ((X < 285) & (s == 'L')), 1)], 3)

        def w_arm(P, Q, A=A, u=u, s1=s1, s2=s2, path=path, s=s):
            k = A.at(u, P)[:, 0]
            S_ = along(path, Q)[0]
            if s == 'L':
                pole = (Q[:, 0] < np.interp(Q[:, 1], [588, 604, 640, 722], [294, 262, 236, 190])) & (Q[:, 1] < 722) | (Q[:, 0] < 132) & (Q[:, 1] > 884)
                S_ = np.where(pole, s2 + 200, S_)
                k = np.where(pole, 1, k)
            w = Weights({f'clav{s}': np.ones(len(P))})
            w.turn(k, f'clav{s}', f'shoulder{s}', f'upperArm{s}')
            w.turn(smoothstep(S_, s1 - e0, s1 + e1), f'upperArm{s}', f'elbow{s}', f'foreArm{s}')
            w.turn(smoothstep(S_, s2 - r0, s2 + r1), f'foreArm{s}', f'wrist{s}', f'hand{s}')
            w.share(.2 * (1 - k), {'chest': 1})
            if s == 'L':
                w.share(np.where(pole, 1, 0), {'club': 1})
                c = np.where(pole & (Q[:, 1] < 700), 1, 0)
                w.share(c * smoothstep(Q[:, 0], 82, 130), {'flag1': 1})
                w.share(c * smoothstep(Q[:, 0], 120, 220), {'flag2': 1})
            else:
                inhand = smoothstep(S_, s2 + 20, s2 + 50)
                w.share(inhand * smoothstep(Q[:, 1], 1030, 1076) * smoothstep(Q[:, 0], 640, 664), {'fingersR': 1})
                w.share(inhand * smoothstep(Q[:, 1], 1000, 1040) * (1 - smoothstep(Q[:, 0], 640, 656)), {'thumbR': 1})
            return w
        mesh(f'arm{s}', f'arm{s}', im, ORIG, 17, w_arm)

    # ── legs ─────────────────────────────────────────────────────────────────
    for s, shoe in (('L', [(160, 1480), (200, 1436), (290, 1410), (322, 1380), (352, 1366), (374, 1378), (384, 1406), (430, 1398), (448, 1380), (520, 1400), (520, 1560), (160, 1560)]),
                    ('R', [(585, 1400), (600, 1392), (625, 1382), (655, 1380), (672, 1396), (700, 1440), (800, 1500), (800, 1600), (540, 1600), (540, 1440)])):
        im, knee, ankle = load(f'leg{s}'), KNEE[s], ANKLE[s]
        G = Field(im[..., 3] > 8, ORIG, 5)
        X, Y = G.XY[..., 0], G.XY[..., 1]
        g = G.solve([(Y < knee[1] - 40, (0, 0)), ((Y > knee[1] + 50) & (Y < ankle[1] - 60) & ~poly(G.XY, shoe), (1, 0)), (poly(G.XY, shoe), (1, 1))], 3)

        def w_leg(P, Q, G=G, g=g, s=s):
            v = G.at(g, P)
            return Weights({f'thigh{s}': 1 - v[:, 0], f'shin{s}': v[:, 0] * (1 - v[:, 1]), f'foot{s}': v[:, 0] * v[:, 1]})
        mesh(f'leg{s}', f'leg{s}', im, ORIG, 19, w_leg)

    joints = along(TAIL, np.array([(612, 1088), (700, 1185), (835, 1191), (930, 1090), (902, 975)], float))[0]

    def w_tail(P, Q):
        S_ = along(TAIL, Q)[0]
        w = Weights(hip=np.ones(len(P)))
        names = ['hip', 'tail1', 'tail2', 'tail3', 'tail4', 'tail5']
        for i, j in enumerate(joints):
            k = smoothstep(S_, j - (18 if i == 0 else 40), j + 40)
            m = w.pop(names[i])
            w[names[i]], w[names[i + 1]] = m * (1 - k), m * k
        return w
    mesh('tail', 'tail', load('tail'), ORIG, 16, w_tail)

    # ── the head and the face ────────────────────────────────────────────────
    head = load('head')
    solid = head[..., 3] > 8
    solid = cv2.morphologyEx(solid.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((131, 131), np.uint8)) > 0
    H = Field(solid, FACE, 8)
    q = H.XY
    X, Y = q[..., 0], q[..., 1]
    parts = ['head', 'eyes', 'nose', 'muzzle', 'jaw', 'browL', 'browR', 'earL', 'earR', 'cap', 'pom']
    one = lambda n: [float(p == n) for p in parts]
    rimmed = ~cv2.erode(H.m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & H.m
    pins = [
        (rimmed & (Y > 440) & (X < 510), one('head')),
        (poly(q, [(250, 270), (266, 270), (268, 330), (262, 372), (236, 396), (222, 420), (208, 420), (236, 380), (254, 350)]), one('head')),
        (poly(q, [(452, 270), (500, 300), (512, 340), (506, 400), (508, 440), (480, 450), (470, 400), (456, 330)]), one('head')),
        (disc(q, EYE_L, 30), one('eyes')), (disc(q, EYE_R, 44), one('eyes')),
        (poly(q, [(274, 362), (298, 352), (336, 356), (344, 372), (322, 386), (290, 392)]), one('nose')),
        (poly(q, [(238, 410), (262, 396), (340, 400), (400, 380), (440, 384), (440, 410), (380, 440), (300, 446), (244, 430)]), one('muzzle')),
        (poly(q, [(280, 470), (330, 474), (390, 468), (384, 486), (330, 494), (284, 486)]), one('jaw')),
        (poly(q, [(270, 262), (276, 240), (288, 234), (300, 244), (304, 260), (288, 250)]), one('browL')),
        (poly(q, [(348, 254), (362, 234), (388, 226), (410, 236), (420, 260), (400, 246), (376, 240)]), one('browR')),
        (disc(q, (222, 350), 44), one('earL')), (disc(q, (580, 385), 52), one('earR')),
        (poly(q, [(136, 160), (200, 140), (330, 160), (440, 130), (520, 200), (556, 300), (520, 300), (430, 248), (340, 214), (250, 190), (180, 226), (140, 200)]), one('cap')),
        (poly(q, [(250, 110), (300, 40), (400, 45), (380, 90), (330, 110)]), one('pom')),
    ]
    face = H.solve(pins, 2.2)

    def w_head(P, Q):
        f = H.at(face, P).clip(0, 1)
        f = f / f.sum(1, keepdims=True)
        return Weights({n: f[:, i] for i, n in enumerate(parts)})
    mesh('head', 'head', head, FACE, 28, w_head)
    mesh('eyeback', 'eyeback', load('eyeback'), FACE, 60, lambda P, Q: Weights(eyes=np.ones(len(P))))
    for s in 'LR':
        mesh(f'pupil{s}', f'pupil{s}', load(f'pupil{s}'), FACE, 60, lambda P, Q, s=s: Weights({f'pup{s}': np.ones(len(P))}))
        lid = load(f'lid{s}')
        lifted = np.zeros_like(lid)
        lifted[:-TRAVEL[s]] = lid[TRAVEL[s]:]
        mesh(f'lid{s}', f'lid{s}', lifted, FACE, 80, lambda P, Q, s=s: Weights({f'lid{s}': np.ones(len(P))}))
    from face_fg import EYES, MOUTHS
    for part, names in (('eyes', EYES), ('mouth', MOUTHS)):
        for n in names:
            mesh(part, f'{part}_{n}', load(f'{part}_{n}'), FACE, 28, w_head)

    n = 200
    yy, xx = np.mgrid[0:60, 0:n].astype(np.float32)
    r = np.hypot((xx - n / 2) / (n / 2 - 4), (yy - 30) / 26)
    sh = np.zeros((60, n, 4), np.float32)
    sh[..., :3] = (10, 22, 16)
    sh[..., 3] = 255 * np.clip(1 - r, 0, 1) ** 1.1
    c = ORIG.skel(np.array((500, 1548), float))
    at = ORIG.__class__(.5, n / 2 - (c[0] + 280) * .5, 30 - (904 - c[1]) * .5)
    mesh('shadow', 'shadow', sh, at, 100, lambda P, Q: Weights(shadow=np.ones(len(P))), scale=1 / 3)
