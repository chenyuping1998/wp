"""Fang Frenzy symbol acts. Executed inside render_acts.py (shares its helpers). The parts are the game's own
fangActingV2 / fangSymbols layers, all on the same 256 px canvas as the symbol; pivots are the ones the game's
mesh acting already uses. PARTS here is the folder of the extra cut-outs (bat parts, goblet parts...)."""
import math, random
import bpy

BLOOD, BLOOD_SHADE = (0.86, 0.1, 0.18), (0.46, 0.02, 0.1)
STINK, STINK_SHADE = (0.78, 0.92, 0.42), (0.46, 0.62, 0.22)


def card(label, file, parent, z=0.0, pivot=None, grid=False):
    """A part on the symbol canvas, rotating about `pivot` (canvas px)."""
    o = art(label, find(PARTS, file) or find(SRC, file), 0.0, grid)
    if pivot:
        hinge = bpy.data.objects.new(label + '_pivot', None); bpy.context.scene.collection.objects.link(hinge)
        hinge.parent = parent; px, py, _ = P(*pivot); hinge.location = (px, py, z)
        o.parent = hinge; o.location = (-px, -py, 0); return o, hinge
    o.parent = parent; o.location.z = z
    return o, o


def bat(parent, z, size=1.0):
    """The game's bat (bat_body + two wings) as a rig: returns (root, wingL hinge, wingR hinge, body)."""
    root = bpy.data.objects.new('bat', None); bpy.context.scene.collection.objects.link(root); root.parent = parent; root.location.z = z
    root.scale = (size, size, 1)
    wl, hl = card('wingL', 'bat_wing_l', root, -0.01, (103, 146))
    wr, hr = card('wingR', 'bat_wing_r', root, -0.01, (153, 146))
    body, _ = card('body', 'bat_body', root, 0.0)
    return root, hl, hr, body


def show(root, visible):
    """Hiding an empty does not hide what hangs from it: set the whole branch."""
    root.hide_render = not visible
    for c in root.children_recursive: c.hide_render = not visible


def flap(hl, hr, f, speed=1.0, amp=38):
    a = math.radians(amp * math.sin(f * 1.3 * speed))
    hl.rotation_euler = (0, 0, -a); hr.rotation_euler = (0, 0, a)


def blood_drops(balls, f, start, origin, n=6, seed=1, up=1.1):
    rng = random.Random(seed); out = []
    for k in range(n):
        u = (f - start - k * 0.6) / 16
        if 0 < u < 1:
            vx = rng.uniform(-0.6, 0.6); vy = up * rng.uniform(0.8, 1.2)
            out.append((origin[0] + vx * u, origin[1] + vy * u - 2.4 * u * u, rng.uniform(0.04, 0.07) * (1 - u * 0.5)))
    balls.set(out)


def fang_low(name):
    """Shared by every low symbol: a bat swoops in from the side, snatches the letter up into a full turn, and drops
    it back with a bounce as it flaps away."""
    S = stage(name, f'{name}_letter')
    for k in range(1, 6):
        o = art(f'edge{k}', find(SRC, f'{name}_letter'), -0.012 * k, tint=(0.1 + 0.02 * k, 0.07 + 0.015 * k, 0.12 + 0.02 * k)); o.parent = S['holder']
    root, hl, hr, body = bat(S['tile'], 0.5, 0.55)
    R = math.radians
    for f in range(FRAMES):
        depth = track(f, [(0, 0.1), (6, 0.08), (12, 0.62), (18, 0.1), (21, 0.06), (26, 0.22), (31, 0.1), (36, 0.1)])
        spin = track(f, [(0, 0), (8, 0), (12, 190), (18, 360), (36, 360)])
        sx = track(f, [(0, 1), (6, 1.08), (9, 0.94), (18, 1.0), (20, 1.13), (23, 0.96), (26, 1.0), (31, 1.02), (36, 1)])
        sy = track(f, [(0, 1), (6, 0.9), (9, 1.08), (18, 1.0), (20, 0.87), (23, 1.05), (26, 1.0), (31, 0.99), (36, 1)])
        tip = track(f, [(0, 0), (7, 3), (12, -6), (18, 5), (23, -2), (29, 1), (36, 0)])
        S['tile'].rotation_euler = (R(tip) * 0.5, R(tip) * 0.3, 0)
        S['holder'].location = (0, track(f, [(0, 0), (8, 0), (12, 0.22), (18, 0), (36, 0)]), depth)
        S['holder'].rotation_euler = (0, R(spin), R(tip) * 0.4); S['holder'].scale = (sx, sy, 1)
        # the bat: in from the left, over the letter as it is lifted, and out to the top right
        bx = track(f, [(0, -1.9), (8, -0.3), (12, 0.0), (16, 0.5), (24, 1.9), (36, 1.9)])
        by = track(f, [(0, 0.2), (8, 0.55), (12, 0.75), (16, 0.85), (24, 1.5), (36, 1.5)])
        root.location = (bx, by, 0.5); root.rotation_euler = (0, 0, math.radians(track(f, [(0, -12), (12, 4), (24, 18), (36, 18)])))
        flap(hl, hr, f, 1.2); show(root, 1 <= f <= 24)
        shoot(name, f)


def fang_h1():
    """The coffin: it rattles, the lid swings open on its hinge, a bat bursts out and flies off, the lid slams."""
    S = stage('h1', 'coffin_body')
    lid, hinge = card('lid', 'coffin_lid', S['holder'], 0.04, (50, 128))
    root, hl, hr, body = bat(S['holder'], 0.02, 0.7)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.3, 0.45)
        S['holder'].location.x += 0.02 * window(f, 2, 9, 1) * (1 if f % 2 else -1)
        a = track(f, [(0, 0), (8, 0), (9, -4), (13, 68), (22, 62), (26, 0), (28, 5), (30, 0), (36, 0)])
        hinge.rotation_euler = (0, math.radians(-a), 0)
        u = smooth((f - 11) / 11)
        root.location = (0.1 + 1.4 * u, -0.1 + 1.6 * u + 0.15 * math.sin(u * 6), 0.02 + 0.5 * u)
        s_ = 0.5 + 0.5 * smooth((f - 11) / 4); root.scale = (s_ * 0.7, s_ * 0.7, 1)
        flap(hl, hr, f, 1.4); show(root, 11 <= f <= 23)
        shoot('h1', f)


def fang_h2():
    """The goblet: a slurp through the straw (the level drops and comes back), the cocktail umbrella spins, the
    drink sloshes and a few drops of blood splash over the rim."""
    S = stage('h2', 'goblet_body')
    liquid, lh = card('liquid', 'goblet_liquid', S['holder'], 0.01, (128, 86))
    straw, sh = card('straw', 'goblet_straw', S['holder'], 0.02, (79, 84))
    umb, uh = card('umbrella', 'goblet_umbrella', S['holder'], 0.03, (163, 87))
    drops = Balls(S['holder'], toon('blood', BLOOD, BLOOD_SHADE, 0.8), 0.05, 0.6)
    for f in range(FRAMES):
        base_move(S, f, -1, 0.35, 0.5)
        slosh = math.radians(9 * math.sin(f * 0.7) * window(f, 2, 32, 3))
        lh.rotation_euler = (0, 0, slosh)
        lh.location.y = P(0, 86)[1] - 0.06 * window(f, 5, 15, 3)            # the slurp
        sh.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (5, -8), (10, 6), (15, -4), (20, 0), (36, 0)])))
        uh.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (14, 0), (20, 200), (27, 330), (32, 360), (36, 360)])))
        blood_drops(drops, f, 15, P(128, 80), 6, 3)
        shoot('h2', f)


def fang_h3():
    """The garlic: it grins, its cloves pop out to the sides and snap back, the sprout whips, and stink rises."""
    S = stage('h3', 'garlic_body', grid=False)
    grin, _ = card('grin', 'garlic_grin', S['holder'], 0.02)
    cl, chl = card('cloveL', 'garlic_clove_l', S['holder'], -0.01, (104, 228))
    cr, chr_ = card('cloveR', 'garlic_clove_r', S['holder'], -0.01, (152, 228))
    sp, sph = card('sprout', 'garlic_sprout', S['holder'], 0.01, (124, 92))
    stink = Balls(S['holder'], toon('stink', STINK, STINK_SHADE, 0.2, 0.75), 0.06, 0.6)
    rng = random.Random(9)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.4, 0.5)
        opacity(grin, smooth((f - 3) / 3) * (1 - smooth((f - 30) / 3)))
        pop = track(f, [(0, 0), (8, 0), (11, 26), (14, 18), (17, 22), (22, 0), (36, 0)])
        chl.rotation_euler = (0, 0, math.radians(pop)); chr_.rotation_euler = (0, 0, math.radians(-pop))
        sph.rotation_euler = (0, 0, math.radians(14 * math.sin(f * 0.9) * window(f, 3, 31, 3)))
        out = []
        for k in range(5):
            u = (f - 10 - k * 3) / 16
            if 0 < u < 1: out.append((P(80 + k * 24, 0)[0] + 0.08 * math.sin(u * 6 + k), P(0, 70)[1] + 0.8 * u, 0.09 * math.sin(math.pi * u) ** 0.6))
        stink.set(out)
        shoot('h3', f)


def fang_h4():
    """The bat: it beats its wings hard, rises, does a loop-the-loop flip and lands with a blink."""
    S = stage('h4', 'bat_body')
    S['subject'].hide_render = True
    root, hl, hr, body = bat(S['holder'], 0.0, 1.0)
    blink, _ = card('blink', 'bat_blink', root, 0.005)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.3, 0.4)
        flap(hl, hr, f, 1.6, 45 * window(f, 2, 32, 3) + 6)
        root.location.y = track(f, [(0, 0), (6, 0.12), (12, 0.35), (20, 0.25), (26, 0.0), (36, 0)])
        root.rotation_euler = (math.radians(track(f, [(0, 0), (12, 0), (20, 360), (36, 360)])), 0, 0)
        opacity(blink, 1.0 if f in (28, 29) else 0.0)
        shoot('h4', f)


def fang_w():
    """The Count: he throws his head back laughing and a flock of bats bursts out from behind him."""
    S = stage('w', 'w', grid=False)
    laugh, _ = card('laugh', 'w_laugh', S['holder'], 0.01)
    flock = [bat(S['tile'], 0.3 + 0.03 * k, 0.4 + 0.08 * (k % 3)) for k in range(6)]
    rng = random.Random(4); paths = [(rng.uniform(-1, 1), rng.uniform(0.6, 1.3), rng.uniform(0, 4)) for _ in flock]
    for f in range(FRAMES):
        base_move(S, f, 1, 0.3, 0.45)
        opacity(laugh, smooth((f - 3) / 2) * (1 - smooth((f - 30) / 3)))
        S['holder'].rotation_euler.z += math.radians(2 * math.sin(f * 1.1) * window(f, 4, 30, 2))
        for (root, hl, hr, body), (dx, dy, ph) in zip(flock, paths):
            u = smooth((f - 8 - ph) / 16)
            root.location = (dx * 1.6 * u, -0.2 + dy * 1.6 * u + 0.1 * math.sin(u * 8 + ph), 0.3)
            show(root, 0.01 < u < 0.99)
            flap(hl, hr, f + ph * 3, 1.5)
        shoot('w', f)


def fang_s():
    """The moon: its bat wings beat, it rises and turns, and its smile widens with a soft halo."""
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    for f in range(FRAMES):
        base_move(S, f, -1, 0.4, 0.5)
        beat = math.sin(f * 1.2) * window(f, 2, 32, 3)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]
            wing = max(0.0, (abs(x) - 0.42) / 0.58)                # the wings are the outer parts of the picture
            v.co.y = y + 0.28 * beat * wing ** 1.3
            v.co.x = x * (1 - 0.06 * abs(beat) * wing)
        sub.data.update()
        S['holder'].location.y += track(f, [(0, 0), (6, 0.08), (14, 0.2), (24, 0.12), (32, 0), (36, 0)])
        shoot('s', f)


FANG_ACTS = {'h1': fang_h1, 'h2': fang_h2, 'h3': fang_h3, 'h4': fang_h4, 'w': fang_w, 's': fang_s,
             **{n: (lambda n=n: fang_low(n)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}
