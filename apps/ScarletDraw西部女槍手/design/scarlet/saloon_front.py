"""The saloon seen from the street, for the opening (SaloonEntry.svelte): three pictures through one camera, so they come apart
in depth when it walks up: `wall` (with an empty doorway), `porch` (columns, balcony, steps, road) and `inside`.
`leaf` is the left one of its two batwing doors, hinge on the left, 1 x 1.9 m, seen square on; the right one is its mirror.
Lanterns and dust are the game's own sprites.

E:/Blender/blender.exe -b --factory-startup -P design/scarlet/saloon_front.py -- <out folder> <percent> [wall|porch|inside|leaf ...]
Metres; the street is at z 0, the front wall at y 0, the camera 15 m before it. 16 x 10.5 m of it (z -1.75 to 8.75) fill the picture.
"""
import math
import random
import sys

import bpy

ARG = sys.argv[sys.argv.index("--") + 1:]
OUT, PCT, WANT = ARG[0], int(ARG[1]), ARG[2:] or ["wall", "porch", "inside", "leaf"]
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = {}
for n in ("wall", "porch", "inside", "leaf"):
    COL[n] = bpy.data.collections.new(n)
    S.collection.children.link(COL[n])
layer = "wall"


def material(name, a, b, grain=(1, 1, 1), scale=3.0, rough=.55, bump=.25, chips=None, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    g, mp = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = grain
    L.new(g.outputs["Position"], mp.inputs["Vector"])
    oi, off = N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    L.new(mp.outputs[0], off.inputs[0])
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 37
    L.new(oi.outputs["Random"], mul.inputs[0])
    L.new(mul.outputs[0], off.inputs[1])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Distortion"].default_value = scale, 7, .7
    L.new(off.outputs[0], nz.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .32, .68
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*a, 1), (*b, 1)
    L.new(nz.outputs["Fac"], r.inputs[0])
    hsv = N.new("ShaderNodeHueSaturation")        # no two boards alike
    v = N.new("ShaderNodeMapRange")
    v.inputs[3].default_value, v.inputs[4].default_value = .74, 1.2
    L.new(oi.outputs["Random"], v.inputs[0])
    L.new(v.outputs[0], hsv.inputs["Value"])
    L.new(r.outputs[0], hsv.inputs["Color"])
    col = hsv.outputs[0]
    if chips:                                      # bare wood where the paint has gone
        n2, r2, mix = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeMixRGB")
        n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = scale * 1.6, 9
        L.new(off.outputs[0], n2.inputs["Vector"])
        r2.color_ramp.elements[0].position, r2.color_ramp.elements[1].position = .66, .7
        L.new(n2.outputs["Fac"], r2.inputs[0])
        L.new(r2.outputs[0], mix.inputs[0])
        L.new(col, mix.inputs[1])
        mix.inputs[2].default_value = (*chips, 1)
        col = mix.outputs[0]
    L.new(col, p.inputs["Base Color"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .03
    L.new(nz.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs[0], p.inputs["Normal"])
    return m


def glow(name, color, k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*[c * .3 for c in color], 1)
    p.inputs["Emission Color"].default_value, p.inputs["Emission Strength"].default_value = (*color, 1), k
    return m


RED = material("red", (.20, .012, .012), (.47, .035, .022), (.35, 1, 9), 3.2, .5, .3, (.33, .15, .07))
GOLD = material("trim", (.30, .115, .028), (.64, .31, .085), (.6, 1, 5), 3, .42, .2)
GOLDV = material("trimv", (.30, .115, .028), (.64, .31, .085), (6, 6, .5), 3, .42, .2)
DECK = material("deck", (.16, .075, .035), (.42, .22, .10), (.5, 8, 5), 3, .6, .35)
DARK = material("dark", (.05, .02, .012), (.15, .06, .03), (.5, 5, 5), 3, .5, .2)
SAND = material("sand", (.30, .12, .055), (.62, .29, .13), (1, 1, 1), 1.1, .95, .5)
BRASS = material("brass", (.55, .30, .07), (.95, .62, .2), (1, 1, 1), 4, .3, .05, None, .55)


def done(o, mat, bevel=.012):
    o.data.materials.clear()
    o.data.materials.append(mat)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    COL[layer].objects.link(o)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    return o


def box(x0, x1, y0, y1, z0, z1, mat, bevel=.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(location=False, scale=True)
    return done(o, mat, bevel)


def mesh(verts, faces, mat, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new("m")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("m", me)
    S.collection.objects.link(o)
    if smooth:
        for f in me.polygons:
            f.use_smooth = True
    return done(o, mat, bevel)


def lathe(x, y, z0, z1, profile, mat, n=20):
    """profile: (share of the height, radius)"""
    V, F = [], []
    for t, r in profile:
        for i in range(n):
            a = 2 * math.pi * i / n
            V.append((x + r * math.cos(a), y + r * math.sin(a), z0 + (z1 - z0) * t))
    for j in range(len(profile) - 1):
        for i in range(n):
            F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    return mesh(V, F, mat, 0, True)


def slab(pts, y0, y1, mat, bevel=.012):
    """an outline in x z, as thick as y0..y1"""
    n = len(pts)
    V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return mesh(V, F, mat, bevel)


def band(line, w, y0, y1, mat):
    """a moulding of width w along a line in x z"""
    up, dn = [], []
    for i, (x, z) in enumerate(line):
        ax, az = line[max(0, i - 1)]
        bx, bz = line[min(len(line) - 1, i + 1)]
        L = math.hypot(bx - ax, bz - az)
        nx, nz = -(bz - az) / L, (bx - ax) / L
        up.append((x + nx * w / 2, z + nz * w / 2))
        dn.append((x - nx * w / 2, z - nz * w / 2))
    return slab(up + dn[::-1], y0, y1, mat, .01)


DOOR = (-1.0, 1.0, .45, 3.0)
WINDOWS = [(-4.35, -2.95, 1.2, 2.95), (2.95, 4.35, 1.2, 2.95), (-3.95, -2.75, 4.35, 5.95), (-.62, .62, 4.35, 5.95), (2.75, 3.95, 4.35, 5.95)]
W = 5.3


def front():
    global layer
    layer = "wall"
    z = .45
    while z < 6.5:                                  # the boards of the front, cut where something is let in
        h = .19
        cuts = sorted((a, b) for a, b, lo, hi in [DOOR, *WINDOWS] if lo < z + h - .02 and hi > z + .02)
        x = -W
        for a, b in [*cuts, (W, W)]:
            while x < a - .01:
                e = min(a, x + random.uniform(1.7, 3.2))
                e = a if a - e < .35 else e
                o = box(x + .004, e - .004, -.03 - random.random() * .012, .06, z + .006, z + h - .004, RED, .008)
                o.rotation_euler[0] = -.045
                x = e
            x = max(x, b)
        z += h
    for s in (-1, 1):
        box(s * W - .13, s * W + .13, -.1, .1, .4, 6.6, GOLDV)
    lit = glow("lit", (1.0, .36, .05), .95)
    for a, b, lo, hi in WINDOWS:
        box(a, b, .05, .08, lo, hi, lit, 0)
        box(a - .02, a + (b - a) * .24, .02, .05, lo, hi, DARK, .02)          # curtains
        box(b - (b - a) * .24, b + .02, .02, .05, lo, hi, DARK, .02)
        for s in (a, b):
            box(s - .09, s + .09, -.11, .05, lo - .02, hi + .02, GOLDV)
        box(a - .2, b + .2, -.2, .05, lo - .15, lo, GOLD)
        m = (a + b) / 2
        arc = [(m + (b - a + .36) / 2 * math.sin(t), hi + .02 + .24 * math.cos(t)) for t in [(-1 + 2 * i / 14) * math.pi / 2 for i in range(15)]]
        slab(arc, -.14, .05, GOLD)
        band(arc, .1, -.2, .05, GOLD)
        for i in range(1, 3):
            box(a + (b - a) * i / 3 - .022, a + (b - a) * i / 3 + .022, -.05, .03, lo, hi, GOLDV, .006)
        for i in range(1, 4):
            box(a, b, -.05, .03, lo + (hi - lo) * i / 4 - .02, lo + (hi - lo) * i / 4 + .02, GOLD, .006)
    a, b, lo, hi = DOOR
    for s in (-1, 1):                               # the doorway
        box(s * 1.13 - .14, s * 1.13 + .14, -.16, .35, lo, hi, GOLDV, .02)
        box(s * 1.13 - .18, s * 1.13 + .18, -.2, .1, lo, lo + .38, GOLDV, .02)
        box(s * 1.13 - .19, s * 1.13 + .19, -.22, .1, hi - .16, hi + .02, GOLD, .02)
    arc = [(1.42 * math.sin(t), hi + .42 * math.cos(t)) for t in [(-1 + 2 * i / 24) * math.pi / 2 for i in range(25)]]
    slab(arc, -.14, .3, RED)
    band(arc, .15, -.24, .12, GOLD)
    box(-1.45, 1.45, -.2, .3, hi - .02, hi + .11, GOLD, .02)
    for i in range(-9, 10):                         # the sun's rays over the door
        t = i / 9 * 1.32
        band([(.16 * math.sin(t), hi + .13 + .05 * math.cos(t)), (1.2 * math.sin(t), hi + .13 + .25 * math.cos(t))], .035, -.18, -.1, GOLD)
    box(-W, W, -2.35, 0, .33, .45, DECK, .01)
    for i in range(22):                             # deck boards run toward us
        x = -W + i * 2 * W / 22
        box(x + .008, x + 2 * W / 22 - .008, -2.3, 0, .44, .47, DECK, .006)
    for i in range(18):                             # the ceiling under the balcony
        box(-W, W, -2.3 + i * .128, -2.3 + i * .128 + .12, 3.78, 3.82, DECK, .006)
    # cornice, and the false front above it
    for z0, z1, out in ((6.5, 6.72, .22), (6.72, 6.84, .36), (6.84, 6.94, .46)):
        box(-W - out, W + out, -out, .2, z0, z1, GOLD, .02)
    for i in range(34):
        x = -W + .1 + i * (2 * W - .2) / 33
        box(x - .06, x + .06, -.34, -.18, 6.56, 6.73, GOLDV, .01)
    top = [(-3.3, 6.94), (-3.3, 7.42), (-2.55, 7.42)] + [(2.55 * math.sin(t), 7.42 + .98 * math.cos(t)) for t in [(-1 + 2 * i / 24) * math.pi / 2 for i in range(1, 24)]] + [(2.55, 7.42), (3.3, 7.42), (3.3, 6.94)]
    slab(top, -.02, .18, RED)
    z = 6.95
    while z < 8.3:
        half = 3.3 if z < 7.35 else 2.55 * math.sqrt(max(0, 1 - ((z + .1 - 7.42) / .98) ** 2))
        if half > .2:
            box(-half, half, -.06, 0, z + .006, z + .185, RED, .01).rotation_euler[0] = -.045
        z += .19
    band(top, .17, -.16, .2, GOLD)
    for s in (-1, 1):
        lathe(s * 3.3, .02, 7.48, 8.05, [(0, .13), (.1, .16), (.2, .07), (.45, .16), (.62, .17), (.8, .1), (.9, .03), (1, .0)], GOLDV)
    image = bpy.data.images.load("E:/stake/proposals/ScarletDraw西部女槍手/cels/SD-D-crest.png")
    w, h = image.size
    me = mesh([(-1.5, -.2, 0), (1.5, -.2, 0), (1.5, -.2, 3 * h / w), (-1.5, -.2, 3 * h / w)], [(0, 1, 2, 3)], RED)
    me.location[2] = 7.05
    uv = me.data.uv_layers.new()
    for q, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        q.uv = c
    m = bpy.data.materials.new("crest")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    t = N.new("ShaderNodeTexImage")
    t.image = image
    L.new(t.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    L.new(t.outputs[1], N["Principled BSDF"].inputs["Alpha"])
    L.new(t.outputs[0], N["Principled BSDF"].inputs["Emission Color"])
    N["Principled BSDF"].inputs["Emission Strength"].default_value = .35
    me.data.materials[0] = m
    star = [((.3 if i % 2 == 0 else .125) * math.sin(i * math.pi / 5), 7.05 + 3 * h / w * .56 + (.3 if i % 2 == 0 else .125) * math.cos(i * math.pi / 5)) for i in range(10)]
    slab(star, -.3, -.2, BRASS, .012)


def porch():
    global layer
    layer = "porch"
    box(-W - .3, W + .3, -2.55, -2.3, 3.62, 3.9, GOLD, .03)
    box(-W - .36, W + .36, -2.62, -2.28, 3.88, 3.98, GOLD, .02)
    box(-W - .3, W + .3, -2.58, -2.34, 3.52, 3.62, GOLD, .02)
    post = [(0, .1), (.02, .17), (.05, .17), (.07, .11), (.1, .19), (.14, .2), (.2, .13), (.24, .115), (.3, .16), (.5, .15), (.72, .11), (.76, .105), (.78, .16), (.82, .16), (.84, .11), (.88, .11), (.9, .18), (.95, .19), (.97, .2), (1, .2)]
    for x in (-W, -2.15, 2.15, W):
        box(x - .24, x + .24, -2.68, -2.2, .36, .62, GOLDV, .03)
        box(x - .19, x + .19, -2.63, -2.25, .62, 1.2, GOLDV, .025)
        box(x - .125, x + .125, -2.645, -2.6, .72, 1.1, RED, .01)
        box(x - .235, x + .235, -2.67, -2.21, 1.2, 1.28, GOLD, .02)
        lathe(x, -2.44, 1.28, 3.34, post, GOLDV, 28)
        box(x - .19, x + .19, -2.63, -2.25, 3.34, 3.52, GOLD, .02)
        for s in (-1, 1):                           # carved brackets
            if abs(x) > 5 and s * x > 0:
                continue
            a = [(x + s * .1, 3.5), (x + s * .98, 3.5), (x + s * .96, 3.4)] + [(x + s * (.96 - .8 * math.sin(t)), 2.62 + .78 * math.cos(t)) for t in [i / 12 * math.pi / 2 for i in range(1, 12)]] + [(x + s * .1, 2.62)]
            slab(a if s > 0 else a[::-1], -2.47, -2.41, GOLD, .015)
            for cx, cz, r0 in ((.33, 3.24, .2), (.62, 3.36, .11), (.2, 2.92, .1)):
                sp = [(x + s * (cx + r0 * (1 - k / 26) * math.cos(k * .42)), cz + r0 * (1 - k / 26) * math.sin(k * .42)) for k in range(24)]
                band(sp, .035, -2.52, -2.46, GOLDV)
    rail = [(0, .05), (.06, .05), (.1, .03), (.16, .06), (.3, .075), (.45, .045), (.6, .03), (.72, .05), (.78, .03), (.84, .05), (1, .05)]
    box(-W - .2, W + .2, -2.52, -2.36, 4.06, 4.14, GOLD, .015)
    box(-W - .24, W + .24, -2.56, -2.32, 4.86, 4.97, GOLD, .02)
    for i in range(45):
        x = -W + i * 2 * W / 44
        if min(abs(x - c) for c in (-W, -2.15, 2.15, W)) > .15:
            lathe(x, -2.44, 4.14, 4.86, rail, GOLDV, 12)
    for x in (-W, -2.15, 2.15, W):
        box(x - .13, x + .13, -2.57, -2.31, 3.98, 5.05, GOLDV, .02)
        lathe(x, -2.44, 5.05, 5.36, [(0, .09), (.15, .06), (.3, .1), (.6, .125), (.85, .08), (1, 0)], GOLDV)
    for i in range(44):                             # the face of the deck, then the steps
        x = -W - .1 + i * (2 * W + .2) / 44
        if abs(x + .12) > 1.55:
            box(x + .005, x + (2 * W + .2) / 44 - .005, -2.4, -2.34, 0, .4, DECK, .008)
    box(-W - .1, W + .1, -2.46, -2.3, .36, .47, GOLD, .015)
    for i in range(3):
        box(-1.62, 1.62, -2.36 - .36 * (i + 1), -2.3, .0, .33 - .11 * i, DARK, .01)
        box(-1.7, 1.7, -2.4 - .36 * (i + 1), -2.34 - .36 * i, .33 - .11 * i - .05, .345 - .11 * i, DECK, .015)
    o = mesh([(-14, -14, 0), (14, -14, 0), (14, -2.3, 0), (-14, -2.3, 0)], [(0, 1, 2, 3)], SAND)
    o.modifiers.clear()
    for _ in range(46):
        x, y = random.uniform(-9, 9), random.uniform(-8.5, -3.6)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(.03, .1), location=(x, y, .01))
        o = bpy.context.object
        o.scale = (1.4, 1, .6)
        done(o, SAND, 0)


def inside():
    global layer
    layer = "inside"
    back = material("panel", (.10, .03, .018), (.28, .095, .045), (5, 5, .6), 3, .45, .2)
    for i in range(30):
        box(-4.5 + i * .3 + .005, -4.5 + (i + 1) * .3 - .005, 7.0, 7.1, .45, 4.4, back, .012)
    for i in range(30):
        box(-4.5 + i * .3 + .005, -4.5 + (i + 1) * .3 - .005, .05, 7, .4, .45, DECK, .006)
    box(-4.5, 4.5, .1, 7, 4.3, 4.4, DARK, 0)
    for s in (-1, 1):
        box(s * 4.5 - .05, s * 4.5 + .05, .1, 7, .45, 4.4, back, 0)
    box(-2.6, 2.6, 5.1, 5.7, .45, 1.5, DARK, .03)    # the bar
    box(-2.75, 2.75, 5.0, 5.8, 1.5, 1.6, GOLD, .03)
    for i in range(6):
        box(-2.45 + i * .82, -1.75 + i * .82, 5.05, 5.12, .62, 1.4, back, .03)
    bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=5, location=(0, 4.92, .72), rotation=(0, math.pi / 2, 0))
    done(bpy.context.object, BRASS, 0)
    for s in (-1, 1):
        box(s * 2.3 - .14, s * 2.3 + .14, 6.55, 7, 1.0, 3.9, GOLDV, .03)
    box(-2.6, 2.6, 6.45, 7, 3.85, 4.05, GOLD, .03)
    box(-1.0, 1.0, 6.95, 7.0, 2.0, 3.6, glow("mirror", (1, .42, .12), .16), 0)
    for a, b in ((-1.1, 1.1),):
        for x in (a, b):
            box(x - .06, x + .06, 6.85, 7, 1.9, 3.7, GOLDV, .02)
        box(a, b, 6.85, 7, 3.62, 3.76, GOLD, .02)
    glass = [material(f"g{i}", tuple(v * .35 for v in c), c, (1, 1, 1), 2, .12, 0) for i, c in enumerate(((.5, .2, .03), (.06, .22, .07), (.45, .05, .03), (.7, .42, .1)))]
    shape = [(0, .07), (.55, .075), (.68, .03), (.94, .025), (1, .03)]
    for z in (1.95, 2.6, 3.25):
        for s in (-1, 1):
            box(min(s * 1.15, s * 2.2), max(s * 1.15, s * 2.2), 6.6, 7, z - .05, z, GOLD, .01)
            for i in range(6):
                lathe(s * (1.28 + i * .165), 6.75, z, z + random.uniform(.34, .5), shape, random.choice(glass), 14)
    for x in (-.8, -.45, .6):
        lathe(x, 5.35, 1.6, 2.02, shape, random.choice(glass), 14)
    for x, y in ((-1.9, 3.1), (1.95, 3.4)):           # tables
        lathe(x, y, .45, 1.2, [(0, .34), (.05, .3), (.1, .08), (.9, .07), (1, .1)], DARK)
        bpy.ops.mesh.primitive_cylinder_add(radius=.62, depth=.06, location=(x, y, 1.23), vertices=40)
        done(bpy.context.object, GOLD, .01)
    bulb = glow("bulb", (1, .62, .22), 26)
    for x, y, z in ((-1.25, 4.2, 3.2), (1.25, 4.2, 3.2), (0, 2.3, 3.35)):
        lathe(x, y, z, z + .34, [(0, .34), (.3, .3), (.8, .09), (1, .05)], BRASS, 28)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.1, location=(x, y, z + .02))
        done(bpy.context.object, bulb, 0)
        box(x - .012, x + .012, y - .012, y + .012, z + .3, 4.35, DARK, 0)
        light(f"in{x}", "POINT", (x, y, z - .22), 130, (1, .55, .22), .18)


def leaf():
    """stiles and rails of the saloon's own wood, slats between them, a red panel with a brass star"""
    global layer
    layer = "leaf"
    wave = lambda x: 1.62 + .26 * (.5 + .5 * math.cos(min(1, x / .86) * math.pi)) + (.05 if x > .86 else 0)  # noqa: E731
    xs = [i / 24 for i in range(25)]
    box(0, .13, -.04, .04, .06, 1.88, GOLDV, .02)
    box(.87, 1, -.04, .04, .06, 1.66, GOLDV, .02)
    slab([(x, wave(x) - .2) for x in xs] + [(x, wave(x)) for x in xs[::-1]], -.045, .045, GOLD, .015)
    band([(x, wave(x) - .02) for x in xs], .06, -.07, .05, GOLD)
    slab([(x, .2 - .0) for x in xs] + [(x, .02 + .05 * math.cos(x * 2 * math.pi)) for x in xs[::-1]], -.045, .045, GOLD, .015)
    box(.1, .9, -.05, .05, .62, .74, GOLD, .015)
    for i in range(10):                             # the slats
        z = .79 + i * .083
        if z < wave(.5) - .2:
            o = box(.12, .88, -.012, .012, z - .05, z + .05, DARK if i % 2 else DECK, .005)
            o.rotation_euler[0] = -.62
    box(.11, .89, -.01, .02, .18, .64, RED, .01)
    for a, b, c, d in ((.15, .85, .22, .255), (.15, .85, .57, .605), (.15, .185, .257, .568), (.815, .85, .257, .568)):
        box(a, b, -.035, .0, c, d, GOLD, .008)
    slab([(.5 + r * math.sin(i * math.pi / 5), .412 + r * math.cos(i * math.pi / 5)) for i in range(10) for r in [.125 if i % 2 == 0 else .052]], -.05, -.01, BRASS, .01)
    box(.885, .985, -.055, -.035, .98, 1.3, BRASS, .012)
    for z in (.34, 1.5):                            # hinges
        box(-.02, .2, -.06, -.035, z - .035, z + .035, BRASS, .012)
        lathe(-.012, -.05, z - .09, z + .09, [(0, 0), (.08, .026), (.5, .022), (.92, .026), (1, 0)], BRASS, 14)
        for x in (.07, .16):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.014, location=(x, -.06, z))
            done(bpy.context.object, BRASS, 0)


def light(name, kind, at, power, color, size):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = power, color
    if kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = at
    S.collection.objects.link(o)
    return o


front()
porch()
inside()
leaf()
sun = light("sun", "SUN", (0, 0, 0), 4.3, (1, .55, .26), .035)
sun.rotation_euler = (math.radians(66), 0, math.radians(-38))   # low over our left shoulder
rim = light("rim", "SUN", (0, 0, 0), 1.1, (.75, .3, .55), .3)
rim.rotation_euler = (math.radians(60), 0, math.radians(58))
for x in (-2.95, 2.95):                                          # where the game hangs its lanterns
    light(f"lamp{x}", "POINT", (x, -1.5, 2.75), 70, (1, .52, .18), .12)
light("door", "POINT", (0, .8, 2.2), 55, (1, .5, .17), .3)
S.world = bpy.data.worlds.new("w")
S.world.use_nodes = True
S.world.node_tree.nodes["Background"].inputs[0].default_value = (.34, .10, .16, 1)
S.world.node_tree.nodes["Background"].inputs[1].default_value = .75
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.location, cam.rotation_euler = (0, -15, 1.75), (math.pi / 2, 0, 0)
cam.data.sensor_width, cam.data.lens = 16, 15                    # 16 m wide at the wall
cam.data.shift_y = (3.5 - 1.75) / 16                            # upright walls: the lens is shifted, not tilted
R = S.render
R.engine, R.resolution_x, R.resolution_y, R.resolution_percentage, R.film_transparent = "CYCLES", 2240, 1470, PCT, True
R.image_settings.file_format, R.image_settings.color_mode = "PNG", "RGBA"
S.view_settings.view_transform, S.view_settings.look = "Standard", "None"
S.cycles.samples, S.cycles.use_denoising = (64 if PCT == 100 else 40), True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("CUDA",):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                S.cycles.device = "GPU"
                print("device", kind)
                break
        except TypeError:
            pass
except KeyError:
    pass
for n in WANT:
    for c, k in COL.items():
        for o in k.objects:
            o.visible_camera = c == n
            # the room is lit by its own lamps, the street by the evening
            o.hide_render = (c if c in ("inside", "leaf") else "front") != (n if n in ("inside", "leaf") else "front")
    for o in S.objects:
        if o.type == "LIGHT":
            o.hide_render = (n == "inside") != o.name.startswith("in")
    S.world.node_tree.nodes["Background"].inputs[1].default_value = .12 if n == "inside" else .5
    if n == "leaf":                                # its own camera: square on, no perspective
        cam.data.type, cam.data.ortho_scale, cam.data.shift_y = "ORTHO", 2.04, 0
        cam.location = (.5, -5, .95)
        R.resolution_x, R.resolution_y = 560, 1000
    R.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
