"""Validate the production pixel palette, sprite sheets and installed cues."""

import json
import re
import wave
from pathlib import Path

from PIL import Image


APP = Path(__file__).resolve().parents[1]
STATIC = APP / 'static/assets'
# 12-12 the inherited art the game still loads ships from sprites/common (no other game's name in the upload);
# the Loot Knight palette check covers the files that came from sprites/lootKnight
ART = STATIC / 'sprites/common'
SOUND = STATIC / 'audio'
palette = json.loads((APP / 'design/palette_master.json').read_text(encoding='utf-8'))
colors = {tuple(bytes.fromhex(color[1:])) for color in palette['colors']}
assert len(colors) == 32 and palette['artPixelsPerCell'] == [64, 42]

registries = ''.join((APP/'src/game'/file).read_text(encoding='utf-8') for file in ('assets.ts', 'assetsBounty.ts'))
refs = {r for r in re.findall(r'sprites/common/([a-zA-Z0-9_/.-]+\.(?:png|webp|json))', registries) if (STATIC / 'sprites/lootKnight' / r).exists()}
hs_refs = set(re.findall(r'sprites/heroSquad/([a-zA-Z0-9_/.-]+\.(?:png|webp|json))', registries))
# KO Arcade 12-19 (第 3 批): every paying symbol, its act / idle, the cards, all three scene plates and the 25
# opponent sheets are KO Arcade's own art (sprites/koArcade); W draws the picked fighter's KO tile
ko_refs = set(re.findall(r'sprites/koArcade/([a-zA-Z0-9_/.-]+\.(?:png|webp|json))', registries))
assert all((STATIC / 'sprites/koArcade' / r).is_file() for r in ko_refs), [r for r in ko_refs if not (STATIC / 'sprites/koArcade' / r).is_file()]
assert {f'symbols/{n}.png' for n in ('H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S')} <= ko_refs
assert {f'scene/{s}_{k}.png' for s in ('mg', 'fg', 'sfg') for k in ('far', 'port')} <= ko_refs
assert {f'opponents/{o}_{c}.json' for o in ('thug', 'sumo', 'ninja', 'champ', 'boss') for c in ('enter', 'idle', 'hit_small', 'hit_big', 'ko')} <= ko_refs
assert set(f'symbols/{name}.png' for name in ('VS', 'KILL')) <= refs
# 12-19 第 4 批 in: no Hero Squad art is left at all; the pixelfx effects are KO's (design/build_ko_fx.py), dust and
# the KO burst are drawn (design/cels/build_ko_batch4_cels.py) like the word marks, plates, banner and big-win stages
assert not hs_refs, sorted(hs_refs)
assert {f'fx/kofx_{n}.json' for n in ('confetti_a', 'hit_knight', 'pave_mage', 'charge_archer')} <= ko_refs
assert {'fx/ko_dust.json', 'fx/ko_burst.json', 'hud/banner.json', 'hud/cursor_1p.png', 'hud/big_win_plate.png'} <= ko_refs
assert {f'hud/words/{w}.png' for w in ('big_win', 'super_win', 'mega_win', 'max_win', 'ko', 'round', 'fight', 'triple_ko')} <= ko_refs
assert 'hud/board_frame.png' in ko_refs
hs_palette = json.loads((APP / 'design/palette_herosquad.json').read_text(encoding='utf-8'))
hs_colors = {tuple(bytes.fromhex(color[1:])) for color in hs_palette['colors']}
assert len(hs_colors) >= 32  # 32 base + the batch-3 extra ramps (build_hero_cels PALETTE_EXTRA)


def check(root, ref, allowed):
    path = root / ref
    if path.suffix == '.json':
        doc = json.loads(path.read_text(encoding='utf-8'))
        with Image.open(path.with_name(doc['meta']['image'])) as image:
            assert image.size == (doc['meta']['size']['w'], doc['meta']['size']['h']), ref
            for entry in doc['frames'].values():
                rect = entry['frame']
                assert rect['x'] >= 0 and rect['y'] >= 0, ref
                assert rect['x'] + rect['w'] <= image.width and rect['y'] + rect['h'] <= image.height, ref
                frame = image.crop((rect['x'], rect['y'], rect['x']+rect['w'], rect['y']+rect['h']))
                assert frame.getchannel('A').getbbox(), ref
                if root == HS_ART:
                    rgba = frame.convert('RGBA')
                    entries = rgba.getcolors(maxcolors=4096)
                    assert entries is not None and all(px[3] == 0 or (px[3] == 255 and px[:3] in allowed) for _, px in entries), ref
        return
    with Image.open(path) as image:
        rgba = image.convert('RGBA')
        entries = rgba.getcolors(maxcolors=64)
        assert entries is not None and all(pixel[3] == 0 or (pixel[3] == 255 and pixel[:3] in allowed) for _, pixel in entries), ref


HS_ART = STATIC / 'sprites/heroSquad'
ui_palette = (APP / 'src/game/palette.ts').read_text(encoding='utf-8')
panel_ink = {tuple(bytes.fromhex(rgb)) for rgb in re.findall(r'export const INK(?:_DEEP)? = 0x([0-9a-f]{6});', ui_palette)}
assert len(panel_ink) == 2
for ref in sorted(refs):
    check(ART, ref, colors)
for ref in sorted(hs_refs):
    # frame_panel's flat centre and seam use the UI theme's ink colours.
    check(HS_ART, ref, hs_colors | panel_ink if ref == 'ui/frame_panel.png' else hs_colors)

sound = (APP/'src/components/Sound.svelte').read_text(encoding='utf-8')
tracks = {SOUND/path for path in re.findall(r"'(ko_arcade/[^']+\.(?:m4a|wav))'", sound)}
assert len(tracks) >= 50 and all(path.is_file() for path in tracks), [p.name for p in tracks if not p.is_file()]
# 12-19 KO Arcade ships its own pack only (design/build_ko_arcade_audio.py): no other game's audio folder
assert not any((SOUND/old).exists() for old in ('loot_knight', 'hairpin_heat', 'hero_squad'))
assert 'hero_squad/' not in sound
# 12-12: the synced hero and scoring cues (21 short WAVs); the sound README puts a pack's ceiling near 10 MB
assert sum(path.stat().st_size for path in tracks) <= 6_500_000
for path in tracks:
    if path.suffix == '.wav':
        with wave.open(str(path), 'rb') as stream:
            assert stream.getsampwidth() == 2 and stream.getframerate() == 44100, path
    elif path.stem.startswith('bgm_'):
        loop = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        assert 60 <= loop['end'] - loop['start'] <= 90, path
print(f'Validated {len(refs) + len(hs_refs) + len(ko_refs)} pixel art registrations and {len(tracks)} audio files')
