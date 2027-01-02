"""Joint art of the cast, v10 (2026-12-25, user: the conversion acting was stiff, the joints had to be better).

    python design/qa_cast/fix_joints_v10.py [--restore]

Edits static/assets/castSpine43/<who>/cast_atlas.png in place, always starting from the untouched sheet kept in
design/qa_cast/atlas_base/<who>/cast_atlas_v9.png (made on the first run), so it can be run again.

The arms were cut from one standing drawing, and three things showed as soon as an arm really moved:
  elbow (front)   the forearm's own end carried an outline and a gold corner, so it read as a card lying on the
                  upper arm. It ends in a soft round now, inside the upper arm's own round elbow.
  elbow (back)    the upper-arm piece already holds the bent sleeve down to mid forearm; the forearm piece on top
                  repeated it with a ragged edge. It fades in past the bend instead, and the sleeve bends as one
                  mesh (act_cast_v10.mjs gives it weights across shoulder and elbow).
  shoulder (back) the hidden flap of the sleeve hung out of the armpit once the arm rose: cut.
  wrist (back)    leftovers past the cuff (hidden while the fist sits on the hip) are cut off.
Plus the trouser backing: the marble girl's stuck out of her coat at the hip even at rest. It is cut to 12 px inside
whatever covers it. And her neck, which kept the steps of its cut-out edge at the nape and under the chin.
The Blender form-light twins (rim_*) get the same masks; the front forearm's also dies out toward the elbow, where the
fold is in shadow (it burned the cream sleeve out to white there).
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
CAST = HERE.parents[1] / 'static/assets/castSpine43'
PREFIX = {'alchemist': 'wa43mg_', 'homunculus': 'wa43fg_'}
OUTLINE = (88, 40, 16, 255)

# joints in the part's own pixels (setup pose): elbow pivot, wrist pivot
AXIS = {
    'alchemist': {'arm_r_lower': ((33, 212), (85, 21)), 'arm_l_lower': ((16, 7), (126, 114))},
    'homunculus': {'arm_r_lower': ((29, 177), (84, 19)), 'arm_l_lower': ((38, 50), (130, 174))},
}
# front forearm: a round end that stays inside the upper arm's own round elbow (radius, side offset, first px kept)
CAP = {'alchemist': (35, 3, 5), 'homunculus': (33, 0, 3)}
# back forearm over the bent sleeve: [side offset, fade start, fade end] from the inside of the elbow to the outside
# (the outer edge starts at once: the sleeve under it is about 10 px narrower there)
OVERLAP = {
    'alchemist': [(-14, 34, 74), (8, 6, 30)],
    'homunculus': [(6, 10, 44), (30, -6, 18)],
}
# the shoulder flap of the back sleeve that hung out of the armpit once the arm rose
FLAP = {
    'alchemist': [(199, 90), (270, 90), (270, 172), (216, 172)],
    'homunculus': [(219, 84), (286, 84), (286, 204), (196, 204), (199, 141), (211, 124)],
}
# leftovers past the back cuff, and the edge to redraw
WRIST = {
    'alchemist': ([(152, 77), (145, 98), (143, 131), (131, 160), (131, 170), (200, 170), (200, 77)], [(150, 76), (144, 98)]),
    'homunculus': ([(150, 160), (143, 183), (137, 186), (118, 191), (113, 198), (97, 184), (92, 215), (185, 215), (185, 160)], [(149, 163), (142, 183), (118, 190)]),
}

# the marble girl's neck: [skin over the notch, colour], then [cut, edge to redraw] for the front and the nape
NECK = {
    'homunculus': {
        'skin': ([(13, 86), (30, 86), (32, 108), (19, 108)], (245, 227, 206)),
        'edges': [
            ([(0, 74), (12, 74), (15, 92), (19, 106), (21, 122), (0, 122)], [(12, 73), (15, 92), (19, 106), (21, 123)]),
            ([(131, 0), (131, 191), (127, 191), (121, 150), (119, 112), (117, 78), (117, 50), (115, 22), (108, 0)], [(115, 20), (117, 50), (117, 78), (119, 112), (121, 152)]),
        ],
    },
}
# the form light on the front forearm fades out over this many px from the elbow
RIM_FOLD = (26, 92)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def along(size, axis):
    """per pixel: distance along the forearm from the elbow, and to its side"""
    (ex, ey), (hx, hy) = axis
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ax, ay = hx - ex, hy - ey
    length = (ax * ax + ay * ay) ** 0.5
    ax, ay = ax / length, ay / length
    return (xx - ex) * ax + (yy - ey) * ay, -(xx - ex) * ay + (yy - ey) * ax


def cap_mask(size, axis, cap):
    radius, side, first = cap
    s, p = along(size, axis)
    centre = first + radius
    d = np.hypot(s - centre, p - side)
    return np.where(s >= centre, 1.0, smooth((radius + 1 - d) / 7)).astype(np.float32)


def overlap_mask(size, axis, spec):
    s, p = along(size, axis)
    (p0, a0, b0), (p1, a1, b1) = spec
    k = smooth((p - p0) / (p1 - p0))
    a, b = a0 + (a1 - a0) * k, b0 + (b1 - b0) * k
    return smooth((s - a) / (b - a)).astype(np.float32)


def cut_mask(size, poly):
    big = Image.new('L', (size[0] * 4, size[1] * 4), 255)
    ImageDraw.Draw(big).polygon([(x * 4, y * 4) for x, y in poly], fill=0)
    return np.asarray(big.resize(size, Image.LANCZOS)).astype(np.float32) / 255


def green_elbow(sheet, f, axis):
    """the gold edge light of the forearm turned a corner at its end (the drawing's elbow): sleeve green instead"""
    box = (f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])
    px = np.asarray(sheet.crop(box)).astype(np.float32)
    s, _ = along((f['w'], f['h']), axis)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    gold = smooth((r - g - 14) / 26) * smooth((r - 110) / 50)
    # the soft joins and the outline beside the gold are part of it
    near = np.asarray(Image.fromarray((gold * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))).astype(np.float32) / 255
    k = (near * smooth((66 - s) / 30))[..., None]
    px[..., :3] = px[..., :3] * (1 - k) + np.array([28, 56, 42], np.float32) * k
    sheet.paste(Image.fromarray(np.round(px).astype(np.uint8), 'RGBA'), box[:2])


def patch(sheet, f, poly, colour):
    """plain colour over a small hole of the drawing (only where the part is solid)"""
    big = Image.new('L', (f['w'] * 4, f['h'] * 4), 0)
    ImageDraw.Draw(big).polygon([(x * 4, y * 4) for x, y in poly], fill=255)
    k = np.asarray(big.resize((f['w'], f['h']), Image.LANCZOS)).astype(np.float32)[..., None] / 255
    box = (f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])
    px = np.asarray(sheet.crop(box)).astype(np.float32)
    px[..., :3] = px[..., :3] * (1 - k) + np.array(colour, np.float32) * k
    sheet.paste(Image.fromarray(np.round(px).astype(np.uint8), 'RGBA'), box[:2])


def fold(sheet, f, full, axis):
    """the form light of the front forearm dies out into the fold of the elbow (`full`: size of the part it lights)"""
    box = (f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])
    s, _ = along(full, axis)
    k = smooth((s - RIM_FOLD[0]) / (RIM_FOLD[1] - RIM_FOLD[0])).astype(np.float32)
    k = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).resize((f['w'], f['h']), Image.LANCZOS)).astype(np.float32) / 255
    px = np.asarray(sheet.crop(box)).astype(np.float32)
    px[..., 3] *= k
    sheet.paste(Image.fromarray(np.round(px).astype(np.uint8), 'RGBA'), box[:2])


def covered(who, sheet, frames, joints):
    """the rest-pose cover over the backing, in the backing's own pixels: every later part but the arms and hands"""
    pre = PREFIX[who]
    base = frames[pre + 'pants_backing']['frame']
    # region: world box from pack_pants_backing.py COVERAGE (x0, y0, x1, y1), y up
    x0, y0, x1, y1 = {'alchemist': (-147, 571, 104, 804), 'homunculus': (-133, 503, 126, 814)}[who]
    acc = np.zeros((base['h'], base['w']), np.float32)
    yy, xx = np.mgrid[0:base['h'], 0:base['w']].astype(np.float32)
    wx, wy = x0 + xx + 0.5, y1 - yy - 0.5
    for part, j in joints[who].items():
        if part.startswith(('arm_', 'hand_', 'pants_', 'prop', 'head', 'beard', 'neck')) or pre + part not in frames:
            continue
        f = frames[pre + part]['frame']
        a = np.asarray(sheet.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])).getchannel('A')).astype(np.float32) / 255
        u = (j['cu'][0] * wx + j['cu'][1] * wy + j['cu'][2]) * f['w']
        v = (j['cv'][0] * wx + j['cv'][1] * wy + j['cv'][2]) * f['h']
        ok = (u >= 0) & (v >= 0) & (u < f['w']) & (v < f['h'])
        hit = np.zeros_like(acc)
        hit[ok] = a[v[ok].astype(int), u[ok].astype(int)]
        acc = np.maximum(acc, hit)
    solid = Image.fromarray((acc > 0.9).astype(np.uint8) * 255)
    return np.asarray(solid.filter(ImageFilter.MinFilter(25)).filter(ImageFilter.GaussianBlur(1))).astype(np.float32) / 255


def main():
    joints = json.loads((HERE / 'joints_px.json').read_text())
    for who, pre in PREFIX.items():
        live = CAST / who / 'cast_atlas.png'
        keep = HERE / 'atlas_base' / who / 'cast_atlas_v9.png'
        if '--restore' in sys.argv:
            shutil.copy2(keep, live)
            print(who, 'restored')
            continue
        if not keep.exists():
            shutil.copy2(live, keep)
        frames = json.loads((CAST / who / 'cast_atlas.json').read_text())['frames']
        sheet = Image.open(keep).convert('RGBA')
        out = sheet.copy()

        def edit(part, mask, stroke=None):
            for name in (pre + part, pre + 'rim_' + part):
                if name not in frames:
                    continue
                f = frames[name]['frame']
                box = (f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])
                im = out.crop(box)
                m = mask if mask.shape == (f['h'], f['w']) else np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((f['w'], f['h']), Image.LANCZOS)).astype(np.float32) / 255
                px = np.asarray(im).copy()
                px[..., 3] = np.round(px[..., 3] * m).astype(np.uint8)
                im = Image.fromarray(px, 'RGBA')
                if stroke and 'rim_' not in name:
                    big = Image.new('RGBA', (f['w'] * 4, f['h'] * 4), OUTLINE[:3] + (0,))
                    ImageDraw.Draw(big).line([(x * 4, y * 4) for x, y in stroke], fill=OUTLINE, width=11, joint='curve')
                    im.alpha_composite(big.resize((f['w'], f['h']), Image.LANCZOS))
                out.paste(im, box[:2])

        size = lambda part: (frames[pre + part]['frame']['w'], frames[pre + part]['frame']['h'])
        if who == 'alchemist':
            green_elbow(out, frames[pre + 'arm_r_lower']['frame'], AXIS[who]['arm_r_lower'])
        edit('arm_r_lower', cap_mask(size('arm_r_lower'), AXIS[who]['arm_r_lower'], CAP[who]))
        poly, stroke = WRIST[who]
        edit('arm_l_lower', overlap_mask(size('arm_l_lower'), AXIS[who]['arm_l_lower'], OVERLAP[who]) * cut_mask(size('arm_l_lower'), poly), stroke)
        edit('arm_l_upper', cut_mask(size('arm_l_upper'), FLAP[who]))
        edit('pants_backing', covered(who, sheet, frames, joints))
        fold(out, frames[pre + 'rim_arm_r_lower']['frame'], size('arm_r_lower'), AXIS[who]['arm_r_lower'])
        if who in NECK:
            poly, colour = NECK[who]['skin']
            patch(out, frames[pre + 'neck']['frame'], poly, colour)
            for poly, stroke in NECK[who]['edges']:
                edit('neck', cut_mask(size('neck'), poly), stroke)
        out.save(live, optimize=True)
        print(who, live.stat().st_size)


if __name__ == '__main__':
    main()
