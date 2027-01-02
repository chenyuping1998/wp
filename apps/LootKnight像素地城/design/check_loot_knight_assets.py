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
# the cut stones have tones of their own (design/gem3d.py RAMPS)
gems = colors | {tuple(bytes.fromhex(color[1:])) for color in palette['gems']}

registries = ''.join((APP/'src/game'/file).read_text(encoding='utf-8') for file in ('assets.ts', 'assetsBounty.ts'))
refs = set(re.findall(r'sprites/lootKnight/([a-zA-Z0-9_/.-]+\.(?:png|webp|json))', registries))
assert set(f'symbols/{name}.png' for name in ('H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'W', 'VS', 'KILL', 'S')) <= refs
assert 'car/car_rest.png' in refs
frame_atlases = {}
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
                assert frame.getchannel('A').getbbox(), ref
        continue
    with Image.open(path) as image:
        rgba = image.convert('RGBA')
        entries = rgba.getcolors(maxcolors=64)
        if re.match(r'hud/board_(frame|seams|gilt)', ref):
            # the frame round the reels (constants.ts BOARD_FRAME_ART + margin): it hangs over the board by a dot or two at most
            assert rgba.size == (378, 266), ref
            assert rgba.crop((29 + 6, 28 + 12, 29 + 320 - 6, 28 + 210 - 12)).getbbox() is None, ref
            assert all(p[3] in (0, 255) or p == (0x15, 0x13, 0x21, 128) for _, p in entries), ref
            entries = [e for e in entries if e[1][3] != 128]  # the shade it throws on the cells
        allowed = gems if re.fullmatch(r'symbols/L\d\.png', ref) else colors
        assert entries is not None and all(pixel[3] == 0 or (pixel[3] == 255 and pixel[:3] in allowed) for _, pixel in entries), ref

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
print(f'Validated {len(refs)} pixel art registrations and {len(tracks)} audio files')
