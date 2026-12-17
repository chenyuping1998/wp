"""Win FX for WAYS games (and any game that lights cells rather than draws lines), rendered in Blender headless:

    E:/Blender/blender.exe -b --factory-startup --python tools/winline-fx/render_ways.py -- <out dir>

Neutral white light on transparent film, like render_fx.py: pack_ways.py adds the bloom and packs core / glow
atlases, the game tints the glow per theme. Soft light only: no hard rings, no sparkles (they read as cheap).
  pillar  20 frames, 128x512, once: light rises up one reel (a soft column with a few drifting strands), holds a
          beat and thins away. A ways win lights the reels left to right, one pillar each.
  bloom   18 frames, 256x256, once: a soft backlight swelling behind a winning cell (nested rounded squares, the
          tile's shape), settling, fading. (Rays were tried and read as a star: taken out.)
  pulse   16 frames, 256x64, loop: a bead of light running along x with a tapering tail. Stretched between a cell
          and the winning cell on the next reel it shows the way being followed.
  flare   18 frames, 512x128, once: a horizontal streak that opens from the centre: behind "N WAYS" or an amount.
"""
import bpy, math, sys, os, random

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
TAU = math.tau
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = 'BLENDER_EEVEE'; scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
try: scene.eevee.taa_render_samples = 16
except Exception: pass

cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cd); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 10)


def white(name, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    clear = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = alpha
    nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m


def quad(name, verts, alpha):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], [tuple(range(len(verts)))]); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); o.data.materials.append(white(name, alpha)); return o


def clear():
    for o in list(bpy.data.objects):
        if o.name != 'cam': bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)


def shoot(name, f, w, h, ortho):
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    cd.ortho_scale = ortho; scene.render.filepath = os.path.join(OUT, f'{name}_{f:02d}.png'); bpy.ops.render.render(write_still=True)


def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


# ── pillar: frame is 1 x 4 units (128 x 512)
rng = random.Random(3)
strands = [(rng.uniform(-0.32, 0.32), rng.uniform(0.012, 0.03), rng.uniform(0, TAU), rng.uniform(0.6, 1.0)) for _ in range(7)]
for f in range(20):
    clear()
    rise = smooth(f / 7); fade = 1 - smooth((f - 11) / 8)
    top = -2 + 4 * rise
    # the column: a soft vertical band, brightest at the rising front
    for k, (hw, a) in enumerate(((0.38, 0.18), (0.22, 0.32), (0.08, 0.7))):
        quad(f'col{k}', [(-hw, -2, 0), (hw, -2, 0), (hw * 0.6, top, 0), (-hw * 0.6, top, 0)], a * fade)
    for i, (x, w, ph, a) in enumerate(strands):
        xx = x + 0.04 * math.sin(f * 0.5 + ph)
        quad(f's{i}', [(xx - w, -2, 0.02), (xx + w, -2, 0.02), (xx + w * 0.4, top - 0.1, 0.02), (xx - w * 0.4, top - 0.1, 0.02)], 0.5 * a * fade)
    shoot('pillar', f, 128, 512, 4.0)

# ── bloom: frame is 2 x 2 units (256 x 256); the tile is ~1.3 units
def rounded(name, half, r, alpha, z=0.0, seg=6):
    pts = []
    for cx, cy, a0 in ((half - r, half - r, 0), (-half + r, half - r, 90), (-half + r, -half + r, 180), (half - r, -half + r, 270)):
        for s in range(seg + 1):
            a = math.radians(a0 + 90 * s / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return quad(name, pts, alpha)

for f in range(18):
    clear()
    grow = smooth(f / 6); fade = 1 - smooth((f - 9) / 8)
    size = 0.45 + 0.28 * grow - 0.05 * smooth((f - 6) / 5)
    # soft nested panels, densest at the rim (it is a backlight: the symbol covers the middle); no rays, no rings
    for k, (s, a) in enumerate(((1.12, 0.12), (1.0, 0.2), (0.9, 0.24), (0.78, 0.16))):
        rounded(f'b{k}', size * s, 0.2 * s, a * fade)
    shoot('bloom', f, 256, 256, 2.0)

# ── pulse: frame is 4 x 1 units (256 x 64), loops in x
for f in range(16):
    clear()
    x = -2 + 4 * f / 16
    for dx in (0, 4, -4):                         # wrap: the bead re-enters on the other side
        cx = x + dx
        quad(f'tail{dx}', [(cx - 1.4, -0.03, 0), (cx, -0.09, 0), (cx, 0.09, 0), (cx - 1.4, 0.03, 0)], 0.45)
        quad(f'bead{dx}', [(cx + 0.13 * math.cos(a_ * TAU / 16), 0.13 * math.sin(a_ * TAU / 16), 0.01) for a_ in range(16)], 1.0)   # round
    quad('thread', [(-2, -0.012, -0.01), (2, -0.012, -0.01), (2, 0.012, -0.01), (-2, 0.012, -0.01)], 0.25)
    shoot('pulse', f, 256, 64, 4.0)

# ── flare: frame is 4 x 1 units (512 x 128)
for f in range(18):
    clear()
    open_ = smooth(f / 5); fade = 1 - smooth((f - 8) / 9)
    for k, (L, h, a) in enumerate(((1.9, 0.06, 0.35), (1.3, 0.035, 0.7), (0.6, 0.12, 0.5))):
        L *= open_
        quad(f'f{k}', [(-L, 0, 0), (0, -h, 0), (L, 0, 0), (0, h, 0)], a * fade)
    shoot('flare', f, 512, 128, 4.0)
print('WAYS_DONE')
