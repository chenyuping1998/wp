"""KO Arcade 12-19 上機回饋 #7: the MG lantern string's four drawings moved the hooks and the whole rope, which read
as the string itself flapping. Rebuilt from drawing 0 (design/source/ko_scene_orig/lanterns.webp): hooks and rope
stay put, and each of the five lanterns swings on its own from where it hangs — a pixel shear that is 0 at the
lantern's top and up to 2 px at its tassel, each lantern on its own phase. 8 drawings, looped (koSceneLife fps 4).
Writes static/assets/sprites/koArcade/scene/lanterns.webp / .json (same frame size 108x60, same key)."""
import json, math
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'design/source/ko_scene_orig/lanterns.webp'
OUT = ROOT / 'static/assets/sprites/koArcade/scene'
W, H, N = 108, 60, 8
CENTERS = [15, 34, 54, 73, 92]
PHASES = [0.0, 0.3, 0.55, 0.15, 0.8]
AMP = 1.6

src = Image.open(SRC).convert('RGBA').crop((0, 0, W, H))
px = src.load()

# the rope: per column the first opaque run from the top, at most 3 px; the two hooks are their own blocks
rope_bottom = {}
for x in range(W):
    ys = [y for y in range(H) if px[x, y][3] > 0]
    if not ys:
        continue
    y = ys[0]
    while y + 1 < H and px[x, y + 1][3] > 0 and y + 1 - ys[0] < 3:
        y += 1
    rope_bottom[x] = y

def hook(x, y):
    return y <= 15 and (x <= 15 or x >= 92)

def static(x, y):
    return hook(x, y) or y <= rope_bottom.get(x, -1)

def lantern_of(x):
    return min(range(5), key=lambda i: abs(CENTERS[i] - x))

# each lantern's pivot: the rope's bottom at its centre; its length: down to its lowest pixel
pivot = [rope_bottom[c] for c in CENTERS]
low = [pivot[i] for i in range(5)]
for x in range(W):
    for y in range(H):
        if px[x, y][3] and not static(x, y):
            i = lantern_of(x)
            low[i] = max(low[i], y)

frames = []
for k in range(N):
    f = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fp = f.load()
    for x in range(W):
        for y in range(H):
            if px[x, y][3] and static(x, y):
                fp[x, y] = px[x, y]
    for i in range(5):
        amp = AMP * math.sin(2 * math.pi * (k / N + PHASES[i]))
        length = max(1, low[i] - pivot[i])
        for x in range(W):
            if lantern_of(x) != i:
                continue
            for y in range(H):
                if px[x, y][3] and not static(x, y):
                    s = round(amp * max(0, y - pivot[i]) / length)
                    nx = x + s
                    if 0 <= nx < W:
                        fp[nx, y] = px[x, y]
    frames.append(f)

sheet = Image.new('RGBA', (N * (W + 2), H + 2), (0, 0, 0, 0))
data = {'frames': {}, 'animations': {'lanterns': []}, 'meta': {'image': 'lanterns.webp', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}
for k, f in enumerate(frames):
    sheet.alpha_composite(f, (k * (W + 2), 0))
    name = f'lanterns_{k:02d}'
    data['frames'][name] = {'frame': {'x': k * (W + 2), 'y': 0, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False,
                            'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'sourceSize': {'w': W, 'h': H}, 'anchor': {'x': 0.5, 'y': 0.5}}
    data['animations']['lanterns'].append(name)
sheet.save(OUT / 'lanterns.webp', lossless=True)
(OUT / 'lanterns.json').write_text(json.dumps(data), encoding='utf-8')
print('pivots', pivot, 'low', low)
