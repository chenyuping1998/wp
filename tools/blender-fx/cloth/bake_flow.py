"""Bandage cloth, simulated in Blender: each loose bandage of the mascot is a cloth strip pinned at its anchor,
carried through every body animation along the anchor path sampled by sample_anchors.mjs, and thrown about by
it. The pin weights fall off toward the free end and act as a SOFT goal (the drawn rest shape), so the strip
keeps its painted look and only the inertia shows: it lags when the body moves off, overshoots when it stops,
and settles. Headless:

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/cloth/bake_flow.py -- <anchors.json> <out.json> [anim ...]

Output: for each animation and each chain, per frame, the translate offsets (x, y) of chain bones 0..5 in the
anchor's frame (the chain bones carry no rotation, so their frame is the anchor's), relative to the setup pose.
write_flow.py turns them into Spine timelines.
"""
import bpy, json, math, sys

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, ONLY = args[0], args[1], set(args[2:])
S = 0.01                     # Spine px -> Blender m: a 192 px strip is ~2 m
BONES, SEG = 6, 32           # each chain: 6 bones, 32 px apart (flow_*_0..5)
COLS = BONES * 2 + 1         # cloth resolution: a vertex every 16 px
HALF_W = 9                   # strip half width, px
PIN = [1.0, 1.0, 0.7, 0.5, 0.37, 0.28, 0.22, 0.17, 0.14, 0.11, 0.09, 0.08, 0.07]   # soft goal along the strip
GRAVITY = 2.2                # m/s^2: light linen, mostly held by the goal

data = json.load(open(SRC, encoding='utf-8'))
FPS = data['fps']
scene = bpy.context.scene
scene.render.fps = FPS
scene.gravity = (0.0, -GRAVITY, 0.0)


def decompose(m):
    a, b, c, d, x, y = m
    return (x * S, y * S), math.atan2(c, a), (math.hypot(a, c), math.hypot(b, d) * (1 if a * d - b * c >= 0 else -1))


def to_local(m, px, py):
    """A world point (Spine px) into the anchor's frame."""
    a, b, c, d, x, y = m
    det = a * d - b * c; dx, dy = px - x, py - y
    return ((d * dx - b * dy) / det, (-c * dx + a * dy) / det)


def strip(name):
    verts, faces = [], []
    for i in range(COLS):
        for j, w in enumerate((-HALF_W, HALF_W)): verts.append((i * SEG / 2 * S, w * S, 0.0))
    for i in range(COLS - 1): faces.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name='pin')
    for i in range(COLS):
        vg.add([i * 2, i * 2 + 1], PIN[i], 'REPLACE')
    return ob


def bake(name, anim):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    frames = anim['frames']; n = len(frames)
    scene.frame_start, scene.frame_end = 1, n
    rigs = []
    for anchor in data['anchors']:
        holder = bpy.data.objects.new(anchor, None); scene.collection.objects.link(holder)
        for f, fr in enumerate(frames):
            (x, y), rot, (sx, sy) = decompose(fr[anchor])
            holder.location = (x, y, 0); holder.rotation_euler = (0, 0, rot); holder.scale = (sx, sy, 1)
            holder.keyframe_insert('location', frame=f + 1); holder.keyframe_insert('rotation_euler', frame=f + 1); holder.keyframe_insert('scale', frame=f + 1)
        ob = strip(anchor + '_cloth'); ob.parent = holder
        mod = ob.modifiers.new('cloth', 'CLOTH'); st = mod.settings
        st.quality = 10; st.mass = 0.3; st.air_damping = 1.5
        st.tension_stiffness = st.compression_stiffness = 60; st.shear_stiffness = 20; st.bending_stiffness = 1.2
        st.tension_damping = st.compression_damping = 8; st.bending_damping = 0.8
        st.vertex_group_mass = 'pin'; st.pin_stiffness = 0.45
        mod.point_cache.frame_start, mod.point_cache.frame_end = 1, n
        rigs.append((anchor, ob))
    out = {a: [] for a in data['anchors']}
    for f in range(1, n + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for anchor, ob in rigs:
            ev = ob.evaluated_get(dg); mw = ev.matrix_world; vs = ev.data.vertices
            m = frames[f - 1][anchor]
            pts = []
            for i in range(0, COLS, 2):                      # the bone joints: every other column
                p = (mw @ vs[i * 2].co + mw @ vs[i * 2 + 1].co) / 2
                pts.append(to_local(m, p.x / S, p.y / S))
            t = [pts[0][0], pts[0][1]]
            for i in range(1, BONES):
                t += [pts[i][0] - pts[i - 1][0] - SEG, pts[i][1] - pts[i - 1][1]]
            out[anchor].append([round(v, 2) for v in t])
    return out


result = {'fps': FPS, 'lead': data['lead'], 'anchors': data['anchors'], 'animations': {}}
for name, anim in data['animations'].items():
    if ONLY and name not in ONLY: continue
    result['animations'][name] = {'loop': anim['loop'], 'duration': anim['duration'], 'offsets': bake(name, anim)}
    print('BAKED', name, len(anim['frames']))
json.dump(result, open(OUT, 'w', encoding='utf-8'))
