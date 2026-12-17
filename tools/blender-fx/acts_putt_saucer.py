# Putt Monkey + Saucer Monkey symbol acts (2026-11-22). Exec'd by render_acts.py, which supplies the helpers
# (art, opacity, brightness, track, window, smooth, P, Balls, Bolts, jag, toon, glow, shoot, find, SRC, PARTS).
#
# Stake: "Static symbols". Volt Monster's answer, on these two games' print-style art: every high symbol does ONE
# thing of its own with a physical consequence and a secondary reaction, as cards of the game's own painting in
# real 3D (it lifts off its paper card, which the game keeps drawing, and casts a shadow on it):
#
#   Putt   h1 windmill  wound back by a gust, the sails whirl two turns; a golf ball shoots out of the door,
#                       bounces twice and rolls off
#          h2 dinosaur  a ball drops in, CHOMP, the cheeks chew twice, and it spits the ball back out
#          h3 golf bag  the clubs leap out of the bag, hang, and clatter back in; the towel swings after
#          h4 lemonade  a toast: the glass tips, the lemon wheel spins on the rim, a splash leaps out and falls
#                       back, the drink sloshes, bubbles rise
#          w  golfer    tips his cap to the player, the pompom boings, his face turns toward you
#          s  flag      the flag cracks in the wind; a ball drops in, rattles round the rim and goes down
#   Saucer h1 ray gun   the coil charges, it kicks, three rings of light fly out of the emitter, smoke curls
#          h2 helmet    it hops, the aerial boings, its bulb blinks and radio rings go out
#          h3 foil hat  rings of signal come IN to its tip, the foil crackles, it spins round once
#          h4 soda      shaken, the fizz rises and erupts out of the straw, falling back
#          w  captain   winks, the aerial boings and blinks, his face turns toward you
#          s  saucer    the hatch lifts, the rim lights chase, a tractor beam comes down and goes back up
#
# Each has an IDLE act too (24 frames, 1 s): the same thing a size smaller, nothing leaves the tile.
# Frame 0 and the last frame are the still symbol (no shadow, at rest), so the hand-off to the sprite is exact.
import os

PS_INK = tuple(int(os.environ.get('ACT_INK', '1b2a22')[i:i + 2], 16) / 255 for i in (0, 2, 4))
PS_BALL = os.environ.get('ACT_BALL', '')
PS_BALL_FRAC = float(os.environ.get('ACT_BALL_FRAC', '0.75'))   # the ball's radius as a share of its png's half-width
IDLE_FRAMES = 24
R = math.radians


def ps_card(label, path, z=0.0, sub=0, tint=None, alpha=None):
    """art() as a plane, or as a `sub` x `sub` grid that can be deformed (o['rest'] keeps the rest vertices)."""
    o = art(label, path, z, False, alpha, tint)
    if sub:
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=sub, y_subdivisions=sub, size=2, location=(0, 0, z))
        g = bpy.context.object
        g.data.materials.append(o.data.materials[0])
        bpy.data.objects.remove(o, do_unlink=True)
        g.name = label; o = g
        o['rest'] = [c for v in o.data.vertices for c in v.co]
    return o


def ps_stage(name, file=None, sub=48):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 70; cam_data.sensor_width = 36
    cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, 0, VIEW / math.tan(math.atan(18 / 70)))
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun); sun.data.energy = 3
    sun.rotation_euler = (math.radians(35), math.radians(-25), 0)
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    tile = bpy.data.objects.new('tile', None); scene.collection.objects.link(tile)
    holder = bpy.data.objects.new('holder', None); scene.collection.objects.link(holder); holder.parent = tile
    src = file or find(SRC, name)
    shadow = art('shadow', src, 0.001, alpha=0.0, tint=(0, 0, 0)); shadow.parent = tile
    subject = ps_card('subject', src, 0.0, sub); subject.parent = holder
    return dict(tile=tile, holder=holder, shadow=shadow, subject=subject, src=src, rest=list(subject['rest']) if sub else None)


# the shared lift: out of the card toward the camera on the first beat (0.41 s), back, a smaller second beat
# (~1 s), home at 1.5 s — Sweet Loot's rhythm (slot-motion-recipes §1.2)
# 2026-11-22 second pass (user: the symbols' own motion bigger, less light): a higher lift, a bigger swell,
# every turn x1.4 (ROT_GAIN); the idle — now also played as every symbol's reaction when its reel stops — gets
# its own small hop (IDLE_DEP/IDLE_SCL) under its signature move
DEP = [(0, 0), (4, -0.04), (10, 0.48), (16, 0.14), (23, 0.3), (30, 0.05), (36, 0)]
SCL = [(0, 1), (4, 0.95), (10, 1.18), (16, 1.03), (23, 1.1), (30, 1.0), (36, 1)]
IDLE_DEP = [(0, 0), (3, -0.02), (8, 0.15), (13, 0.03), (17, 0.07), (21, 0.0), (24, 0)]
IDLE_SCL = [(0, 1), (3, 0.96), (8, 1.07), (13, 1.0), (17, 1.025), (21, 1.0), (24, 1)]
ROT_GAIN = 1.4


def ps_pop(S, f, depth=DEP, scale=SCL, tx=None, ty=None, rz=None, dx=None, dy=None, k=1.0):
    """the holder's lift and turn; the shadow stays on the card, spreading and darkening as it rises"""
    d = track(f, depth) * k
    s = 1 + (track(f, scale) - 1) * k
    G = ROT_GAIN
    ax = G * track(f, tx) if tx else 0.0; ay = G * track(f, ty) if ty else 0.0; az = G * track(f, rz) if rz else 0.0
    ox = G * track(f, dx) if dx else 0.0; oy = G * track(f, dy) if dy else 0.0
    S['holder'].location = (ox, oy, d); S['holder'].rotation_euler = (R(ax), R(ay), R(az)); S['holder'].scale = (s, s, 1)
    sh = S['shadow']; up = max(0.0, d + max(0.0, oy) * 0.6)
    sh.location = (ox + 0.1 * up, min(oy, 0) - 0.14 * up, 0.001); ss = s * (1 + 0.1 * up); sh.scale = (ss, ss, 1)
    sh.rotation_euler = (0, 0, R(az))
    opacity(sh, 0.3 * smooth(up / 0.25))
    return d


# ── weighted deformation of the subject grid (weights on the REST picture, 256 grid, y down) ──
def ell(cx, cy, rx, ry, soft=0.6):
    def w(x, y):
        e = math.hypot((x - cx) / rx, (y - cy) / ry)
        return 1 - smooth((e - 1) / soft)
    return w


def above(y0, soft, x0=-1e9, x1=1e9, xsoft=12):
    """1 above y0 (grid y smaller), fading over `soft`; limited to x0..x1"""
    def w(x, y):
        return (1 - smooth((y - y0) / soft)) * smooth((x - x0) / xsoft) * smooth((x1 - x) / xsoft)
    return w


def ps_deform(S, ops):
    """ops: (weight, pivot (gx, gy), degrees CCW, dx, dy (grid px, + down), sx, sy)"""
    sub = S['subject']; rest = S['rest']
    for i, v in enumerate(sub.data.vertices):
        x0, y0 = (rest[i * 3] + 1) * 128, (1 - rest[i * 3 + 1]) * 128
        x, y = x0, y0
        for (wf, piv, ang, dx, dy, sx, sy) in ops:
            k = wf(x0, y0)
            if k <= 1e-4: continue
            a = R(ang) * k
            ux, uy = (x - piv[0]) * (1 + (sx - 1) * k), (y - piv[1]) * (1 + (sy - 1) * k)
            x = piv[0] + ux * math.cos(a) + uy * math.sin(a) + dx * k
            y = piv[1] - ux * math.sin(a) + uy * math.cos(a) + dy * k
        v.co.x, v.co.y = x / 128 - 1, 1 - y / 128
    sub.data.update()


class InkBalls:
    """metaballs in the art's two painted tones with an ink rim (a darker, slightly larger copy behind)"""
    def __init__(self, parent, color, shade, z=0.0, spec=0.6, alpha=1.0, ink=True, pad=0.018):
        self.fill = Balls(parent, toon('fill', color, shade, spec, alpha), z)
        self.ink = Balls(parent, glow('ink', PS_INK, 1.0), z - 0.02) if ink else None
        # metaballs are spheres: the bigger ink one would bulge out in front of the fill, so it is pressed flat
        if self.ink: self.ink.o.scale = (1, 1, 0.06)
        self.pad = pad
    def set(self, balls):
        self.fill.set(balls)
        if self.ink: self.ink.set([(x, y, r + self.pad) for x, y, r in balls if r > 0.004])


def ball_card(parent, r_grid=14.0, z=0.05):
    """the game's own golf ball (flag_ball.png) as a card of radius r_grid on the 256 grid"""
    o = art('ball', PS_BALL, z); o.parent = parent
    k = (r_grid / 128) / PS_BALL_FRAC; o.scale = (k, k, 1)
    return o


def place(o, gxy, z=None, scale=None, rot=None):
    p = P(*gxy); o.location = (p[0], p[1], o.location.z if z is None else z)
    if scale is not None: base = o.get('k0') or o.scale.x; o['k0'] = base; o.scale = (base * scale, base * scale, 1)
    if rot is not None: o.rotation_euler = (0, 0, R(rot))


def bounce_path(f, f0, x0, y0, vx, vy, floor, g=0.0045, damp=0.5):
    """a ball thrown at frame f0 from (x0, y0) (grid px), velocity in px per frame, bouncing on `floor` (grid y, down)"""
    x, y, v = x0, y0, vy
    for _ in range(int(max(0, f - f0) * 8)):
        dt = 1 / 8; x += vx * dt; v += g * 256 * dt; y += v * dt
        if y > floor: y = floor - (y - floor) * damp; v = -abs(v) * damp
    return x, min(y, floor)


def rings(bolt, centre, radii, squash=1.0, n=28):
    """circles (or ellipses) as lines for a Bolts object, card space"""
    lines = []
    for r in radii:
        if r <= 0.001: continue
        lines.append([(centre[0] + r * math.cos(TAU * i / n) * squash, centre[1] + r * math.sin(TAU * i / n), 0) for i in range(n + 1)])
    bolt.set(lines, taper=False)


def arcs(bolt, centre, radii, a0, a1, n=14):
    lines = []
    for r in radii:
        if r <= 0.001: continue
        lines.append([(centre[0] + r * math.cos(a0 + (a1 - a0) * i / n), centre[1] + r * math.sin(a0 + (a1 - a0) * i / n), 0) for i in range(n + 1)])
    bolt.set(lines, taper=False)


def spring(f, f0, amp, hz=2.6, decay=0.16):
    """a struck spring: f frames after f0, at 24 fps"""
    if f < f0: return 0.0
    t = (f - f0) / 24
    return amp * math.exp(-decay * 24 * t / 4) * math.sin(TAU * hz * t)


def home(f, n, ramp=4):
    """1 until the last `ramp` frames, then eases to 0 at frame n-1: the act lands exactly on the still symbol"""
    return smooth((n - 1 - f) / ramp)


# ═════════════════════════ PUTT ═════════════════════════
def putt_h1(idle=False):
    """windmill: house + sails as their own cards (h1_house / h1_sails)"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h1', find(SRC, 'h1_house'), sub=24)
    hub = P(129, 104)
    pivot = bpy.data.objects.new('hub', None); scene.collection.objects.link(pivot); pivot.parent = S['holder']; pivot.location = (hub[0], hub[1], 0.01)
    sails = art('sails', find(SRC, 'h1_sails'), 0.0); sails.parent = pivot; sails.location = (-hub[0], -hub[1], 0)
    if not idle:
        ball = ball_card(S['holder'], 13, 0.06); opacity(ball, 0.0)
        dust = InkBalls(S['holder'], (0.93, 0.9, 0.82), (0.72, 0.68, 0.6), 0.04, 0.2)
    for f in range(n):
        if idle:
            # a breath of wind: the sails go round a quarter and stop (4-fold, so 90 deg is the drawing)
            pivot.rotation_euler = (0, 0, -R(track(f, [(0, 0), (4, -10), (15, 186), (20, 178), (24, 180)])))
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            shoot('h1_idle', f); continue
        ps_pop(S, f, rz=[(0, 0), (5, 2), (12, -3), (20, 1.5), (28, -1), (36, 0)], k=0.9)
        # wound back by the gust, whirled two turns, coasting home on a sail (720 deg is the drawing again)
        pivot.rotation_euler = (0, 0, -R(track(f, [(0, 0), (5, -20), (12, 200), (20, 480), (28, 670), (33, 724), (36, 720)])))
        ps_deform(S, [(lambda x, y: 1.0, (128, 222), 0, 0, 0, 1 + 0.05 * window(f, 9, 13, 1.5), 1 - 0.07 * window(f, 9, 13, 1.5))])
        # the ball shoots out of the door toward the player, bounces twice, and rolls off the tile
        if 8 <= f <= 27:
            x, y = bounce_path(f, 8, 128, 198, 7.5, -2.2, 224, 0.006, 0.45)
            u = smooth((f - 8) / 3)
            place(ball, (x, y), z=0.06 + 0.12 * u, scale=0.55 + 0.45 * u, rot=-(x - 128) * 2.2)
            opacity(ball, 1.0 if f < 26 else 0.0)
        else: opacity(ball, 0.0)
        puffs = []
        for t0, x0 in ((14, 176), (20, 214)):
            u = (f - t0) / 8
            if 0 < u < 1: puffs += [(P(x0 + dx * 12 * u, 224)[0], P(0, 224 - 10 * u)[1], 0.045 * math.sin(math.pi * u)) for dx in (-1, 1)]
        dust.set(puffs)
        shoot('h1', f)


def putt_h2(idle=False):
    """dinosaur: a ball drops in, chomp, chew, spit"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h2', sub=48)
    snout, jaw = ell(196, 86, 58, 40, 0.5), ell(198, 170, 48, 26, 0.6)
    cheek = ell(178, 132, 58, 50, 0.5)
    if not idle: ball = ball_card(S['holder'], 13, 0.05); opacity(ball, 0.0)
    for f in range(n):
        if idle:
            c = window(f, 4, 10, 2) + window(f, 11, 17, 2)   # two quick chomps
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            ps_deform(S, [(snout, (150, 112), -9 * c, 0, 5 * c, 1, 1), (jaw, (156, 150), 11 * c, 0, -5 * c, 1, 1)])
            shoot('h2_idle', f); continue
        ps_pop(S, f, tx=[(0, 0), (10, 4), (16, -2), (24, 3), (36, 0)], ty=[(0, 0), (10, -6), (16, 3), (24, -8), (30, 2), (36, 0)])
        # open wide for the ball (f9), snap shut (f13), chew twice, open wide to spit (f24), close
        op = track(f, [(0, 0), (4, -0.2), (9, 1), (12, 1), (13.5, -1), (16, -0.7), (18, -1), (20, -0.7), (22, -1), (24.5, 1.2), (27, 1), (31, -0.15), (35, 0), (36, 0)])
        cl = max(0, -op); wo = max(0, op)
        bulge = 0.1 * (window(f, 14, 17, 1.2) + window(f, 18, 21, 1.2) + 0.8 * window(f, 22, 24, 1))
        ps_deform(S, [
            (cheek, (178, 132), 0, 0, 0, 1 + bulge, 1 + bulge * 0.8),
            (snout, (150, 112), 9 * wo - 14 * cl, 0, -4 * wo + 9 * cl, 1, 1),
            (jaw, (156, 150), -10 * wo + 15 * cl, 0, 4 * wo - 9 * cl, 1, 1),
        ])
        # the ball: dropped in from above the tile into the mouth; gone while it chews; spat out at the player
        if 4 <= f <= 13:
            u = (f - 4) / 9
            place(ball, (238 - 50 * u, -30 + 175 * u * u), z=0.05, scale=1.0, rot=-200 * u); opacity(ball, 1.0 if f < 13 else 0.0)
        elif 24 <= f <= 35:
            x, y = bounce_path(f, 24, 196, 142, -4.2, -3.4, 226, 0.007, 0.45)
            place(ball, (x, y), z=0.05 + 0.25 * window(f, 24, 31, 3), scale=1.0 + 0.35 * window(f, 24, 31, 3), rot=150 * (f - 24) / 11)
            opacity(ball, 1.0 if f < 35 else 0.0)
        else: opacity(ball, 0.0)
        shoot('h2', f)


def putt_h3(idle=False):
    """golf bag: the clubs leap out and clatter back"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h3', sub=48)
    clubs = above(74, 14, 78, 170)
    heads = [ell(96, 40, 18, 16, 0.6), ell(126, 32, 18, 16, 0.6), ell(152, 42, 18, 16, 0.6)]
    towel = lambda x, y: ell(166, 124, 30, 52, 0.4)(x, y) * smooth((y - 84) / 30)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            lift = 13 * window(f, 3, 10, 1.5); rat = 2 * math.sin(f * 1.7) * window(f, 8, 16, 1.5)
            sw = 4 * math.sin(TAU * (f - 2) / 22) * window(f, 2, 22, 4)
            ps_deform(S, [(clubs, (124, 74), 0, 0, -lift, 1, 1), (heads[0], (96, 52), 3 * rat, 0, 0, 1, 1), (heads[2], (152, 54), -3 * rat, 0, 0, 1, 1),
                          (towel, (160, 86), sw, 0, 0, 1, 1)])
            shoot('h3_idle', f); continue
        ps_pop(S, f, rz=[(0, 0), (4, -4), (10, 6), (16, -3), (23, 3), (30, -1), (36, 0)])
        # out they go (f8-11), hang, drop back in (f17) and rattle; a smaller jump on the second beat
        lift = track(f, [(0, 0), (6, 3), (10, -40), (14, -35), (17, 3), (19, -4), (21, 0), (24, -16), (27, 1), (29, 0), (36, 0)])
        spread = track(f, [(0, 0), (7, 0), (11, 1), (14, 1), (17, 0), (36, 0)])
        rat = math.sin(f * 2.1) * (window(f, 16, 24, 2) + 0.6 * window(f, 26, 32, 2))
        sw = track(f, [(0, 0), (6, -6), (11, 12), (17, -10), (23, 7), (29, -3), (36, 0)])
        ps_deform(S, [
            (clubs, (124, 74), 0, 0, lift, 1, 1),
            (heads[0], (96, 56), 9 * spread + 5 * rat, 0, 0, 1, 1),
            (heads[1], (126, 50), -3 * spread - 4 * rat, 0, 0, 1, 1),
            (heads[2], (152, 56), -10 * spread + 5 * rat, 0, 0, 1, 1),
            (towel, (160, 86), sw, 0, 0, 1, 1),
        ])
        shoot('h3', f)


def putt_h4(idle=False):
    """lemonade: a toast"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h4', find(PARTS, 'h4_base'), sub=48)
    lc = P(90, 60)
    lpiv = bpy.data.objects.new('lemonpiv', None); scene.collection.objects.link(lpiv); lpiv.parent = S['holder']; lpiv.location = (lc[0], lc[1], 0.012)
    lemon = art('lemon', find(PARTS, 'h4_part_lemon'), 0.0); lemon.parent = lpiv; lemon.location = (-lc[0], -lc[1], 0)
    straw = lambda x, y: ell(176, 56, 20, 46, 0.5)(x, y) * smooth((96 - y) / 20)
    liquid = lambda x, y: (1 - smooth((y - 120) / 50)) * smooth((y - 88) / 8) * smooth((x - 78) / 10) * smooth((196 - x) / 10)
    bubbles = Balls(S['holder'], toon('bubble', (1.0, 0.98, 0.86), (0.98, 0.86, 0.45), 0.9, 0.7), 0.008)
    if not idle: splash = InkBalls(S['holder'], (1.0, 0.8, 0.16), (0.9, 0.55, 0.06), 0.03, 0.6, pad=0.014)
    rng = random.Random(4)
    seeds = [(rng.uniform(92, 178), rng.uniform(0, 1), rng.uniform(0.012, 0.022)) for _ in range(10)]
    for f in range(n):
        u = f / n
        rise = []
        for x, ph, r in seeds:
            q = (u * (2 if idle else 1.4) + ph) % 1
            rise.append((P(x + 4 * math.sin(q * 9 + x), 0)[0], P(0, 205 - 105 * q)[1], r * math.sin(math.pi * q) ** 0.5))
        bubbles.set(rise)
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, rz=[(0, 0), (4, 3), (9, -6), (14, 4), (19, -1.5), (24, 0)])
            lpiv.rotation_euler = (0, 0, R(track(f, [(0, 0), (5, -12), (15, 378), (19, 355), (24, 360)])))
            ps_deform(S, [(straw, (160, 96), 8 * math.sin(TAU * f / 12) * home(f, n), 0, 0, 1, 1)])
            shoot('h4_idle', f); continue
        ps_pop(S, f, rz=[(k, v) for k, v in [(0, 0), (4, 4), (9, -15), (12, 12), (17, -6), (23, 4), (29, -2), (36, 0)]])
        # the lemon wheel spins a full turn on the rim (a wheel spinning covers its own hole), hopping a little
        lpiv.rotation_euler = (0, 0, R(track(f, [(0, 0), (6, -10), (16, 300), (22, 372), (27, 356), (32, 361), (36, 360)])))
        lpiv.location = (lc[0], lc[1] + 0.02 * window(f, 8, 18, 3), 0.012)
        slosh = 5 * math.sin(TAU * (f - 9) / 12) * window(f, 9, 33, 4)
        ps_deform(S, [
            (straw, (160, 96), 9 * math.sin(TAU * (f - 8) / 9) * window(f, 7, 30, 3), 0, 0, 1, 1),
            (liquid, (136, 120), slosh, 0, 0, 1, 1),
        ])
        # the clink: a splash leaps out of the top and falls back in
        drops = []
        for k in range(9):
            t0 = 11 + 0.4 * k; tt = (f - t0) / 24
            if 0 < tt < 0.55:
                vx = (k - 4) * 0.55; vy = 1.9 + 0.3 * (k % 3)
                drops.append((P(136, 92)[0] + vx * tt, P(0, 92)[1] + vy * tt - 0.5 * 11 * tt * tt, 0.062 * (1 - tt / 0.55) ** 0.5))
        splash.set(drops)
        shoot('h4', f)


def putt_w(idle=False):
    """the golfer tips his cap"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('w', sub=48)
    cap = ell(122, 70, 60, 30, 0.35)
    pom = ell(120, 40, 24, 22, 0.5)
    face = ell(138, 140, 62, 58, 0.45)
    if not idle: ball = ball_card(S['holder'], 12, 0.08); opacity(ball, 0.0)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, ty=[(0, 0), (8, 5), (16, -3), (24, 0)])
            b = spring(f, 4, 16, 2.4, 0.45) * home(f, n)
            ps_deform(S, [(cap, (186, 104), 6 * window(f, 4, 14, 2), 0, -9 * window(f, 4, 14, 2), 1, 1), (pom, (120, 60), b, 0, -2.5 * abs(b) / 16, 1, 1)])
            shoot('w_idle', f); continue
        ps_pop(S, f, ty=[(0, 0), (6, -3), (12, 10), (20, 8), (26, -4), (32, 1), (36, 0)])
        # the cap lifts and tips from its brim (f6-12), held, settles (f20); the pompom whips after it
        lift = track(f, [(0, 0), (4, 2), (10, -24), (18, -22), (23, 2), (26, 0), (36, 0)])
        tipa = track(f, [(0, 0), (4, -2), (10, 18), (18, 16), (23, -3), (27, 0), (36, 0)])
        pomb = spring(f, 9, 22, 2.4, 0.35) + spring(f, 22, -12, 2.4, 0.4)
        turn = track(f, [(0, 0), (6, 0), (11, 10), (19, 9), (25, -3), (30, 0), (36, 0)])
        ps_deform(S, [
            (face, (138, 140), 0, turn, 0, 1, 1),
            (cap, (186, 104), tipa, 0, lift, 1, 1),
            (pom, (120, 60), pomb, 0, 0, 1, 1),
        ])
        # the gag: a golf ball was under the cap — it pops out as the cap lifts, bounces on the card and rolls off
        if 9 <= f <= 30:
            x, y = bounce_path(f, 9, 116, 78, 3.4, -4.6, 236, 0.0055, 0.42)
            u = smooth((f - 9) / 2)
            place(ball, (x, y), z=0.08, scale=0.6 + 0.4 * u, rot=-(x - 116) * 3)
            opacity(ball, 1.0 if f < 30 else 0.0)
        else: opacity(ball, 0.0)
        shoot('w', f)


def putt_s(idle=False):
    """the golden flag: wind, and a ball in the cup"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('s', sub=48)
    flag = lambda x, y: smooth((x - 108) / 8) * (1 - smooth((y - 118) / 14)) * smooth((y - 34) / 8) * smooth((222 - x) / 8)
    pin = lambda x, y: smooth((190 - y) / 40) * ell(105, 110, 16, 90, 0.3)(x, y)
    if not idle: ball = ball_card(S['holder'], 11, 0.05); opacity(ball, 0.0)
    for f in range(n):
        amp = (4.0 if idle else 7.5) * (home(f, n, 5))
        speed = 0.55 if idle else 0.9
        # the wave runs out from the pole to the point, growing toward the free end (displacement only, no fold)
        ops = []
        sub = S['subject']; rest = S['rest']
        for i, v in enumerate(sub.data.vertices):
            x0, y0 = (rest[i * 3] + 1) * 128, (1 - rest[i * 3 + 1]) * 128
            w = flag(x0, y0); g = max(0.0, (x0 - 108) / 106)
            dy = amp * w * g ** 1.2 * math.sin(0.075 * (x0 - 108) - speed * f)
            dx = -2.5 * w * g * (0.5 + 0.5 * math.sin(0.075 * (x0 - 108) - speed * f + 1.2)) * (amp / 6.5)
            v.co.x, v.co.y = (x0 + dx) / 128 - 1, 1 - (y0 + dy) / 128
        sub.data.update()
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            shoot('s_idle', f); continue
        ps_pop(S, f, depth=[(0, 0), (4, -0.03), (10, 0.22), (16, 0.08), (23, 0.16), (30, 0.03), (36, 0)])
        # the pin shudders as the ball hits the rim (f11) and as it drops (f24)
        sh = spring(f, 11, 3.5, 4, 0.6) + spring(f, 24, 2.5, 4, 0.6)
        if abs(sh) > 0.01:
            for i, v in enumerate(sub.data.vertices):
                x0, y0 = (rest[i * 3] + 1) * 128, (1 - rest[i * 3 + 1]) * 128
                w = max(pin(x0, y0), flag(x0, y0) * 0.9) * max(0.0, (190 - y0) / 150)
                v.co.x += sh * w / 128
            sub.data.update()
        # the ball: dropped from above the tile onto the rim (f11), round the lip, and down (f24)
        if 3 <= f <= 11:
            u = (f - 3) / 8
            place(ball, (160, -20 + 196 * u * u), z=0.05, rot=-60 * u); opacity(ball, 1.0)
        elif 11 < f <= 24:
            a = (f - 11) / 13 * 1.6 * math.pi
            r = 1 - 0.65 * smooth((f - 11) / 13)
            place(ball, (122 + 40 * r * math.cos(a), 183 - 6 * abs(math.sin(TAU * (f - 11) / 8)) * (1 - (f - 11) / 13) + 14 * r * math.sin(a) * 0.6), z=0.05, rot=-60 - 400 * (f - 11) / 13)
            opacity(ball, 1.0)
        elif 24 < f <= 26:
            place(ball, (122, 186 + 4 * (f - 24)), scale=1 - 0.35 * (f - 24)); opacity(ball, 1 - 0.5 * (f - 24))
        else: opacity(ball, 0.0)
        shoot('s', f)


# ═════════════════════════ SAUCER ═════════════════════════
MECH = (0.49, 0.94, 0.35)
RAYG = (0.6, 1.0, 0.75)


def sau_h1(idle=False):
    """ray gun: charge, kick, rings"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h1', sub=48)
    coil = ell(66, 86, 58, 40, 0.5)
    muzzle = P(28, 68)
    beam = Bolts(S['holder'], MECH, 0.04, 0.022)
    if not idle: smoke = InkBalls(S['holder'], (0.82, 0.84, 0.86), (0.55, 0.58, 0.64), 0.03, 0.15)
    for f in range(n):
        if idle:
            c = window(f, 3, 11, 2)
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, dx=[(0, 0), (10, 0), (11.5, 0.04), (16, 0), (24, 0)])
            ps_deform(S, [(coil, (118, 96), 0, 0, 0, 1 - 0.13 * c, 1 + 0.05 * c)])
            r = (f - 11) / 10
            rings(beam, (muzzle[0] - 0.05 - 0.3 * max(0, r), muzzle[1]), [0.07 + 0.16 * r] if 0 < r < 1 else [], 0.45)
            shoot('h1_idle', f); continue
        # charge (coil squeezes, f3-9), FIRE (f10): it kicks right, three rings fly out left; a smaller second shot
        ch = window(f, 2, 10, 2) * (1 - smooth((f - 9.5) / 1)) + 0.6 * window(f, 21, 26, 1.5) * (1 - smooth((f - 25.5) / 1))
        ps_deform(S, [(coil, (118, 96), 0, 0, 0, 1 - 0.14 * ch, 1 + 0.06 * ch)])
        ps_pop(S, f, dx=[(0, 0), (9.5, -0.01), (11, 0.09), (16, 0.01), (25.5, 0), (27, 0.05), (31, 0), (36, 0)],
               rz=[(0, 0), (9.5, 0), (11, -6), (16, 1), (25.5, 0), (27, -3), (31, 0), (36, 0)])
        rs = []
        for t0, scale in ((10, 1.0), (11.5, 0.85), (13, 0.7), (26, 0.7), (27.5, 0.55)):
            u = (f - t0) / 9
            if 0 <= u < 1: rs.append((muzzle[0] - 0.05 - 1.35 * u, (0.1 + 0.26 * u) * scale))
        lines = []
        for cx, r in rs:
            lines.append([(cx + r * 0.45 * math.cos(TAU * i / 28), muzzle[1] + r * math.sin(TAU * i / 28), 0) for i in range(29)])
        beam.set(lines, taper=False)
        puffs = []
        for k in range(4):
            u = (f - 14 - 1.5 * k) / 16
            if 0 < u < 1: puffs.append((muzzle[0] - 0.05 + 0.05 * math.sin(u * 5 + k), muzzle[1] + 0.05 + 0.45 * u, 0.06 * math.sin(math.pi * u) ** 0.7))
        smoke.set(puffs)
        shoot('h1', f)


def sau_h2(idle=False):
    """space helmet: aerial boing, bulb, radio"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h2', sub=48)
    aer = lambda x, y: ell(206, 50, 26, 34, 0.5)(x, y) * smooth((84 - y) / 10)
    radio = Bolts(S['holder'], (1.0, 0.45, 0.4), 0.04, 0.017)
    tipb = P(212, 36)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            b = spring(f, 4, 16, 2.6, 0.4) * home(f, n)
            ps_deform(S, [(aer, (190, 80), b, 0, 0, 1, 1)])
            u = (f - 6) / 12
            arcs(radio, tipb, [0.06 + 0.12 * u] if 0 < u < 1 else [], 0.2, 1.6)
            shoot('h2_idle', f); continue
        ps_pop(S, f, ty=[(0, 0), (10, 8), (16, -4), (23, 6), (30, -2), (36, 0)])
        b = spring(f, 9, 20, 2.6, 0.3) + spring(f, 23, -12, 2.6, 0.35)
        ps_deform(S, [(aer, (190, 80), b, 0, -3 * window(f, 8, 12, 1.5), 1, 1 + 0.1 * window(f, 8, 12, 1.5))])
        # radio rings out of the bulb on both beats, each growing and leaving
        rr = []
        for t0 in (11, 14, 17, 25, 28):
            u = (f - t0) / 10
            if 0 < u < 1: rr.append(0.06 + 0.3 * u)
        arcs(radio, (tipb[0], tipb[1]), rr, 0.1, 1.7)
        shoot('h2', f)


def sau_h3(idle=False):
    """foil hat: signal in, crackle, one spin"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h3', sub=48)
    tip = lambda x, y: ell(130, 52, 24, 40, 0.5)(x, y) * smooth((100 - y) / 16)
    signal = Bolts(S['holder'], MECH, 0.04, 0.017)
    top = P(128, 36)
    # thickness for the spin: copies behind, darker toward the back
    edge = []
    if not idle:
        for k in range(1, 6):
            o = art(f'edge{k}', S['src'], -0.01 * k, tint=(0.25 + 0.03 * k, 0.27 + 0.03 * k, 0.33 + 0.03 * k)); o.parent = S['holder']; opacity(o, 0.0); edge.append(o)
    rest = S['rest']; sub = S['subject']; rng = random.Random(8)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            w = spring(f, 4, 15, 2.8, 0.4) * home(f, n)
            ps_deform(S, [(tip, (132, 100), w, 0, 0, 1, 1)])
            u = 1 - (f - 4) / 12
            arcs(signal, top, [0.05 + 0.3 * u] if 0 < u < 1 else [], 1.0, 2.15)
            shoot('h3_idle', f); continue
        # rings come IN to the tip (f2-10)
        rr = []
        for t0 in (1, 3.5, 6):
            u = 1 - (f - t0) / 7
            if 0 < u < 1: rr.append(0.06 + 0.5 * u)
        arcs(signal, top, rr, 0.9, 2.25)
        crack = window(f, 6, 13, 1.5)
        wob = spring(f, 9, 14, 2.8, 0.3)
        ps_deform(S, [(tip, (132, 100), wob, 0, 0, 1, 1)])
        if crack > 0.01:
            for i, v in enumerate(sub.data.vertices):
                v.co.x += crack * rng.uniform(-1.6, 1.6) / 128; v.co.y += crack * rng.uniform(-1.6, 1.6) / 128
            sub.data.update()
        spin = track(f, [(0, 0), (12, 0), (14, -10), (22, 370), (25, 356), (28, 361), (32, 360), (36, 360)])
        ps_pop(S, f, depth=[(0, 0), (4, -0.02), (10, 0.15), (14, 0.25), (22, 0.32), (28, 0.06), (36, 0)],
               scale=[(0, 1), (12, 1.03), (20, 1.1), (28, 1.0), (36, 1)])
        S['holder'].rotation_euler = (0, R(spin), 0)
        c = math.cos(R(spin)); away = -1 if c >= 0 else 1
        S['shadow'].scale = (S['shadow'].scale.x * max(0.1, abs(c)), S['shadow'].scale.y, 1)   # the shadow turns edge-on with it
        for k, o in enumerate(edge, 1):
            o.location.z = away * 0.01 * k
            opacity(o, 1.0 if abs(c) < 0.45 else 0.0)
        shoot('h3', f)


def sau_h4(idle=False):
    """moon soda: shake, fizz, eruption"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h4', sub=48)
    straw = lambda x, y: ell(152, 48, 18, 36, 0.5)(x, y) * smooth((86 - y) / 12)
    bubbles = Balls(S['holder'], toon('fizz', (0.88, 1.0, 0.9), (0.5, 0.86, 0.6), 0.9, 0.75), 0.008)
    if not idle: spray = InkBalls(S['holder'], (0.45, 0.88, 0.42), (0.18, 0.55, 0.26), 0.03, 0.85)
    rng = random.Random(6)
    seeds = [(rng.uniform(116, 144), rng.uniform(0, 1), rng.uniform(0.01, 0.018)) for _ in range(9)]
    top = P(166, 24)
    for f in range(n):
        u = f / n
        fizz = 1.0 if idle else 1 + 2.5 * window(f, 3, 14, 2)
        rise = []
        for x, ph, r in seeds:
            q = (u * 1.6 * fizz + ph) % 1
            rise.append((P(x + 3 * math.sin(q * 9 + x), 0)[0], P(0, 215 - 135 * q)[1], r * math.sin(math.pi * q) ** 0.5 * (0.8 + 0.4 * (fizz > 1))))
        bubbles.set(rise)
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, rz=[(0, 0), (3, -3), (6, 3), (9, -2.5), (12, 2), (15, -1), (24, 0)])
            ps_deform(S, [(straw, (138, 86), 8 * math.sin(TAU * f / 10) * home(f, n), 0, 0, 1, 1)])
            shoot('h4_idle', f); continue
        shake = 0.03 * window(f, 3, 11, 1) * (1 if f % 2 else -1) * min(1, (f - 2) / 6)
        ps_pop(S, f, dx=[(k, 0) for k in (0, 36)], rz=[(0, 0), (12, 0), (14, -5), (20, 3), (26, -1), (36, 0)])
        S['holder'].location.x += shake
        ps_deform(S, [(straw, (138, 86), 10 * math.sin(TAU * (f - 11) / 7) * window(f, 11, 30, 3), 0, 0, 1, 1)])
        drops = []
        for k in range(14):
            t0 = 12 + 0.45 * k; tt = (f - t0) / 24
            if 0 < tt < 0.6:
                vx = 0.35 + 0.06 * (k % 5) - (0.5 if k % 4 == 0 else 0); vy = 2.2 + 0.25 * (k % 3)
                drops.append((top[0] + vx * tt, top[1] + vy * tt - 0.5 * 10 * tt * tt, 0.045 * (1 - tt / 0.6) ** 0.5))
        for k in range(5):
            t0 = 26 + 0.6 * k; tt = (f - t0) / 24
            if 0 < tt < 0.4: drops.append((top[0] + 0.2 * tt, top[1] + 1.4 * tt - 5 * tt * tt, 0.03 * (1 - tt / 0.4)))
        spray.set(drops)
        shoot('h4', f)


def sau_w(idle=False):
    """the captain winks"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('w', sub=56)
    aer = lambda x, y: ell(164, 42, 16, 26, 0.5)(x, y) * smooth((70 - y) / 8)
    face = ell(150, 140, 58, 56, 0.45)
    eyeL, eyeR = ell(130, 124, 15, 11, 0.5), ell(166, 121, 15, 11, 0.5)
    bulb = Bolts(S['holder'], (1.0, 0.4, 0.35), 0.04, 0.016); ball = P(165, 30)
    for f in range(n):
        if idle:
            bl = window(f, 9, 12, 0.8)   # a blink, both eyes
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            b = spring(f, 4, 15, 2.6, 0.4) * home(f, n)
            ps_deform(S, [(aer, (162, 66), b, 0, 0, 1, 1), (eyeL, (130, 126), 0, 0, 0, 1, 1 - 0.8 * bl), (eyeR, (166, 123), 0, 0, 0, 1, 1 - 0.8 * bl)])
            bulb.set([])
            shoot('w_idle', f); continue
        ps_pop(S, f, ty=[(0, 0), (6, -3), (12, 9), (20, 7), (26, -3), (32, 1), (36, 0)])
        wink = window(f, 9, 18, 1.2)
        turn = track(f, [(0, 0), (6, 0), (11, 7), (19, 6), (25, -2), (30, 0), (36, 0)])
        b = spring(f, 8, 18, 2.6, 0.3) + spring(f, 24, -10, 2.6, 0.4)
        ps_deform(S, [(face, (150, 140), 0, turn, 0, 1, 1), (eyeL, (130 + turn, 126), 0, 0, 0, 1, 1 - 0.85 * wink), (aer, (162, 66), b, 0, 0, 1, 1)])
        rr = []
        for t0 in (10, 13, 25):
            u = (f - t0) / 9
            if 0 < u < 1: rr.append(0.04 + 0.22 * u)
        arcs(bulb, ball, rr, 0.2, 2.9)
        shoot('w', f)


def sau_s(idle=False):
    """golden saucer: hatch, chase lights, tractor beam"""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('s', sub=48)
    dome = lambda x, y: ell(130, 84, 42, 32, 0.4)(x, y) * smooth((106 - y) / 6)
    lamps = [P(x, 143, 0.01) for x in (62, 96, 130, 164, 198)]
    lights = []
    for i, p in enumerate(lamps):
        bpy.ops.mesh.primitive_circle_add(vertices=20, radius=0.035, fill_type='NGON', location=p); o = bpy.context.object
        o.data.materials.append(glow(f'lamp{i}', (1.0, 0.9, 0.45), 2.2, 1.0)); o.parent = S['holder']; lights.append(o)
    if not idle:
        cones = []
        for (r1, r2, a) in ((0.62, 0.14, 0.16), (0.36, 0.07, 0.26)):
            bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=1.1, location=(0, 0, 0)); c = bpy.context.object
            c.data.materials.append(glow('beam', MECH, 1.5, a)); c.parent = S['holder']; cones.append(c)
    for f in range(n):
        if idle:
            for i, o in enumerate(lights): o.hide_render = not (abs(f - 4 - 3 * i) < 2)
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, dy=[(0, 0), (8, 0.04), (16, -0.012), (24, 0)], rz=[(0, 0), (6, 3), (14, -3), (20, 1), (24, 0)])
            shoot('s_idle', f); continue
        ps_pop(S, f, dy=[(0, 0), (4, -0.02), (10, 0.1), (16, 0.06), (24, 0.08), (30, 0.01), (36, 0)],
               tx=[(0, 0), (10, -8), (18, 6), (26, -4), (36, 0)], rz=[(0, 0), (8, 3), (16, -4), (24, 2), (32, 0), (36, 0)])
        h = window(f, 7, 18, 2)
        ps_deform(S, [(dome, (130, 106), -4 * h, 0, -10 * h, 1, 1)])
        for i, o in enumerate(lights): o.hide_render = not (6 <= f <= 32 and (f // 2 + i) % 5 < 2)
        b = window(f, 12, 28, 3)
        top = P(130, 150); length = 1.15 * b
        for cone in cones:
            cone.hide_render = b < 0.02
            cone.scale = (0.4 + 0.6 * b, 0.4 + 0.6 * b, max(0.01, b))
            cone.location = (top[0], top[1] - 0.55 * max(0.01, b), -0.02)
            cone.rotation_euler = (R(-90), 0, 0)
        shoot('s', f)


PUTT_ACTS = {'h1': putt_h1, 'h2': putt_h2, 'h3': putt_h3, 'h4': putt_h4, 'w': putt_w, 's': putt_s}
PUTT_IDLE = {k: (lambda fn=fn: fn(True)) for k, fn in PUTT_ACTS.items()}
SAUCER_ACTS = {'h1': sau_h1, 'h2': sau_h2, 'h3': sau_h3, 'h4': sau_h4, 'w': sau_w, 's': sau_s}
SAUCER_IDLE = {k: (lambda fn=fn: fn(True)) for k, fn in SAUCER_ACTS.items()}
