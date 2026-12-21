"""KO Arcade 12-19 上機回饋 (讀取頁小圖不要只上下動): the loading card plays the game's own frame animation, so its
pictures are cut into plain horizontal strips (one drawing after another, no gaps) the DOM can step through:
  intro/<who>_super_col.webp  the fighter's super move (panel 1, the picked fighter)
  intro/<who>_win_small.webp  each fighter's small win reaction (panel 2, the three fighters)
  intro/S_act.webp            the ring bell struck twice (panel 3)
From the game's atlases (cast/*.json, symbols/S_act.json). Played by components/ui/IntroCel.svelte on the game's
own hold tables (fighterSheets.ts FIGHTER_ONCE, symbolFrameAct.ts KO_ACT.S)."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPR = ROOT / 'static/assets/sprites/koArcade'
OUT = SPR / 'intro'
OUT.mkdir(exist_ok=True)

def strip(atlas: Path, out: Path):
    data = json.loads(atlas.read_text(encoding='utf-8'))
    sheet = Image.open(atlas.with_suffix('.webp')).convert('RGBA')
    frames = list(data['frames'].values())
    w = frames[0]['sourceSize']['w']
    h = frames[0]['sourceSize']['h']
    img = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        r = f['frame']
        cell = sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
        o = f.get('spriteSourceSize', {'x': 0, 'y': 0})
        img.alpha_composite(cell, (i * w + o['x'], o['y']))
    img.save(out, lossless=True)
    print(out.name, len(frames), w, h, out.stat().st_size)

for who in ('master', 'wrestler', 'robot'):
    for clip in ('super_col', 'win_small'):
        strip(SPR / f'cast/{who}_{clip}.json', OUT / f'{who}_{clip}.webp')
strip(SPR / 'symbols/S_act.json', OUT / 'S_act.webp')
