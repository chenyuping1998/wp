"""Pack the Fishnet Fatale cast (showgirl headliner MG / lounge singer FG) for the app-owned 4.3 renderer.

Source of truth: new-games/fishnet-fatale/art/cast/<who>/export/ (the stand34 kit rig exported for SPEC 6.2 method A:
only the idle is a real motion, the other eight clips are clocks for the hand-drawn acts, castDrawn.ts). Every Spine
image is a full 1024x1536 canvas; each is cropped to its alpha box and packed into one PAGE x PAGE page per figure; the
renderer (src/game/dragonCastScene.ts, Dragon Tide file names kept) draws the crop at (cropX, cropY) inside the
attachment's full canvas.

The singer's microphone stand is not on her rig (it never moves): it goes in here as one more slot, first in the draw
order (behind her), on the root bone at its canvas place, so the idle shows the same stand, at the same pixels, as the
hand-drawn acts (2026-12-13-cast-frames/stand.py puts this very image into every drawing).

    /Applications/anaconda3/bin/python3 design/cast_fishnet/build_runtime.py
    node design/cast_dragon/motion_extents.mjs
"""
from pathlib import Path
import json, os, shutil, sys
from PIL import Image

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
SRC = Path(os.environ.get('CAST_SRC', '/Users/stone/stake-engine/new-games/fishnet-fatale/art/cast'))
sys.path.insert(0, str(APP / 'design' / 'cast_dragon'))
from build_runtime import skyline, sha  # noqa: E402  (the Dragon Tide packer's helpers)
import build_runtime as bt  # noqa: E402

PAGE = 2048
CAST = {'mg': ('headliner', 'dragonKing'), 'fg': ('singer', 'dragonPrincess')}   # file keys kept from Dragon Tide
ORIGIN = (512, 1456)
STAND = SRC / 'singer' / 'props' / 'mic_stand.png'


def build(kind: str):
    who, key = CAST[kind]
    exp = SRC / who / 'export'
    rig = json.loads((exp / f'{who}.json').read_text())
    images = {name: exp / 'images' / f'{name}.png'
              for name in {n for slot in rig['skins'][0]['attachments'].values() for n in slot}}
    if who == 'singer':
        # root space: x right, y up, the root at canvas ORIGIN; a full-canvas region centred on the canvas centre
        rig['slots'].insert(0, {'name': 'mic_stand', 'bone': 'root', 'attachment': 'mic_stand'})
        rig['skins'][0]['attachments']['mic_stand'] = {'mic_stand': {
            'x': 1024 / 2 - ORIGIN[0], 'y': ORIGIN[1] - 1536 / 2, 'width': 1024, 'height': 1536}}
        images['mic_stand'] = STAND
    entries = {}
    for name, path in sorted(images.items()):
        assert path.exists(), f'missing Spine image {path}'
        image = Image.open(path).convert('RGBA')
        assert image.size == (1024, 1536), (name, image.size)
        box = image.getchannel('A').getbbox()
        entries[name] = (image.crop(box), box, sha(path))
    bt.PAGE = PAGE
    for scale in (1.0, 0.9, 0.8, 0.75, 0.7):
        sized = {n: (im if scale == 1 else im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS))
                 for n, (im, _, _) in entries.items()}
        try:
            place = skyline([(n, im.width + 4, im.height + 4) for n, im in sized.items()])
            break
        except AssertionError:
            continue
    atlas = Image.new('RGBA', (PAGE, PAGE))
    parts = {}
    for name, (image, box, digest) in entries.items():
        x, y = place[name]; x += 2; y += 2
        im = sized[name]
        atlas.alpha_composite(im, (x, y))
        parts[name] = {'x': x, 'y': y, 'width': image.width, 'height': image.height, 'aw': im.width, 'ah': im.height,
                       'cropX': box[0], 'cropY': box[1], 'sourceSha256': digest}
    folder = APP / 'static/assets/sprites/dragonCast'; folder.mkdir(parents=True, exist_ok=True)
    out = folder / f'{kind}-atlas.png'
    atlas.save(out, optimize=True)
    game = APP / 'src/game'
    (game / f'{key}Atlas.json').write_text(json.dumps({'width': PAGE, 'height': PAGE, 'scale': scale, 'parts': parts}, indent=1) + '\n')
    (game / f'{key}Data.json').write_text(json.dumps(rig, separators=(',', ':')) + '\n')
    report = json.loads((exp / 'report.json').read_text())
    return {'who': who, 'atlas': str(out.relative_to(APP)), 'atlasSha256': sha(out), 'page': PAGE, 'scale': scale,
            'spine': str(exp / f'{who}.json'), 'spineSha256': sha(exp / f'{who}.json'),
            # the runtime rig is the export re-serialised (plus the singer's stand slot), so it has its own digest
            'runtime': f'src/game/{key}Data.json', 'runtimeSha256': sha(game / f'{key}Data.json'), 'drawings': len(parts),
            'hipY': report['hipY'], 'release': report['release'], 'restBBox': report['restBBox'],
            'usedPixels': sum(p['width'] * p['height'] for p in parts.values())}


if __name__ == '__main__':
    manifest = {kind: build(kind) for kind in CAST}
    (HERE / 'runtime-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    for kind, m in manifest.items():
        print(kind, m['who'], m['drawings'], 'drawings ->', m['atlas'], 'scale', m['scale'], 'hipY', m['hipY'],
              'release', m['release']['slot'], m['release']['drawing'], m['release']['x'], m['release']['y'])

if __name__ == '__main__':
    # claude-review:after-render
    import runpy as _claude_runpy
    _claude_runpy.run_path('/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py')["after_render"](__file__)
