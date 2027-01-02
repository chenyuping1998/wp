"""NOT USED since 12-26 (design/build_cast_dust.py draws them at the figure's own dot; running this would overwrite them).

Loot Knight side-figure effects from wp/library/pixelfx (MIT; NOTICE in the library) — 12-18, after build_duel_fx.py.

Renders are made with the library's own tool, then this script packs them for pixi:
  cd wp/library/pixelfx && node tools/render.mjs <ids> --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx
Every second frame (30 -> 15 fps, the game's pixel beat), trimmed to the frames' common box, one sheet
per effect (<= 2048 wide), pixi hash JSON with the effect's pivot as each frame's anchor.
Played by components/PixelFigure.svelte (the board-side knight / boss) at the figure's art-pixel scale.
"""
import json
import sys
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
OUT = APP / 'static/assets/sprites/lootKnight/fx/cast'
LINE_OUT = APP / 'static/assets/sprites/lootKnight/fx/line'
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'D:/AI-work/temp/lk-motion/pfx-cast')
# game name: (pixelfx id, last source frame kept[, source step, default 2])
EFFECTS = {
    # 12-18 side-figure fx (「人物動作的音效跟動畫要再加強，動畫庫的效果可以拿來使用」), recoloured to the game palette:
    #   node tools/render.mjs melee/sword-slash --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx-cast \
    #     --opts '{"palette":["#293c65","#405988","#637796","#a3b7c9","#d4c4a9","#fff0d2","#ffffff"],"sparks":["#ffce73","#e6a64b","#b87b39","#825331"],"glint":false}'
    #   node tools/render.mjs impacts/heavy-landing --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx-cast \
    #     --opts '{"palette":["#1e2234","#2c3148","#3a425e","#535870","#747486","#a0918a","#d4c4a9"],"stone":"#3a425e"}'
    'cast_slash': ('melee/sword-slash', 17),
    'cast_landing': ('impacts/heavy-landing', 30),
    # 12-18 second pass (「繼續加強音效動畫效果」); the first frames' four-point star flash is cut (no sparkle stars):
    #   node tools/render.mjs impacts/parry --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx-cast
    #   node tools/render.mjs impacts/ground-slam --sheet --no-actor --out D:/AI-work/temp/lk-motion/pfx-cast --opts '{"stone":"#3a425e","reach":72}'
    'cast_clang': ('impacts/parry', 24, 2, 4),       # the shield takes the hit: a gold ring breaks into sparks
    'cast_slam': ('impacts/ground-slam', 72, 3, 4),  # the big win's landing: shock ring, crater glow, a column of dust
    # win lines: fx/line/line_cut is drawn by build_line_cut.py (12-25; before it, a torch fuse and Hero Squad's crescent)
}

for name, (fx_id, last, *rest) in EFFECTS.items():
    out_dir = LINE_OUT if name.startswith('line_') else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    step = rest[0] if rest else 2
    first = rest[1] if len(rest) > 1 else 0
    folder = SRC / fx_id
    stem = fx_id.split('/')[1]
    meta = json.loads((folder / f'{stem}.json').read_text(encoding='utf-8'))
    sheet = Image.open(folder / f'{stem}.png').convert('RGBA')
    rects = [f['frame'] for f in meta['frames']][first : last + 1 : step]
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
    out.save(out_dir / f'{name}.webp', lossless=True)
    (out_dir / f'{name}.json').write_text(json.dumps({
        'frames': frames, 'animations': {name: list(frames)},
        'meta': {'image': f'{name}.webp', 'size': {'w': out.width, 'h': out.height}, 'scale': '1',
                 'fps': 15 if step == 2 else 30, 'source': f'pixelfx {fx_id} (MIT)'},
    }, separators=(',', ':')), encoding='utf-8')
    print(name, len(crops), 'frames', out.size, (out_dir / f'{name}.webp').stat().st_size // 1024, 'KB')
