"""Copy the rendered sheets into the game and write src/game/golferFrames.json.

    python -I design/frames/pack_golfer_frames.py <bakeDir> <renderDir>

The JSON is what GolferFrames.svelte plays: per clip its box in skeleton units
(x, y = top-left in pixi's y-down skeleton space; w, h in sheet pixels at
`scale`), grid, frame count, loop flag and each frame's distance from the rest
pose; plus the loops' baked bridges (index.json `bridges`).
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

bake, render = Path(sys.argv[1]), Path(sys.argv[2])
app = Path(__file__).resolve().parents[2]
dest = app / 'static/assets/sprites/golferFrames'
if dest.exists():
    shutil.rmtree(dest)
dest.mkdir(parents=True)
index = json.loads((bake / 'index.json').read_text(encoding='utf-8'))
clips = {}
for name, info in index['clips'].items():
    meta = json.loads((render / f'{name}.meta.json').read_text(encoding='utf-8'))
    assert meta['n'] == info['n'], name
    shutil.copy(render / f'{name}.webp', dest / f'{name}.webp')
    clips[name] = {
        'x': round(meta['x'], 2), 'y': round(meta['y'], 2), 'w': meta['w'], 'h': meta['h'],
        'cols': meta['cols'], 'n': meta['n'], 'loop': info['loop'],
        'rest': [round(r) for r in info['rest']],
    }
    scale = meta['scale']
# the skeleton these frames were baked from (after design/polish_cast_motion.mjs):
# check_golfer_player.mjs fails the build when it no longer matches
rig = hashlib.sha1((app / 'static/assets/spines/sushiMaster/monkey.json').read_bytes()).hexdigest()
out = {'fps': index['fps'], 'scale': scale, 'rig': rig, 'clips': clips, 'bridges': index['bridges']}
(app / 'src/game/golferFrames.json').write_text(json.dumps(out, separators=(',', ':')), encoding='utf-8')
total = sum(p.stat().st_size for p in dest.glob('*.webp'))
print(len(clips), 'sheets', f'{total / 1e6:.1f} MB', 'frames', sum(c['n'] for c in clips.values()))
