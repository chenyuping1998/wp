"""Form light for flat game art, rendered in Blender (2026-11-25):

    python tools/blender-fx/rim_light.py symbols <app dir> <work dir>
    python tools/blender-fx/rim_light.py cast <app dir> <work dir>

The art is flat; read under a moving light it stays a sticker. This gives each piece a relief and lets Blender light
it: a height is inflated from the silhouette (sqrt of the distance to the edge over a radius, so the outline rolls
off like a cushion) with a little of the ink as grooves, and render_rim_light.py lights it with a raking sun, once
with the relief and once flat. The difference is the light the FORM adds: highlights along the edges that face the
sun and on round shapes, nothing on the flat middle. That is written as an RGBA layer (RGB = the added light, A =
the piece's own alpha) for an additive Spine slot over the piece.

symbols: every high / WILD body, low glyph and scatter subject in static/assets/artBriefSymbols →
  <stem>_rimL.png (warm sun from the upper left, el 24°) and <stem>_rimR.png (cool, from the right, el 30°), 256².
cast: every drawing in static/assets/castSpine43/<who>/cast_atlas (read from design/qa_cast/atlas_base/<who>/, saved there the first time)
  → frames <prefix>rim_<name> at half size, untrimmed (the rig maps UVs frame-relative), packed below the drawings in
  the same cast_atlas.{png,json}; sun from the board side (left).
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter

BLENDER = 'E:/Blender/blender.exe'
HERE = Path(__file__).resolve().parent
mode, app, work = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
work.mkdir(parents=True, exist_ok=True)


def prep(im: Image.Image, key: str, radius: float):
    a = np.asarray(im.getchannel('A')).astype(np.float32) / 255
    mask = a > 0.5
    dist = distance_transform_edt(mask)
    dome = np.sqrt(np.clip(dist / radius, 0, 1))
    rgb = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    ink = gaussian_filter(1 - lum, 1.2) * mask
    height = gaussian_filter(dome, 1.5) - 0.06 * ink
    height = np.clip(height, 0, 1)
    hp = work / f'{key}_h.png'
    Image.fromarray((height * 65535).astype(np.uint16)).save(hp)
    ap = work / f'{key}_a.png'
    im.save(ap)
    return str(ap), str(hp)


def run(items):
    job = work / 'job.json'
    job.write_text(json.dumps({'items': items}), 'utf8')
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(HERE / 'render_rim_light.py'), '--', str(job)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if 'rim renders done' not in r.stdout:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit('blender failed')


def rim_of(key: str, light: str, alpha: np.ndarray, gain: float):
    lit = np.asarray(Image.open(work / f'{key}_{light}.png').convert('RGB')).astype(np.float32) / 255
    flat = np.asarray(Image.open(work / f'{key}_{light}_flat.png').convert('RGB')).astype(np.float32) / 255
    add = np.clip(lit - flat, 0, None) * gain
    add = np.clip(add, 0, 1)
    out = np.dstack([add, alpha[..., None]])
    return Image.fromarray((out * 255).round().astype(np.uint8), 'RGBA')


LIGHTS = {'L': {'az': 150, 'el': 24}, 'R': {'az': 10, 'el': 30}}

if mode == 'symbols':
    man = json.loads((app / 'src/game/artBriefSymbols.json').read_text('utf8'))
    base = app / 'static/assets/artBriefSymbols'
    pieces = []
    for sid, rig in man['rigs'].items():
        for p in rig['parts']:
            main = (rig['kind'] in ('high', 'wild') and any(t in p['file'] for t in ('_body', '_subject'))) \
                or (rig['kind'] == 'low' and p['motion'] == 'glyph') \
                or (rig['kind'] == 'scatter' and p is rig['parts'][0])
            if main:
                pieces.append(p['file'])
    items = []
    for f in sorted(set(pieces)):
        key = f.removesuffix('.png')
        im = Image.open(base / f).convert('RGBA').resize((512, 512), Image.LANCZOS)
        alb, hgt = prep(im, key, radius=34)
        out = {}
        for n, l in LIGHTS.items():
            out[n] = {**l, 'path': str(work / f'{key}_{n}.png')}
            out[f'{n}_flat'] = {**l, 'bump': 0, 'path': str(work / f'{key}_{n}_flat.png')}
        items.append({'albedo': alb, 'height': hgt, 'w': 512, 'h': 512, 'out': out})
    run(items)
    for it in items:
        key = Path(it['albedo']).name.removesuffix('_a.png')
        alpha = np.asarray(Image.open(it['albedo']).getchannel('A')).astype(np.float32) / 255
        for n in LIGHTS:
            rim_of(key, n, alpha, 2.2).resize((256, 256), Image.LANCZOS).save(base / f'{key}_rim{n}.png', optimize=True)
    print('symbol rims', len(items))

elif mode == 'cast':
    for who in ('alchemist', 'homunculus'):
        d = app / 'static/assets/castSpine43' / who
        # the drawings only: a sheet this script already merged into keeps its rims below the original area
        keep = app / 'design/qa_cast/atlas_base' / who     # outside static/: not shipped
        keep.mkdir(parents=True, exist_ok=True)
        base_json, base_png = keep / 'cast_atlas.json', keep / 'cast_atlas.png'
        if not base_json.exists():
            base_json.write_bytes((d / 'cast_atlas.json').read_bytes())
            base_png.write_bytes((d / 'cast_atlas.png').read_bytes())
        atlas = json.loads(base_json.read_text('utf8'))
        sheet = Image.open(base_png).convert('RGBA')
        items, names = [], []
        for name, fr in atlas['frames'].items():
            r = fr['frame']
            im = sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
            if fr.get('rotated'):
                raise SystemExit(f'{name}: rotated frames not handled')
            key = f'{who}_{name}'
            alb, hgt = prep(im, key, radius=max(10.0, 0.09 * min(r['w'], r['h'])))
            l = LIGHTS['L']
            items.append({'albedo': alb, 'height': hgt, 'w': r['w'], 'h': r['h'], 'out': {
                'L': {**l, 'path': str(work / f'{key}_L.png')},
                'L_flat': {**l, 'bump': 0, 'path': str(work / f'{key}_L_flat.png')}}})
            names.append((name, key, r['w'], r['h']))
        run(items)
        # shelf-pack the half-size rims, untrimmed
        tiles = []
        for name, key, w, h in names:
            alpha = np.asarray(Image.open(work / f'{key}_a.png').getchannel('A')).astype(np.float32) / 255
            tiles.append((name, rim_of(key, 'L', alpha, 2.2).resize((max(1, w // 2), max(1, h // 2)), Image.LANCZOS)))
        W = 1024
        x = y = row = 0
        place = {}
        for name, t in sorted(tiles, key=lambda nt: -nt[1].height):
            if x + t.width + 2 > W:
                x, y, row = 0, y + row + 2, 0
            place[name] = (x, y, t)
            x += t.width + 2
            row = max(row, t.height)
        H = 1 << int(np.ceil(np.log2(y + row + 2)))
        out = Image.new('RGBA', (W, H))
        frames = {}
        prefix = name_prefix = None
        for name, (x0, y0, t) in place.items():
            out.paste(t, (x0, y0))
            cut = name.index('_') + 1  # wa43mg_ / wa43fg_
            rim_name = f'{name[:cut]}rim_{name[cut:]}'
            frames[rim_name] = {'frame': {'x': x0, 'y': y0, 'w': t.width, 'h': t.height}, 'rotated': False, 'trimmed': False,
                                'spriteSourceSize': {'x': 0, 'y': 0, 'w': t.width, 'h': t.height},
                                'sourceSize': {'w': t.width, 'h': t.height}}
        # merged under the drawings in ONE sheet (the game and the hub editor both read cast_atlas.json):
        # the original area is untouched, its frames keep their coordinates; design/qa_cast/atlas_base is the original
        bw, bh = sheet.size
        merged = Image.new('RGBA', (max(bw, W), bh + H))
        merged.paste(sheet, (0, 0))
        merged.paste(out, (0, bh))
        for f in frames.values():
            f['frame']['y'] += bh
        full = {**atlas, 'frames': {**atlas['frames'], **frames}}
        full['meta'] = {**atlas['meta'], 'size': {'w': merged.width, 'h': merged.height},
                        'note': 'drawings + tools/blender-fx/rim_light.py form light (<prefix>rim_*, half size, untrimmed) below them; design/qa_cast/atlas_base = drawings only'}
        merged.save(d / 'cast_atlas.png', optimize=True)
        (d / 'cast_atlas.json').write_text(json.dumps(full, indent=1), 'utf8')
        for stale in ('cast_rim_atlas.png', 'cast_rim_atlas.json'):
            (d / stale).unlink(missing_ok=True)
        print(who, 'cast rims', len(frames), 'merged sheet', merged.size)
