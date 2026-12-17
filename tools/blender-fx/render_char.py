"""Character effects rendered in Blender, laid over the game's Spine character (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_char.py -- <character canvas png> <out dir> <spec json>

The camera frames the character's own delivery canvas (the full-canvas layer art, 1024x1536 for the mascot-rig
template), so every effect lands on the body in the same coordinates the rig was built from.
  aura   24 frames, loop, quarter size: lightning crawling over the body. The paths are picked inside the
         character's silhouette (read from its alpha), so they run along arms and torso and never over empty air;
         one arc holds between the two neck bolts the whole time, re-striking on twos.
  smoke  20 frames, once, around the top of the head: three cartoon puffs rise, swell and thin away.
spec json: { "bolts": [[x, y], [x, y]], "head": [x, y], "style": "bolts" | "wisps", "smoke": [r, g, b] } in canvas pixels.
  style wisps: instead of lightning, pale-green spirit wisps curl round the body (a curse), smooth and soft.
"""
import bpy, math, sys, os, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1])))
from ghost import Ghost

a = sys.argv[sys.argv.index('--') + 1:]
CANVAS, OUT, SPEC = a[0], a[1], json.loads(open(a[2], encoding='utf-8').read())
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 24
except Exception: pass
scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True; scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4

img = bpy.data.images.load(CANVAS); W, H = img.size
small = img.copy(); small.scale(W // 8, H // 8)
px = list(small.pixels); sw, sh = small.size
inside = [((i % sw) * 8 + 4, H - ((i // sw) * 8 + 4)) for i in range(sw * sh) if px[i * 4 + 3] > 0.6]   # canvas px, y down
S = 1 / 256                                            # canvas px -> scene units: the canvas is 4 x 6 units
def P(x, y, z=0.0): return ((x - W / 2) * S, (H / 2 - y) * S, z)

cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam.location = (0, 0, 10)


def lin(c): return tuple(v ** 2.2 for v in c)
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


def curves(width, layers):
    objs = []
    for k, (scale, color, strength, alpha) in enumerate(layers):
        data = bpy.data.curves.new(f'c{k}', 'CURVE'); data.dimensions = '3D'; data.bevel_depth = width * scale; data.bevel_resolution = 2; data.use_fill_caps = True
        o = bpy.data.objects.new(f'c{k}', data); scene.collection.objects.link(o); o.location.z = -k * 0.01
        data.materials.append(glow(f'm{k}', color, strength, alpha)); objs.append(o)
    return objs
def set_lines(objs, lines):
    for o in objs:
        d = o.data
        while d.splines: d.splines.remove(d.splines[0])
        for pts in lines:
            sp = d.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts): sp.points[i].co = (*p, 1); sp.points[i].radius = 1.15 - 0.8 * i / (len(pts) - 1)
def jag(p, q, rng, amp, n=8):
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
    return [(p[0] + dx * i / n + nx * (rng.uniform(-1, 1) * amp * math.sin(math.pi * i / n) if 0 < i < n else 0),
             p[1] + dy * i / n + ny * (rng.uniform(-1, 1) * amp * math.sin(math.pi * i / n) if 0 < i < n else 0), 0) for i in range(n + 1)]


def shoot(name, f, w, h, ortho, centre):
    scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.resolution_percentage = 100
    cam_data.ortho_scale = ortho; cam.location = (centre[0], centre[1], 10)
    scene.render.filepath = os.path.join(OUT, f'{name}_{f:02d}.png'); bpy.ops.render.render(write_still=True)


# a key light for everything below (the souls' two painted tones come from it)
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN')); scene.collection.objects.link(key); key.data.energy = 3; key.rotation_euler = (math.radians(30), math.radians(-30), 0)

# ───────── aura
VOLT = (0.55, 1.0, 0.92)
STYLE = SPEC.get('style', 'bolts')
bolts = curves(0.011, [(1, (1, 1, 1), 5, 1.0), (2.6, VOLT, 2.6, 0.4), (5.5, VOLT, 1.8, 0.13)]) if STYLE == 'bolts' else         curves(0.022, [(1, (0.72, 1.0, 0.86), 1.8, 0.4), (3, (0.45, 1.0, 0.75), 1.4, 0.16), (6.5, (0.45, 1.0, 0.75), 1.1, 0.06)])
b0, b1 = [P(*b) for b in SPEC['bolts']]
WISPS = [dict(phase=k * math.tau / 4, height=0.9 + 0.35 * k, speed=1 if k % 2 else -1, r=1.0 + 0.15 * k) for k in range(4)]
GHOSTS = [Ghost(None, 0.19 - 0.015 * k) for k in range(4)] if STYLE == 'wisps' else []
if GHOSTS:
    for o in bolts: o.hide_render = True
cx, cy = P(W / 2, H * 0.55)[0], P(W / 2, H * 0.55)[1]
for f in range(24 if STYLE == 'wisps' else 0):
    lines = []
    t = f / 24
    for k, w_ in enumerate(WISPS):                       # each soul is born at the feet, spirals up round the body and fades at the head
        life = (t + k / len(WISPS)) % 1
        fade = math.sin(math.pi * life) ** 1.2
        pts = []
        for i in range(12):
            u = i / 11                                  # tail -> head; the tail lags along the orbit, and waves
            a = w_['phase'] + w_['speed'] * (life * math.tau * 1.3 - (1 - u) * 1.1)
            pts.append((cx + math.cos(a) * w_['r'], cy - 1.9 + life * 2.6 - (1 - u) * 0.35 + 0.06 * math.sin(u * 7 + f * 0.8), math.sin(a) * 0.6 + 0.2))
        GHOSTS[k].set(pts, fade, blink=(f + k * 5) % 24 in (11, 12))
    shoot('aura', f, W // 4, H // 4, W * S, (0, 0))
for f in range(24 if STYLE == 'bolts' else 0):
    rng = random.Random(1000 + f // 2)                  # re-strikes on twos
    lines = []
    mid = ((b0[0] + b1[0]) / 2, max(b0[1], b1[1]) + 0.22 + rng.uniform(-0.06, 0.1), 0)
    lines.append(jag(b0, mid, rng, 0.07, 6) + jag(mid, b1, rng, 0.07, 6)[1:])
    inset = set(inside)
    for _ in range(9):                                  # body crawlers: a short hop to a nearby point, inside the silhouette
        x, y = rng.choice(inside); q = min((rng.choice(inside) for _ in range(16)), key=lambda c: abs(math.hypot(c[0] - x, c[1] - y) - 150))
        pts = jag(P(x, y), P(*q), rng, 0.08, 7)
        lines.append(pts)
    for _ in range(2):                                  # a couple of short sparks leave the body
        x, y = rng.choice(inside); ang = rng.uniform(0, math.tau); r = rng.uniform(60, 110)
        lines.append(jag(P(x, y), P(x + math.cos(ang) * r, y + math.sin(ang) * r), rng, 0.06, 5))
    set_lines(bolts, lines)
    shoot('aura', f, W // 4, H // 4, W * S, (0, 0))
for o in bolts: o.hide_render = True
for g in GHOSTS:
    g.set([], 0)

# ───────── smoke
mball = bpy.data.metaballs.new('smoke'); mball.resolution = 0.012; mball.render_resolution = 0.012
mo = bpy.data.objects.new('smoke', mball); scene.collection.objects.link(mo)
m = bpy.data.materials.new('smoke'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); diff = nt.nodes.new('ShaderNodeBsdfDiffuse'); rgb = nt.nodes.new('ShaderNodeShaderToRGB'); ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.interpolation = 'EASE'; ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[1].position = 0.45
SMOKE = SPEC.get('smoke', [0.8, 0.82, 0.84]); SHADE = [c * 0.55 for c in SMOKE]
ramp.color_ramp.elements[0].color = (*lin(SHADE), 1); ramp.color_ramp.elements[1].color = (*lin(SMOKE), 1)
em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(diff.outputs[0], rgb.inputs[0]); nt.links.new(rgb.outputs['Color'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
nt.links.new(em.outputs[0], out.inputs['Surface'])      # opaque: the game fades it (a blended metaball renders with hatching)
mball.materials.append(m)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (math.radians(30), math.radians(-30), 0)
head = P(*SPEC['head']); rng = random.Random(7)
puffs = [dict(dx=(k - 1) * 0.2, delay=k * 2.2, r=0.12 - 0.015 * abs(k - 1), wob=rng.uniform(0, 6)) for k in range(3)]
for f in range(20):
    mball.elements.clear()
    for p in puffs:
        u = (f - p['delay']) / (20 - p['delay'])
        if u <= 0: continue
        size = p['r'] * math.sin(math.pi * min(1, u * 1.2)) ** 0.6 * (1 - u ** 3)
        for j in range(3):                               # each puff is a small cluster, so it reads lumpy
            e = mball.elements.new(); e.co = (head[0] + p['dx'] + 0.05 * math.sin(u * 5 + p['wob'] + j * 2) + 0.06 * (j - 1), head[1] + 0.05 + 0.85 * u + 0.04 * math.cos(j * 2.1), 0)
            e.radius = max(0.001, size * (1.6 if j == 0 else 1.1) * 2)
    shoot('smoke', f, 192, 192, 1.6, (head[0], head[1] + 0.55))
print('CHAR_DONE')
