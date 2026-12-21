"""KO Arcade 12-19 上機回饋 #1: the water-tower cat (grey on the grey-blue night sky) did not read, and it only sat.
From the original eight drawings (design/source/ko_scene_orig/cat.webp):
  - every drawing gets a 1 px ink outline and a slightly lighter coat, so the silhouette reads against the sky
  - four walk drawings (cat_08..11) built from the standing side view (cat_05): legs stride (front and back pairs
    1 px apart, opposite ways) and the body bobs up a pixel on the passing drawings
KoSceneLife's cat actor walks it along the tower roof's rim, sits, licks, stretches and walks back.
Writes static/assets/sprites/koArcade/scene/cat.webp / .json (30x22 drawings, 12 of them)."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'design/source/ko_scene_orig/cat.webp'
OUT = ROOT / 'static/assets/sprites/koArcade/scene'
W, H, STRIDE = 30, 22, 32
INK = (21, 2, 28, 255)
SHADOW_ROW = 21

sheet = Image.open(SRC).convert('RGBA')
frames = [sheet.crop((i * STRIDE, 0, i * STRIDE + W, H)) for i in range(8)]

def lighten(f):
    out = f.copy()
    px = out.load()
    for x in range(W):
        for y in range(H):
            r, g, b, a = px[x, y]
            if a and y < SHADOW_ROW and r + g + b > 200 and abs(r - b) < 60:  # the grey coat, not the ink or the neon rim
                px[x, y] = (min(255, int(r * 1.18)), min(255, int(g * 1.18)), min(255, int(b * 1.14)), a)
    return out

def outline(f):
    out = f.copy()
    src = f.load()
    px = out.load()
    for x in range(W):
        for y in range(SHADOW_ROW):
            if src[x, y][3]:
                continue
            if any(0 <= x + dx < W and 0 <= y + dy < SHADOW_ROW and src[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = INK
    return out

def walk(base, front, back, bob):
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    b = base.load()
    o = out.load()
    for x in range(W):
        for y in range(H):
            c = b[x, y]
            if not c[3]:
                continue
            if y >= 17 and y < SHADOW_ROW:  # legs
                nx = x + (front if x <= 14 else back)
                if 0 <= nx < W:
                    o[nx, y] = c
            elif y < 17:
                o[x, y - bob] = c
            else:
                o[x, y] = c
    if bob:  # the gap the raised body leaves over the legs: carry the leg tops up
        for x in range(W):
            if not o[x, 16][3] and o[x, 17][3]:
                o[x, 16] = o[x, 17]
    return out

walks = [walk(frames[5], -1, 1, 0), walk(frames[5], 0, 0, 1), walk(frames[5], 1, -1, 0), walk(frames[5], 0, 0, 1)]
all_frames = [outline(lighten(f)) for f in frames + walks]

out = Image.new('RGBA', (len(all_frames) * STRIDE, H + 2), (0, 0, 0, 0))
data = {'frames': {}, 'animations': {'cat': []}, 'meta': {'image': 'cat.webp', 'size': {'w': out.width, 'h': out.height}, 'scale': '1'}}
for i, f in enumerate(all_frames):
    out.alpha_composite(f, (i * STRIDE, 0))
    name = f'cat_{i:02d}'
    data['frames'][name] = {'frame': {'x': i * STRIDE, 'y': 0, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False,
                            'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'sourceSize': {'w': W, 'h': H}, 'anchor': {'x': 0.5, 'y': 0.5}}
    data['animations']['cat'].append(name)
out.save(OUT / 'cat.webp', lossless=True)
(OUT / 'cat.json').write_text(json.dumps(data), encoding='utf-8')
print('frames', len(all_frames))
