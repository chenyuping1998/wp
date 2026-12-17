"""Idle acts for Volt Monster and Fang Frenzy: what a settled symbol does between spins. Executed inside
render_acts.py (shares its helpers, and acts_fang.py's card / bat / flap / show). Same contract as Mummy's
MUMMY_IDLE: 24 frames (1 s), frame 0 and 23 are the still tile, no base_move, one small beat of life.

    render_acts.py -- VoltMonsterIdle <voltSymbols> <volt_parts> <out>      (ACT_SIZE=256)
    render_acts.py -- FangFrenzyIdle  <fang_parts>  <fang_parts> <out>
"""
import math, random
import bpy

IDLE_FRAMES = 24


def idle_shoot(name, f): shoot(f'{name}_idle', f)


# ───────────────────────── Volt Monster
def vidle_h1():
    """The brain bobs once in its jar, two bubbles rise, the electrodes tick with one small spark."""
    S = stage('h1', 'h1_base')
    brain = art('brain', find(PARTS, 'h1_part_brain'), 0.03); brain.parent = S['holder']
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 1.0, 1.0), (0.45, 0.85, 0.9), 0.9, 0.75), 0.015, 0.6)
    bolts = Bolts(S['holder'], VOLT, 0.05, 0.012); rng = random.Random(3)
    for f in range(IDLE_FRAMES):
        y = track(f, [(0, 0), (3, 0), (9, 0.06), (15, -0.01), (19, 0.01), (23, 0)])
        brain.location = (0, y, 0.03); brain.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (6, -3), (13, 3), (23, 0)])))
        out = []
        for k, x in enumerate((112, 142)):
            u = (f - 3 - k * 6) / 14
            if 0 < u < 1: out.append((P(x + 5 * math.sin(u * 8), 0)[0], P(0, 200 - 90 * u)[1], 0.03 * math.sin(math.pi * u) ** 0.5))
        bubbles.set(out)
        bolts.set(jag(P(96, 58), P(160, 58), rng, 0.12, 6) if f in (11, 12) else [])
        idle_shoot('h1', f)


def vidle_h2():
    """The knife switch twitches on its hinge and a small arc snaps at the contact."""
    S = stage('h2', 'h2_base')
    hinge = bpy.data.objects.new('hinge', None); bpy.context.scene.collection.objects.link(hinge); hinge.parent = S['holder']; hinge.location = P(86, 164, 0.02)
    lever = art('lever', find(PARTS, 'h2_part_switch'), 0.0); lever.parent = hinge; lever.location = (-P(86, 164)[0], -P(86, 164)[1], 0)
    bolts = Bolts(S['holder'], VOLT, 0.05, 0.012); rng = random.Random(5); contact = P(160, 132)
    for f in range(IDLE_FRAMES):
        hinge.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (4, 0), (7, 5), (10, -2), (13, 1), (16, 0), (23, 0)])))
        lines = []
        if f in (8, 9, 10):
            for k in range(3):
                ang = rng.uniform(0, math.tau); lines += jag(contact, (contact[0] + math.cos(ang) * 0.25, contact[1] + math.sin(ang) * 0.25, 0), rng, 0.08, 4)
        bolts.set(lines)
        idle_shoot('h2', f)


def vidle_h3():
    """The flask rocks a little on its base and the cork hops in its neck."""
    S = stage('h3', 'h3_base')
    pivot = bpy.data.objects.new('pivot', None); bpy.context.scene.collection.objects.link(pivot); pivot.parent = S['holder']; pivot.location = P(128, 228)
    S['subject'].parent = pivot; S['subject'].location = (-P(128, 228)[0], -P(128, 228)[1], 0)
    cork = art('cork', find(PARTS, 'h3_part_cork'), 0.03); cork.parent = pivot; cork.location = (-P(128, 228)[0], -P(128, 228)[1], 0.03)
    for f in range(IDLE_FRAMES):
        pivot.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (3, 0), (8, 6), (13, -4), (17, 1.5), (21, 0), (23, 0)])))
        cork.location.y = -P(128, 228)[1] + 0.07 * window(f, 7, 12, 1.2) + 0.03 * window(f, 13, 16, 1)
        idle_shoot('h3', f)


def vidle_h4():
    """The battery gives one small swell, as if a charge went through it."""
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    for f in range(IDLE_FRAMES):
        swell = 0.45 * window(f, 5, 14, 3)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; bulge = math.exp(-(x * x * 0.9 + y * y * 2.2) * 1.6)
            v.co.x = x * (1 + 0.04 * swell); v.co.y = y * (1 + 0.18 * swell * bulge + 0.03 * swell)
        sub.data.update(); brightness(sub, 1 + 0.18 * swell)
        idle_shoot('h4', f)


def vidle_w():
    """The monster's hair twitches up for a moment and a thin arc jumps between his neck bolts."""
    S = stage('w', 'w_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bolts = Bolts(S['holder'], VOLT, 0.03, 0.012); rng = random.Random(7)
    for f in range(IDLE_FRAMES):
        z = window(f, 6, 14, 2) * 0.45
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; top = max(0.0, (y - 0.42) / 0.58)
            v.co.x = x + x * 0.1 * top * z; v.co.y = y + 0.14 * top * z
        sub.data.update()
        bolts.set(jag(P(88, 128), P(170, 128), rng, 0.1, 6) if 8 <= f <= 11 and f % 2 == 0 else [])
        idle_shoot('w', f)


def vidle_s():
    """The plasma inside the globe drifts: three slow tendrils, no break-out."""
    S = stage('s', 's_subject'); PLASMA = (0.86, 0.5, 1.0)
    bolts = Bolts(S['holder'], PLASMA, 0.04, 0.012); core = P(128, 101)
    for f in range(IDLE_FRAMES):
        on = window(f, 2, 21, 4); hold = random.Random(40 + f // 3); lines = []
        for k in range(3):
            ang = k * math.tau / 3 + f * 0.05 + 0.6
            end = (core[0] + math.cos(ang) * 0.42 * on, core[1] + 0.04 + math.sin(ang) * 0.4 * on, 0)
            if on > 0.1: lines += jag(core, end, hold, 0.1, 6)
        bolts.set(lines)
        idle_shoot('s', f)


VOLT_IDLE = {'h1': vidle_h1, 'h2': vidle_h2, 'h3': vidle_h3, 'h4': vidle_h4, 'w': vidle_w, 's': vidle_s}


# ───────────────────────── Fang Frenzy
def fidle_h1():
    """The coffin lid creaks open a crack on its hinge and eases shut."""
    S = stage('h1', 'coffin_body')
    lid, hinge = card('lid', 'coffin_lid', S['holder'], 0.04, (50, 128))
    for f in range(IDLE_FRAMES):
        hinge.rotation_euler = (0, math.radians(-track(f, [(0, 0), (3, 0), (9, 26), (15, 23), (20, 0), (21, 2), (23, 0)])), 0)
        idle_shoot('h1', f)


def fidle_h2():
    """The cocktail umbrella turns a quarter, the straw wags, the drink sloshes."""
    S = stage('h2', 'goblet_body')
    liquid, lh = card('liquid', 'goblet_liquid', S['holder'], 0.01, (128, 86))
    straw, sh = card('straw', 'goblet_straw', S['holder'], 0.02, (79, 84))
    umb, uh = card('umbrella', 'goblet_umbrella', S['holder'], 0.03, (163, 87))
    for f in range(IDLE_FRAMES):
        lh.rotation_euler = (0, 0, math.radians(5 * math.sin(f * 0.6) * window(f, 1, 22, 4)))
        sh.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (4, 0), (8, -5), (12, 4), (16, 0), (23, 0)])))
        uh.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (6, 0), (13, 100), (18, 88), (23, 90)]) % 360 if f < 23 else 0))
        idle_shoot('h2', f)


def fidle_h3():
    """The garlic flashes a grin and its sprout sways."""
    S = stage('h3', 'garlic_body', grid=False)
    grin, _ = card('grin', 'garlic_grin', S['holder'], 0.02)
    sp, sph = card('sprout', 'garlic_sprout', S['holder'], 0.01, (124, 92))
    for f in range(IDLE_FRAMES):
        opacity(grin, window(f, 6, 17, 2))
        sph.rotation_euler = (0, 0, math.radians(9 * math.sin(f * 0.7) * window(f, 2, 22, 4)))
        idle_shoot('h3', f)


def fidle_h4():
    """The bat gives two lazy beats of its wings and blinks."""
    S = stage('h4', 'bat_body'); S['subject'].hide_render = True
    root, hl, hr, body = bat(S['holder'], 0.0, 1.0)
    blink, _ = card('blink', 'bat_blink', root, 0.005)
    for f in range(IDLE_FRAMES):
        flap(hl, hr, f, 0.9, 22 * window(f, 2, 20, 4))
        root.location.y = 0.04 * window(f, 4, 18, 4)
        opacity(blink, 1.0 if f in (19, 20) else 0.0)
        idle_shoot('h4', f)


def fidle_w():
    """The Count tips his head back with a short laugh and recovers."""
    S = stage('w', 'w', grid=False)
    laugh, _ = card('laugh', 'w_laugh', S['holder'], 0.01)
    for f in range(IDLE_FRAMES):
        opacity(laugh, window(f, 5, 17, 2))
        S['holder'].rotation_euler.z = math.radians(1.6 * math.sin(f * 1.0) * window(f, 5, 18, 2))
        idle_shoot('w', f)


def fidle_s():
    """The moon beats its bat wings once."""
    S = stage('s', 's', grid=True); sub = S['subject']; rest = list(sub['rest'])
    for f in range(IDLE_FRAMES):
        beat = math.sin(math.pi * 2 * min(1, max(0, (f - 3) / 16))) * 0.6
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; wing = max(0.0, (abs(x) - 0.42) / 0.58)
            v.co.y = y + 0.22 * beat * wing ** 1.3; v.co.x = x * (1 - 0.05 * abs(beat) * wing)
        sub.data.update()
        idle_shoot('s', f)


FANG_IDLE = {'h1': fidle_h1, 'h2': fidle_h2, 'h3': fidle_h3, 'h4': fidle_h4, 'w': fidle_w, 's': fidle_s}
