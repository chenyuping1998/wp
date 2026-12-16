#!/usr/bin/env python3
"""Tan Lines cast → game assets (Spine 4.3, spine-motion-kit stand34 output). Ported from Wild Alchemy.

The kit writes one full-canvas 1024×1536 PNG per attachment. This crops every attachment to its alpha
box, packs the crops into one atlas per figure (a Pixi `sprites` sheet) and moves each region
attachment's centre by the crop offset, so the rig draws exactly the same pixels in the same place.

  /Applications/anaconda3/bin/python3 design/build_game_cast.py [ace|captain] [--force]

Ends with the Claude API motion review (house rule B18b, qc-hub/claude-review). Refuses to overwrite a cast.json the
motion-correction hub has edited since the last export (see guard()).

Inputs (new-games/tan-lines/art/cast, see its 拆層紀錄.md):
  ace      ace/spine/ace.json         + images/   (MG ace hitter)
  captain  captain/spine/captain.json + images/   (FG final-rival captain)
Outputs: static/assets/castSpine43/<who>/{cast.json, cast_atlas.json, cast_atlas.png}

Approach A (as Fishnet Fatale): the game plays only the skeleton IDLE; the big one-shot moves (the spike, the wins,
the turn) come later as hand-drawn frames. So the exported rig keeps `idle` alone and drops every other kit clip
(idle_fidget, gaze, react_small, … — never reviewed, and castRig43 measures placement over every clip).
CastAlchemy keeps the idle running through a cue whose clip the rig lacks (restarting an idle copy on every win
snapped the ponytail back to frame 0, and turbo sped it up); trans_out without a clip fades the figure out at
REF_TIMING.transOutDissolve, as the `cast_release` event would.
"""
import hashlib, json, math, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..'))
ART = os.path.abspath(os.path.join(APP, '..', '..', '..', 'new-games', 'tan-lines', 'art', 'cast'))
CAST = {
    'ace': {'rig': 'ace/spine/ace.json', 'prefix': 'tl43ace_'},
    'captain': {'rig': 'captain/spine/captain.json', 'prefix': 'tl43cap_'},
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


def idle_only(rig):
    """The rig with its `idle` clip alone (Approach A); everything else the kit wrote is dropped."""
    if 'idle' not in rig['animations']:
        raise SystemExit('rig has no idle clip')
    rig['animations'] = {'idle': rig['animations']['idle']}
    rig.pop('events', None)
    return rig


def build(who, cfg):
    rig_path = os.path.join(ART, cfg['rig'])
    rig = idle_only(json.load(open(rig_path)))
    img_dir = os.path.join(os.path.dirname(rig_path), rig['skeleton'].get('images', './images/'))
    if not rig['skeleton']['spine'].startswith('4.3.'):
        raise SystemExit(f'{who}: not a Spine 4.3 rig')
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
            crops[name] = (im.crop(box), box, im.size)
            sizes[name] = (box[2] - box[0], box[3] - box[1])

    pos, (aw, ah) = pack(sizes)
    atlas = Image.new('RGBA', (aw, ah), (0, 0, 0, 0))
    frames = {}
    for name, (crop, box, _) in crops.items():
        x, y = pos[name]
        atlas.paste(crop, (x, y))
        w, h = sizes[name]
        frames[cfg['prefix'] + name] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}

    # Move every region centre by its crop offset (image y runs down, attachment y up).
    for slot, atts in skin.items():
        for name, att in atts.items():
            _, (bx, by, bx1, by1), (iw, ih) = crops[name]
            w, h = bx1 - bx, by1 - by
            dx, dy = bx + w / 2 - iw / 2, ih / 2 - (by + h / 2)
            t = math.radians(att.get('rotation', 0))
            att['x'] = round(att.get('x', 0) + dx * math.cos(t) - dy * math.sin(t), 4)
            att['y'] = round(att.get('y', 0) + dx * math.sin(t) + dy * math.cos(t), 4)
            att['width'], att['height'] = w, h

    out = os.path.join(APP, 'static', 'assets', 'castSpine43', who)
    os.makedirs(out, exist_ok=True)
    atlas.save(os.path.join(out, 'cast_atlas.png'), optimize=True)
    sheet = {'frames': frames, 'meta': {'app': 'build_game_cast.py', 'image': 'cast_atlas.png',
             'format': 'RGBA8888', 'size': {'w': aw, 'h': ah}, 'scale': '1'}}
    json.dump(sheet, open(os.path.join(out, 'cast_atlas.json'), 'w'), indent=1)
    src_hash = hashlib.sha256(open(rig_path, 'rb').read()).hexdigest()[:16]
    rig['skeleton']['images'] = ''
    rig['tanLines'] = {'prefix': cfg['prefix'], 'source': cfg['rig'], 'sourceSha256_16': src_hash,
                     'clips': 'idle only (Approach A)'}
    json.dump(rig, open(os.path.join(out, 'cast.json'), 'w'), separators=(',', ':'))
    used = sum(w * h for w, h in sizes.values())
    print(f'{who}: {len(crops)} images → atlas {aw}×{ah} ({used / (aw * ah):.0%} used), rig {src_hash}')
    return crops


def verify(who, crops):
    """The cropped rig must put every image pixel where the full-canvas rig did:
    map each crop's corners through both attachment frames and compare."""
    rig = json.load(open(os.path.join(ART, CAST[who]['rig'])))
    new = json.load(open(os.path.join(APP, 'static', 'assets', 'castSpine43', who, 'cast.json')))
    worst = 0.0
    for slot, atts in rig['skins'][0]['attachments'].items():
        for name, a in atts.items():
            b = new['skins'][0]['attachments'][slot][name]
            _, (bx, by, bx1, by1), (iw, ih) = crops[name]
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


# The motion-correction hub (qc-hub, house rule B18a) saves straight into castSpine43/<who>/cast.json. Each export
# records the hash of what it wrote; a cast.json that no longer matches was edited there, and rebuilding would throw
# those edits away. Port them into the source (spine-motion qc) first, or pass --force.
HASHES = os.path.join(HERE, 'cast_export_hashes.json')


def guard(who, force):
    out = os.path.join(APP, 'static', 'assets', 'castSpine43', who, 'cast.json')
    known = json.load(open(HASHES)).get(who) if os.path.exists(HASHES) else None
    if force or not known or not os.path.exists(out):
        return
    if hashlib.sha256(open(out, 'rb').read()).hexdigest()[:16] != known:
        raise SystemExit(f'{who}: cast.json was changed after the last export (motion-correction hub?). '
                         'Port the edits into the source first, or rerun with --force.')


def record(who):
    out = os.path.join(APP, 'static', 'assets', 'castSpine43', who, 'cast.json')
    known = json.load(open(HASHES)) if os.path.exists(HASHES) else {}
    known[who] = hashlib.sha256(open(out, 'rb').read()).hexdigest()[:16]
    json.dump(known, open(HASHES, 'w'), indent=1, sort_keys=True)


if __name__ == '__main__':
    force = '--force' in sys.argv
    for who in ([a for a in sys.argv[1:] if not a.startswith('--')] or CAST):
        if who not in CAST:
            raise SystemExit(f'unknown figure {who} (known: {", ".join(CAST)})')
        guard(who, force)
        verify(who, build(who, CAST[who]))
        record(who)
    # claude-review:after-render
    import runpy as _claude_runpy
    _claude_runpy.run_path('/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py')["after_render"](__file__)
