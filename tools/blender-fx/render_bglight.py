"""Background light passes, rendered in Blender from the games' own paintings (run headless):

    E:/Blender/blender.exe -b --factory-startup --python tools/blender-fx/render_bglight.py -- <job> <work dir>

Jobs
  volt_storm   Volt Monster's window. The painted sky crop is put on a plane with a bump taken from its own shading
               and relit by flash lights inside the clouds, so the PAINTED clouds light up; a branching bolt (a curve
               with an emission shader) is rendered as a second pass. Three 24-frame strikes: a near bolt, a far bolt
               behind the keep, and sheet lightning with no bolt.
  volt_floor   The light the window throws into the lab when it flashes: a wall with the window's glass cut out of
               it (pixel-exact, from the glass mask) under a steep sun, landing on the floor in the painting's
               perspective. One still; the game drives its brightness from the strike.
  fang_shafts  Fang Frenzy's moonlight through the tall left window: a wall with the glass cut out, a sun behind it
               and a scattering volume in the hall, so the tracery and the candelabra cast real shafts. Drifting
               cloud and dust (noise on a circular path, so the 32 frames loop) make the shafts breathe.
  fang_candles The candelabras' flicker on the stone round them: the painting relit by three warm point lights per
               candelabra, 24 looping frames.
Masks and crops come from prep in pack_bglight.py (same folder). Output is luminance on black; pack_bglight.py
composites, masks and packs it.
"""
import bpy, math, sys, random
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['volt_storm', 'E:/stake/tmp/bgfx']
JOB, WORK = args[0], args[1]
TAU = math.tau
scene = bpy.context.scene


def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    try: scene.eevee.taa_render_samples = 32
    except Exception: pass
    scene.world = bpy.data.worlds.new('black'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    scene.render.use_border = False; scene.render.use_crop_to_border = False


def camera(ortho=False):
    d = bpy.data.cameras.new('cam'); d.type = 'ORTHO' if ortho else 'PERSP'
    c = bpy.data.objects.new('cam', d); scene.collection.objects.link(c); scene.camera = c
    return c, d


def shoot(path, w, h, pct=100):
    scene.render.resolution_x = w; scene.render.resolution_y = h; scene.render.resolution_percentage = pct
    scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial')
    build(nt, out); return m


def diffuse(color):
    def b(nt, out):
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (*color, 1)
        nt.links.new(d.outputs[0], out.inputs['Surface'])
    return b


def emission(color, strength):
    def b(nt, out):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
        nt.links.new(e.outputs[0], out.inputs['Surface'])
    return b


def add_obj(name, verts, faces, material=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if material: o.data.materials.append(material)
    return o


def mask_wall(mask_path, box, to_world, outer, material, thick=0.03):
    """A wall at y=0 with the glass cut out of it. Pixels of the crop where the mask is dark are wall (run-length
    merged into quads), and four slabs fill the rest of `outer` round the crop. Given depth so shadows are solid."""
    img = bpy.data.images.load(mask_path); w, h = img.size; px = list(img.pixels)
    verts, faces = [], []
    def quad(x0, z0, x1, z1):
        i = len(verts)
        verts.extend([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (x0, thick, z0), (x1, thick, z0), (x1, thick, z1), (x0, thick, z1)])
        faces.extend([(i, i + 1, i + 2, i + 3), (i + 4, i + 7, i + 6, i + 5), (i, i + 4, i + 5, i + 1), (i + 1, i + 5, i + 6, i + 2), (i + 2, i + 6, i + 7, i + 3), (i + 3, i + 7, i + 4, i)])
    for row in range(h):                    # image rows run bottom-up in Blender
        py = box[1] + (h - 1 - row); run = None
        for col in range(w + 1):
            solid = col < w and px[(row * w + col) * 4] < 0.5
            if solid and run is None: run = col
            if not solid and run is not None:
                (x0, z1), (x1, z0) = to_world(box[0] + run, py), to_world(box[0] + col, py + 1)
                quad(x0, z0, x1, z1); run = None
    (cx0, cz1), (cx1, cz0) = to_world(box[0], box[1]), to_world(box[2], box[3])
    X0, Z0, X1, Z1 = outer
    quad(X0, Z0, cx0, Z1); quad(cx1, Z0, X1, Z1); quad(cx0, cz1, cx1, Z1); quad(cx0, Z0, cx1, cz0)
    return add_obj('wall', verts, faces, material)


def sun(direction, strength, angle_deg, color=(1, 1, 1)):
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = strength; d.angle = math.radians(angle_deg); d.color = color
    o = bpy.data.objects.new('sun', d); scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o


# ───────────────────────── Volt: the storm in the window
# Per scene: the crop (prep writes <crop>.png), its size in px, the render size, how far a bolt may wander sideways,
# and each strike's geometry in crop px. The timing curves are shared (STRIKE_CURVES).
STRIKE_CURVES = {
    'near': dict(cloud=[.10, .22, 1.0, .72, .38, .86, .62, .42, .30, .21, .15, .11, .08, .06, .14, .22, .1, .05, .03, .02, 0, 0, 0, 0],
                 bolt_k=[.25, .4, 1.0, .5, .16, .9, .5, .24, .1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], grow=[.35, .75] + [1] * 22),
    'far': dict(cloud=[.06, .16, .7, .45, .2, .1, .52, .34, .2, .12, .07, .04, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                bolt_k=[.15, .3, .75, .3, .08, 0, .6, .25, .08, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], grow=[.4, .8] + [1] * 22),
    'sheet': dict(cloud=[.05, .14, .35, .6, .42, .25, .5, .7, .45, .28, .18, .12, .26, .18, .1, .06, .03, .01, 0, 0, 0, 0, 0, 0],
                  bolt_k=[0] * 24, grow=[1] * 24),
}
STORM_SCENES = {
    'base': dict(crop='volt_crop', size=(220, 536), res=(165, 402), clamp=(14, 205), prefix='', geo={
        'near': dict(bolt=((150, -20), (132, 520), 11, 0.085), branches=[(0.22, 0.9, 120), (0.38, -0.7, 90), (0.55, 0.6, 80), (0.7, -0.9, 60)],
                     lights=[(150, 90, 0.9, 1.0), (60, 160, 1.4, 0.45), (170, 260, 0.8, 0.5)], width=0.011),
        'far': dict(bolt=((64, 120), (50, 470), 5, 0.09), branches=[(0.3, -0.8, 60), (0.5, 0.8, 50)],
                    lights=[(70, 170, 1.2, 0.8), (150, 120, 1.6, 0.3)], width=0.0075),
        'sheet': dict(bolt=None, branches=[], lights=[(120, 120, 1.8, 0.8), (50, 60, 1.4, 0.55), (180, 230, 1.6, 0.5)], width=0)}),
    # the broken wall in the free-spins hall: a wide, short opening, the keep on the left
    'feature': dict(crop='volt_feature_crop', size=(380, 230), res=(285, 173), clamp=(60, 300), prefix='feature_', geo={
        'near': dict(bolt=((222, -10), (214, 186), 21, 0.08), branches=[(0.3, 0.9, 55), (0.5, -0.8, 45), (0.68, 0.7, 35)],
                     lights=[(215, 50, 0.9, 1.0), (110, 70, 1.3, 0.45), (275, 110, 0.8, 0.4)], width=0.011),
        'far': dict(bolt=((128, 20), (112, 130), 8, 0.09), branches=[(0.45, -0.8, 30)],
                    lights=[(115, 55, 1.1, 0.8), (230, 50, 1.4, 0.3)], width=0.0075),
        'sheet': dict(bolt=None, branches=[], lights=[(170, 55, 1.6, 0.8), (90, 90, 1.3, 0.5), (255, 40, 1.4, 0.5)], width=0)}),
    # the hold-and-spin window: the base window's shape, smaller
    'hold': dict(crop='volt_hold_crop', size=(210, 390), res=(158, 293), clamp=(28, 180), prefix='hold_', geo={
        'near': dict(bolt=((140, -15), (126, 380), 31, 0.085), branches=[(0.24, 0.9, 85), (0.42, -0.7, 65), (0.6, 0.6, 55)],
                     lights=[(138, 70, 0.9, 1.0), (60, 120, 1.3, 0.45), (150, 190, 0.8, 0.5)], width=0.0105),
        'far': dict(bolt=((62, 95), (52, 340), 6, 0.09), branches=[(0.35, -0.8, 45)],
                    lights=[(66, 130, 1.1, 0.8), (140, 90, 1.5, 0.3)], width=0.0072),
        'sheet': dict(bolt=None, branches=[], lights=[(110, 90, 1.7, 0.8), (50, 50, 1.3, 0.55), (160, 170, 1.5, 0.5)], width=0)}),
}


def volt_storm(which='base'):
    reset()
    cfg = STORM_SCENES[which]; PW, PH = cfg['size']; RW, RH = cfg['res']; LO, HI = cfg['clamp']
    crop = f"{WORK}/{cfg['crop']}.png"
    W, H = PW * 0.01, PH * 0.01                         # 0.01 per px
    cam, cd = camera(ortho=True); cam.location = (0, 0, 10); cd.ortho_scale = max(W, H)
    img = bpy.data.images.load(crop)

    def plane_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.55; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.3
        nt.links.new(gam.outputs[0], mix.inputs['A']); mix.inputs['B'].default_value = (0.8, 0.93, 1, 1)
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.9; bump.inputs['Distance'].default_value = 0.06
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(mix.outputs['Result'], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
        nt.links.new(d.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1); plane = bpy.context.object; plane.scale = (W, H, 1)
    plane.data.materials.append(mat('sky', plane_build))

    def to3(px, py, z=0.05): return ((px - PW / 2) * 0.01, (PH / 2 - py) * 0.01, z)

    def bolt_path(a, b, seed, rough, depth=7):
        rnd = random.Random(seed); pts = [a, b]
        for level in range(depth):
            nxt = [pts[0]]
            for p, q in zip(pts, pts[1:]):
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; L = math.hypot(q[0] - p[0], q[1] - p[1])
                nx, ny = -(q[1] - p[1]) / (L or 1), (q[0] - p[0]) / (L or 1); off = rnd.gauss(0, 1) * L * rough
                nxt += [(mx + nx * off, my + ny * off), q]
            pts = nxt
        return [(min(HI, max(LO, x)), y) for x, y in pts]

    def make_curve(name, pts, radius, strength):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, (x, y) in enumerate(pts):
            t = i / (len(pts) - 1); sp.points[i].co = (*to3(x, y), 1); sp.points[i].radius = 1 - 0.55 * t
        o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
        o.data.materials.append(mat(name, emission((0.82, 0.94, 1), strength)))
        return o

    def lamp(x, y, z, radius):
        d = bpy.data.lights.new('flash', 'POINT'); d.shadow_soft_size = radius; d.color = (0.72, 0.87, 1)
        o = bpy.data.objects.new('flash', d); scene.collection.objects.link(o); o.location = to3(x, y, z); return o

    STRIKES = {n: {**STRIKE_CURVES[n], **g} for n, g in cfg['geo'].items()}
    for name, s in STRIKES.items():
        bolts = []
        if s['bolt']:
            a, b, seed, rough = s['bolt']; main = bolt_path(a, b, seed, rough)
            bolts.append((make_curve(f'{name}_main', main, s['width'], 30), 0.0))
            rnd = random.Random(seed + 99)
            for i, (at, ang, length) in enumerate(s['branches']):
                k = int(at * (len(main) - 1)); p = main[k]
                q = (p[0] + math.sin(ang) * length, p[1] + math.cos(ang) * length * 0.9)
                bolts.append((make_curve(f'{name}_br{i}', bolt_path(p, q, seed + i * 7, 0.14, 5), s['width'] * 0.55, 22), at))
        lights = [(lamp(x, y, zz * 0.9, zz * 1.2), k) for x, y, zz, k in s['lights']]   # (x, y, depth in front = softness, share)
        for f in range(24):
            for o, at in bolts:
                g = s['grow'][f]; o.data.bevel_factor_end = max(0.0, min(1.0, (g - at) / max(0.05, 1 - at))) if at > 0 else g
                o.data.bevel_factor_mapping_end = 'SPLINE'
                o.hide_render = s['bolt_k'][f] <= 0.001 or (at > 0 and g < at + 0.05)
                o.active_material.node_tree.nodes['Emission'].inputs['Strength'].default_value = 30 * s['bolt_k'][f]
            # pass A: the painted clouds relit
            for o, _ in bolts: o.hide_render = True
            for o, k in lights: o.data.energy = 110 * k * s['cloud'][f]
            plane.hide_render = False
            shoot(f"{WORK}/storm/{cfg['prefix']}{name}_clouds_{f:02d}.png", RW, RH)
            # pass B: the bolt alone
            plane.hide_render = True
            for o, at in bolts:
                g = s['grow'][f]; o.hide_render = s['bolt_k'][f] <= 0.001 or (at > 0 and g < at + 0.05)
            if bolts: shoot(f"{WORK}/storm/{cfg['prefix']}{name}_bolt_{f:02d}.png", RW, RH)
            plane.hide_render = False
        for o, _ in bolts: bpy.data.objects.remove(o, do_unlink=True)
        for o, _ in lights: bpy.data.objects.remove(o, do_unlink=True)


def volt_roomflash():
    """The free-spins and hold-and-spin halls lit by the flash through their openings: the whole painting on a plane,
    bump from its own shading, one cold area light just in front of the opening. One still per scene; pack masks
    the sky out (the storm sequence covers that) and the game drives its brightness from the strike."""
    for which, path, (cx, cy) in (('feature', 'bg_feature_far', (230, 95)), ('hold', 'bg_holdandspin_far', (135, 215))):
        reset(); scene.eevee.taa_render_samples = 48
        paint = bpy.data.images.load(f'E:/stake/wp/apps/VoltMonster科學怪人/static/assets/sprites/voltBackground/{path}.webp')
        cam, cd = camera(ortho=True); cam.location = (0, 0, 10); cd.ortho_scale = 19.2

        def wall_build(nt, out):
            tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = paint
            nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
            gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
            bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
            bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8; bump.inputs['Distance'].default_value = 0.05
            nt.links.new(bw.outputs[0], bump.inputs['Height'])
            d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(gam.outputs[0], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
            nt.links.new(d.outputs[0], out.inputs['Surface'])
        bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (19.2, 10.8, 1)
        pl.data.materials.append(mat('wall', wall_build))
        d = bpy.data.lights.new('flash', 'AREA'); d.shape = 'DISK'; d.size = 1.6; d.energy = 260; d.color = (0.72, 0.87, 1)
        o = bpy.data.objects.new('flash', d); scene.collection.objects.link(o)
        # just in front of the opening and a little into the room, so it rakes the stone below it
        o.location = ((cx - 960) * 0.01 + 0.4, (540 - cy) * 0.01 - 0.3, 1.1); o.rotation_euler = (math.radians(-25), math.radians(12), 0)
        shoot(f'{WORK}/storm/{which}_room.png', 1920, 1080, 50)


# ───────────────────────── perspective room shared by volt_floor and fang_shafts
def room(frame_w, frame_h, f_px, dist=6.0, eye=1.5):
    cam, cd = camera(); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f_px / frame_w * 36
    cam.location = (0, -dist, eye); cam.rotation_euler = (math.pi / 2, 0, 0)
    to_world = lambda px, py: ((px - frame_w / 2) / f_px * dist, eye - (py - frame_h / 2) / f_px * dist)
    return cam, to_world


def volt_floor():
    reset(); scene.eevee.taa_render_samples = 64
    _, to_world = room(1920, 1080, 1400)
    black = mat('wall', diffuse((0, 0, 0)))
    mask_wall(f'{WORK}/volt_mask_cut.png', (28, 44, 248, 580), to_world, (-9, -1, 9, 9), black)
    add_obj('floor', [(-9, -8, 0), (9, -8, 0), (9, 0, 0), (-9, 0, 0)], [(0, 1, 2, 3)], mat('floor', diffuse((1, 1, 1))))
    # 52 degrees down and 45 degrees across, so the window's light lands on the visible strip of floor and leans in
    # toward the middle of the room instead of hugging the left edge
    sun((0.707, -0.707, -math.tan(math.radians(52))), 3.2, 2.2)
    shoot(f'{WORK}/storm/floor.png', 1920, 1080, 50)


def fang_shafts():
    reset(); scene.eevee.taa_render_samples = 24
    for k, v in (('volumetric_tile_size', '4'), ('volumetric_samples', 96), ('volumetric_end', 40.0), ('use_volumetric_shadows', True), ('volumetric_shadow_samples', 32)):
        try: setattr(scene.eevee, k, v)
        except Exception: pass
    _, to_world = room(1672, 941, 1220, eye=1.77)          # puts the floor line at y 830, where the painting has it
    black = mat('wall', diffuse((0, 0, 0)))
    mask_wall(f'{WORK}/fang_mask_cut.png', (60, 100, 250, 680), to_world, (-9, -1, 9, 9), black)
    # no floor: its patch falls below the frame, and the shadow bias at the wall's foot leaked a speckled band

    def vol_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 3
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.3; ramp.inputs['From Max'].default_value = 0.75
        ramp.inputs['To Min'].default_value = 0.012; ramp.inputs['To Max'].default_value = 0.06
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Value'])
        v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (0.86, 0.9, 1, 1); v.inputs['Anisotropy'].default_value = 0.55
        nt.links.new(ramp.outputs['Result'], v.inputs['Density']); nt.links.new(v.outputs[0], out.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1); vol = bpy.context.object
    vol.scale = (12, 5.9, 6); vol.location = (-2, -3.0, 3)
    vol.data.materials.append(mat('air', vol_build))
    vmap = vol.active_material.node_tree.nodes['Mapping']

    # cloud: a perforated sheet outside the window between it and the moon, drifting on a circle so the loop closes
    def cloud_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 2
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.42; mr.inputs['From Max'].default_value = 0.62
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0, 0, 0, 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mr.outputs['Result'], mx.inputs['Fac'])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    cm = mat('cloud', cloud_build)
    try: cm.surface_render_method = 'DITHERED'
    except Exception: pass
    try: cm.use_transparent_shadow = True
    except Exception: pass
    cloud = add_obj('cloud', [(-14, 0, -4), (14, 0, -4), (14, 0, 16), (-14, 0, 16)], [(0, 1, 2, 3)], cm)
    cloud.location = (-4, 3.5, 0); cloud.visible_camera = False
    cmap = cm.node_tree.nodes['Mapping']
    sun((0.62, -0.62, -0.48), 9, 0.6, (0.82, 0.88, 1))
    # render only the left third of the frame (the window and where its shafts fall)
    scene.render.use_border = True; scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = 0.0, 760 / 1672
    scene.render.border_min_y, scene.render.border_max_y = 0.0, (941 - 60) / 941
    N = 32
    for f in range(N):
        a = TAU * f / N
        cmap.inputs['Location'].default_value = (2.2 * math.cos(a), 0, 2.2 * math.sin(a))
        vmap.inputs['Location'].default_value = (0.35 * math.cos(a), 0.35 * math.sin(a), 0.2 * math.sin(a))
        shoot(f'{WORK}/shafts/shaft_{f:02d}.png', 1672, 941, 34)



def mummy_sun():
    """Mummy Mayhem's free-spins hall: the sun through the gap between the pillars at the top left (the painting
    already has a still beam there), as a volumetric shaft that breathes with passing cloud and drifting dust. Same
    rig as fang_shafts; the opening is drawn by hand (x 135-300, y 0-600) as its colours are as warm as the stone."""
    reset(); scene.eevee.taa_render_samples = 24
    for k, v in (('volumetric_tile_size', '4'), ('volumetric_samples', 96), ('volumetric_end', 40.0), ('use_volumetric_shadows', True), ('volumetric_shadow_samples', 32)):
        try: setattr(scene.eevee, k, v)
        except Exception: pass
    _, to_world = room(1920, 1080, 1400, eye=1.71)          # puts the floor line at y 830, where the painting has it
    black = mat('wall', diffuse((0, 0, 0)))
    mask_wall(f'{WORK}/mummy_sun_mask_cut.png', (135, 0, 300, 600), to_world, (-9, -1, 9, 9), black)
    # no floor: its patch falls below the frame, and the shadow bias at the wall's foot leaked a speckled band

    def vol_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 3
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.3; ramp.inputs['From Max'].default_value = 0.75
        ramp.inputs['To Min'].default_value = 0.012; ramp.inputs['To Max'].default_value = 0.06
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Value'])
        v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (1, 0.9, 0.75, 1); v.inputs['Anisotropy'].default_value = 0.55
        nt.links.new(ramp.outputs['Result'], v.inputs['Density']); nt.links.new(v.outputs[0], out.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1); vol = bpy.context.object
    vol.scale = (12, 5.9, 6); vol.location = (-2, -3.0, 3)
    vol.data.materials.append(mat('air', vol_build))
    vmap = vol.active_material.node_tree.nodes['Mapping']

    # cloud: a perforated sheet outside the window between it and the moon, drifting on a circle so the loop closes
    def cloud_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 2
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.42; mr.inputs['From Max'].default_value = 0.62
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0, 0, 0, 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mr.outputs['Result'], mx.inputs['Fac'])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    cm = mat('cloud', cloud_build)
    try: cm.surface_render_method = 'DITHERED'
    except Exception: pass
    try: cm.use_transparent_shadow = True
    except Exception: pass
    cloud = add_obj('cloud', [(-14, 0, -4), (14, 0, -4), (14, 0, 16), (-14, 0, 16)], [(0, 1, 2, 3)], cm)
    cloud.location = (-4, 3.5, 0); cloud.visible_camera = False
    cmap = cm.node_tree.nodes['Mapping']
    sun((0.6, -0.55, -0.6), 9, 0.6, (1, 0.9, 0.72))
    # render only the left third of the frame (the window and where its shafts fall)
    scene.render.use_border = True; scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = 0.0, 1100 / 1920
    scene.render.border_min_y, scene.render.border_max_y = 0.0, 1.0
    N = 32
    for f in range(N):
        a = TAU * f / N
        cmap.inputs['Location'].default_value = (2.2 * math.cos(a), 0, 2.2 * math.sin(a))
        vmap.inputs['Location'].default_value = (0.35 * math.cos(a), 0.35 * math.sin(a), 0.2 * math.sin(a))
        shoot(f'{WORK}/mummy_sun/sun_{f:02d}.png', 1920, 1080, 30)


def fang_candles():
    reset()
    paint = bpy.data.images.load('E:/stake/wp/apps/FangFrenzy吸血鬼/static/assets/sprites/fangIntro/castle_loading_far_v1.png')
    cam, cd = camera(ortho=True); cam.location = (0, 0, 10); cd.ortho_scale = 16.72   # the whole 1672 px painting at 0.01 per px

    def wall_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = paint
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.7; bump.inputs['Distance'].default_value = 0.05
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(gam.outputs[0], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
        nt.links.new(d.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (16.72, 9.41, 1)
    pl.data.materials.append(mat('wall', wall_build))
    flames = [(99, 577), (125, 566), (151, 579), (1521, 577), (1548, 566), (1573, 579)]
    lamps = []
    for i, (x, y) in enumerate(flames):
        d = bpy.data.lights.new('candle', 'POINT'); d.shadow_soft_size = 0.06; d.color = (1, 0.62, 0.3)
        o = bpy.data.objects.new('candle', d); scene.collection.objects.link(o)
        lamps.append((o, (x - 836) * 0.01, (470.5 - (y - 14)) * 0.01, i))
    scene.render.use_border = True; scene.render.use_crop_to_border = True
    N = 24
    for side, (x0, x1) in (('l', (0, 300)), ('r', (1372, 1672))):
        scene.render.border_min_x, scene.render.border_max_x = x0 / 1672, x1 / 1672
        scene.render.border_min_y, scene.render.border_max_y = (941 - 720) / 941, (941 - 430) / 941
        for f in range(N):
            a = TAU * f / N
            for o, x, y, i in lamps:
                ph = i * 1.7
                flick = 1 + 0.16 * math.sin(a * 2 + ph) + 0.09 * math.sin(a * 5 + ph * 2) + 0.05 * math.sin(a * 9 + ph)
                o.data.energy = 9 * flick
                o.location = (x + 0.012 * math.sin(a * 3 + ph), y + 0.01 * math.sin(a * 4 + ph), 0.32)
            shoot(f'{WORK}/candles/candle_{side}_{f:02d}.png', 1672, 941, 100)


# ───────────────────────── Fang: free-spins and hold-and-spin halls
FANG_DIR = 'E:/stake/wp/apps/FangFrenzy吸血鬼/static/assets/sprites/fangBackground'
FANG_GLOW = {
    # region: name, box (x0, y0, x1, y1) in 1672 px, lights [(x, y, colour, kind)], kind 'flame' flickers, 'orb' breathes
    'feature': (f'{FANG_DIR}/bg_feature_far_v1.png', [
        ('lantern_l', (20, 300, 300, 580), [(151, 430, (1, 0.62, 0.3), 'flame')]),
        ('lantern_r', (1372, 300, 1652, 580), [(1522, 430, (1, 0.62, 0.3), 'flame')]),
    ]),
    'hold': (f'{FANG_DIR}/bg_holdandspin_far_v2.png', [
        ('sconce_l', (0, 170, 290, 460), [(98, 309, (1, 0.62, 0.3), 'flame'), (126, 295, (1, 0.62, 0.3), 'flame'), (155, 310, (1, 0.62, 0.3), 'flame')]),
        ('sconce_m', (185, 40, 475, 330), [(300, 180, (1, 0.62, 0.3), 'flame'), (329, 170, (1, 0.62, 0.3), 'flame'), (358, 181, (1, 0.62, 0.3), 'flame')]),
        ('sconce_r', (1400, 170, 1672, 460), [(1517, 309, (1, 0.62, 0.3), 'flame'), (1546, 295, (1, 0.62, 0.3), 'flame'), (1574, 309, (1, 0.62, 0.3), 'flame')]),
        ('orb', (1460, 470, 1672, 700), [(1590, 598, (0.78, 0.42, 1), 'orb')]),
    ]),
}


def fang_glow(which):
    """Candle, lantern and crystal-ball light on the painted stone: the painting relit by point lights at the flames
    (or inside the ball), 24 looping frames per region. Same method as fang_candles."""
    reset()
    path, regions = FANG_GLOW[which]
    paint = bpy.data.images.load(path)
    cam, cd = camera(ortho=True); cam.location = (0, 0, 10); cd.ortho_scale = 16.72

    def wall_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = paint
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.7; bump.inputs['Distance'].default_value = 0.05
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(gam.outputs[0], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
        nt.links.new(d.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (16.72, 9.41, 1)
    pl.data.materials.append(mat('wall', wall_build))
    scene.render.use_border = True; scene.render.use_crop_to_border = True
    N = 24
    for name, (x0, y0, x1, y1), lights in regions:
        lamps = []
        for i, (x, y, color, kind) in enumerate(lights):
            d = bpy.data.lights.new('glow', 'POINT'); d.shadow_soft_size = 0.06 if kind == 'flame' else 0.3; d.color = color
            o = bpy.data.objects.new('glow', d); scene.collection.objects.link(o)
            lamps.append((o, (x - 836) * 0.01, (470.5 - (y - (14 if kind == 'flame' else 0))) * 0.01, i, kind))
        scene.render.border_min_x, scene.render.border_max_x = x0 / 1672, x1 / 1672
        scene.render.border_min_y, scene.render.border_max_y = (941 - y1) / 941, (941 - y0) / 941
        for f in range(N):
            a = TAU * f / N
            for o, x, y, i, kind in lamps:
                ph = i * 1.7
                if kind == 'flame':
                    flick = 1 + 0.16 * math.sin(a * 2 + ph) + 0.09 * math.sin(a * 5 + ph * 2) + 0.05 * math.sin(a * 9 + ph)
                    o.data.energy = 9 * flick; o.location = (x + 0.012 * math.sin(a * 3 + ph), y + 0.01 * math.sin(a * 4 + ph), 0.32)
                else:
                    o.data.energy = 14 * (1 + 0.35 * math.sin(a)); o.location = (x, y, 0.42)
            shoot(f'{WORK}/glow/{which}_{name}_{f:02d}.png', 1672, 941, 100)
        for o, *_ in lamps: bpy.data.objects.remove(o, do_unlink=True)


def fang_moonwash():
    """The free-spins balcony lit by its moon: the painting relit by a cool disc light at the moon, so the arch, the
    pillar caps and the balustrade catch moonlight on the sides facing it. One still; the game lets it breathe
    slowly. (Volumetric clouds were tried first: EEVEE would not light them from behind and they read as a grey smear.)"""
    reset(); scene.eevee.taa_render_samples = 48
    paint = bpy.data.images.load(f'{FANG_DIR}/bg_feature_far_v1.png')
    cam, cd = camera(ortho=True); cam.location = (0, 0, 10); cd.ortho_scale = 16.72

    def wall_build(nt, out):
        tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = paint
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs[1].default_value = 0.6; nt.links.new(tex.outputs['Color'], gam.inputs[0])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.06
        nt.links.new(bw.outputs[0], bump.inputs['Height'])
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(gam.outputs[0], d.inputs['Color']); nt.links.new(bump.outputs[0], d.inputs['Normal'])
        nt.links.new(d.outputs[0], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.scale = (16.72, 9.41, 1)
    pl.data.materials.append(mat('wall', wall_build))
    d = bpy.data.lights.new('moon', 'AREA'); d.shape = 'DISK'; d.size = 1.5; d.energy = 520; d.color = (0.72, 1, 0.95)
    o = bpy.data.objects.new('moon', d); scene.collection.objects.link(o)
    o.location = ((1186 - 836) * 0.01, (470.5 - 196) * 0.01, 1.4)
    shoot(f'{WORK}/glow/feature_moon.png', 1672, 941, 50)

{'volt_storm': lambda: volt_storm(args[2] if len(args) > 2 else 'base'), 'volt_roomflash': volt_roomflash, 'volt_floor': volt_floor, 'fang_shafts': fang_shafts, 'fang_candles': fang_candles, 'fang_glow': lambda: fang_glow(args[2]), 'fang_moonwash': fang_moonwash, 'mummy_sun': mummy_sun}[JOB]()
