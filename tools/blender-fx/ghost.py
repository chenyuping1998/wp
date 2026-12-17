"""A cartoon soul for Blender scenes, drawn in the style of the game art: a round head trailing a tapering wisp of a
tail, two painted tones from the light, a pale rim, a white shine on the head and a dark teal outline (the symbol
art's ink line). With cat=True (the default, for Mummy Mayhem) it has a cat's face: pointed ears with pink insides,
amber eyes with black pupils and a white glint (like the mummy cat's) and a pink nose. No mouth or whiskers.
Only the tail goes see-through, by getting thin; the body stays solid enough to read at reel size.

    from ghost import Ghost          (render scripts add this folder to sys.path)
    g = Ghost(parent, size=0.18)
    g.set(path, fade, blink)         path: points tail -> head (x, y, z); fade 0..1
"""
import math
import bpy


def _lin(c): return tuple(v ** 2.2 for v in c)


def ghost_material(name, color, rim, shade=None):
    """Two painted tones (lit colour / a deeper shadow colour, soft step between) plus a pale rim, mostly opaque."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    shade = shade or tuple(c * 0.62 for c in color)
    diff = N('ShaderNodeBsdfDiffuse'); torgb = N('ShaderNodeShaderToRGB'); tone = N('ShaderNodeValToRGB')
    tone.color_ramp.interpolation = 'EASE'; tone.color_ramp.elements[0].position = 0.28; tone.color_ramp.elements[1].position = 0.46
    tone.color_ramp.elements[0].color = (*_lin(shade), 1); tone.color_ramp.elements[1].color = (*_lin(color), 1)
    L(diff.outputs[0], torgb.inputs[0]); L(torgb.outputs['Color'], tone.inputs['Fac'])
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.3
    rim_ramp = N('ShaderNodeValToRGB'); rim_ramp.color_ramp.interpolation = 'EASE'
    rim_ramp.color_ramp.elements[0].position = 0.55; rim_ramp.color_ramp.elements[0].color = (0, 0, 0, 0.92)
    rim_ramp.color_ramp.elements[1].position = 0.9; rim_ramp.color_ramp.elements[1].color = (*_lin(rim), 1.0)
    L(lw.outputs['Facing'], rim_ramp.inputs['Fac'])
    add = N('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 0.55
    L(tone.outputs['Color'], add.inputs['A']); L(rim_ramp.outputs['Color'], add.inputs['B'])
    em = N('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.15; L(add.outputs['Result'], em.inputs['Color'])
    clear = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader')
    fade = N('ShaderNodeMath'); fade.operation = 'MULTIPLY'; fade.name = 'fade'; fade.inputs[1].default_value = 1.0
    L(rim_ramp.outputs['Alpha'], fade.inputs[0]); L(fade.outputs[0], mix.inputs['Fac'])
    L(clear.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = True
    return m


def flat_material(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*_lin(color), 1)
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


FACE = {   # part: (x, y, depth in front of the head surface) in head radii; scale in head radii
    'eyeL': ((-0.34, 0.12, 0.0), (0.22, 0.27, 0.08)), 'eyeR': ((0.34, 0.12, 0.0), (0.22, 0.27, 0.08)),
    'pupilL': ((-0.31, 0.11, 0.03), (0.1, 0.17, 0.06)), 'pupilR': ((0.37, 0.11, 0.03), (0.1, 0.17, 0.06)),
    'glintL': ((-0.4, 0.2, 0.06), (0.05, 0.05, 0.04)), 'glintR': ((0.28, 0.2, 0.06), (0.05, 0.05, 0.04)),
    'shine': ((-0.42, 0.62, -0.1), (0.26, 0.13, 0.03)), 'nose': ((0.0, -0.1, 0.0), (0.12, 0.085, 0.06)),
}


class Ghost:
    def __init__(self, parent, size=0.18, color=(0.55, 1.0, 0.8), rim=(0.85, 1.0, 0.92), cat=True):
        self.size = size
        self.mat = ghost_material('ghost', color, rim)
        self.mb = bpy.data.metaballs.new('ghost'); self.mb.resolution = self.mb.render_resolution = size * 0.08; self.mb.threshold = 0.6
        self.body = bpy.data.objects.new('ghost', self.mb); bpy.context.scene.collection.objects.link(self.body); self.body.parent = parent
        self.mb.materials.append(self.mat)
        # the ink line: the same blobs a little larger, just behind, in dark teal
        self.ink_mat = ghost_material('ghostink', (0.06, 0.25, 0.24), (0.06, 0.25, 0.24), (0.04, 0.17, 0.17))
        self.ink_mb = bpy.data.metaballs.new('ghostink'); self.ink_mb.resolution = self.ink_mb.render_resolution = size * 0.08; self.ink_mb.threshold = 0.6
        self.ink = bpy.data.objects.new('ghostink', self.ink_mb); bpy.context.scene.collection.objects.link(self.ink); self.ink.parent = parent
        self.ink_mat.blend_method = 'OPAQUE' if hasattr(self.ink_mat, 'blend_method') else None
        try: self.ink_mat.surface_render_method = 'DITHERED'      # opaque and depth-tested, so it can never sort in front
        except Exception: pass
        self.ink_mb.materials.append(self.ink_mat)
        ink = flat_material('ghostface', (0.04, 0.16, 0.14)); pink = flat_material('ghostnose', (1.0, 0.6, 0.7))
        amber = flat_material('ghosteye', (1.0, 0.74, 0.16)); white = flat_material('ghostglint', (1, 1, 1))
        mats = {'eye': amber, 'pupil': ink, 'glint': white, 'shine': white, 'nose': pink}
        self.parts = []
        for part in FACE:
            if part == 'nose' and not cat: continue
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); o = bpy.context.object
            o.data.materials.append(mats[part.rstrip('LR')]); o.parent = parent; o['part'] = part; self.parts.append(o)
        self.ears, self.lines = [], None
        if cat:
            for side in (-1, 1):                          # ears: the body colour, a dark outline cone behind, pink inside
                for layer, mat, k in (('ear', self.mat, 1.0), ('earink', self.ink_mat, 1.18), ('earpink', pink, 0.55)):
                    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1, radius2=0, depth=1.6); o = bpy.context.object
                    o.data.materials.append(mat); o.parent = parent; o['side'] = side; o['k'] = k; o['layer'] = layer; self.ears.append(o)
                    bpy.ops.object.shade_smooth()
            d = bpy.data.curves.new('catface', 'CURVE'); d.dimensions = '3D'; d.bevel_depth = 0.012; d.bevel_resolution = 1
            self.lines = bpy.data.objects.new('catface', d); bpy.context.scene.collection.objects.link(self.lines); self.lines.parent = parent
            d.materials.append(ink)

    def set(self, path, fade=1.0, blink=False):
        self.mb.elements.clear(); self.ink_mb.elements.clear()
        hidden = fade < 0.03 or len(path) < 2
        for o in [self.body, self.ink] + self.parts + self.ears: o.hide_render = hidden
        if self.lines: self.lines.hide_render = True        # no mouth or whiskers
        if hidden: return
        self.mat.node_tree.nodes['fade'].inputs[1].default_value = fade
        self.ink_mat.node_tree.nodes['fade'].inputs[1].default_value = fade
        r = self.size * (0.75 + 0.25 * fade)
        # resample densely so the tail stays one continuous wisp instead of a string of beads
        for i in range(36):
            g = i / 35 * (len(path) - 1); k = min(int(g), len(path) - 2); w = g - k
            p = tuple(path[k][c] * (1 - w) + path[k + 1][c] * w for c in range(3))
            u = i / 35                                       # 0 = tail tip, 1 = head
            e = self.mb.elements.new(); e.co = p; e.radius = 2 * r * (0.3 + 0.7 * u ** 1.6)
            q = self.ink_mb.elements.new(); q.co = (p[0], p[1], p[2] - r * 1.6); q.radius = e.radius + 2 * r * 0.09     # well behind: only its rim shows round the body
        hx, hy, hz = path[-1]
        lean = max(-0.6, min(0.6, (path[-1][0] - path[-2][0]) * 4))      # the face looks the way it is travelling
        for o in self.parts:
            part = o['part']                                 # Blender renames repeats (eyeL.001): the part is a property
            (ox, oy, oz), (sx, sy, sz) = FACE[part]
            shut = 0.15 if blink and part[:3] in ('eye', 'pup', 'gli') else 1
            o.location = (hx + (ox + lean * 0.3) * r, hy + oy * r, hz + r * (1.9 + oz))     # in front of the body, toward the camera (both cameras look straight on)
            o.scale = (sx * r, sy * r * shut, sz * r)
        for o in self.ears:                                  # pointed ears on top of the head, leaning out a little
            side, k, layer = o['side'], o['k'], o['layer']
            # a cone points along its local +Z; turn it to point up (+Y) and lean it outward
            o.rotation_mode = 'XYZ'; o.rotation_euler = (math.radians(-90), 0, side * math.radians(-20))
            dz = {'ear': -0.3, 'earink': -0.9, 'earpink': 0.4}[layer] * r
            o.location = (hx + (side * 0.62 + lean * 0.3) * r, hy + (1.32 - (1 - k) * 0.12) * r, hz + dz)
            o.scale = (0.46 * r * k, 0.28 * r * k, 0.5 * r * k)
        if self.lines and False:                             # mouth and whiskers taken off (user, 2026-11-14)
            d = self.lines.data
            while d.splines: d.splines.remove(d.splines[0])
            cx, cy, cz = hx + lean * 0.3 * r, hy, hz + r * 1.95
            strokes = [[(-0.2, -0.16), (-0.1, -0.26), (0.0, -0.17), (0.1, -0.26), (0.2, -0.16)]]
            for side in (-1, 1):
                for k, dy in enumerate((-0.04, -0.14, -0.24)):
                    strokes.append([(side * 0.32, -0.12 - k * 0.05), (side * 1.05, dy + 0.04 * (1 - k))])
            for st in strokes:
                sp = d.splines.new('POLY'); sp.points.add(len(st) - 1)
                for i, (x, y) in enumerate(st): sp.points[i].co = (cx + x * r, cy + y * r, cz, 1)
            d.bevel_depth = 0.045 * r
