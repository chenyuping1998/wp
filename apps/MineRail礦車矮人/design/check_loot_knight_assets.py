"""Validate the production pixel palette, sprite sheets and installed cues."""

import json
import re
import wave
from pathlib import Path

from PIL import Image


APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static/assets'
ART = STATIC / 'sprites/lootKnight'
SOUND = STATIC / 'audio'
palette = json.loads((APP / 'design/palette_master.json').read_text(encoding='utf-8'))
colors = {tuple(bytes.fromhex(color[1:])) for color in palette['colors']}
assert len(colors) == 32 and palette['artPixelsPerCell'] == [64, 42]

registries = ''.join((APP/'src/game'/file).read_text(encoding='utf-8') for file in ('assets.ts', 'assetsBounty.ts'))
refs = set(re.findall(r'sprites/lootKnight/([a-zA-Z0-9_/.-]+\.(?:png|webp|json))', registries))
assert set(f'symbols/{name}.png' for name in ('H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'W', 'VS', 'KILL', 'S')) <= refs
assert 'car/car_rest.png' in refs
frame_atlases = {}
leftovers = []
for ref in sorted(refs):
    # Comments can mention intermediate directories; these references all name files.
    path = ART / ref
    if path.suffix == '.json':
        doc = json.loads(path.read_text(encoding='utf-8'))
        with Image.open(path.with_name(doc['meta']['image'])) as image:
            assert image.size == (doc['meta']['size']['w'], doc['meta']['size']['h']), ref
            for name, entry in doc['frames'].items():
                assert name not in frame_atlases, f'Duplicate Pixi frame key {name}: {frame_atlases.get(name)} and {ref}'
                frame_atlases[name] = ref
                rect = entry['frame']
                assert rect['x'] >= 0 and rect['y'] >= 0, ref
                assert rect['x'] + rect['w'] <= image.width and rect['y'] + rect['h'] <= image.height, ref
                frame = image.crop((rect['x'], rect['y'], rect['x']+rect['w'], rect['y']+rect['h']))
                # The dissolve starts and ends fully transparent. Backdrop
                # loops also use empty drawings for their quiet intervals.
                assert frame.getchannel('A').getbbox() or ref.startswith('scene/') or ref == 'fx/ore_dissolve.json', ref
        continue
    # Mine Rail 12-14: the locked 32 colours cover the art redrawn for Mine Rail (symbols, cards, the cart icon, the
    # dwarf); the backdrop plates keep their own 32 colours; Loot Knight leftovers not yet replaced are counted
    ours = ref.startswith(('symbols/', 'cards/', 'cards_dark/')) or ref in ('car/car_rest.png', 'people/driver.png')
    if not ours:
        if ref.startswith('scene/'):
            with Image.open(path) as image:
                assert len(image.convert('RGB').getcolors(maxcolors=4096) or range(9999)) <= 64, ref
        else:
            leftovers.append(ref)
        continue
    with Image.open(path) as image:
        rgba = image.convert('RGBA')
        entries = rgba.getcolors(maxcolors=64)
        assert entries is not None and all(pixel[3] == 0 or (pixel[3] == 255 and pixel[:3] in colors) for _, pixel in entries), ref

sound = (APP/'src/components/Sound.svelte').read_text(encoding='utf-8')
tracks = {SOUND/path for path in re.findall(r"'(loot_knight/[^']+\.(?:m4a|wav))'", sound)}
assert len(tracks) >= 50 and all(path.is_file() for path in tracks)
assert sum(path.stat().st_size for path in tracks) <= 6_000_000
for path in tracks:
    if path.suffix == '.wav':
        with wave.open(str(path), 'rb') as stream:
            assert stream.getsampwidth() == 2 and stream.getframerate() == 44100, path
    elif path.stem.startswith('bgm_'):
        loop = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        assert 60 <= loop['end'] - loop['start'] <= 90, path
print(f'Loot Knight stills still to replace: {len(leftovers)}')
print(f'Validated {len(refs)} pixel art registrations and {len(tracks)} audio files')
