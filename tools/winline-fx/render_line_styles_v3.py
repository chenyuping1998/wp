"""Win-line STYLES, v3 = v2's motion with a finer, less cartoon finish (user, 2026-11-15: "線獎效果不能太粗，或者太漫畫").

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_line_styles_v3.py -- <out dir> [style ...]

Same three sequences and frame counts as v2 (beam 16 / head 12 / node 24). What changes:
  thinner  the beam is built at half scale and repeated, so a 512 px tile holds two periods and the line reads as a
           fine thread in the same ribbon width; head and node elements are built at 0.72 scale
  finish   v2's two-tone toon shading is replaced by physically shaded materials (Principled BSDF): polished metal for
           chain / coins / neon clips, glossy translucent water and ice, soft matte for leaves, petals, rope, sand,
           chalk; fire and neon stay emissive. Lit by a key, a fill and a soft environment.
Implementation: v2 is exec'd without its render loop; `toon` and `shoot2` are replaced before the styles run.
"""
import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1]))
_v2 = open(os.path.join(HERE, 'render_line_styles_v2.py'), encoding='utf-8').read()
exec(_v2[:_v2.index('STYLES2 = dict(')], globals())

BEAM_K, NODE_K = 0.5, 0.72
METAL = ('steel', 'gold', 'clip')
GLASSY = ('water', 'foam', 'ice', 'glint', 'wet')


def toon(name, color, shade, spec=0.6, alpha=1.0):            # noqa: F811  (replaces v1's toon for every style)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*lin(color), 1)
    metal = name.startswith(METAL); glassy = name.startswith(GLASSY)
    p.inputs['Metallic'].default_value = 1.0 if metal else 0.0
    p.inputs['Roughness'].default_value = (0.32 if name.startswith('gold') else 0.22) if metal else (0.08 if glassy else 0.55)
    try: p.inputs['Coat Weight'].default_value = 0.4 if glassy else 0.0
    except Exception: pass
    a = min(alpha, 0.85) if name.startswith(('ice', 'glint')) else (1.0 if name.startswith(('water', 'foam', 'wet')) else alpha)   # metaballs streak when translucent
    if a < 1:
        p.inputs['Alpha'].default_value = a
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m


_reset_v1 = reset
def reset():                                                  # noqa: F811
    cd = _reset_v1()
    # key + fill + environment (v1 had one sun, which suited flat toon shading)
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': o.data.energy = 4.0; o.data.angle = math.radians(12)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN')); scene.collection.objects.link(fill)
    fill.data.energy = 1.1; fill.data.color = (0.75, 0.85, 1.0); fill.rotation_euler = (math.radians(-40), math.radians(35), 0)
    w = scene.world.node_tree; bg = w.nodes['Background']; bg.inputs[1].default_value = 0.8
    sky = w.nodes.new('ShaderNodeTexGradient'); tc = w.nodes.new('ShaderNodeTexCoord'); ramp = w.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.32, 0.3, 0.3, 1); ramp.color_ramp.elements[1].color = (1.3, 1.3, 1.35, 1)   # metals need something bright to reflect
    w.links.new(tc.outputs['Generated'], sky.inputs['Vector']); w.links.new(sky.outputs['Fac'], ramp.inputs['Fac']); w.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    return cd


def _content():
    return [o for o in bpy.data.objects if o.type not in ('CAMERA', 'LIGHT') and o.parent is None and not o.name.startswith('_')]


def shoot2(cd, name, kind, f):                                 # noqa: F811
    objs = _content()
    rig = bpy.data.objects.new('_rig', None); scene.collection.objects.link(rig)
    extra = []
    if kind == 'beam':
        # half scale, and a copy one (scaled) period either side: the 4-unit tile now holds two periods
        rig.scale = (BEAM_K, BEAM_K, BEAM_K)
        for o in objs: o.parent = rig
        for dx in (-4.0, 4.0):
            r2 = bpy.data.objects.new('_rig2', None); scene.collection.objects.link(r2); r2.location = (dx * BEAM_K, 0, 0); r2.scale = rig.scale; extra.append(r2)
            for o in objs:
                c = o.copy(); scene.collection.objects.link(c); c.parent = r2; extra.append(c)
    else:
        k = NODE_K if kind == 'node' else 0.8
        rig.scale = (k, k, k)
        for o in objs: o.parent = rig
    w, h, ortho = {'beam': (512, 128, 4.0), 'head': (128, 128, 1.0), 'node': (192, 192, 2.0)}[kind]
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    cd.ortho_scale = ortho; scene.render.filepath = os.path.join(OUT, f'{name}_{kind}_{f:02d}.png'); bpy.ops.render.render(write_still=True)
    for o in objs: o.parent = None
    for o in extra + [rig]: bpy.data.objects.remove(o, do_unlink=True)


STYLES3 = dict(fire=fire2, water=water2, ice=ice2, chain=chain2, coins=coins2, rope=rope2, vine=vine2, petals=petals2, sand=sand2, neon=neon2, ink=ink2, chalk=chalk2)
for name, fn in STYLES3.items():
    if ONLY and name not in ONLY: continue
    cd = reset(); fn(cd); print('STYLE_DONE', name)
