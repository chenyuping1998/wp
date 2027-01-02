"""Generate the phone textures, or verify the release budget with --check."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from PIL import Image


APP = Path(__file__).resolve().parent.parent
ASSETS = APP / 'static/assets'
GAME = APP / 'src/game'
IMAGE_EXTENSIONS = {'.png', '.webp', '.jpg', '.jpeg'}
MIB = 1024 ** 2
HANDHELD_PEAK_MIB = 240


def registry_images():
    files = set()
    for sources in GAME.glob('assets*.ts'):
        for ref in re.findall(r"new URL\('\.\./\.\./assets/([^']+)'", sources.read_text(encoding='utf-8')):
            file = ASSETS / ref
            if file.suffix in IMAGE_EXTENSIONS:
                files.add(ref)
            if file.suffix == '.json':
                image = json.loads(file.read_text(encoding='utf-8')).get('meta', {}).get('image')
                if image:
                    files.add((Path(ref).parent / image).as_posix())
    return files


def scene_images(scene, lights):
    folder = f'artBriefMotion/{scene}'
    meta = json.loads((ASSETS / folder / 'scene.json').read_text(encoding='utf-8'))
    meshes = {part['image'] for part in meta['meshes']}
    relights = {part[key] for part in lights[scene]['passes'] for key in ('tex', 'texB') if part.get(key)}
    return {f'{folder}/{file}' for file in meshes | relights | {'images/00_base.jpg'}}


def decoded_bytes(files):
    total = 0
    for ref in files:
        with Image.open(ASSETS / ref) as image:
            total += image.width * image.height * 4
    return total


def main(check):
    registry = registry_images()
    symbols = {f'artBriefSymbols/{file.name}' for file in (ASSETS / 'artBriefSymbols').glob('*.png')}
    fx = {f'sprites/wildAlchemyFx/{stem}.webp' for stem in (
        'cardmorph_h1', 'cardmorph_h2', 'cardmorph_h3', 'cardmorph_h4', 'paint_splat', 'paint_splash', 'toon_smoke',
    )}
    lights = json.loads((GAME / 'sceneLight.json').read_text(encoding='utf-8'))
    scenes = scene_images('mg', lights) | scene_images('fg', lights)
    candidates = symbols | fx | {ref for ref in registry if '/win_' in ref and ref.endswith('.jpg')}
    mapping = {}
    for ref in sorted(candidates):
        source = ASSETS / ref
        with Image.open(source) as image:
            width, height = image.size
            # Exact halves preserve coordinates in sliced atlases and symbol rigs.
            if width * height < 128 * 128 or width % 2 or height % 2:
                continue
            digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
            target = f'{ref.rsplit(".", 1)[0]}.{digest}@0.5x.webp'
            mapping[ref] = target
            if not check:
                scaled = image.convert('RGBA').resize((width // 2, height // 2), Image.Resampling.BOX)
                scaled.save(ASSETS / target, lossless=True)
    manifest = GAME / 'liteTextureMap.json'
    if check:
        if json.loads(manifest.read_text(encoding='utf-8')) != mapping:
            raise SystemExit('Phone art is stale. Run python design/handheld_textures.py.')
        render_budget = (GAME / 'renderBudget.ts').read_text(encoding='utf-8')
        game = (APP / 'src/components/Game.svelte').read_text(encoding='utf-8')
        renderer = (APP.parent.parent / 'packages/pixi-svelte/dist/components/InitialiseApplication.svelte').read_text(encoding='utf-8')
        if ('setMaxResolution(2)' not in render_budget or
                not game.split('<script lang="ts">', 1)[1].lstrip().startswith("import '../game/renderBudget';") or
                'getRenderResolution(' not in renderer):
            raise SystemExit('The Pixi renderer must be capped at 2x before game initialisation.')
    else:
        manifest.write_text(json.dumps(mapping, indent=2) + '\n', encoding='utf-8')
    all_images = registry | scenes | symbols | fx
    desktop = decoded_bytes(all_images) / MIB
    handheld = decoded_bytes({mapping.get(ref, ref) for ref in all_images}) / MIB
    if handheld > HANDHELD_PEAK_MIB:
        raise SystemExit(f'Phone decoded art {handheld:.1f} MiB exceeds {HANDHELD_PEAK_MIB} MiB.')
    print(f'OK texture budget: desktop {desktop:.1f} MiB, phone {handheld:.1f}/{HANDHELD_PEAK_MIB} MiB (both scenes included)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    main(parser.parse_args().check)
