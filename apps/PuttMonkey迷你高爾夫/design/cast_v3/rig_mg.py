"""The golfer's bones, what every part follows, and the drawing order. Every point is in px of source/putt/cast/mg.png."""
from pathlib import Path

CANVAS = (1 / 0.5344, 10 - 20 / 0.5344, 1 - 58 / 0.5344)
PAGE = (2048, 1024)
TEXEL = 1.5
APP = Path(__file__).resolve().parents[2]

TAIL = [(600, 902), (660, 908), (700, 911), (735, 914), (765, 915.5), (800, 916), (850, 907), (890, 886), (915, 867), (937, 840), (953, 803), (958, 770), (953, 737),
        (942, 708), (923, 695), (905, 693), (887, 702), (877, 718), (878, 740), (890, 755), (902, 755)]
SH_L, EL_L, WR_L = (309, 532), (238, 746), (182, 847)
SH_R, EL_R, WR_R = (703, 540), (777, 787), (841, 933)
GRIP = (157, 955)
TIP = (91, 1516)
HEAD = (478, 458)
EYE_L, EYE_R = (408.7, 304.9), (506.8, 268.9)

BONES = [
    dict(name='root'),
    dict(name='hip', parent='root', at=(487, 940)),
    dict(name='belly', parent='hip', at=(487, 842)),
    dict(name='chest', parent='belly', at=(487, 706)),
    dict(name='neck', parent='chest', at=(482, 512)),
    dict(name='head', parent='neck', at=HEAD),
    # arms
    dict(name='clavL', parent='chest', at=(418, 520), to=SH_L),
    dict(name='upperArmL', parent='clavL', at=SH_L, to=EL_L),
    dict(name='shoulderL', parent='clavL', at=SH_L, rot='upperArmL'),
    dict(name='foreArmL', parent='upperArmL', at=EL_L, to=WR_L),
    dict(name='elbowL', parent='upperArmL', at=EL_L, rot='foreArmL'),
    dict(name='handL', parent='foreArmL', at=WR_L, to=GRIP),
    dict(name='wristL', parent='foreArmL', at=WR_L, rot='handL'),
    dict(name='club', parent='handL', at=GRIP, to=(79, 1385)),
    dict(name='gripR', parent='club', at=(147, 1012)),
    dict(name='clavR', parent='chest', at=(556, 524), to=SH_R),
    dict(name='upperArmR', parent='clavR', at=SH_R, to=EL_R),
    dict(name='shoulderR', parent='clavR', at=SH_R, rot='upperArmR'),
    dict(name='foreArmR', parent='upperArmR', at=EL_R, to=WR_R),
    dict(name='elbowR', parent='upperArmR', at=EL_R, rot='foreArmR'),
    dict(name='handR', parent='foreArmR', at=WR_R, to=(850, 1075)),
    dict(name='wristR', parent='foreArmR', at=WR_R, rot='handR'),
    dict(name='fingersR', parent='handR', at=(862, 1004), to=(852, 1078)),
    dict(name='thumbR', parent='handR', at=(806, 968), to=(796, 1046)),
    # legs: the thigh hangs from the hips, the shin stands on the foot, both reach for the knee
    dict(name='footL', parent='root', at=(452, 1392)),
    dict(name='footR', parent='root', at=(706, 1404)),
    dict(name='kneeL', parent='root', at=(408, 1198)),
    dict(name='kneeR', parent='root', at=(666, 1214)),
    dict(name='thighL', parent='hip', at=(392, 1036), to=(408, 1198)),
    dict(name='thighR', parent='hip', at=(650, 1046), to=(666, 1214)),
    dict(name='shinL', parent='footL', at=(452, 1392), to=(408, 1198)),
    dict(name='shinR', parent='footR', at=(706, 1404), to=(666, 1214)),
    # cloth, tail
    dict(name='towel1', parent='hip', at=(645, 836), to=(650, 906)),
    dict(name='towel2', parent='towel1', at=(650, 906), to=(655, 986)),
    dict(name='towel3', parent='towel2', at=(655, 986), to=(658, 1066)),
    dict(name='tail1', parent='hip', at=(712, 912), to=(800, 916)),
    dict(name='tail2', parent='tail1', at=(800, 916), to=(890, 886)),
    dict(name='tail3', parent='tail2', at=(890, 886), to=(948, 815)),
    dict(name='tail4', parent='tail3', at=(948, 815), to=(944, 712)),
    dict(name='tail5', parent='tail4', at=(944, 712), to=(880, 730)),
    # the face: `face` is where he turns it, the parts take their share of it by how far they stand out
    dict(name='face', parent='head', at=HEAD),
    dict(name='eyes', parent='head', at=(458, 287)),
    dict(name='nose', parent='head', at=(472, 311)),
    dict(name='muzzle', parent='head', at=(476, 372)),
    dict(name='jaw', parent='head', at=(470, 425)),
    dict(name='browL', parent='head', at=(413, 276)),
    dict(name='browR', parent='head', at=(505, 225)),
    dict(name='earL', parent='head', at=(308, 348)),
    dict(name='earR', parent='head', at=(553, 238)),
    dict(name='cap', parent='head', at=(410, 222)),
    dict(name='pom', parent='cap', at=(370, 104), to=(361, 52)),
    dict(name='gaze', parent='eyes', at=(458, 287)),
    dict(name='pupL', parent='eyes', at=EYE_L),
    dict(name='pupR', parent='eyes', at=EYE_R),
    dict(name='blink', parent='eyes', at=(458, 287)),
    dict(name='lidL', parent='eyes', at=EYE_L),
    dict(name='lidR', parent='eyes', at=EYE_R),
    # what he plays with
    dict(name='ball', parent='root', at=(150, 1530)),
    dict(name='shadow', parent='root', at=(520, 1520)),
    dict(name='cup', parent='root', at=(13.7, 1541)),
    dict(name='pin', parent='cup', at=(33, 1539), to=(33, 1372)),
    # no pictures on these: where the putter's sole is and how it leans, and how much the right hand holds it (x: 0..100)
    dict(name='tip', parent='root', at=TIP),
    dict(name='hold', parent='root', at=(496.5, 1584)),
]
FACE_SHARE = dict(eyes=.82, nose=1.18, muzzle=1.0, jaw=.92, browL=.8, browR=.8, cap=.22, earL=-.34, earR=-.34)
CONSTRAINTS = (
    [dict(kind='follow', name=f'half {h}', bones=[h], target=t, rotate=.5) for h, t in
     (('shoulderL', 'upperArmL'), ('shoulderR', 'upperArmR'), ('elbowL', 'foreArmL'), ('elbowR', 'foreArmR'), ('wristL', 'handL'), ('wristR', 'handR'))]
    + [dict(kind='follow', name=f'{b} with the face', bones=[b], target='face', x=s, y=s) for b, s in FACE_SHARE.items()]
    + [dict(kind='follow', name=f'{b} looks', bones=[b], target='gaze', x=1, y=1) for b in ('pupL', 'pupR')]
    + [dict(kind='follow', name=f'{b} shuts', bones=[b], target='blink', x=0, y=k) for b, k in (('lidL', .185), ('lidR', .2193))]
    + [dict(kind='follow', name=f'knee{s} half way to the {t}', bones=[f'knee{s}'], target=t if t == 'hip' else f'foot{s}', x=.5, y=.5) for s in 'LR' for t in ('hip', 'foot')]
    + [dict(kind='ik', name=f'{b}{s} to the knee', bones=[f'{b}{s}'], target=f'knee{s}', compress=True, stretch=True) for s in 'LR' for b in ('thigh', 'shin')]
)
# slot, bone, what it shows at rest
SLOTS = [
    ('shadow', 'shadow', 'shadow', {}), ('cup', 'cup', None, {}), ('pin', 'pin', None, {}),
    ('tail', 'root', 'tail', {}), ('legR', 'root', 'legR', {}), ('legL', 'root', 'legL', {}), ('body', 'root', 'body', {}), ('towel', 'root', 'towel', {}),
    ('armR', 'root', 'armR', {}), ('armL', 'root', 'armL', {}), ('club', 'root', 'club', {}), ('ball', 'ball', None, {}), ('lip', 'cup', None, {}), ('handL', 'root', 'handL', {}), ('handR', 'root', 'handR', {}),
    ('eyeback', 'root', 'eyeback', {}), ('pupilL', 'root', 'pupilL', {}), ('pupilR', 'root', 'pupilR', {}), ('lidL', 'root', 'lidL', {}), ('lidR', 'root', 'lidR', {}),
    ('head', 'root', 'head', {}), ('mouth', 'root', None, {}), ('mouthWas', 'root', None, {}), ('eyes', 'root', None, {}), ('eyesWas', 'root', None, {}),
]


def build(np, cv2, load, ORIG, FACE, Field, Weights, smoothstep, along, region, grow, shrink, mesh, spline):
    poly = lambda Q, pts: inside(np, Q, pts)
    disc = lambda Q, c, r: np.hypot(Q[..., 0] - c[0], Q[..., 1] - c[1]) < r

    # ── the body ─────────────────────────────────────────────────────────────
    body = load('body')
    F = Field(body[..., 3] > 8, ORIG, 6)
    X, Y = F.XY[..., 0], F.XY[..., 1]
    torso = F.solve([(Y > 872, (0, 0, 0)), (abs(Y - 772) < 6, (1, 0, 0)), ((Y < 655) & (Y > 540) & (X > 392) & (X < 590), (1, 1, 0)), ((Y < 470) & (X > 380) & (X < 575), (1, 1, 1))], 5)
    # the top of the armholes goes with the collar bones; the front of the chest does not
    arm = F.solve([(poly(F.XY, [(352, 440), (300, 470), (285, 560), (322, 590), (330, 540), (346, 490), (372, 466)]), (1, 0)),
                   (poly(F.XY, [(640, 420), (780, 420), (760, 470), (690, 475), (655, 505), (640, 560), (640, 620), (606, 600), (606, 520), (632, 462)]), (0, 1)),
                   ((abs(X - 482) < 70) | (Y > 690), (0, 0)), (poly(F.XY, [(380, 400), (590, 370), (610, 400), (560, 470), (500, 560), (420, 520), (372, 470)]), (0, 0))], 4)
    hem = F.solve([((X < 470) & (Y > 1092), (1, 0)), ((X > 512) & (Y > 1104), (0, 1)), (Y < 985, (0, 0)), (disc(F.XY, (490, 1050), 26), (0, 0))], 4)

    def w_body(P, Q):
        t = F.at(torso, P)
        a = F.at(arm, P)
        h = F.at(hem, P)
        w = Weights(hip=1 - t[:, 0], belly=t[:, 0] * (1 - t[:, 1]), chest=t[:, 0] * t[:, 1] * (1 - .7 * t[:, 2]), neck=t[:, 0] * t[:, 1] * .7 * t[:, 2])
        w.share(.8 * a[:, 0], {'clavL': 1})
        w.share(.8 * a[:, 1], {'clavR': 1})
        w.share(.5 * h[:, 0], {'thighL': 1})
        w.share(.5 * h[:, 1], {'thighR': 1})
        return w
    mesh('body', 'body', body, ORIG, 26, w_body)

    # ── the arms, shoulder to finger tips, and the hands again in front of what they hold ──
    for s, SH, EL, WR, tip, pin in (('L', SH_L, EL_L, WR_L, (150, 985), [(362, 440), (330, 452), (296, 486), (300, 512), (322, 530), (336, 500), (352, 474)]),
                                    ('R', SH_R, EL_R, WR_R, (850, 1075), [(640, 520), (652, 480), (690, 440), (742, 428), (764, 446), (726, 470), (690, 482), (668, 506), (654, 540)])):
        im = load(f'arm{s}')
        A = Field(im[..., 3] > 8, ORIG, 5)
        path = [SH, EL, WR, tip]
        S, V, D, _ = along(path, A.XY.reshape(-1, 2))
        S = S.reshape(A.XY.shape[:2])
        s1 = np.hypot(EL[0] - SH[0], EL[1] - SH[1])
        s2 = s1 + np.hypot(WR[0] - EL[0], WR[1] - EL[1])
        u = A.solve([(poly(A.XY, pin), 0), (S > 128, 1)], 3)

        def w_arm(P, Q, A=A, u=u, s1=s1, s2=s2, path=path, s=s):
            k = A.at(u, P)[:, 0]
            S_, _, _, _ = along(path, Q)
            w = Weights({f'clav{s}': np.ones(len(P))})
            w.turn(k, f'clav{s}', f'shoulder{s}', f'upperArm{s}')
            w.turn(smoothstep(S_, s1 - (108 if s == 'L' else 74), s1 + (92 if s == 'L' else 70)), f'upperArm{s}', f'elbow{s}', f'foreArm{s}')
            w.turn(smoothstep(S_, s2 - 52, s2 + 46), f'foreArm{s}', f'wrist{s}', f'hand{s}')
            # the seam's own end goes on with the chest, as the vest does there
            w.share(.2 * (1 - k), {'chest': 1})
            if s == 'R':
                inhand = smoothstep(S_, s2 + 30, s2 + 60)
                w.share(inhand * smoothstep(Q[:, 1] + (Q[:, 0] - 860) * .15, 1000, 1046) * smoothstep(Q[:, 0], 806, 832), {'fingersR': 1})
                w.share(inhand * smoothstep(Q[:, 1], 968, 1012) * (1 - smoothstep(Q[:, 0], 808, 826)), {'thumbR': 1})
            return w
        org = mesh(f'arm{s}', f'arm{s}', im, ORIG, 17, w_arm)
        mesh(f'hand{s}', f'hand{s}', load(f'hand{s}'), ORIG, 17, w_arm, origin=org)
    mesh('club', 'club', load('club'), ORIG, 90, lambda P, Q: Weights(club=np.ones(len(P))))

    # ── legs ─────────────────────────────────────────────────────────────────
    for s, knee, ankle, shoe in (('L', (408, 1198), (452, 1392), [(180, 1440), (250, 1404), (322, 1372), (328, 1345), (352, 1342), (384, 1338), (412, 1346), (424, 1378), (452, 1396), (484, 1384), (496, 1350), (516, 1352), (545, 1400), (545, 1530), (180, 1530)]),
                                 ('R', (666, 1214), (706, 1404), [(655, 1394), (664, 1412), (690, 1412), (704, 1388), (740, 1384), (764, 1374), (800, 1400), (810, 1430), (880, 1480), (890, 1590), (630, 1590), (636, 1470), (644, 1400)])):
        im = load(f'leg{s}')
        G = Field(im[..., 3] > 8, ORIG, 5)
        X, Y = G.XY[..., 0], G.XY[..., 1]
        g = G.solve([(Y < knee[1] - 40, (0, 0)), ((Y > knee[1] + 52) & (Y < ankle[1] - 66) & ~poly(G.XY, shoe), (1, 0)), (poly(G.XY, shoe), (1, 1))], 3)

        def w_leg(P, Q, G=G, g=g, s=s):
            v = G.at(g, P)
            return Weights({f'thigh{s}': 1 - v[:, 0], f'shin{s}': v[:, 0] * (1 - v[:, 1]), f'foot{s}': v[:, 0] * v[:, 1]})
        mesh(f'leg{s}', f'leg{s}', im, ORIG, 19, w_leg)

    # ── the towel and the tail ───────────────────────────────────────────────
    def w_towel(P, Q):
        y = Q[:, 1] + (Q[:, 0] - 650) * -.08
        w = Weights(hip=np.ones(len(P)))
        for a, b, y0, y1 in (('hip', 'towel1', 822, 880), ('towel1', 'towel2', 880, 946), ('towel2', 'towel3', 956, 1026)):
            k = smoothstep(y, y0, y1)
            m = w.pop(a)
            w[a], w[b] = m * (1 - k), m * k
        return w
    mesh('towel', 'towel', load('towel'), ORIG, 15, w_towel)
    joints = along(TAIL, np.array([(712, 912), (800, 916), (890, 886), (948, 815), (944, 712)], float))[0]

    def w_tail(P, Q):
        S_, _, _, _ = along(TAIL, Q)
        w = Weights(hip=np.ones(len(P)))
        names = ['hip', 'tail1', 'tail2', 'tail3', 'tail4', 'tail5']
        for i, j in enumerate(joints):
            k = smoothstep(S_, j - (18 if i == 0 else 40), j + 40)
            m = w.pop(names[i])
            w[names[i]], w[names[i + 1]] = m * (1 - k), m * k
        return w
    mesh('tail', 'tail', load('tail'), ORIG, 15, w_tail)

    # ── the head and the face ────────────────────────────────────────────────
    head = load('head')
    solid = head[..., 3] > 8
    solid = cv2.morphologyEx(solid.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((91, 91), np.uint8)) > 0
    H = Field(solid, FACE, 8)
    q = H.XY
    X, Y = q[..., 0], q[..., 1]
    parts = ['head', 'eyes', 'nose', 'muzzle', 'jaw', 'browL', 'browR', 'earL', 'earR', 'cap', 'pom']
    one = lambda n: [float(p == n) for p in parts]
    rimmed = ~cv2.erode(H.m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & H.m
    pins = [
        (rimmed & (Y > 300) & (X > 300), one('head')), (rimmed & (X > 575) & (Y > 292), one('head')),
        (poly(q, [(314, 296), (330, 286), (344, 340), (350, 400), (330, 440), (308, 420), (318, 360)]), one('head')),
        (poly(q, [(562, 250), (596, 290), (600, 340), (612, 340), (612, 300), (580, 268)]), one('head')),
        (disc(q, EYE_L, 34), one('eyes')), (disc(q, EYE_R, 33), one('eyes')),
        (poly(q, [(436, 306), (470, 288), (500, 288), (506, 306), (490, 330), (446, 336)]), one('nose')),
        (poly(q, [(396, 366), (440, 372), (500, 352), (556, 316), (570, 330), (540, 372), (480, 400), (420, 398), (394, 386)]), one('muzzle')),
        (poly(q, [(430, 424), (480, 424), (520, 412), (516, 430), (480, 440), (436, 438)]), one('jaw')),
        (poly(q, [(372, 290), (386, 268), (420, 262), (440, 270), (436, 280), (410, 276), (386, 292)]), one('browL')),
        (poly(q, [(482, 246), (490, 216), (510, 204), (524, 216), (512, 230), (494, 252)]), one('browR')),
        (disc(q, (250, 350), 46), one('earL')), (disc(q, (610, 215), 40), one('earR')),
        (poly(q, [(202, 252), (222, 200), (300, 130), (400, 100), (500, 72), (556, 92), (562, 130), (530, 152), (440, 182), (340, 218), (270, 258), (225, 264)]), one('cap')),
        (disc(q, (361, 56), 40), one('pom')),
    ]
    face = H.solve(pins, 2.2)

    def w_head(P, Q):
        f = H.at(face, P).clip(0, 1)
        f = f / f.sum(1, keepdims=True)
        return Weights({n: f[:, i] for i, n in enumerate(parts)})
    mesh('head', 'head', head, FACE, 26, w_head)
    mesh('eyeback', 'eyeback', load('eyeback'), FACE, 60, lambda P, Q: Weights(eyes=np.ones(len(P))))
    for s in 'LR':
        mesh(f'pupil{s}', f'pupil{s}', load(f'pupil{s}'), FACE, 60, lambda P, Q, s=s: Weights({f'pup{s}': np.ones(len(P))}))
        # drawn shut, hung up out of sight
        lid = load(f'lid{s}')
        up = int(round({'L': 54, 'R': 64}[s]))
        lifted = np.zeros_like(lid)
        lifted[:-up] = lid[up:]
        mesh(f'lid{s}', f'lid{s}', lifted, FACE, 80, lambda P, Q, s=s: Weights({f'lid{s}': np.ones(len(P))}))
    for part, names in (('eyes', ['wink', 'happy', 'joy', 'wide', 'keen', 'sly']), ('mouth', ['smile', 'grin', 'o', 'ha1', 'ha2', 'ha3'])):
        for n in names:
            im = load(f'{part}_{n}')
            mesh(part, f'{part}_{n}', im, FACE, 26, w_head)

    # ── the ball, the shade on the ground ────────────────────────────────────
    from cutlib import load as open_
    b = open_(APP / 'static/assets/sprites/sushiSymbols/flag_ball.png')
    h, w = b.shape[:2]

    class At:
        """a loose picture: `per` px per unit, its middle on the bone's own place"""
        def __init__(self, k, cx, cy, at):
            c = ORIG.skel(np.array(at, float))
            self.k, self.x0, self.y0 = k, cx - (c[0] + 280) * k, cy - (904 - c[1]) * k
        skel, draw = ORIG.__class__.skel, ORIG.__class__.draw
    sp = At(97 / 36, 65, 64.5, (150, 1530))
    mesh('ball', 'ball', b, sp, 200, lambda P, Q: Weights(ball=np.ones(len(P))))
    n = 200
    yy, xx = np.mgrid[0:60, 0:n].astype(np.float32)
    r = np.hypot((xx - n / 2) / (n / 2 - 4), (yy - 30) / 26)
    sh = np.zeros((60, n, 4), np.float32)
    sh[..., :3] = (10, 22, 16)
    sh[..., 3] = 255 * np.clip(1 - r, 0, 1) ** 1.1
    mesh('shadow', 'shadow', sh, At(.5, n / 2, 30, (520, 1520)), 100, lambda P, Q: Weights(shadow=np.ones(len(P))), scale=1 / 3)


    # ── the cup he putts to: a hole with a cream rim, the near rim again in front of the ball, a small pin ──
    def paint(w, h, k, draw):
        big = np.zeros((h * 4, w * 4, 4), np.uint8)
        draw(big, lambda *p: tuple(int(round(v * k * 4 * 16)) for v in p), k * 4)
        f = big.astype(np.float32)
        f[..., :3] *= f[..., 3:] / 255
        f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        f[..., :3] /= np.maximum(f[..., 3:], 1) / 255
        return f
    K = 3.0                                            # px per unit
    INK, CREAM, HOLE, RED = (6, 21, 15, 255), (250, 238, 205, 255), (22, 30, 26, 255), (226, 52, 34, 255)

    def ell(im, c, r, col, a0=0, a1=360, th=-1):
        cv2.ellipse(im, tuple(int(v * 16) for v in c), tuple(int(v * 16) for v in r), 0, a0, a1, col, th, cv2.LINE_AA, 4)

    def cup_(im, _, k):
        c = (50 * k, 20 * k)
        ell(im, c, (45 * k, 16 * k), INK)
        ell(im, c, (41 * k, 12.6 * k), CREAM)
        ell(im, (c[0], c[1] - .6 * k), (34 * k, 9 * k), INK)
        ell(im, (c[0], c[1] + 1.6 * k), (31.5 * k, 6.6 * k), HOLE)

    def lip_(im, _, k):
        c = (50 * k, 20 * k)
        ell(im, c, (45 * k, 16 * k), INK, 0, 180)
        ell(im, c, (41 * k, 12.6 * k), CREAM, 0, 180)
        hole = np.zeros(im.shape[:2], np.uint8)
        cv2.ellipse(hole, tuple(int(v * 16) for v in (c[0], c[1] - .6 * k)), tuple(int(v * 16) for v in (34 * k, 9 * k)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        im[..., 3] = np.minimum(im[..., 3], 255 - hole)
        im[:int(c[1])] = 0

    def pin_(im, _, k):
        q = lambda pts: np.round(np.array(pts, float) * k * 16).astype(np.int32)
        cv2.fillPoly(im, [q([(7, 4), (11.4, 4), (11.4, 92), (7, 92)])], INK, cv2.LINE_AA, 4)
        cv2.fillPoly(im, [q([(8.6, 6), (10, 6), (10, 91), (8.6, 91)])], CREAM, cv2.LINE_AA, 4)
        cv2.fillPoly(im, [q([(9, 2.5), (49, 16.5), (9, 33)])], INK, cv2.LINE_AA, 4)
        cv2.fillPoly(im, [q([(11.6, 7), (39.5, 16.6), (11.6, 28)])], RED, cv2.LINE_AA, 4)
        cv2.fillPoly(im, [q([(11.6, 19), (33.5, 19), (11.6, 28)])], (186, 36, 26, 255), cv2.LINE_AA, 4)
    # the picture's middle (50, 20) is the bone's place; the pin stands on its foot (9.2, 90)
    mesh('cup', 'cup', paint(300, 120, K, cup_), At(K, 150, 60, (13.7, 1541)), 60, lambda P, Q: Weights(cup=np.ones(len(P))))
    mesh('lip', 'lip', paint(300, 120, K, lip_), At(K, 150, 60, (13.7, 1541)), 60, lambda P, Q: Weights(cup=np.ones(len(P))))
    mesh('pin', 'pin', paint(160, 300, K, pin_), At(K, 9.2 * K, 90 * K, (33, 1539)), 60, lambda P, Q: Weights(pin=np.ones(len(P))))


def inside(np, Q, pts):
    """which cells of a grid of points lie in a polygon"""
    x, y = Q[..., 0], Q[..., 1]
    r = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if ay != by:
            r ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return r
