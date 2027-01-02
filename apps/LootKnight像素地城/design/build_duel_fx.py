"""Loot Knight duel effects from wp/library/pixelfx (MIT; NOTICE in the library) — 12-05.

Renders are made with the library's own tool, then this script packs them for pixi:
  cd wp/library/pixelfx && node tools/render.mjs <ids> --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx
  (holy/sunburst and holy/divine-shield with --opts '{"glint":false}': no star sparkles, 12-25)
  python design/build_duel_fx.py [render folder] [--only win_knight,...]
Every second frame (30 -> 15 fps, the game's pixel beat), trimmed to the frames' common box, one sheet
per effect (<= 2048 wide), pixi hash JSON with the effect's pivot as each frame's anchor.
Played by components/DuelReel.svelte (DUEL_FX in game/duelTimeline.ts) at the figures' art-pixel scale.
"""
import json
import sys
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/sprites/lootKnight/fx/duel'
ARGS = sys.argv[1:]
ONLY = ARGS.pop(ARGS.index('--only') + 1).split(',') if '--only' in ARGS else None
if ONLY:
    ARGS.remove('--only')
SRC = Path(ARGS[0] if ARGS else 'D:/AI-work/temp/lk-motion/pfx')
# game name: (pixelfx id, last source frame kept[, source step, default 2])
EFFECTS = {
    'aura_knight': ('holy/divine-shield', 71),
    'aura_boss': ('shadow/curse', 70),
    'clash': ('melee/heavy-cleave', 47),
    'boss_poof': ('spawn/poof', 48),
    'knight_hit': ('impacts/blunt-hit', 27),
    'win_knight': ('holy/sunburst', 59),
    # 12-05 (「勇者背後有光環，但魔王沒有」): the boss's win is a dark halo too, a looping eclipse corona behind him
    # (every 4th of its 120-frame loop: 30 drawings; was the one-shot dark explosion, 543 KB)
    'win_boss': ('shadow/eclipse', 119, 4),
}

for name, (fx_id, last, *rest) in EFFECTS.items():
    if ONLY and name not in ONLY:
        continue
    step = rest[0] if rest else 2
    folder = SRC / fx_id
    stem = fx_id.split('/')[1]
    meta = json.loads((folder / f'{stem}.json').read_text(encoding='utf-8'))
    sheet = Image.open(folder / f'{stem}.png').convert('RGBA')
    rects = [f['frame'] for f in meta['frames']][: last + 1 : step]
    crops = [sheet.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])) for r in rects]
    # the tail that has faded out completely is dropped (the asset check wants ink in every frame)
    while crops and not crops[-1].getchannel('A').getbbox():
        crops.pop()
    boxes = [c.getbbox() for c in crops if c.getbbox()]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    w, h = box[2] - box[0], box[3] - box[1]
    per_row = max(1, 2048 // w)
    rows = -(-len(crops) // per_row)
    out = Image.new('RGBA', (min(len(crops), per_row) * w, rows * h))
    px, py = meta['meta']['pixelfx']['pivot']
    frames = {}
    for i, c in enumerate(crops):
        x, y = i % per_row * w, i // per_row * h
        out.alpha_composite(c.crop(box), (x, y))
        frames[f'{name}_{i:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': round((px - box[0]) / w, 5), 'y': round((py - box[1]) / h, 5)},
        }
    assert out.width <= 2048 and out.height <= 2048, (name, out.size)
    out.save(OUT / f'{name}.webp', lossless=True)
    (OUT / f'{name}.json').write_text(json.dumps({
        'frames': frames, 'animations': {name: list(frames)},
        'meta': {'image': f'{name}.webp', 'size': {'w': out.width, 'h': out.height}, 'scale': '1',
                 'fps': 15, 'source': f'pixelfx {fx_id} (MIT)'},
    }, separators=(',', ':')), encoding='utf-8')
    print(name, len(crops), 'frames', out.size, (OUT / f'{name}.webp').stat().st_size // 1024, 'KB')
