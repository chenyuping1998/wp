"""Symbol win ACTS: each symbol performs something of its own, built in Blender from the game's own art (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_acts.py -- <game> <sprites dir> <parts dir> <out dir> [name ...]

`sprites dir` has <name>_plate / _subject / _shadow as shipped; `parts dir` has what prep_parts.py cut from the
subject (<name>_base.png, <name>_part_*.png). Nothing is redrawn: the painted layers are cards in 3D, and what is
added (lightning, liquid, bubbles, smoke) is real geometry animated frame by frame.

Volt Monster:
  w   the monster is ELECTROCUTED: he shakes, his hair stands on end, his silhouette flashes, bolts crawl over
      him and jump between his neck bolts, and he is left smoking
  h3  the flask TIPS OVER and the potion pours out in an arc, splashes on the tile and runs off; the cork is
      blown off and drops back
  h1  the brain JUMPS in its jar and bangs the lid, twice; the electrodes spark on each hit, bubbles rise
  h2  the knife switch is THROWN: contact, a burst of arcs, the current holds, the lever springs back
  h4  the battery OVERCHARGES: it swells in three pulses, arcs spit from the terminal, then it lets go
  s   the plasma globe's tendrils WHIP round inside the glass and two of them break out

36 frames at 24 fps = the 1.5 s win gesture, with its beats at 0 / 0.5 / 1.0 s; frame 0 and the frame after the
last are the still symbol. Tracks are Catmull-Rom through their keys (smooth through every key, no linear
corners); lightning deliberately re-strikes on ones or twos, which is what makes it crackle.
"""
import bpy, math, sys, os, random

args = sys.argv[sys.argv.index('--') + 1:]
GAME, SRC, PARTS, OUT, ONLY = args[0], args[1], args[2], args[3], set(args[4:])
FRAMES = 36
# frame size (px) and how many cells a frame shows; Mummy renders larger and wider so a high symbol can BREAK OUT of
# its tile over its neighbours (ACT_SIZE=256 ACT_VIEW=1.5; its SymbolFlipWin must use the same numbers)
SIZE, VIEW = int(os.environ.get('ACT_SIZE', 192)), float(os.environ.get('ACT_VIEW', 1.25))
BREAKOUT = float(os.environ.get('ACT_BREAKOUT', 0))   # 0: as before; 1: the subject swells ~25 % out of its tile
TAU = math.tau
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = SIZE; scene.render.resolution_percentage = 100
try: scene.eevee.taa_render_samples = 32
except Exception: pass


# ───────────────────────── helpers
def lin(c): return tuple(v ** 2.2 for v in c)
def P(x, y, z=0.0):
    """A point given on the art's 256 px grid (x right, y down) -> card space (2 x 2, y up)."""
    return (x / 128 - 1, 1 - y / 128, z)
def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def track(f, keys):
    """Catmull-Rom through (frame, value) keys: passes through each key with a continuous slope."""
    if f <= keys[0][0]: return keys[0][1]
    if f >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        (f0, v0), (f1, v1) = keys[i], keys[i + 1]
        if f0 <= f <= f1:
            fp, vp = keys[i - 1] if i > 0 else (f0 - (f1 - f0), v0)
            fn, vn = keys[i + 2] if i + 2 < len(keys) else (f1 + (f1 - f0), v1)
            u = (f - f0) / (f1 - f0)
            m0 = (v1 - vp) / (f1 - fp) * (f1 - f0); m1 = (vn - v0) / (fn - f0) * (f1 - f0)
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * v1 + (u ** 3 - u ** 2) * m1
def window(f, a, b, ramp=1.5): return smooth((f - a) / ramp) * smooth((b - f) / ramp)
def find(folder, stem):
    for ext in ('png', 'webp'):
        p = os.path.join(folder, f'{stem}.{ext}')
        if os.path.exists(p): return p
    return None


def art(label, path, z, grid=False, alpha=None, tint=None):
    """A painted layer as a card. The art keeps its own colours (emission). `alpha` < 1 scales its opacity through
    a node that can be animated; `tint` replaces its colour (a silhouette used as light)."""
    if grid: bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=2, location=(0, 0, z))
    else: bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z))
    o = bpy.context.object; o.name = label
    m = bpy.data.materials.new(label); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    if tint: em.inputs['Color'].default_value = (*lin(tint), 1)
    else: nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.0 if alpha is None else alpha
    nt.links.new(tex.outputs['Alpha'], mul.inputs[0])
    clear = nt.nodes.new('ShaderNodeBsdfTransparent'); cut = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], cut.inputs['Fac']); nt.links.new(clear.outputs[0], cut.inputs[1]); nt.links.new(em.outputs[0], cut.inputs[2])
    nt.links.new(cut.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    o.data.materials.append(m)
    o['rest'] = [c for v in o.data.vertices for c in v.co]
    return o
def opacity(o, value): o.data.materials[0].node_tree.nodes['Math'].inputs[1].default_value = value
def brightness(o, value): o.data.materials[0].node_tree.nodes['Emission'].inputs['Strength'].default_value = value


def glow(name, color, strength, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(color), 1); em.inputs['Strength'].default_value = strength
    if alpha < 1:
        clear = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
        nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else: nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def toon(name, color, shade, spec=0.7, alpha=1.0):
    """Two painted tones with a soft edge and one small highlight: the look of the symbol art."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); diff = N('ShaderNodeBsdfDiffuse'); rgb = N('ShaderNodeShaderToRGB'); ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'; ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 0.5
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['A'].default_value = (*lin(shade), 1); mix.inputs['B'].default_value = (*lin(color), 1)
    L(diff.outputs[0], rgb.inputs[0]); L(rgb.outputs['Color'], ramp.inputs['Fac']); L(ramp.outputs['Color'], mix.inputs['Factor'])
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.2; g_rgb = N('ShaderNodeShaderToRGB'); g_ramp = N('ShaderNodeValToRGB')
    g_ramp.color_ramp.interpolation = 'EASE'; g_ramp.color_ramp.elements[0].position = 0.7; g_ramp.color_ramp.elements[1].position = 0.84
    add = N('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['B'].default_value = (spec, spec, spec, 1)
    L(gl.outputs[0], g_rgb.inputs[0]); L(g_rgb.outputs['Color'], g_ramp.inputs['Fac']); L(mix.outputs['Result'], add.inputs['A']); L(g_ramp.outputs['Color'], add.inputs['Factor'])
    em = N('ShaderNodeEmission'); L(add.outputs['Result'], em.inputs['Color'])
    if alpha < 1:
        clear = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = alpha
        L(clear.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else: L(em.outputs[0], out.inputs['Surface'])
    return m


class Bolts:
    """Lightning: a white-hot core inside two wider, fainter sheaths (the glow), all the same jagged paths."""
    def __init__(self, parent, color, z=0.0, width=0.016):
        self.layers = []
        for k, (scale, strength, alpha) in enumerate(((1, 5.0, 1.0), (3.2, 2.2, 0.3), (7, 1.6, 0.11))):
            data = bpy.data.curves.new(f'bolt{k}', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = width * scale; data.bevel_resolution = 2; data.use_fill_caps = True
            o = bpy.data.objects.new(f'bolt{k}', data); scene.collection.objects.link(o); o.parent = parent; o.location = (0, 0, z - k * 0.004)
            data.materials.append(glow(f'boltmat{k}', (1, 1, 1) if k == 0 else color, strength, alpha)); self.layers.append(o)
    def set(self, lines, taper=True):
        for o in self.layers:
            data = o.data
            while data.splines: data.splines.remove(data.splines[0])
            for pts in lines:
                if len(pts) < 2: continue
                sp = data.splines.new('POLY'); sp.points.add(len(pts) - 1)
                for i, p in enumerate(pts):
                    sp.points[i].co = (p[0], p[1], p[2] if len(p) > 2 else 0, 1)
                    sp.points[i].radius = (1.15 - 0.85 * i / (len(pts) - 1)) if taper else 1


def jag(a, b, rng, amp=0.07, n=7, fork=None):
    """A jagged path from a to b; the middle wanders most. Optionally returns a fork off its middle."""
    dx, dy = b[0] - a[0], b[1] - a[1]; length = math.hypot(dx, dy) or 1; nx, ny = -dy / length, dx / length
    pts = []
    for i in range(n + 1):
        u = i / n; off = rng.uniform(-1, 1) * amp * math.sin(math.pi * u) * (0.6 + length * 0.5) if 0 < i < n else 0
        pts.append((a[0] + dx * u + nx * off, a[1] + dy * u + ny * off, 0))
    lines = [pts]
    if fork:
        base = pts[n // 2]; ang = math.atan2(dy, dx) + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0); fl = length * fork
        lines.append([base, (base[0] + math.cos(ang) * fl * 0.5 + rng.uniform(-.02, .02), base[1] + math.sin(ang) * fl * 0.5, 0), (base[0] + math.cos(ang) * fl, base[1] + math.sin(ang) * fl, 0)])
    return lines


_MB_COUNT = [0]
class Balls:
    """Merging blobs (metaballs): liquid, bubbles, smoke.

    Every instance gets its own name BASE (2026-11-23): Blender joins metaballs whose object names share a base
    ('balls', 'balls.001', ...) into ONE surface drawn with the first one's material — tea came out the colour of
    the steam, and an ink outline behind a fill vanished into it."""
    def __init__(self, parent, material, z=0.0, threshold=0.6):
        _MB_COUNT[0] += 1
        base = 'mb' + ''.join(chr(97 + int(c)) for c in str(_MB_COUNT[0]))
        self.data = bpy.data.metaballs.new(base); self.data.resolution = 0.035; self.data.render_resolution = 0.035; self.data.threshold = threshold
        self.o = bpy.data.objects.new(base, self.data); scene.collection.objects.link(self.o); self.o.parent = parent; self.o.location = (0, 0, z)
        self.data.materials.append(material)
    def set(self, balls):
        self.data.elements.clear()
        for x, y, r in balls:
            if r <= 0.004: continue
            e = self.data.elements.new(); e.co = (x, y, 0); e.radius = r * 2      # a metaball's visible size is about half its radius
        self.data.update_tag()


# ───────────────────────── the stage every act shares
def stage(name, subject_stem, grid=False):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 70; cam_data.sensor_width = 36
    cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, 0, VIEW / math.tan(math.atan(18 / 70)))
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (math.radians(35), math.radians(-25), 0)
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    tile = bpy.data.objects.new('tile', None); scene.collection.objects.link(tile)
    plate_path = find(PARTS, f'{name}_plate') or find(SRC, f'{name}_plate')     # low plates are made by prep_low_plates.py
    plate = art('plate', plate_path, 0.0) if plate_path else None                  # W / S are whole tiles
    if plate: plate.parent = tile
    shadow_path = find(SRC, f'{name}_shadow'); shadow = art('shadow', shadow_path, 0.02, alpha=0.5, tint=(0, 0, 0)) if shadow_path else None
    if shadow: shadow.parent = tile
    holder = bpy.data.objects.new('holder', None); scene.collection.objects.link(holder); holder.parent = tile      # everything of the subject
    subject = art('subject', find(PARTS, subject_stem) or find(SRC, subject_stem), 0.0, grid); subject.parent = holder
    return dict(tile=tile, plate=plate, shadow=shadow, holder=holder, subject=subject)


def base_move(S, f, side=1, reach=1.0, tip=1.0):
    """Out of the tile toward the camera, turning; two rebounds; home. The tile tips a third as far."""
    R = math.radians
    tx = track(f, [(0, 0), (4, 4), (10, -9), (16, 4), (23, -5), (30, 2), (36, 0)]) * tip
    ty = track(f, [(0, 0), (4, -3 * side), (10, 12 * side), (16, -8 * side), (23, 7 * side), (30, -3 * side), (36, 0)]) * tip
    depth = track(f, [(0, 0.10), (4, 0.04), (10, 0.10 + 0.5 * reach), (16, 0.34), (23, 0.10 + 0.36 * reach), (30, 0.2), (36, 0.10)])
    k = BREAKOUT
    scale = track(f, [(0, 1), (4, 0.96 - 0.02 * k), (10, 1.07 + 0.2 * k), (16, 1.02 + 0.08 * k), (23, 1.05 + 0.12 * k), (30, 1.01), (36, 1)])
    S['tile'].rotation_euler = (R(tx) * 0.35, R(ty) * 0.35, 0)
    S['holder'].location = (0, 0, depth); S['holder'].rotation_euler = (R(tx) * 0.65, R(ty) * 0.65, 0); S['holder'].scale = (scale, scale, 1)
    if S['shadow']:
        away = depth - 0.1; S['shadow'].location = (0.16 * away, -0.2 * away, 0.02); k = scale * (1 + 0.12 * away); S['shadow'].scale = (k, k, 1)
        opacity(S['shadow'], 0.5 * (1 - 0.55 * min(1, away / 0.6)))
    return depth


def shoot(name, f):
    os.makedirs(OUT, exist_ok=True); bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(OUT, f'{name}_{f:02d}.png'); bpy.ops.render.render(write_still=True)


# ───────────────────────── Volt Monster
VOLT = (0.55, 1.0, 0.92)

def volt_w():
    """Electrocuted."""
    S = stage('w', 'w_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    flash = art('flash', find(SRC, 'w_subject'), 0.012, grid=True, alpha=0.0, tint=(0.75, 1.0, 0.97)); flash.parent = S['holder']
    bolts = Bolts(S['holder'], VOLT, 0.03); far = Bolts(S['holder'], VOLT, 0.035, 0.012)
    smoke = Balls(S['holder'], toon('smoke', (0.62, 0.66, 0.7), (0.36, 0.4, 0.48), 0.2, 0.8), 0.02)
    rng = random.Random(3)
    body = [P(88, 128), P(170, 128), P(128, 30), P(52, 178), P(204, 178), P(128, 152), P(128, 228), P(72, 236), P(188, 236)]
    for f in range(FRAMES):
        base_move(S, f, 1, 0.8, 0.8)
        z = window(f, 6, 21)                               # the current is on
        odd = f % 2
        S['holder'].location.x = 0.035 * z * (1 if odd else -1); S['holder'].rotation_euler.z = math.radians(1.6) * z * (1 if odd else -1)
        # hair on end: everything above the brow is pulled up and fans out, twitching
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; top = max(0.0, (y - 0.42) / 0.58)     # card space: the hair is above y = 0.42
            v.co.x = x + x * 0.16 * top * z; v.co.y = y + 0.2 * top * z * (0.82 + 0.18 * (1 if odd else -1))
        sub.data.update()
        for v, w in zip(flash.data.vertices, sub.data.vertices): v.co = w.co   # the flash follows the raised hair
        flash.data.update()
        # a short, half-strength flash of his own silhouette on one frame in three: he stays readable
        opacity(flash, 0.5 * z if (z > 0.4 and f % 3 == 0) else 0.0)
        brightness(sub, 1.0 + 0.45 * z * odd)
        lines = []
        if z > 0.3:
            # between the neck bolts, arching over the head, every frame; then wherever it finds a path
            arch = jag(P(88, 128), P(128, 4 + rng.uniform(-6, 10)), rng, 0.08, 5)[0] + jag(P(128, 6), P(170, 128), rng, 0.08, 5)[0][1:]
            lines.append(arch)
            for _ in range(4):
                a, b = rng.sample(body, 2); lines += jag(a, b, rng, 0.09, 6, fork=0.3 if rng.random() < 0.5 else None)
        bolts.set(lines)
        # a few leave him altogether
        out = []
        if z > 0.5 and f % 3 != 2:
            for _ in range(3):
                a = rng.choice(body); ang = rng.uniform(0, TAU); out += jag(a, (a[0] + math.cos(ang) * 0.8, a[1] + math.sin(ang) * 0.8, 0), rng, 0.1, 6, fork=0.35)
        far.set(out)
        # left smoking: three puffs rise off his head and thin out
        puffs = []
        for k in range(3):
            u = (f - 20 - k * 2.5) / 13
            if 0 < u < 1: puffs.append((P(128 + (k - 1) * 22, 40)[0] + 0.08 * math.sin(u * 5 + k), P(0, 40)[1] + 0.55 * u, 0.13 * math.sin(math.pi * u) ** 0.7))
        smoke.set(puffs)
        shoot('w', f)


def volt_h3():
    """The potion pours out."""
    S = stage('h3', 'h3_base')
    pivot = bpy.data.objects.new('pivot', None); scene.collection.objects.link(pivot); pivot.parent = S['holder']; pivot.location = P(128, 228)
    S['subject'].parent = pivot; S['subject'].location = (-P(128, 228)[0], -P(128, 228)[1], 0)
    cork = art('cork', find(PARTS, 'h3_part_cork'), 0.03); cork.parent = S['holder']
    drops = art('drops', find(PARTS, 'h3_part_drops'), 0.02); drops.parent = S['holder']
    liquid = Balls(S['holder'], toon('potion', (0.5, 0.96, 0.14), (0.14, 0.58, 0.1), 0.85), 0.04, 0.55)
    rng = random.Random(5)
    tilt_keys = [(0, 0), (4, -7), (11, 40), (22, 42), (29, -5), (33, 1.5), (36, 0)]      # degrees, + = tips to the left
    px, py = P(128, 228)[0], P(128, 228)[1]
    def mouth(a):                                          # the flask's mouth, as the flask tips about its base
        mx, my = P(128, 124)[0] - px, P(128, 124)[1] - py
        return (px + mx * math.cos(a) - my * math.sin(a), py + mx * math.sin(a) + my * math.cos(a))
    emitted = []
    for e in range(11, 25):
        a = math.radians(track(e, tilt_keys)); m = mouth(a)
        for k in range(3):
            speed = 1.5 + rng.uniform(-0.25, 0.35) - 0.03 * (e - 11)
            emitted.append(dict(f=e + k / 3, x=m[0], y=m[1], vx=-math.sin(a) * speed + rng.uniform(-0.1, 0.1), vy=math.cos(a) * speed, r=rng.uniform(0.07, 0.115)))
    FLOOR = -0.84
    for f in range(FRAMES):
        base_move(S, f, -1, 0.6, 0.7)
        a = math.radians(track(f, tilt_keys)); pivot.rotation_euler = (0, 0, a)
        # the cork is blown off as it tips, tumbles, and drops back into place at the end
        u = smooth((f - 8) / 6) * smooth((34 - f) / 5)
        cork.location = (-0.42 * u + 0.05 * math.sin(f * 0.5) * u, 0.3 * math.sin(math.pi * min(1, max(0, (f - 8) / 26))) ** 0.6 * (1 if u > 0 else 0), 0.03)
        cork.rotation_euler = (0, 0, math.radians(track(f, [(0, 0), (8, 0), (14, 150), (22, 235), (30, 350), (34, 360), (36, 360)])))
        vis = 1 - smooth((f - 7) / 2) + smooth((f - 32) / 3); opacity(drops, max(0, min(1, vis)))
        blobs = []
        for b in emitted:
            age = (f - b['f']) / 24
            if age < 0: continue
            x = b['x'] + b['vx'] * age; y = b['y'] + b['vy'] * age - 0.5 * 9.0 * age * age
            drain = 1 - smooth((f - 27) / 7)               # it runs off the tile
            if y <= FLOOR:                                  # landed: it spreads and slides away along the floor
                since = age - (b['vy'] + math.sqrt(max(0, b['vy'] ** 2 + 2 * 9.0 * (b['y'] - FLOOR)))) / 9.0
                blobs.append((x - 0.25 * min(0.5, max(0, since)), FLOOR + 0.02, b['r'] * 0.8 * drain))
            else: blobs.append((x, y, b['r'] * drain))
        liquid.set(blobs)
        shoot('h3', f)


def volt_h1():
    """The brain jumps and bangs the lid."""
    S = stage('h1', 'h1_base')
    brain = art('brain', find(PARTS, 'h1_part_brain'), 0.03); brain.parent = S['holder']
    bubbles = Balls(S['holder'], toon('bubble', (0.86, 1.0, 1.0), (0.45, 0.85, 0.9), 0.9, 0.75), 0.015, 0.6)
    bolts = Bolts(S['holder'], VOLT, 0.05, 0.014); rng = random.Random(9)
    seeds = [(rng.uniform(100, 156), rng.uniform(0, 1), rng.uniform(0.022, 0.04)) for _ in range(9)]
    c = P(128, 156)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.55, 0.6)
        # up to the lid (0.21 of a card is the headroom in the jar), flatten against it, drop, and again, lower
        y = track(f, [(0, 0), (4, -0.035), (9, 0.2), (11, 0.2), (15, 0.0), (20, 0.15), (22, 0.15), (27, -0.01), (31, 0.01), (36, 0)])
        hit = window(f, 9, 11.5, 1) + 0.7 * window(f, 20, 22.5, 1)
        sx, sy = 1 + 0.13 * hit - 0.04 * window(f, 5, 8, 1), 1 - 0.16 * hit + 0.07 * window(f, 5, 8, 1)       # stretched going up, squashed on the lid
        rot = math.radians(track(f, [(0, 0), (5, -6), (10, 9), (16, -7), (21, 6), (28, -2), (36, 0)]))
        brain.scale = (sx, sy, 1); brain.rotation_euler = (0, 0, rot)
        # scale and turn about the brain's own centre, not the card's
        ox, oy = c[0] * (1 - sx), c[1] * (1 - sy)
        brain.location = (ox + 0.0, oy + y, 0.03)
        S['subject'].location = (0.02 * hit * (1 if f % 2 else -1), 0.012 * hit, 0)        # the jar rattles on each hit
        rise = []
        for x, phase, r in seeds:
            u = (f / 30 + phase) % 1; rise.append((P(x + 6 * math.sin(u * 9 + x), 0)[0], P(0, 205 - 95 * u)[1], r * math.sin(math.pi * u) ** 0.5 * (1 + 0.8 * hit)))
        bubbles.set(rise)
        lines = []
        if hit > 0.25:
            lines += jag(P(86, 58), P(170, 58), rng, 0.16, 7, fork=0.35)
            lines += jag(P(86, 58), P(128, 30 + rng.uniform(-10, 14)), rng, 0.08, 5) + jag(P(170, 58), P(128, 26), rng, 0.08, 5)
        bolts.set(lines)
        shoot('h1', f)


def volt_h2():
    """The switch is thrown."""
    S = stage('h2', 'h2_base')
    hinge = bpy.data.objects.new('hinge', None); scene.collection.objects.link(hinge); hinge.parent = S['holder']; hinge.location = P(86, 164, 0.02)
    lever = art('lever', find(PARTS, 'h2_part_switch'), 0.0); lever.parent = hinge; lever.location = (-P(86, 164)[0], -P(86, 164)[1], 0)
    bolts = Bolts(S['holder'], VOLT, 0.05); rng = random.Random(13); contact = P(160, 132)
    for f in range(FRAMES):
        base_move(S, f, -1, 0.5, 0.7)
        # raised a little first, slammed down (36 degrees to the contacts), a bounce, held live, then sprung back up
        a = track(f, [(0, 0), (4, 10), (9, -36), (11, -32), (13, -36), (24, -36), (29, 6), (33, -1.5), (36, 0)])
        hinge.rotation_euler = (0, 0, math.radians(a))
        bang = window(f, 9, 15, 1); live = window(f, 12, 25, 2)
        S['holder'].location.x += 0.03 * bang * (1 if f % 2 else -1); S['holder'].location.y -= 0.025 * window(f, 9, 11, 0.8)
        lines = []
        if bang > 0.2:
            for k in range(7):
                ang = k * TAU / 7 + rng.uniform(-0.3, 0.3); r = (0.45 + 0.5 * rng.random()) * bang
                lines += jag(contact, (contact[0] + math.cos(ang) * r, contact[1] + math.sin(ang) * r, 0), rng, 0.09, 5, fork=0.4 if k % 2 else None)
        if live > 0.3 and f % 2 == 0:
            lines += jag(P(148, 128), P(190, 106), rng, 0.12, 5) + jag(P(122, 150), P(160, 132), rng, 0.1, 4)
        bolts.set(lines)
        shoot('h2', f)


def volt_h4():
    """Overcharge."""
    S = stage('h4', 'h4_subject', grid=True); sub = S['subject']; rest = list(sub['rest'])
    bolts = Bolts(S['holder'], VOLT, 0.05); rng = random.Random(17); terminal = P(234, 128)
    for f in range(FRAMES):
        base_move(S, f, 1, 0.5, 0.6)
        # three swells, each bigger and held longer, then it lets go
        swell = 0.5 * window(f, 6, 10, 1.5) + 0.75 * window(f, 12, 17, 1.5) + 1.0 * window(f, 19, 26, 1.5)
        for i, v in enumerate(sub.data.vertices):
            x, y = rest[i * 3], rest[i * 3 + 1]; bulge = math.exp(-(x * x * 0.9 + y * y * 2.2) * 1.6)      # most in the middle of the cell
            v.co.x = x * (1 + 0.05 * swell) + 0.0; v.co.y = y * (1 + 0.2 * swell * bulge + 0.04 * swell)
        sub.data.update()
        brightness(sub, 1 + 0.3 * swell * (f % 2))
        shake = swell * 0.02 * (1 if f % 2 else -1); S['holder'].location.x += shake
        lines = []
        if swell > 0.25:
            for k in range(2 + int(swell * 4)):
                ang = rng.uniform(-1.3, 1.3); r = (0.3 + 0.6 * rng.random()) * swell
                lines += jag(terminal, (terminal[0] + math.cos(ang) * r, terminal[1] + math.sin(ang) * r, 0), rng, 0.1, 5, fork=0.4 if rng.random() < 0.5 else None)
            if swell > 0.7: lines += jag(P(40, 128), P(232, 128 + rng.uniform(-30, 30)), rng, 0.2, 8)          # all the way along the case
        bolts.set(lines)
        shoot('h4', f)


def volt_s():
    """The plasma breaks out of the globe."""
    S = stage('s', 's_subject'); PLASMA = (0.86, 0.5, 1.0)
    bolts = Bolts(S['holder'], PLASMA, 0.04, 0.014); out = Bolts(S['holder'], PLASMA, 0.045, 0.018); rng = random.Random(21)
    core = P(128, 101); R = 0.5
    for f in range(FRAMES):
        base_move(S, f, 1, 0.7, 0.8)
        on = window(f, 2, 33, 2)
        lines = []
        hold = random.Random(21 + f // 2)                   # the tendrils re-strike on twos
        for k in range(6):
            ang = k * TAU / 6 + f * 0.11 + hold.uniform(-0.25, 0.25)
            end = (core[0] + math.cos(ang) * R * on, core[1] + 0.04 + math.sin(ang) * R * 0.98 * on, 0)
            lines += jag(core, end, hold, 0.13, 6, fork=0.3 if k % 2 else None)
        bolts.set(lines)
        breaks = []
        for beat, ang in ((10, 2.5), (22, 0.6)):
            u = window(f, beat - 1, beat + 6, 1.5)
            if u > 0.2: breaks += jag(core, (core[0] + math.cos(ang) * (0.6 + 0.55 * u), core[1] + math.sin(ang) * (0.6 + 0.55 * u), 0), rng, 0.12, 7, fork=0.4)
        out.set(breaks)
        brightness(S['subject'], 1 + 0.25 * (window(f, 9, 14, 1.5) + window(f, 21, 26, 1.5)))
        shoot('s', f)


def volt_low(name):
    """One shared act for every low symbol: the letter is CHARGED. It is pressed down, springs out toward the
    camera and turns a full circle (stacked copies give it a real edge, seen as it turns), and as it lands the
    four rivets fire into it and it lights up from inside; one small rebound and it is home."""
    S = stage(name, f'{name}_letter')
    letter = S['subject']
    # thickness: copies behind the face, darker toward the back, so the turning letter shows an edge
    edge = []
    for k in range(1, 7):
        o = art(f'edge{k}', find(SRC, f'{name}_letter'), -0.012 * k, tint=(0.08 + 0.02 * k, 0.12 + 0.02 * k, 0.15 + 0.02 * k))
        o.parent = S['holder']; edge.append(o)
    lit = art('lit', find(SRC, f'{name}_letter'), 0.004, alpha=0.0, tint=(0.62, 1.0, 0.93)); lit.parent = S['holder']
    bolts = Bolts(S['holder'], VOLT, 0.03, 0.014); rng = random.Random(sum(map(ord, name)))
    rivets = [P(45, 45), P(211, 45), P(45, 211), P(211, 211)]
    R = math.radians
    for f in range(FRAMES):
        depth = track(f, [(0, 0.1), (4, 0.03), (11, 0.62), (17, 0.1), (20, 0.06), (25, 0.24), (30, 0.1), (36, 0.1)])
        spin = track(f, [(0, 0), (4, -8), (11, 200), (17, 360), (36, 360)])
        sx = track(f, [(0, 1), (4, 1.12), (8, 0.9), (17, 1.0), (19, 1.14), (22, 0.96), (25, 1.0), (30, 1.03), (36, 1)])
        sy = track(f, [(0, 1), (4, 0.84), (8, 1.12), (17, 1.0), (19, 0.86), (22, 1.06), (25, 1.0), (30, 0.98), (36, 1)])
        tip = track(f, [(0, 0), (4, 3), (11, -6), (17, 5), (22, -2), (28, 1), (36, 0)])
        S['tile'].rotation_euler = (R(tip) * 0.5, R(tip) * 0.3, 0)
        S['holder'].location = (0, 0, depth); S['holder'].rotation_euler = (0, R(spin), R(tip) * 0.4); S['holder'].scale = (sx, sy, 1)
        if S['shadow']:
            away = depth - 0.1; S['shadow'].location = (0.16 * away, -0.2 * away, 0.02); k = 1 + 0.15 * away; S['shadow'].scale = (k, k, 1)
            opacity(S['shadow'], 0.5 * (1 - 0.6 * min(1, away / 0.5)))
        charge = window(f, 16, 26, 1.2)
        opacity(lit, (0.75 if f % 2 else 0.45) * charge + 0.25 * window(f, 7, 12, 1.5))
        lines = []
        if charge > 0.3:
            for rv in rivets:
                if rng.random() < 0.75: lines += jag(rv, (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0), rng, 0.1, 6, fork=0.3 if rng.random() < 0.4 else None)
        bolts.set(lines)
        shoot(name, f)


# each game's acts live in their own file, run in this module so they share the helpers above
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1]))
sys.path.insert(0, HERE)
exec(open(os.path.join(HERE, 'acts_mummy.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_fang.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_idle_vf.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_boost.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_neon.py'), encoding='utf-8').read(), globals())      # Go Bananeon (11-15)
exec(open(os.path.join(HERE, 'acts_alchemy.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_putt_saucer.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(HERE, 'acts_jade.py'), encoding='utf-8').read(), globals())   # Jade Teahouse (11-23)   # Putt + Saucer Monkey (11-22)   # Go Banalchemy (11-15)   # stronger object acting (11-15)

ACTS = {'JadeTeahouse': JADE_ACTS, 'JadeTeahouseIdle': JADE_IDLE, 'PuttMonkey': PUTT_ACTS, 'PuttMonkeyIdle': PUTT_IDLE, 'SaucerMonkey': SAUCER_ACTS, 'SaucerMonkeyIdle': SAUCER_IDLE, 'GoBananeon': NEON_ACTS, 'GoBanalchemy': ALCHEMY_ACTS, 'FangFrenzy': FANG_ACTS, 'MummyMayhem': MUMMY_ACTS, 'MummyMayhemIdle': MUMMY_IDLE, 'VoltMonsterIdle': VOLT_IDLE, 'FangFrenzyIdle': FANG_IDLE, 'VoltMonster': {'w': volt_w, 'h3': volt_h3, 'h1': volt_h1, 'h2': volt_h2, 'h4': volt_h4, 's': volt_s, **{n: (lambda n=n: volt_low(n)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}}
for name, act in ACTS[GAME].items():
    if ONLY and name not in ONLY: continue
    act(); print('ACT_DONE', name)
