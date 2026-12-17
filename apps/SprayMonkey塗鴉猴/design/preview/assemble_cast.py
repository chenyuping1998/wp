"""Assemble a Spine 4.3 cast (region attachments only) in its setup pose.

usage: python assemble_cast.py <cast_dir> <out.png> [--parts <dir>]
  --parts <dir>: a folder of replacement part PNGs named like the attachment
                 (e.g. head_idle.png). A replacement is drawn in the same
                 slot transform, so it must keep the original size.

Used by the Spray Monkey reskin previews: the rig stays WildAlchemy's, only
the textures change.
"""
import json, math, os, sys
from PIL import Image


def mat(bone):
    r = math.radians(bone.get('rotation', 0))
    shx = math.radians(bone.get('shearX', 0))
    shy = math.radians(bone.get('shearY', 0))
    sx, sy = bone.get('scaleX', 1), bone.get('scaleY', 1)
    return (math.cos(r + shx) * sx, math.cos(r + math.pi / 2 + shy) * sy,
            math.sin(r + shx) * sx, math.sin(r + math.pi / 2 + shy) * sy)


def world_bones(bones):
    W = {}
    for b in bones:
        a, bb, c, d = mat(b)
        x, y = b.get('x', 0), b.get('y', 0)
        p = W.get(b.get('parent'))
        if p is None:
            W[b['name']] = (a, bb, c, d, x, y)
        else:
            pa, pb, pc, pd, px, py = p
            W[b['name']] = (pa * a + pb * c, pa * bb + pb * d,
                            pc * a + pd * c, pc * bb + pd * d,
                            pa * x + pb * y + px, pc * x + pd * y + py)
    return W


def load_regions(cast_dir):
    meta = json.load(open(os.path.join(cast_dir, 'cast_atlas.json')))
    page = Image.open(os.path.join(cast_dir, 'cast_atlas.png')).convert('RGBA')
    out = {}
    for name, f in meta['frames'].items():
        fr = f['frame']
        im = page.crop((fr['x'], fr['y'], fr['x'] + fr['w'], fr['y'] + fr['h']))
        if f.get('rotated'):
            im = im.rotate(90, expand=True)
        out[name] = im
    return out


def assemble(cast_dir, parts_dir=None, scale=0.5, attach_override=None):
    d = json.load(open(os.path.join(cast_dir, 'cast.json')))
    prefix = d.get('wildAlchemy', {}).get('prefix', '')
    W = world_bones(d['bones'])
    regions = load_regions(cast_dir)
    sk = d['skins'][0]['attachments']
    S = d['skeleton']
    cw, ch = int(S['width'] * scale), int(S['height'] * scale)
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ox, oy = S['x'], S['y']
    for slot in d['slots']:
        an = (attach_override or {}).get(slot['name'], slot.get('attachment'))
        if not an:
            continue
        att = sk[slot['name']][an]
        img = None
        if parts_dir and os.path.exists(os.path.join(parts_dir, an + '.png')):
            img = Image.open(os.path.join(parts_dir, an + '.png')).convert('RGBA')
        else:
            img = regions.get(prefix + att.get('path', an))
        if img is None:
            continue
        a, b, c, dd, wx, wy = W[slot['bone']]
        r = math.radians(att.get('rotation', 0))
        sx, sy = att.get('scaleX', 1), att.get('scaleY', 1)
        la, lb = math.cos(r) * sx, -math.sin(r) * sy
        lc, ld = math.sin(r) * sx, math.cos(r) * sy
        ax, ay = att.get('x', 0), att.get('y', 0)
        # attachment -> world (spine, y up)
        A = a * la + b * lc; B = a * lb + b * ld
        C = c * la + dd * lc; D = c * lb + dd * ld
        TX = a * ax + b * ay + wx; TY = c * ax + dd * ay + wy
        w, h = att['width'], att['height']
        iw, ih = img.size
        # image pixel (u,v) -> attachment local: x = (u/iw - .5)*w, y = (.5 - v/ih)*h
        # world -> canvas: X = (x-ox)*scale, Y = ch - (y-oy)*scale
        M = [  # canvas = M * (u,v,1)
            scale * A * w / iw, -scale * B * h / ih, scale * (A * -w / 2 + B * h / 2 + TX - ox),
            -scale * C * w / iw, scale * D * h / ih, ch - scale * (C * -w / 2 + D * h / 2 + TY - oy),
        ]
        # PIL wants the inverse (canvas -> image)
        m0, m1, m2, m3, m4, m5 = M
        det = m0 * m4 - m1 * m3
        inv = (m4 / det, -m1 / det, (m1 * m5 - m4 * m2) / det,
               -m3 / det, m0 / det, (m3 * m2 - m0 * m5) / det)
        layer = img.transform((cw, ch), Image.AFFINE, inv, resample=Image.BICUBIC)
        canvas.alpha_composite(layer)
    return canvas


if __name__ == '__main__':
    cast_dir, out = sys.argv[1], sys.argv[2]
    parts = sys.argv[sys.argv.index('--parts') + 1] if '--parts' in sys.argv else None
    im = assemble(cast_dir, parts)
    bbox = im.getbbox()
    im.crop(bbox).save(out)
    print(out, im.crop(bbox).size)
