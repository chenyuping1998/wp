"""Win-line STYLES, v2: each style has its own motion language (render_line_styles.py v1 gave every style the same
drift-along-x beam and the same radial burst, so they all felt like one particle in different costumes).

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_line_styles_v2.py -- <out dir> [style ...]

Three sequences per style (transparent film):
  beam  16 frames 512x128, tiles in x, loops     the line itself while it is shown
  head  12 frames 128x128, loops                 the front of the line while it grows (fuse spark, brush tip...)
  node  24 frames 192x192, once (0.8 s at 30)    on a winning cell: anticipation -> action -> follow-through -> settle
Animation rules used throughout: anticipation before the hit, overshoot and settle, gravity and drag on anything
thrown, staggered starts, secondary motion that lags the primary, and nothing moving at one constant speed.
Materials and mesh helpers are v1's (exec'd). pack_line_styles.py --v2 packs them.
"""
import bpy, math, os, sys, random

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1]))
_src = open(os.path.join(HERE, 'render_line_styles.py'), encoding='utf-8').read()
exec(_src[:_src.index('STYLES = dict(')], globals())          # helpers (and v1's styles, unused)
NB, NH, NN = 16, 12, 24
G = 3.2                                                       # gravity, units / (node duration)^2 scaled below


def shoot2(cd, name, kind, f):
    w, h, ortho = {'beam': (512, 128, 4.0), 'head': (128, 128, 1.0), 'node': (192, 192, 2.0)}[kind]
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    cd.ortho_scale = ortho; scene.render.filepath = os.path.join(OUT, f'{name}_{kind}_{f:02d}.png'); bpy.ops.render.render(write_still=True)


def wipe():
    for o in list(bpy.data.objects):
        if o.type not in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o, do_unlink=True)
    for d in (bpy.data.meshes, bpy.data.curves, bpy.data.metaballs):
        for x in list(d):
            if x.users == 0: d.remove(x)


def track(t, keys):
    """Catmull-Rom through (t, v) keys."""
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        (t0, v0), (t1, v1) = keys[i], keys[i + 1]
        if t0 <= t <= t1:
            tp, vp = keys[i - 1] if i > 0 else (t0 - (t1 - t0), v0)
            tn, vn = keys[i + 2] if i + 2 < len(keys) else (t1 + (t1 - t0), v1)
            u = (t - t0) / (t1 - t0); m0 = (v1 - vp) / (t1 - tp) * (t1 - t0); m1 = (vn - v0) / (tn - t0) * (t1 - t0)
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * v1 + (u ** 3 - u ** 2) * m1


def window(t, a, b, ramp=0.08): return smooth((t - a) / ramp) * smooth((b - t) / ramp)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3


def ballistic(x0, y0, vx, vy, t, drag=0.6, g=G, floor=None, bounce=0.35):
    """Position under gravity with air drag; optional floor with decaying bounces."""
    k = drag; ex = (1 - math.exp(-k * t)) / k if k else t
    x = x0 + vx * ex; y = y0 + vy * ex - 0.5 * g * t * t
    if floor is not None and y < floor:
        y = floor + abs(y - floor) * bounce * math.exp(-4 * t)
    return x, y


def tongue(name, x, y, w, h, lean, mat, z=0.0, curl=0.0):
    """A flame tongue: a curved teardrop whose tip leans and curls."""
    left, right = [], []
    for i in range(9):
        u = i / 8; wd = w * math.sin(math.pi * min(1, u * 1.15 + 0.05)) * (1 - u) ** 0.35
        cx = x + lean * h * u ** 1.6 + curl * h * math.sin(u * 3.5) * u
        left.append((cx - wd, y + h * u, z)); right.append((cx + wd, y + h * u, z))
    verts = [(x, y - w * 0.4, z)] + left + right[::-1]
    return mesh(name, verts, [tuple(range(len(verts)))], mat)


# ───────────────────────── FIRE: licking flames, embers drifting up; node = ignition whoomp
def fire2(cd):
    outer, mid, core = glow('fo', (1.0, 0.36, 0.06)), glow('fm', (1.0, 0.62, 0.12)), glow('fc', (1.0, 0.92, 0.55))
    ember = glow('emb', (1.0, 0.7, 0.25))
    rng = random.Random(21)
    T = [dict(x=-2 + i * 0.16 + rng.uniform(-0.04, 0.04), h=rng.uniform(0.28, 0.5), w=rng.uniform(0.07, 0.11), f=rng.choice((1, 2, 3)), p=rng.uniform(0, TAU)) for i in range(25)]
    E = [dict(x=rng.uniform(-2, 2), p=rng.uniform(0, 1), d=rng.uniform(-0.2, 0.2)) for _ in range(14)]
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        for i, t in enumerate(T):
            flick = 0.78 + 0.22 * math.sin(ph * t['f'] + t['p']) + 0.08 * math.sin(ph * (t['f'] + 2) + t['p'] * 2)
            lean = 0.25 + 0.15 * math.sin(ph + t['p'])
            for dx in (0, 4):
                x = t['x'] + dx if t['x'] + dx < 2.3 else t['x'] - 4 + dx
                tongue(f'o{i}{dx}', x, -0.2, t['w'], t['h'] * flick, lean, outer, 0)
                tongue(f'm{i}{dx}', x + 0.01, -0.19, t['w'] * 0.65, t['h'] * flick * 0.7, lean * 0.9, mid, 0.01)
                tongue(f'c{i}{dx}', x + 0.01, -0.18, t['w'] * 0.35, t['h'] * flick * 0.38, lean * 0.7, core, 0.02)
        for k, e in enumerate(E):                              # embers: rise, drift, wink out
            u = (e['p'] + f / NB) % 1
            x = wrapx(e['x'] + 0.3 * u + e['d'] * math.sin(u * 6)); y = -0.05 + 0.45 * u
            prim('primitive_uv_sphere_add', ember, segments=8, ring_count=4, radius=0.022 * (1 - u) + 0.004, location=(x, y, 0.05))
        shoot2(cd, 'fire', 'beam', f)
    for f in range(NH):                                        # head: a fuse spark ball with a short lick of flame behind
        wipe(); ph = TAU * f / NH
        tongue('h1', 0.05, -0.12, 0.13, 0.42 + 0.06 * math.sin(ph * 2), -0.9, outer, 0, 0.2 * math.sin(ph))
        tongue('h2', 0.05, -0.1, 0.08, 0.28 + 0.04 * math.sin(ph * 3), -0.9, mid, 0.01)
        prim('primitive_uv_sphere_add', core, segments=12, ring_count=6, radius=0.09 + 0.015 * math.sin(ph * 4), location=(0.05, -0.02, 0.03))
        shoot2(cd, 'fire', 'head', f)
    B = [dict(x=rng.uniform(-0.35, 0.35), h=rng.uniform(0.6, 1.0), w=rng.uniform(0.1, 0.16), d=rng.uniform(0, 0.12), p=rng.uniform(0, TAU)) for _ in range(9)]
    EB = [dict(x=rng.uniform(-0.3, 0.3), vx=rng.uniform(-0.25, 0.25), vy=rng.uniform(1.2, 2.0), t0=rng.uniform(0.25, 0.55)) for _ in range(12)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        pre = window(t, 0.0, 0.16, 0.05) * 0.25                # anticipation: a small flicker at the base
        whoomp = track(t, [(0, 0), (0.12, 0), (0.22, 1.25), (0.32, 0.95), (0.5, 1.0), (0.75, 0.55), (1.0, 0)])
        for i, b in enumerate(B):
            g = max(pre * 0.5, track(t - b['d'], [(0, 0), (0.12, 0), (0.22, 1.25), (0.32, 0.95), (0.5, 1.0), (0.75, 0.55), (1.0, 0)]))
            if g < 0.02: continue
            fl = 0.85 + 0.15 * math.sin(t * 30 + b['p'])
            tongue(f'n{i}', b['x'], -0.6, b['w'] * (0.7 + 0.3 * g), 1.1 * b['h'] * g * fl, 0.12 * math.sin(t * 9 + b['p']), outer, 0, 0.1 * math.sin(t * 12 + b['p']))
            tongue(f'm{i}', b['x'], -0.59, b['w'] * 0.6, 0.75 * b['h'] * g * fl, 0.1 * math.sin(t * 9 + b['p']), mid, 0.01)
            tongue(f'c{i}', b['x'], -0.58, b['w'] * 0.32, 0.4 * b['h'] * g * fl, 0.08 * math.sin(t * 9 + b['p']), core, 0.02)
        for k, e in enumerate(EB):                              # embers thrown up, slowed by air, winking out
            tt = t - e['t0']
            if tt <= 0: continue
            x, y = ballistic(e['x'], -0.3, e['vx'], e['vy'], tt, drag=2.4, g=0.6)
            r = 0.028 * (1 - tt / (1 - e['t0'])) + 0.003
            prim('primitive_uv_sphere_add', ember, segments=8, ring_count=4, radius=r, location=(x, y, 0.05))
        shoot2(cd, 'fire', 'node', f)


# ───────────────────────── WATER: a stream with travelling swells and a glint; node = splash crown, gravity
def water2(cd):
    body = toon('water', (0.42, 0.8, 1.0), (0.1, 0.4, 0.78), 0.0)
    foam = toon('foam', (0.95, 0.99, 1.0), (0.7, 0.86, 0.95), 0.0)
    rng = random.Random(22)
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        items = []
        for i in range(90):
            x = -2.25 + i * 0.05
            swell = 0.035 * math.sin(x * TAU / 2 - ph) + 0.02 * math.sin(x * TAU / 1 - 2 * ph + 1)
            items.append((x, swell * 0.6, 0.075 + swell))
        balls('st', body, items, 0.012)
        # the glint: a thin foam crest riding each swell
        for c in range(2):
            x0 = wrapx(c * 2 + 4 * f / NB * 0.5 * 2)
            curve(f'gl{c}', foam, 0.012, [[(x0 + u * 0.5, 0.06 + 0.035 * math.sin((x0 + u * 0.5) * TAU / 2 - ph), 0.2) for u in [k / 10 for k in range(11)]]])
        # droplets flicked off the crests, arcing back
        for d in range(4):
            u = (f / NB + d / 4) % 1; x0 = -1.5 + d
            x, y = ballistic(x0, 0.05, 0.6, 1.0, u * 0.6, drag=0.3, g=5.5)
            if y > -0.02: prim('primitive_uv_sphere_add', body, segments=10, ring_count=6, radius=0.03 * (1 - 0.4 * u), location=(x, y, 0.1))
        shoot2(cd, 'water', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        balls('hd', body, [(0.0, 0, 0.16 + 0.02 * math.sin(ph * 2)), (-0.2, -0.01, 0.11), (-0.38, 0.0, 0.08), (0.12, 0.03, 0.07 + 0.02 * math.sin(ph * 3))], 0.008)
        for k in range(3):
            u = (f / NH + k / 3) % 1; x, y = ballistic(0.1, 0.05, 0.5, 1.4, u * 0.5, 0.2, 7)
            prim('primitive_uv_sphere_add', foam, segments=8, ring_count=4, radius=0.025, location=(x, y, 0.1))
        shoot2(cd, 'water', 'head', f)
    D = [dict(a=rng.uniform(-1.1, 1.1), v=rng.uniform(1.8, 2.9), r=rng.uniform(0.05, 0.085)) for _ in range(14)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        items = []
        # a drop falls in, the column jumps up (overshoot), the crown throws droplets that arc and fall
        fall = 1 - smooth(t / 0.18);
        if t < 0.18: items.append((0, 0.9 * fall - 0.1, 0.13))
        col = track(t, [(0, 0), (0.18, 0), (0.3, 0.85), (0.42, 0.55), (0.6, 0.0), (1, 0)])
        if col > 0.01: items += [(0, -0.35 + col * u, 0.13 * (1 - u * 0.45)) for u in (0, 0.25, 0.5, 0.75, 1.0)]
        pool = track(t, [(0, 0), (0.18, 0), (0.28, 0.5), (0.6, 0.38), (1, 0.0)])
        items += [(x * pool * 1.3, -0.42, 0.09 * pool) for x in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
        balls('sp', body, items, 0.008)
        for k, d in enumerate(D):
            tt = t - 0.2
            if tt <= 0: continue
            x, y = ballistic(0, -0.3, math.sin(d['a']) * d['v'] * 0.6, math.cos(d['a']) * d['v'], tt, drag=0.4, g=9)
            if y < -0.45: continue
            prim('primitive_uv_sphere_add', body if k % 3 else foam, segments=10, ring_count=6, radius=d['r'] * (1 - 0.5 * tt), location=(x, y, 0.1))
        shoot2(cd, 'water', 'node', f)


# ───────────────────────── ICE: glint travelling the shards, frost breath; node = crystallise, crack, shatter
def ice2(cd):
    mat = toon('ice', (0.88, 0.97, 1.0), (0.46, 0.74, 0.94), 0.0)
    shine = glow('glint', (1, 1, 1), 1.0, 0.9)
    def shard(name, x, y, ang, L, w, m=mat, z=0.0):
        c, s = math.cos(ang), math.sin(ang)
        tip = (x + c * L, y + s * L, z + 0.05); l = (x - s * w, y + c * w, z); r = (x + s * w, y - c * w, z); top = (x + c * L * 0.35, y + s * L * 0.35, z + 0.12)
        return mesh(name, [tip, l, r, top], [(0, 1, 3), (0, 3, 2), (1, 2, 3), (0, 2, 1)], m)
    rng = random.Random(23)
    S = [(rng.uniform(-2, 2), (math.pi / 2 + rng.uniform(-0.7, 0.7)) * rng.choice((1, -1)), rng.uniform(0.14, 0.34)) for _ in range(26)]
    for f in range(NB):
        wipe()
        mesh('bar', [(-2.3, -0.04, 0), (2.3, -0.04, 0), (2.3, 0.04, 0), (-2.3, 0.04, 0)], [(0, 1, 2, 3)], mat)
        gx = wrapx(-2 + 4 * f / NB)
        for i, (x, a, L) in enumerate(S):
            for dx in (0, 4, -4):
                if abs(x + dx) > 2.4: continue
                lit = math.exp(-((x + dx - gx) / 0.25) ** 2)       # the glint sweeping along lights each shard it passes
                shard(f's{i}{dx}', x + dx, 0, a, L, 0.045, shine if lit > 0.55 else mat)
        shoot2(cd, 'ice', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        for k in range(5):
            a = math.pi + (k - 2) * 0.5; grow = 0.5 + 0.5 * ((f / NH + k * 0.2) % 1)
            shard(f'h{k}', 0.15, 0, a, 0.35 * grow, 0.05)
        shard('front', 0.15, 0, 0, 0.18 + 0.03 * math.sin(ph * 2), 0.06, shine)
        shoot2(cd, 'ice', 'head', f)
    C = [dict(x=(i - 3) * 0.13 + rng.uniform(-0.03, 0.03), a=math.pi / 2 + (i - 3) * 0.2 + rng.uniform(-0.1, 0.1), L=rng.uniform(0.45, 0.85) * (1 - abs(i - 3) * 0.12), d=abs(i - 3) * 0.035 + rng.uniform(0, 0.02),
              vx=(i - 3) * 0.35 + rng.uniform(-0.2, 0.2), vy=rng.uniform(0.6, 1.3), spin=rng.uniform(-9, 9)) for i in range(7)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        for i, c in enumerate(C):
            grow = track(t - c['d'], [(0, 0), (0.06, 0), (0.22, 1.12), (0.3, 0.97), (0.36, 1.0)])     # snap up, overshoot
            if t < 0.58:
                shake = 0.012 * math.sin(t * 90 + i) * window(t, 0.46, 0.58, 0.03)                       # the crack: a tremor
                shard(f'c{i}', c['x'] + shake, -0.6, c['a'], c['L'] * grow, 0.075, shine if 0.5 < t < 0.56 else mat)
            else:                                                                                       # shattered: pieces fall and spin
                tt = t - 0.58
                for p in range(2):
                    x, y = ballistic(c['x'] + math.cos(c['a']) * c['L'] * (0.3 + 0.4 * p), -0.6 + math.sin(c['a']) * c['L'] * (0.3 + 0.4 * p), c['vx'] * (0.7 + 0.5 * p), c['vy'] * (0.6 + 0.3 * p), tt, drag=0.5, g=7)
                    shard(f'p{i}{p}', x, y, c['a'] + c['spin'] * tt * (1 + p), c['L'] * 0.32, 0.05)
        shoot2(cd, 'ice', 'node', f)


# ───────────────────────── CHAIN: links sway as it slides, a glint; node = links drop in, clank, bounce, settle
def chain2(cd):
    steel = toon('steel', (0.84, 0.86, 0.9), (0.33, 0.36, 0.43), 0.9)
    def link(name, x, y, rx, ry, rz, s=1.0):
        o = prim('primitive_torus_add', steel, major_radius=0.2 * s, minor_radius=0.046 * s, major_segments=24, minor_segments=8, location=(x, y, 0))
        o.scale = (1.35, 0.85, 1); o.rotation_euler = (rx, ry, rz); o.name = name; return o
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        for i in range(-1, 10):
            x = -2 + i * 0.5 + 0.5 * f / NB
            sag = -0.04 * math.cos((x / 4) * TAU)                    # a slight catenary that travels with it
            link(f'l{i}', x, sag, math.pi / 2 if i % 2 else 0, 0, 0.12 * math.sin(ph + i * 0.9))
        shoot2(cd, 'chain', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        for i in range(3):
            link(f'h{i}', -0.35 * i + 0.1, -0.05 * i * i, math.pi / 2 if i % 2 else 0, 0, -0.3 * i + 0.15 * math.sin(ph + i), 0.8)
        shoot2(cd, 'chain', 'head', f)
    rng = random.Random(24)
    L = [dict(x=(i - 2) * 0.26, d=i * 0.05, r=rng.uniform(-0.4, 0.4), o=i % 2) for i in range(5)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        for i, l in enumerate(L):
            tt = t - l['d']
            if tt <= 0: continue
            y = track(tt, [(0, 1.1), (0.16, -0.42), (0.22, -0.3), (0.28, -0.42), (0.32, -0.38), (0.36, -0.42)])   # drop, clank, two small bounces
            fade = 1 - smooth((t - 0.8) / 0.2)
            link(f'n{i}', l['x'], y, math.pi / 2 if l['o'] else 0, 0, l['r'] * (1 - smooth(tt / 0.36)), 0.9 * fade + 0.01)
        shoot2(cd, 'chain', 'node', f)


# ───────────────────────── COINS: a flip wave running down the row; node = fountain, tumble, bounce, settle
def coins2(cd):
    gold = toon('gold', (1.0, 0.83, 0.32), (0.72, 0.45, 0.1), 0.9)
    def coin(name, x, y, rx, ry, s=1.0):
        o = prim('primitive_cylinder_add', gold, radius=0.17 * s, depth=0.04 * s, vertices=28, location=(x, y, 0)); o.rotation_euler = (rx, ry, 0); o.name = name; return o
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        for i in range(8):
            x = -1.75 + i * 0.5; w = (ph - i * TAU / 8) % TAU
            flip = math.pi * smooth(min(1, w / 1.4))                   # each coin flips once as the wave passes, then rests
            hop = 0.12 * math.sin(math.pi * min(1, w / 1.4)) if w < 1.4 else 0
            coin(f'c{i}', x, hop, 0, flip)
        shoot2(cd, 'coins', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        coin('h', 0, 0.05 * abs(math.sin(ph)), 0.4, ph * 2, 1.1)
        shoot2(cd, 'coins', 'head', f)
    rng = random.Random(25)
    C = [dict(vx=rng.uniform(-0.9, 0.9), vy=rng.uniform(2.2, 3.2), sx=rng.uniform(6, 14), sy=rng.uniform(3, 9), d=rng.uniform(0, 0.12), s=rng.uniform(0.75, 1.05)) for _ in range(9)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        for i, c in enumerate(C):
            tt = t - 0.1 - c['d']
            if tt <= 0: continue
            x, y = ballistic(0, -0.35, c['vx'], c['vy'], tt, drag=0.3, g=9, floor=-0.62, bounce=0.5)
            settle = smooth((tt - 0.55) / 0.2)
            coin(f'n{i}', x, y, c['sx'] * tt * (1 - settle), c['sy'] * tt * (1 - settle), 1.05 * c['s'] * (1 - smooth((t - 0.82) / 0.18)) + 0.01)
        shoot2(cd, 'coins', 'node', f)


# ───────────────────────── ROPE: strands twist, a slow sag wave; node = lasso loop cinches tight
def rope2(cd):
    a, b = toon('ropeA', (0.88, 0.7, 0.44), (0.5, 0.34, 0.18), 0.15), toon('ropeB', (0.78, 0.58, 0.34), (0.44, 0.28, 0.14), 0.15)
    def rope_pts(path, ph, r=0.065, k3=3):
        out = [[] for _ in range(k3)]
        for i, (x, y, tx, ty) in enumerate(path):
            nx, ny = -ty, tx
            for k in range(k3):
                ang = i * 0.55 + k * TAU / k3 + ph
                out[k].append((x + nx * r * math.cos(ang), y + ny * r * math.cos(ang), r * math.sin(ang)))
        return out
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        path = []
        for i in range(221):
            x = -2.2 + i * 0.02; y = 0.05 * math.sin(x * TAU / 4 - ph)
            path.append((x, y, 1, 0.05 * TAU / 4 * math.cos(x * TAU / 4 - ph)))
        for k, pts in enumerate(rope_pts(path, ph * 1)):
            curve(f'r{k}', (a, b, a)[k], 0.05, [pts])
        shoot2(cd, 'rope', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        path = [(-0.6 + i * 0.012, 0.04 * math.sin(i * 0.15 - ph * 2) * (i / 60), 1, 0) for i in range(61)]
        for k, pts in enumerate(rope_pts(path, ph, 0.07)):
            curve(f'h{k}', (a, b, a)[k], 0.055, [pts])
        prim('primitive_uv_sphere_add', b, segments=12, ring_count=6, radius=0.09, location=(0.13, 0, 0.02))   # the frayed end, a knot
        shoot2(cd, 'rope', 'head', f)
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        R = track(t, [(0, 1.0), (0.1, 1.08), (0.3, 0.42), (0.36, 0.5), (0.42, 0.46), (0.75, 0.46), (1.0, 0.46)])   # flung wide, cinched, settles
        fade = 1 - smooth((t - 0.8) / 0.2)
        if fade > 0.02:
            path = []
            for i in range(90):
                u = i / 89; ang = -math.pi / 2 + u * TAU * 1.04
                x, y = math.cos(ang) * 0.6 * R, math.sin(ang) * 0.5 * R
                path.append((x, y, -math.sin(ang), math.cos(ang)))
            path += [(0.0 + 0.02 * i, -0.5 * R - 0.03 * i, 0.5, -1) for i in range(12)]    # the tail out of the knot
            for k, pts in enumerate(rope_pts(path, t * 6, 0.06 * fade)):
                curve(f'n{k}', (a, b, a)[k], 0.045 * fade, [pts])
            prim('primitive_uv_sphere_add', b, segments=12, ring_count=6, radius=0.09 * fade, location=(0, -0.5 * R, 0.03))
        shoot2(cd, 'rope', 'node', f)


# ───────────────────────── VINE: leaves flutter behind the stem's sway; node = sprout, unfurl, bloom
def vine2(cd):
    stem, leaf = toon('stem', (0.42, 0.66, 0.24), (0.2, 0.38, 0.12), 0.1), toon('leaf', (0.52, 0.84, 0.34), (0.22, 0.5, 0.16), 0.2)
    petal = toon('bloom', (1.0, 0.72, 0.82), (0.86, 0.4, 0.56), 0.3); core = toon('core', (1.0, 0.86, 0.4), (0.8, 0.6, 0.2), 0.3)
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        y = lambda x: 0.11 * math.sin(x * TAU / 2) + 0.03 * math.sin(x * TAU / 2 * 2 - ph)
        curve('stem', stem, 0.03, [[(x, y(x), 0) for x in [-2.2 + i * 0.04 for i in range(111)]]])
        for i in range(8):
            x = -1.75 + i * 0.5; side = 1 if i % 2 else -1
            flutter = 0.3 * math.sin(ph - i * 0.8 - 0.9) + 0.1 * math.sin(2 * ph - i)     # lags the stem by ~0.9 rad
            leaf_mesh(f'lf{i}', x, y(x), side * (math.pi / 2.6) + flutter, 1.0, leaf)
        shoot2(cd, 'vine', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        pts = [(-0.6 + u * 0.62, 0.04 * math.sin(u * 5 - ph), 0) for u in [i / 30 for i in range(31)]]
        pts.append((0.08, 0.08 * math.sin(ph) + 0.06, 0))
        curve('h', stem, 0.03, [pts])
        leaf_mesh('hl', 0.0, 0.02, 1.1 + 0.4 * math.sin(ph), 0.4 + 0.6 * ((f / NH) % 1), leaf)      # a leaf unfurling at the tip
        shoot2(cd, 'vine', 'head', f)
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        g = ease_out(t / 0.35)
        pts = [(0.08 * math.sin(u * 3) * (1 - u), -0.65 + 0.55 * u * g, 0) for u in [i / 20 for i in range(21)]]
        curve('st', stem, 0.03, [pts])
        for k, (u0, side) in enumerate(((0.35, -1), (0.6, 1))):                       # leaves unfurl, staggered
            lu = smooth((t - 0.15 - k * 0.08) / 0.2)
            if lu > 0.02: leaf_mesh(f'l{k}', 0, -0.65 + 0.55 * u0 * g, (math.pi / 2 - 0.9 * side) , lu * 1.1, leaf)
        bloom = track(t, [(0, 0), (0.35, 0), (0.5, 1.2), (0.58, 0.95), (0.66, 1.0)])     # bud pops open, overshoots
        fade = 1 - smooth((t - 0.82) / 0.18)
        if bloom > 0.02:
            for i in range(6): leaf_mesh(f'p{i}', 0, -0.1, i * TAU / 6 + 0.3 + 0.2 * (1 - bloom), (0.4 + 1.3 * bloom) * fade + 0.01, petal)
            prim('primitive_uv_sphere_add', core, radius=0.07 * min(1, bloom) * fade + 0.001, location=(0, -0.1, 0.05))
        shoot2(cd, 'vine', 'node', f)


# ───────────────────────── PETALS: 3D tumble and flutter on a gust; node = vortex swirl, then slow drift down
def petals2(cd):
    mats = [toon('pa', (1.0, 0.78, 0.86), (0.86, 0.46, 0.6), 0.2), toon('pb', (1.0, 0.9, 0.93), (0.88, 0.58, 0.7), 0.2)]
    def petal3(name, x, y, rx, ry, rz, s, m):
        o = petal_mesh(name, 0, 0, 0, s, m); o.location = (x, y, 0); o.rotation_euler = (rx, ry, rz); return o
    rng = random.Random(26)
    P = [dict(x=rng.uniform(-2, 2), y=rng.uniform(-0.25, 0.25), s=rng.uniform(0.7, 1.2), sp=rng.choice((1, 2)), a=rng.uniform(0, TAU), b=rng.uniform(0, TAU)) for _ in range(20)]
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        for i, p in enumerate(P):
            x = wrapx(p['x'] + 4 * f / NB * p['sp'] / 1)
            if p['sp'] == 2: x = wrapx(p['x'] + 8 * f / NB)
            y = p['y'] + 0.08 * math.sin(ph * p['sp'] + p['a'])                      # lift and sink on the gust
            for dx in (0, 4, -4):
                if abs(x + dx) > 2.3: continue
                petal3(f'p{i}{dx}', x + dx, y, ph * p['sp'] + p['a'], ph * p['sp'] * 0.5 + p['b'], ph * p['sp'] + p['a'], p['s'], mats[i % 2])
        shoot2(cd, 'petals', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        for k in range(5):
            u = (f / NH + k / 5) % 1
            petal3(f'h{k}', -0.5 * u + 0.1, 0.15 * math.sin(u * 6 + k), ph * 2 + k, ph + k, ph * 2 + k, 0.9 * (1 - 0.5 * u), mats[k % 2])
        shoot2(cd, 'petals', 'head', f)
    V = [dict(r0=rng.uniform(0.0, 0.15), a0=rng.uniform(0, TAU), s=rng.uniform(0.7, 1.15), d=rng.uniform(0, 0.15), w=rng.uniform(5, 12), R=rng.uniform(0.15, 0.8)) for _ in range(16)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        for i, v in enumerate(V):
            tt = max(0.0, t - v['d'])
            spin = ease_out(tt / 0.5)                                           # the vortex spins up then lets go
            r = v['r0'] + v['R'] * spin; a = v['a0'] + v['w'] * (1 - (1 - min(1, tt / 0.55)) ** 2)
            drift = max(0.0, tt - 0.5)
            x = math.cos(a) * r + 0.1 * math.sin(drift * 10 + i); y = math.sin(a) * r * 0.75 - 0.6 * drift * drift - 0.15 * drift
            fade = 1 - smooth((t - 0.8) / 0.2)
            petal3(f'n{i}', x, y, tt * 9 + i, tt * 6, a, v['s'] * fade + 0.01, mats[i % 2])
        shoot2(cd, 'petals', 'node', f)


# ───────────────────────── SAND: a pouring stream with dust haze; node = burst, sheets fall, a dune slumps
def sand2(cd):
    grain = toon('sand', (0.96, 0.82, 0.54), (0.7, 0.5, 0.3), 0.1); haze = toon('haze', (0.98, 0.9, 0.7), (0.9, 0.78, 0.56), 0.0, 0.16)
    rng = random.Random(27)
    E = [dict(x=rng.uniform(-2, 2), y=rng.gauss(0, 0.06), s=rng.uniform(0.6, 1.3), sp=rng.uniform(0.8, 1.2)) for _ in range(110)]
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        for i, e in enumerate(E):
            x = wrapx(e['x'] + 4 * f / NB)
            y = e['y'] + 0.025 * math.sin(x * 5 + ph * 2) * e['sp']
            prim('primitive_ico_sphere_add', grain, subdivisions=1, radius=0.018 * e['s'], location=(x, y, 0))
        balls('hz', haze, [(-2.2 + i * 0.25, 0.03 * math.sin(i + ph), 0.055 + 0.015 * math.sin(i * 1.7 + ph)) for i in range(19)], 0.03)
        shoot2(cd, 'sand', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        balls('hh', haze, [(0.05, 0, 0.14 + 0.02 * math.sin(ph * 2)), (-0.2, 0.02, 0.1)], 0.02)
        for k in range(16):
            u = (f / NH + k / 16) % 1
            prim('primitive_ico_sphere_add', grain, subdivisions=1, radius=0.02, location=(0.1 - 0.7 * u, 0.12 * math.sin(k * 2.3) * u, 0.02))
        shoot2(cd, 'sand', 'head', f)
    GR = [dict(vx=rng.gauss(0, 0.7), vy=rng.uniform(1.2, 2.4), s=rng.uniform(0.6, 1.3), d=rng.uniform(0, 0.08)) for _ in range(70)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        for i, g in enumerate(GR):
            tt = t - 0.08 - g['d']
            if tt <= 0: continue
            x, y = ballistic(0, -0.4, g['vx'], g['vy'], tt, drag=1.6, g=6, floor=-0.62, bounce=0.1)
            prim('primitive_ico_sphere_add', grain, subdivisions=1, radius=0.022 * g['s'], location=(x, y, 0))
        dune = track(t, [(0, 0), (0.35, 0), (0.6, 1.0), (0.8, 0.85), (1, 0.7)])     # the pile builds and slumps wider
        if dune > 0.02: balls('du', grain, [(x * (1 + 0.3 * (1 - dune)), -0.66, 0.11 * dune * (1 - abs(x) / 0.6)) for x in (-0.45, -0.25, 0, 0.25, 0.45)], 0.02)
        puff = track(t, [(0, 0), (0.08, 0), (0.2, 1), (1, 0)])
        if puff > 0.03: balls('pf', haze, [(0.25 * math.cos(k), -0.3 + 0.2 * math.sin(k) + 0.3 * (1 - puff), 0.14 * puff) for k in range(6)], 0.03)
        shoot2(cd, 'sand', 'node', f)


# ───────────────────────── NEON: a tube that hums and stutters; node = a sign strikes on segment by segment
def neon2(cd):
    lit = glow('neon', (1, 1, 1), 1.0); dim = glow('neon_dim', (0.35, 0.35, 0.35), 1.0)
    for f in range(NB):
        wipe()
        stutter = 0.55 if f in (5,) else 1.0                         # one short dip per loop: a tube, not a laser
        curve('t', lit if stutter > 0.9 else dim, 0.03, [[(x, 0, 0) for x in (-2.3, 2.3)]])
        for k in range(3):                                           # mounting clips, unlit
            mesh(f'clip{k}', [(-1.4 + k * 1.4 - 0.03, -0.09, -0.02), (-1.4 + k * 1.4 + 0.03, -0.09, -0.02), (-1.4 + k * 1.4 + 0.03, 0.09, -0.02), (-1.4 + k * 1.4 - 0.03, 0.09, -0.02)], [(0, 1, 2, 3)], toon('clip', (0.5, 0.52, 0.58), (0.25, 0.26, 0.3), 0.6))
        shoot2(cd, 'neon', 'beam', f)
    for f in range(NH):
        wipe()
        on = f % 4 != 3
        curve('h', lit if on else dim, 0.035, [[(x, 0, 0) for x in (-0.6, 0.15)]])
        prim('primitive_uv_sphere_add', lit, segments=12, ring_count=6, radius=0.05, location=(0.17, 0, 0))
        shoot2(cd, 'neon', 'head', f)
    # a sign stroke in three segments (wave, rise, tick); each strikes with its own stutter
    segs = [[(x, -0.45 + 0.07 * math.sin(x * 8), 0) for x in [-0.6 + i * 0.03 for i in range(21)]],
            [(0.0 + 0.012 * i, -0.45 + 0.03 * i, 0) for i in range(16)],
            [(0.19 + 0.02 * i, 0.0 - 0.006 * i * i, 0) for i in range(14)]]
    patterns = [(2, 3, 5), (6, 8, 9), (10, 11, 13)]
    for f in range(NN):
        wipe(); fade = 1 - smooth((f / (NN - 1) - 0.82) / 0.18)
        for k, (seg, (a, b, c)) in enumerate(zip(segs, patterns)):
            state = 'off' if f < a else ('on' if f in (a, c) or f >= c else 'dim')
            if fade < 0.05: continue
            curve(f's{k}', lit if state == 'on' else dim, 0.03 * fade, [seg])
        shoot2(cd, 'neon', 'node', f)


# ───────────────────────── INK: bristle stroke with a wet sheen; node = a drop hangs, falls, splats with tendrils
def ink2(cd):
    ink = toon('ink', (0.12, 0.11, 0.13), (0.04, 0.04, 0.05), 0.0); wet = toon('wet', (0.32, 0.3, 0.36), (0.12, 0.11, 0.14), 0.0)
    rng = random.Random(28)
    BR = [dict(o=rng.uniform(-0.07, 0.07), w=rng.uniform(0.008, 0.02), gaps=[(rng.uniform(-2, 2), rng.uniform(0.05, 0.3)) for _ in range(3)]) for _ in range(14)]
    for f in range(NB):
        wipe(); ph = TAU * f / NB
        balls('core', ink, [(-2.25 + i * 0.06, 0.012 * math.sin(i * 0.5), 0.05 + 0.012 * math.sin(i * 0.9)) for i in range(76)], 0.012)
        for k, b in enumerate(BR):                                   # dry-brush bristles: thin strokes with breaks
            pts, runs = [], []
            for i in range(116):
                x = -2.3 + i * 0.04
                if any(abs(wrapx(x - g)) < l / 2 for g, l in b['gaps']):
                    if len(pts) > 1: runs.append(pts)
                    pts = []; continue
                pts.append((x, b['o'] * (1 + 0.15 * math.sin(x * 2)), 0.01))
            if len(pts) > 1: runs.append(pts)
            if runs: curve(f'b{k}', ink, b['w'], runs)
        sx = wrapx(-2 + 4 * f / NB)                                  # the wet sheen sliding along
        curve('sheen', wet, 0.01, [[(sx + u * 0.4, 0.02, 0.06) for u in (0, 0.5, 1)]])
        shoot2(cd, 'ink', 'beam', f)
    for f in range(NH):
        wipe(); ph = TAU * f / NH
        balls('tip', ink, [(0.12, 0, 0.11), (-0.1, 0.005, 0.08), (-0.35, 0.0, 0.055 + 0.01 * math.sin(ph))], 0.008)
        shoot2(cd, 'ink', 'head', f)
    T = [dict(a=rng.uniform(0, TAU), L=rng.uniform(0.3, 0.7), w=rng.uniform(0.04, 0.07), d=rng.uniform(0, 0.05)) for _ in range(9)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        hang = track(t, [(0, 0.6), (0.12, 0.65), (0.28, 0.0)])          # hangs (stretches a little), then drops
        items = []
        if t < 0.28: items += [(0, 0.2 + hang, 0.07), (0, 0.32 + hang, 0.04)]
        splat = track(t, [(0, 0), (0.27, 0), (0.33, 1.15), (0.4, 0.95), (0.5, 1.0)])
        fade = 1 - smooth((t - 0.8) / 0.2)
        if splat > 0.01:
            items.append((0, 0, 0.22 * splat * fade))
            for k, tr in enumerate(T):                                   # tendrils shoot out, staggered, beads at the ends
                g = smooth((t - 0.28 - tr['d']) / 0.12)
                for u in (0.4, 0.7, 1.0):
                    items.append((math.cos(tr['a']) * tr['L'] * g * u, math.sin(tr['a']) * tr['L'] * g * u, tr['w'] * (1.2 - u * 0.5) * g * fade))
        balls('splat', ink, items, 0.012)
        shoot2(cd, 'ink', 'node', f)


# ───────────────────────── CHALK: grainy line that boils; node = a quick hand-drawn tick, dust falls off it
def chalk2(cd):
    mat = toon('chalk', (0.97, 0.96, 0.93), (0.82, 0.8, 0.76), 0.0)
    rng = random.Random(29)
    def grains(name, path, seed, spread=0.03, density=90):
        r = random.Random(seed); verts, faces = [], []
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L * density))
            for _ in range(n):
                u = r.random(); x = x0 + (x1 - x0) * u + r.gauss(0, spread * 0.4); y = y0 + (y1 - y0) * u + r.gauss(0, spread)
                if r.random() < 0.12: continue                              # skips: chalk on a rough board
                s = r.uniform(0.008, 0.022); b = len(verts)
                verts += [(x - s, y - s * 0.7, 0), (x + s, y - s * 0.7, 0), (x + s, y + s * 0.7, 0), (x - s, y + s * 0.7, 0)]; faces.append((b, b + 1, b + 2, b + 3))
        if verts: mesh(name, verts, faces, mat)
    for f in range(NB):
        wipe()
        grains('ln', [(-2.3, 0), (2.3, 0)], 100 + f // 4, 0.035, 160)        # boils on fours, like hand-drawn animation
        shoot2(cd, 'chalk', 'beam', f)
    for f in range(NH):
        wipe()
        grains('hd', [(-0.6, 0), (0.1, 0)], 200 + f // 2, 0.035, 160)
        mesh('stick', [(0.08, -0.05, 0.05), (0.32, 0.02, 0.05), (0.3, 0.09, 0.05), (0.06, 0.02, 0.05)], [(0, 1, 2, 3)], mat)   # the chalk itself
        for k in range(4):
            u = (f / NH + k / 4) % 1
            mesh(f'dust{k}', [(0.1 + 0.02 * k - 0.01, -0.03 - 0.3 * u - 0.01, 0), (0.1 + 0.02 * k + 0.01, -0.03 - 0.3 * u - 0.01, 0), (0.1 + 0.02 * k + 0.01, -0.03 - 0.3 * u + 0.01, 0), (0.1 + 0.02 * k - 0.01, -0.03 - 0.3 * u + 0.01, 0)], [(0, 1, 2, 3)], mat)
        shoot2(cd, 'chalk', 'head', f)
    tick = [(-0.45, -0.05), (-0.15, -0.38), (0.5, 0.42)]
    D = [dict(x=rng.uniform(-0.4, 0.45), vy=rng.uniform(-0.2, 0.3), vx=rng.uniform(-0.15, 0.15), s=rng.uniform(0.008, 0.018), d=rng.uniform(0.1, 0.4)) for _ in range(40)]
    for f in range(NN):
        wipe(); t = f / (NN - 1)
        draw = ease_out((t - 0.04) / 0.28)                                   # a fast stroke that eases into its end
        fade = 1 - smooth((t - 0.82) / 0.18)
        if draw > 0 and fade > 0.03:
            total = draw * 2; path = [tick[0]]
            if total <= 1: path.append((tick[0][0] + (tick[1][0] - tick[0][0]) * total, tick[0][1] + (tick[1][1] - tick[0][1]) * total))
            else: path += [tick[1], (tick[1][0] + (tick[2][0] - tick[1][0]) * (total - 1), tick[1][1] + (tick[2][1] - tick[1][1]) * (total - 1))]
            grains('tk', path, 300 + f // 3, 0.04 * fade, 140)
        for k, d in enumerate(D):                                            # dust shaken off the stroke, falling
            tt = t - d['d']
            if tt <= 0 or tt > 0.6: continue
            x, y = ballistic(d['x'], -0.1 + 0.5 * (d['x'] + 0.4), d['vx'], d['vy'], tt, drag=3, g=2.4)
            s = d['s'] * (1 - tt / 0.6); b = [(x - s, y - s, 0), (x + s, y - s, 0), (x + s, y + s, 0), (x - s, y + s, 0)]
            mesh(f'd{k}', b, [(0, 1, 2, 3)], mat)
        shoot2(cd, 'chalk', 'node', f)


STYLES2 = dict(fire=fire2, water=water2, ice=ice2, chain=chain2, coins=coins2, rope=rope2, vine=vine2, petals=petals2, sand=sand2, neon=neon2, ink=ink2, chalk=chalk2)
for name, fn in STYLES2.items():
    if ONLY and name not in ONLY: continue
    cd = reset(); fn(cd); print('STYLE_DONE', name)
