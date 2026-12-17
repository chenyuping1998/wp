"""Composite a pose dumped by dump_pose.mjs, optionally swapping part textures.

usage: python compose_pose.py <pose.json> <cast_dir> <out.png> [--parts DIR] [--scale S]
A replacement in --parts is named after the attachment (head_idle.png) and is
mapped onto the same quad, so a redraw must keep the original canvas size.
"""
import json, os, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from assemble_cast import load_regions


def compose(pose_file, cast_dir, parts=None, scale=0.5, recolor=None):
    P = json.load(open(pose_file))
    S = P['skeleton']
    regions = load_regions(cast_dir)
    cw, ch = int(S['width'] * scale), int(S['height'] * scale)
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    for q in P['quads']:
        name = q['attachment']
        img = None
        if parts and os.path.exists(os.path.join(parts, name + '.png')):
            img = Image.open(os.path.join(parts, name + '.png')).convert('RGBA')
        else:
            img = regions.get(P['prefix'] + q['path'])
            if img is not None and recolor:
                img = recolor(name, img)
        if img is None:
            continue
        v = q['v']
        to = lambda x, y: ((x - S['x']) * scale, ch - (y - S['y']) * scale)
        bl, tl, tr = to(v[0], v[1]), to(v[2], v[3]), to(v[4], v[5])
        iw, ih = img.size
        # image (u,v) -> canvas: tl + u/iw*(tr-tl) + v/ih*(bl-tl)
        m0, m1, m2 = (tr[0] - tl[0]) / iw, (bl[0] - tl[0]) / ih, tl[0]
        m3, m4, m5 = (tr[1] - tl[1]) / iw, (bl[1] - tl[1]) / ih, tl[1]
        det = m0 * m4 - m1 * m3
        inv = (m4 / det, -m1 / det, (m1 * m5 - m4 * m2) / det,
               -m3 / det, m0 / det, (m3 * m2 - m0 * m5) / det)
        canvas.alpha_composite(img.transform((cw, ch), Image.AFFINE, inv, resample=Image.BICUBIC))
    return canvas


if __name__ == '__main__':
    a = sys.argv
    parts = a[a.index('--parts') + 1] if '--parts' in a else None
    scale = float(a[a.index('--scale') + 1]) if '--scale' in a else 0.5
    im = compose(a[1], a[2], parts, scale)
    im = im.crop(im.getbbox())
    im.save(a[3])
    print(a[3], im.size)
