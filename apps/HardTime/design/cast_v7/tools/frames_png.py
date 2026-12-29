"""frames_png.py <who> <spine_dir> <out_dir> [scale=2] -- every idle frame (25 fps) on silhouette_diff's paper."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as R
who, sp, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); sc = float(sys.argv[4]) if len(sys.argv) > 4 else 2
out.mkdir(parents=True, exist_ok=True)
fr = json.load(open(sp / 'idle_frames.json')); lst = fr['clips']['idle']
for i, f in enumerate(lst):
    if '--skip' in sys.argv and (out / f'f{i:03d}.png').exists(): continue
    R.render_frame(sp / 'images', f['slots'], sc, (80, 0, 960, 1500), bg=(236, 226, 204)).save(out / f'f{i:03d}.png')
print(who, len(lst), 'frames ->', out)
