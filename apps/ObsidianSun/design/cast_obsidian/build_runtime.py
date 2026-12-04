"""Pack the Obsidian Sun cast (sun priest MG / serpent priestess FG) for the app-owned 4.3 renderer.

Source of truth: new-games/obsidian-sun/art/cast/<who>/ — the stand34 kit rig finished by
tools/finish_rig.py (raised-arm swap drawings from cast-order-1112b, clean rest drawings, fast
swings, wrist/elbow held while raised): <who>/spine/<who>.json + <who>/spine/images. Every Spine
image must be the same bytes as its source drawing (layers/ or layers_up/), so the game never
draws an older revision than the rig.

Each 1024x1536 drawing is cropped to its alpha box and packed (skyline, full resolution) into one
PAGE x PAGE page per character; the renderer (src/game/dragonCastScene.ts, Dragon Tide file names
kept) draws the crop at (cropX, cropY) inside the attachment's full canvas.
    /Applications/anaconda3/bin/python3 design/cast_obsidian/build_runtime.py
    node design/cast_dragon/motion_extents.mjs
"""
from pathlib import Path
import hashlib, json, os, shutil, sys
from PIL import Image

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
# 11-26: Delft Tulips cast (tulip broker MG / tulip-catalogue painter FG) from art/cast-delft (built by
# art/cast-delft/tools/build_v2.sh). The Plumed Altar cast (art/cast) is backed up in _plumed_altar_backup_1126/.
SRC = Path(os.environ.get('CAST_SRC', '/Users/stone/stake-engine/new-games/obsidian-sun/art/cast-delft'))
sys.path.insert(0, str(APP / 'design' / 'cast_dragon'))
from build_runtime import skyline, sha  # noqa: E402  (the Dragon Tide packer's helpers)
import build_runtime as bt  # noqa: E402

PAGE = 2048
CAST = {'mg': 'dragonKing', 'fg': 'dragonPrincess'}   # file keys kept from Dragon Tide


def build(who: str):
    key = CAST[who]
    char = SRC / who
    spine = char / 'spine'
    rig = json.loads((spine / f'{who}.json').read_text())
    used = {name for slot in rig['skins'][0]['attachments'].values() for name in slot}
    entries = {}
    for name in sorted(used):
        path = spine / 'images' / f'{name}.png'
        source = (char / 'layers_up' / f'{name}.png') if name.endswith(('_up', '_mid')) else (char / 'layers' / f'{name}.png')
        assert path.exists(), f'missing Spine image {path}'
        assert source.exists() and sha(source) == sha(path), f'Spine image differs from its drawing: {name}'
        image = Image.open(path).convert('RGBA')
        box = image.getchannel('A').getbbox()
        entries[name] = (image.crop(box), box, sha(path))
    # one 2048 page: full resolution when it fits, else every crop scaled down a little (the cast
    # shows at well under half its source size in game); geometry stays in canvas pixels, the
    # atlas size of each crop is 'aw' x 'ah'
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
    out = folder / f'{who}-atlas.png'
    atlas.save(out, optimize=True)
    game = APP / 'src/game'
    (game / f'{key}Atlas.json').write_text(json.dumps({'width': PAGE, 'height': PAGE, 'scale': scale, 'parts': parts}, indent=1) + '\n')
    shutil.copy2(spine / f'{who}.json', game / f'{key}Data.json')
    full = Image.open(char / 'approved' / 'full.png').getchannel('A').getbbox()
    return {'atlas': str(out.relative_to(APP)), 'atlasSha256': sha(out), 'page': PAGE, 'scale': scale,
            'spine': str(spine / f'{who}.json'), 'spineSha256': sha(spine / f'{who}.json'),
            'drawings': len(parts), 'assembledInkBox': full,
            'usedPixels': sum(p['width'] * p['height'] for p in parts.values())}


if __name__ == '__main__':
    manifest = {who: build(who) for who in CAST}
    (HERE / 'runtime-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    for who, m in manifest.items():
        print(who, m['drawings'], 'drawings ->', m['atlas'], m['page'], 'scale', m['scale'], 'ink box', m['assembledInkBox'])

if __name__ == '__main__':
    # claude-review:after-render
    import runpy as _claude_runpy
    _claude_runpy.run_path('/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py')["after_render"](__file__)
