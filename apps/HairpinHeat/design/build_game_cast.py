#!/usr/bin/env python3
"""Hairpin Heat side characters → game assets (Spine 4.3, spine-motion-kit stand34 output).
Ported from Bounty Blade's exporter (brief 1125G).

The kit writes one full-canvas 1024×1536 PNG per attachment. This crops every attachment to its alpha
box, packs the crops into one atlas per figure (a Pixi `sprites` sheet) and moves each region
attachment's centre by the crop offset, so the rig draws exactly the same pixels in the same place.

  /Applications/anaconda3/bin/python3 design/build_game_cast.py            # every figure whose rig exists
  /Applications/anaconda3/bin/python3 design/build_game_cast.py driver     # one figure

Inputs (new-games/hairpin-heat/art/2026-11-23-side-cast, read only):
  driver  driver/driver_spine/driver.json + images/   (base game; drawn facing the board, never mirrored)
  rival   rival/rival_spine/rival.json   + images/    (both free games; same; skipped while it does not exist)
Outputs:
  static/assets/cast43/<who>/{cast.json, cast_atlas.json, cast_atlas.png}
  static/assets/cast43/index.json   which figures exist (game/castRig43.ts reads it, so a figure that has not
                                    been exported is never fetched: no 404, and the rival shows up on her own
                                    the first time this script finds her rig — no code change)

Checks, every run (a failure stops the script):
  - geometry: every crop corner lands where the full-canvas attachment put it (≤ 0.01 px);
  - pixels: each atlas frame read back from the saved PNG equals the kit image's crop exactly (RGBA), and the
    kit image has no pixel with alpha > 0 outside the crop.
Each cast.json carries `castPack.sha1`: sha1 of the kit's images/*.png (sorted by name) then the rig json,
the same number the art handoff (狀態.md) quotes, so the game build can be matched to an art revision.
"""
import hashlib, json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..'))
ART = os.path.abspath(os.path.join(APP, '..', '..', '..', 'new-games', 'hairpin-heat', 'art', '2026-11-23-side-cast'))
OUT = os.path.join(APP, 'static', 'assets', 'cast43')
CAST = {
    'driver': {'rig': 'driver/driver_spine/driver.json', 'prefix': 'hh43mg_'},
    'rival': {'rig': 'rival/rival_spine/rival.json', 'prefix': 'hh43fg_'},
}
PAD = 2          # transparent border kept around each crop (bilinear sampling)
GAP = 2          # space between crops in the atlas
ATLAS_W = 2048


def crop_box(im):
    bb = im.getchannel('A').getbbox()
    if bb is None:
        raise SystemExit(f'empty attachment image')
    x0, y0, x1, y1 = bb
    return max(0, x0 - PAD), max(0, y0 - PAD), min(im.width, x1 + PAD), min(im.height, y1 + PAD)


def pack(sizes):
    """Shelf packer, tallest first. Returns {name: (x, y)} and the atlas size."""
    order = sorted(sizes, key=lambda n: (-sizes[n][1], -sizes[n][0], n))
    pos, x, y, shelf = {}, 0, 0, 0
    for n in order:
        w, h = sizes[n]
        if x + w > ATLAS_W:
            x, y, shelf = 0, y + shelf + GAP, 0
        pos[n] = (x, y)
        x += w + GAP
        shelf = max(shelf, h)
    height = y + shelf
    h2 = 1
    while h2 < height:
        h2 *= 2
    return pos, (ATLAS_W, h2)


def art_sha1(rig_path, img_dir):
    """sha1 of images/*.png sorted by name, then the rig json (the art handoff's revision number)."""
    h = hashlib.sha1()
    for name in sorted(n for n in os.listdir(img_dir) if n.endswith('.png')):
        h.update(open(os.path.join(img_dir, name), 'rb').read())
    h.update(open(rig_path, 'rb').read())
    return h.hexdigest()


def build(who, cfg):
    rig_path = os.path.join(ART, cfg['rig'])
    rig = json.load(open(rig_path))
    img_dir = os.path.join(os.path.dirname(rig_path), rig['skeleton'].get('images', './images/'))
    if not rig['skeleton']['spine'].startswith('4.3.'):
        raise SystemExit(f'{who}: not a Spine 4.3 rig')
    if len(rig['skins']) != 1:
        raise SystemExit(f'{who}: {len(rig["skins"])} skins (the game reads the default skin only)')
    sha1 = art_sha1(rig_path, img_dir)
    skin = rig['skins'][0]['attachments']
    crops, sizes = {}, {}
    for slot, atts in skin.items():
        for name, att in atts.items():
            if att.get('type', 'region') != 'region':
                raise SystemExit(f'{who}: {slot}/{name} is not a region attachment')
            for k in att:
                if k not in ('x', 'y', 'rotation', 'width', 'height'):
                    raise SystemExit(f'{who}: {slot}/{name} has unsupported key {k}')
            if name in crops:
                continue
            im = Image.open(os.path.join(img_dir, att.get('path', name) + '.png')).convert('RGBA')
            if im.size != (att['width'], att['height']):
                raise SystemExit(f'{who}: {name} image {im.size} != attachment size')
            box = crop_box(im)
            crops[name] = (im.crop(box), box, im.size, im)
            sizes[name] = (box[2] - box[0], box[3] - box[1])

    pos, (aw, ah) = pack(sizes)
    atlas = Image.new('RGBA', (aw, ah), (0, 0, 0, 0))
    frames = {}
    for name, (crop, box, _, _) in crops.items():
        x, y = pos[name]
        atlas.paste(crop, (x, y))
        w, h = sizes[name]
        frames[cfg['prefix'] + name] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}

    # Move every region centre by its crop offset (image y runs down, attachment y up).
    for slot, atts in skin.items():
        for name, att in atts.items():
            _, (bx, by, bx1, by1), (iw, ih), _ = crops[name]
            w, h = bx1 - bx, by1 - by
            dx, dy = bx + w / 2 - iw / 2, ih / 2 - (by + h / 2)
            t = math.radians(att.get('rotation', 0))
            att['x'] = round(att.get('x', 0) + dx * math.cos(t) - dy * math.sin(t), 4)
            att['y'] = round(att.get('y', 0) + dx * math.sin(t) + dy * math.cos(t), 4)
            att['width'], att['height'] = w, h

    out = os.path.join(OUT, who)
    os.makedirs(out, exist_ok=True)
    atlas.save(os.path.join(out, 'cast_atlas.png'), optimize=True)
    sheet = {'frames': frames, 'meta': {'app': 'build_game_cast.py', 'image': 'cast_atlas.png',
             'format': 'RGBA8888', 'size': {'w': aw, 'h': ah}, 'scale': '1'}}
    json.dump(sheet, open(os.path.join(out, 'cast_atlas.json'), 'w'), indent=1)
    rig['skeleton']['images'] = ''
    rig['castPack'] = {'prefix': cfg['prefix'], 'source': cfg['rig'], 'sha1': sha1}
    json.dump(rig, open(os.path.join(out, 'cast.json'), 'w'), separators=(',', ':'))
    used = sum(w * h for w, h in sizes.values())
    print(f'{who}: {len(crops)} images → atlas {aw}×{ah} ({used / (aw * ah):.0%} used), art sha1 {sha1}')
    return crops


def verify(who, crops):
    """The cropped rig must put every image pixel where the full-canvas rig did: map each crop's corners
    through both attachment frames and compare; then read the saved atlas back and compare every frame
    with the kit image, pixel for pixel."""
    rig = json.load(open(os.path.join(ART, CAST[who]['rig'])))
    new = json.load(open(os.path.join(OUT, who, 'cast.json')))
    worst = 0.0
    for slot, atts in rig['skins'][0]['attachments'].items():
        for name, a in atts.items():
            b = new['skins'][0]['attachments'][slot][name]
            _, (bx, by, bx1, by1), (iw, ih), _ = crops[name]
            for px, py in ((bx, by), (bx1, by), (bx, by1), (bx1, by1)):
                def local(att, ox, oy, w, h):
                    u, v = px - ox - w / 2, (h / 2) - (py - oy)
                    t = math.radians(att.get('rotation', 0))
                    return att['x'] + u * math.cos(t) - v * math.sin(t), att['y'] + u * math.sin(t) + v * math.cos(t)
                p0 = local(a, 0, 0, iw, ih)
                p1 = local(b, bx, by, b['width'], b['height'])
                worst = max(worst, math.hypot(p0[0] - p1[0], p0[1] - p1[1]))
    print(f'{who}: max corner drift {worst:.4f} px')
    if worst > 0.01:
        raise SystemExit(f'{who}: crop offsets wrong')

    atlas = np.asarray(Image.open(os.path.join(OUT, who, 'cast_atlas.png')).convert('RGBA'))
    sheet = json.load(open(os.path.join(OUT, who, 'cast_atlas.json')))
    prefix = CAST[who]['prefix']
    bad, dropped_rgb = [], 0
    for name, (_, (bx, by, bx1, by1), _, full) in crops.items():
        f = sheet['frames'][prefix + name]['frame']
        got = atlas[f['y']:f['y'] + f['h'], f['x']:f['x'] + f['w']]
        src = np.asarray(full)
        want = src[by:by1, bx:bx1]
        diff = int(np.count_nonzero(np.any(got != want, axis=2)))
        outside = src.copy()
        outside[by:by1, bx:bx1] = 0
        lost = int(np.count_nonzero(outside[..., 3]))
        # fully transparent pixels outside the crop whose colour channels were not zero (they draw nothing)
        dropped_rgb += int(np.count_nonzero(np.any(outside[..., :3] != 0, axis=2)))
        if diff or lost:
            bad.append(f'{name}: {diff} px differ inside the crop, {lost} visible px outside it')
    print(f'{who}: {len(crops)} atlas frames vs kit images/: '
          f'{"identical (RGBA, every pixel)" if not bad else "MISMATCH"}; '
          f'{dropped_rgb} fully transparent px with non-zero colour left outside the crops')
    if bad:
        raise SystemExit(f'{who}: ' + '; '.join(bad))


def write_index():
    """index.json: the figures that have an export (the game fetches nothing else)."""
    figures = {}
    for who, cfg in CAST.items():
        path = os.path.join(OUT, who, 'cast.json')
        if not os.path.exists(path):
            continue
        rig = json.load(open(path))
        figures[who] = {'rig': f'{who}/cast.json', 'atlas': f'{who}/cast_atlas.json',
                        'prefix': cfg['prefix'], 'sha1': rig.get('castPack', {}).get('sha1')}
    json.dump({'figures': figures}, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)
    print(f'index.json: {", ".join(figures) or "no figures"}')


if __name__ == '__main__':
    for who in (sys.argv[1:] or CAST):
        if who not in CAST:
            raise SystemExit(f'unknown figure {who} (known: {", ".join(CAST)})')
        if not os.path.exists(os.path.join(ART, CAST[who]['rig'])):
            print(f'{who}: no rig yet ({CAST[who]["rig"]}), skipped')
            continue
        verify(who, build(who, CAST[who]))
    write_index()

if __name__ == '__main__':
    # claude-review:after-render
    import runpy as _claude_runpy
    _claude_runpy.run_path('/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py')["after_render"](__file__)
