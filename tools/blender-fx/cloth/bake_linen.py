"""The hanging linen of the tomb backgrounds, simulated as cloth in Blender (headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/cloth/bake_linen.py -- <parts.json> <out.json>

parts.json: [{"id", "w", "h", "swag"}] in background-plate pixels. Each piece is a cloth sheet the size of its
painted cut-out, sewn along the top (a swag also at both sides), held near its painted shape by a soft goal and
blown by a draught that gusts on the game's own period (GUST_PERIOD, 11 s): a slow push, then a slower
release, over a light constant breeze. Two periods are simulated and the second is kept; its last frames are
eased into its first so it loops. Written out as per-frame offsets of a coarse grid (the game spreads them
over the mesh it draws with): int8 in half pixels, base64.
"""
import bpy, base64, json, math, sys

args = sys.argv[sys.argv.index('--') + 1:]
PARTS, OUT = json.load(open(args[0], encoding='utf-8')), args[1]
S = 0.01
COLS, ROWS = 8, 10
FPS, PERIOD = 12, 11.0
N = round(FPS * PERIOD)
SEAM = 8
LIFT = 0.35
scene = bpy.context.scene
scene.render.fps = FPS
scene.gravity = (0.0, -9.81, 0.0)


def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def gust(t):
    """Matches tombWind's shape: a 1.4 s push, a 3.3 s release, quiet for the rest of the 11 s."""
    c = t % PERIOD
    g = smooth(c / 1.4) if c < 1.4 else (1 - smooth((c - 1.4) / 3.3) if c < 4.7 else 0.0)
    return 0.32 + 0.8 * g


def bake(part):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    w, h, swag = part['w'], part['h'], part['swag']
    verts = [(c / COLS * w * S, -r / ROWS * h * S, 0.0) for r in range(ROWS + 1) for c in range(COLS + 1)]
    faces = [(r * (COLS + 1) + c, r * (COLS + 1) + c + 1, (r + 1) * (COLS + 1) + c + 1, (r + 1) * (COLS + 1) + c) for r in range(ROWS) for c in range(COLS)]
    me = bpy.data.meshes.new('linen'); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new('linen', me); scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name='pin')
    for r in range(ROWS + 1):
        for c in range(COLS + 1):
            v = r / ROWS; u = c / COLS
            if r == 0: weight = 1.0
            elif swag and c in (0, COLS) and r <= ROWS * 0.35: weight = 1.0      # tied up at its two supports
            else:
                # the soft goal: firm near the seams, loose where the cloth hangs free
                free = smooth((v - 0.05) / 0.95) * (math.sin(math.pi * u) ** 1.5 if swag else 1.0)
                weight = 0.55 - 0.42 * free
            vg.add([r * (COLS + 1) + c], weight, 'REPLACE')
    mod = ob.modifiers.new('cloth', 'CLOTH'); st = mod.settings
    st.quality = 8; st.mass = 0.12; st.air_damping = 1.2
    st.tension_stiffness = st.compression_stiffness = 15; st.shear_stiffness = 5; st.bending_stiffness = 0.15
    st.vertex_group_mass = 'pin'; st.pin_stiffness = 0.6
    st.effector_weights.gravity = 0.25
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, 2 * N
    # the draught: blows to the right and a little out of the wall, so the cloth billows as well as swings
    bpy.ops.object.effector_add(type='WIND', location=(0, 0, 0)); field = bpy.context.object
    field.rotation_euler = (0, math.radians(40), 0)          # local Z: half across (+X), half into the sheet: cloth feels wind through its normal
    fs = field.field; fs.flow = 0.6; fs.noise = 0.6; fs.seed = part['seed']
    for f in range(1, 2 * N + 1):
        fs.strength = part['strength'] * gust((f - 1) / FPS + part['delay'])
        field.keyframe_insert('field.strength', frame=f)
    rest = [(c / COLS * w, r / ROWS * h) for r in range(ROWS + 1) for c in range(COLS + 1)]
    frames = []
    for f in range(1, 2 * N + 1):
        scene.frame_set(f)
        if f <= N: continue
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); mw = ev.matrix_world
        cur = []
        for i, v in enumerate(ev.data.vertices):
            p = mw @ v.co
            # billowing toward the viewer (z) reads as a lift: the plate is seen from a little below
            cur += [p.x / S - rest[i][0], -p.y / S - rest[i][1] - LIFT * p.z / S]
        frames.append(cur)
    for k in range(SEAM):                                     # ease the tail into the head so it loops
        a = (k + 1) / (SEAM + 1); i = len(frames) - SEAM + k
        frames[i] = [x * (1 - a) + y * a for x, y in zip(frames[i], frames[0])]
    flat = bytes(max(-127, min(127, round(v * 2))) & 0xFF for fr in frames for v in fr)
    peak = max(abs(v) for fr in frames for v in fr)
    return {'cols': COLS, 'rows': ROWS, 'fps': FPS, 'frames': len(frames), 'data': base64.b64encode(flat).decode(), 'peak': round(peak, 1)}


out = {}
for part in PARTS:
    out[part['id']] = bake(part)
    print('LINEN', part['id'], 'peak px', out[part['id']]['peak'])
json.dump(out, open(OUT, 'w', encoding='utf-8'))
