"""Go Banalchemy symbol acts — the alchemist's workshop. Executed inside render_acts.py (shares its helpers). Brass
that swings and clacks, liquids that slosh and boil, vapour, and the glow of a transmutation. The plate/subject/
shadow layers are the game's own goBanalchemyMesh cut; parts were cut by prep_parts.py (parts_alch.json): the
banana in the lantern, the tallest crystal, the upper claw, the flasks, the goggles. Beats follow the game's
mesh acts (hit ~260 ms = frame 6, land ~900 ms = frame 21)."""
import math, random
import bpy

EMER, EMER_SHADE = (0.4, 1.0, 0.5), (0.1, 0.55, 0.25)
AMBER, AMBER_SHADE = (1.0, 0.68, 0.22), (0.7, 0.32, 0.05)
VIOLET_L, GOLD_L, ICE_L = (0.78, 0.5, 1.0), (1.0, 0.82, 0.38), (0.6, 0.88, 1.0)



def swell(S, f, k=1.0):
    """Out of the tile toward the camera on the act's beats and home again (scaled about the holder)."""
    s = 1 + k * track(f, [(0, 0), (4, -0.03), (9, 0.2), (15, 0.08), (21, 0.14), (28, 0.03), (36, 0)])
    # an act may or may not set the holder's scale / depth itself each frame: whichever it left untouched still carries
    # last frame's swell, which is taken off before this frame's goes on (so nothing compounds)
    h = S['holder']; p, (lsx, lsy, lz) = S.get('_swell', (1.0, (None, None, None)))
    bx, by = (h.scale[0] / p, h.scale[1] / p) if lsx is not None and abs(h.scale[0] - lsx) < 1e-6 and abs(h.scale[1] - lsy) < 1e-6 else (h.scale[0], h.scale[1])
    bz = h.location.z - 0.4 * (p - 1) if lz is not None and abs(h.location.z - lz) < 1e-6 else h.location.z
    h.scale = (bx * s, by * s, 1); h.location.z = bz + 0.4 * (s - 1)
    S['_swell'] = (s, (h.scale[0], h.scale[1], h.location.z))

def alc_low(name):
    """The porcelain letters: a transmutation. Green vapour curls up off the tile, the letter rises and turns half
    round, turning to GOLD as it faces away, and comes back round itself again with a little bounce."""
    S = stage(name, f'{name}_subject')
    gold = art('gold', find(SRC, f'{name}_subject'), 0.004, tint=GOLD_L, alpha=0.0); gold.parent = S['holder']
    puff = Balls(S['tile'], toon('vapour', (0.7, 1, 0.8), EMER_SHADE, 0.0, 0.3), 0.3, 0.6)
    R = math.radians
    for f in range(FRAMES):
        depth = track(f, [(0, 0.1), (4, 0.06), (10, 0.6), (18, 0.52), (23, 0.1), (26, 0.2), (30, 0.1), (36, 0.1)])
        turn = track(f, [(0, 0), (6, 0), (16, 360), (36, 360)])   # one quick turn: a hold at 180 showed the letter mirrored
        S['holder'].location = (0, 0.06 * window(f, 6, 24, 4), depth); S['holder'].rotation_euler = (0, R(turn), 0)
        sq = math.exp(-((f - 24) / 1.5) ** 2)
        k = 1 + 0.55 * (depth - 0.1); S['holder'].scale = ((1 + 0.08 * sq) * k, (1 - 0.1 * sq) * k, 1)
        opacity(gold, 0.6 * window(f, 12, 26, 3))
        balls = []
        for k in range(7):
            u = (f - 3 - k * 1.2) / 16
            if 0 < u < 1:
                x0 = -0.5 + 0.17 * k
                balls.append((x0 + 0.08 * math.sin(u * 6 + k), -0.7 + 1.5 * u, 0.035 + 0.05 * u))
        puff.set(balls)
        shoot(name, f)


def alc_h1():
    """The lantern: it swings on its ring like a pendulum, the green elixir sloshes, the banana inside bobs the
    other way, bubbles stream up through the glass and the light inside flares on the swing."""
    S = stage('h1', 'h1_base')
    S['holder'].location = (0, 0, 0)
    ring = bpy.data.objects.new('ring', None); bpy.context.scene.collection.objects.link(ring); ring.parent = S['tile']
    rx, ry, _ = P(128, 14); ring.location = (rx, ry, 0.1)
    S['holder'].parent = ring; S['holder'].location = (-rx, -ry, 0)
    banana, bh = card('banana', 'h1_part_banana', S['holder'], 0.012, (126, 104))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.22); light = bpy.context.object; light.parent = S['holder']
    light.location = P(128, 108, -0.01); light.scale = (1.2, 1, 0.1); light.data.materials.append(glow('elixir', EMER, 1.0, 0.5))
    bubbles = Balls(S['holder'], toon('bubble', (0.75, 1, 0.8), EMER_SHADE, 0.9, 0.85), 0.02, 0.6)
    rng = random.Random(2); seeds = [(rng.uniform(84, 172), rng.uniform(0, 30), rng.uniform(0.02, 0.035)) for _ in range(12)]
    R = math.radians
    for f in range(FRAMES):
        sw = track(f, [(0, 0), (4, -6), (9, 22), (15, -15), (21, 10), (27, -5), (32, 2), (36, 0)])
        ring.rotation_euler = (0, 0, R(sw))
        ring.location.z = 0.1 + 0.25 * window(f, 3, 30, 4)
        bh.rotation_euler = (0, 0, R(-sw * 0.8)); bh.location.y = P(126, 104)[1] + 0.03 * math.sin(f * 0.5) * window(f, 2, 34, 3)
        flare = 1 + 1.5 * math.exp(-((f - 9) / 2) ** 2) + 0.8 * math.exp(-((f - 21) / 2) ** 2)
        light.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.2 * flare
        balls = []
        for x, phase, r in seeds:
            u = ((f + phase) % 30) / 30
            if f > 2: balls.append((P(x + 4 * math.sin(f * 0.6 + x), 168 - 96 * u)[0], P(0, 168 - 96 * u)[1], r * (1 - 0.4 * u)))
        bubbles.set(balls)
        swell(S, f)
        shoot('h1', f)


def alc_h2():
    """The crystals: the cluster hums and gathers light, the tall central spire lifts out and turns, glowing violet
    from inside, rays burst from the heart of it, and it sinks home with a chime."""
    S = stage('h2', 'h2_base')
    spire, sph = card('spire', 'h2_part_spire', S['holder'], 0.03, (134, 140))
    inner = art('inner', find(PARTS, 'h2_part_spire'), 0.035, tint=VIOLET_L, alpha=0.0); inner.parent = sph; px, py, _ = P(134, 140); inner.location = (-px, -py, 0.005)
    rays = Bolts(S['holder'], VIOLET_L, 0.01, 0.005)
    # the socket the spire leaves: a violet glow where it stood, so the lift reads as drawing it out of the cluster
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.1); socket = bpy.context.object; socket.parent = S['holder']
    socket.location = P(134, 132, 0.02); socket.scale = (1.2, 0.5, 0.1); socket.data.materials.append(glow('socket', VIOLET_L, 1.0, 0.7))
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, 1, 0.65, 0.8)
        hum = 1 + 0.03 * math.sin(f * 1.7) * window(f, 0, 8, 2)
        S['holder'].scale = (S['holder'].scale[0] * hum, S['holder'].scale[1] * hum, 1)
        rise = track(f, [(0, 0), (5, -0.02), (9, 0.2), (17, 0.18), (21, 0), (22, -0.015), (24, 0), (36, 0)])
        sph.location.y = P(134, 140)[1] + rise; sph.location.z = 0.03 + 0.2 * rise
        sph.rotation_euler = (0, R(track(f, [(0, 0), (8, 0), (16, 360), (36, 360)])), R(4 * math.sin(f * 0.8) * window(f, 8, 20, 2)))
        on = window(f, 7, 22, 3); opacity(inner, 0.7 * on); brightness(inner, 1.5 + 2 * on)
        socket.hide_render = rise < 0.02
        socket.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = 3.5 * min(1, rise / 0.12)
        lines = []
        for b, amp in ((9, 1), (21, 0.7)):
            age = f - b
            if 0 <= age <= 6:
                L = (0.25 + 0.6 * smooth(age / 4)) * amp
                for i in range(5):
                    a = R(90 + (i - 2) * 26)
                    x0, y0, _ = P(132, 100)
                    lines.append([(x0 + 0.15 * math.cos(a), y0 + 0.15 * math.sin(a), 0), (x0 + L * math.cos(a), y0 + L * math.sin(a), 0)])
        rays.set(lines, taper=True)
        for o in rays.layers: o.hide_render = not lines
        shoot('h2', f)


def alc_h3():
    """The tongs: the upper claw snaps open and clacks shut twice on the beat, the orb on the scepter charges, and a
    discharge leaps from the orb to the closed claw on the second clack."""
    S = stage('h3', 'h3_base')
    claw, ch = card('claw', 'h3_part_claw', S['holder'], 0.02, (196, 86))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.13); orb = bpy.context.object; orb.parent = S['holder']
    orb.location = P(62, 40, -0.005); orb.data.materials.append(glow('orb', ICE_L, 1.0, 0.6))
    bolts = Bolts(S['holder'], ICE_L, 0.06, 0.01)
    rng = random.Random(8); R = math.radians
    for f in range(FRAMES):
        base_move(S, f, -1, 0.65, 0.8)
        a = track(f, [(0, 0), (4, -24), (6, 4), (7, 0), (11, -22), (13, 5), (14, 0), (20, 0), (22, -8), (24, 0), (36, 0)])
        ch.rotation_euler = (0, 0, R(a))
        charge = window(f, 6, 18, 3) + 0.6 * math.exp(-((f - 13) / 1.5) ** 2)
        orb.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = 1 + 3 * charge
        lines = []
        if 13 <= f <= 17:
            lines += jag(P(62, 40)[:2] + (0,), P(214, 40)[:2] + (0,), rng, 0.12, 9, fork=0.35)
        if f in (6, 7, 13, 14):
            lines += jag(P(206, 36)[:2] + (0,), P(222, 70)[:2] + (0,), rng, 0.2, 5)
        bolts.set(lines)
        for o in bolts.layers: o.hide_render = not lines
        swell(S, f)
        shoot('h3', f)


def alc_h4():
    """The cart: it rolls forward and back on its rails, the flasks rattle in it a beat late, and the potions boil
    over: amber bubbles stream out of the necks and pop."""
    S = stage('h4', 'h4_base')
    flasks, fh = card('flasks', 'h4_part_flasks', S['holder'], 0.015, (130, 104))
    fizz = Balls(S['holder'], toon('fizz', AMBER, AMBER_SHADE, 0.6, 0.75), 0.05, 0.6)
    necks = [(84, 32), (128, 22), (172, 32)]
    rng = random.Random(6); seeds = [(rng.choice(necks), rng.uniform(0, 14), rng.uniform(0.09, 0.13), rng.uniform(-8, 8)) for _ in range(9)]
    R = math.radians
    for f in range(FRAMES):
        roll = track(f, [(0, 0), (6, 0.14), (12, -0.11), (18, 0.08), (24, -0.04), (30, 0.015), (36, 0)])
        S['holder'].location = (roll, 0, 0.1 + 0.15 * window(f, 2, 32, 4)); S['holder'].rotation_euler = (0, 0, R(-roll * 30))
        lag = track(f, [(0, 0), (8, 0.03), (14, -0.025), (20, 0.02), (26, -0.01), (32, 0), (36, 0)])
        fh.location.y = P(130, 104)[1] + abs(lag) * 0.8; fh.rotation_euler = (0, 0, R(lag * 120))
        balls = []
        for (nx, ny), born, r, dx in seeds:
            age = (f - 4 - born) % 18
            if f >= 4 + born:
                u = age / 18
                x, y, _ = P(nx + dx * u, ny - 70 * u)
                balls.append((x + 0.02 * math.sin(age), y, r * (1 - u * 0.6)))
        fizz.set(balls)
        swell(S, f)
        shoot('h4', f)


def alc_w():
    """The alchemist gorilla: he pulls his goggles down over his eyes with a jolt, the lenses glow emerald while he
    stares, then flips them back up in a puff of green vapour."""
    S = stage('w', 'w_base')
    gog, gh = card('goggles', 'w_part_goggles', S['holder'], 0.02, (150, 56))
    lenses = []
    for x, y in ((130, 56), (182, 52)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.11); l = bpy.context.object; l.parent = gh
        gx, gy, _ = P(150, 56); lx, ly, _ = P(x, y); l.location = (lx - gx, ly - gy, 0.01); l.scale = (1, 1, 0.1)
        l.data.materials.append(glow('lens', EMER, 1.0, 0.22)); lenses.append(l)
    puff = Balls(S['holder'], toon('vapour', (0.7, 1, 0.8), EMER_SHADE, 0.0, 0.32), 0.1, 0.6)
    R = math.radians
    for f in range(FRAMES):
        pop = track(f, [(0, 1), (5, 0.97), (8, 1.04), (12, 1), (24, 1), (26, 1.03), (29, 1), (36, 1)])
        S['holder'].scale = (pop, pop, 1); S['holder'].location.z = 0.1
        down = track(f, [(0, 0), (5, 0), (8, 0.27), (9, 0.24), (10, 0.25), (22, 0.25), (25, -0.03), (27, 0.01), (29, 0), (36, 0)])
        gh.location.y = P(150, 56)[1] - down; gh.rotation_euler = (R(-20 * window(f, 5, 9, 1) - 20 * window(f, 22, 26, 1)), 0, 0)
        on = window(f, 9, 23, 2)
        # (2026-11-15, user: the goggle effect looked odd) the glow only exists while the lenses are lit, and is a soft
        # light over the painted glass rather than a flat disc covering it
        for l in lenses:
            l.hide_render = on < 0.03
            l.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.4 * on * (0.9 + 0.1 * math.sin(f * 1.5))
        balls = []
        for k in range(8):
            u = (f - 24 - k * 0.6) / 10
            if 0 < u < 1:
                side = -1 if k % 2 else 1
                x, y, _ = P(156 + side * (30 + 40 * u), 50 - 60 * u)
                balls.append((x + 0.03 * math.sin(u * 9 + k), y, 0.035 + 0.05 * u))
        puff.set(balls)
        swell(S, f)
        shoot('w', f)


def alc_s():
    """The banana seal: it spins like a coin set on its edge (with its brass thickness showing), lands with a ring,
    and the six jewels round its rim light up one after another."""
    S = stage('s', 's_subject')
    for k in range(1, 6):
        o = art(f'edge{k}', find(SRC, 's_subject'), -0.012 * k, tint=(0.45 - 0.03 * k, 0.24 - 0.02 * k, 0.08)); o.parent = S['holder']
    back = art('back', find(SRC, 's_subject'), -0.075); back.parent = S['holder']; back.rotation_euler = (0, math.pi, 0)   # the seal's other face
    jewels = []
    for i in range(6):
        a = math.radians(-90 + 60 * i)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.05); j = bpy.context.object; j.parent = S['holder']
        j.location = P(128 + 104 * math.cos(a), 128 + 104 * math.sin(a), 0.02); j.scale = (1, 1, 0.2)
        j.data.materials.append(glow(f'jewel{i}', GOLD_L, 1.0, 0.8)); jewels.append(j)
    R = math.radians
    for f in range(FRAMES):
        base_move(S, f, 1, 0.78, 0.92)
        S['holder'].rotation_euler.y += R(track(f, [(0, 0), (5, 0), (16, 720), (36, 720)]))
        for i, j in enumerate(jewels):
            age = f - 18 - i * 1.6
            v = math.exp(-((age) / 1.6) ** 2) if age > -4 else 0
            j.hide_render = v < 0.05
            j.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = 4 * v
        shoot('s', f)


ALCHEMY_ACTS = {'h1': alc_h1, 'h2': alc_h2, 'h3': alc_h3, 'h4': alc_h4, 'w': alc_w, 's': alc_s,
                **{n: (lambda n=n: alc_low(n)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}
