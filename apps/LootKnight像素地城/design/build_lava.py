"""The lava of the free games' dungeon, drawn to flow: twelve drawings each for the two falls and the pools.
12-26: the plate's own lava colours were stepped up and down on a diagonal wave, a plaid over the falls that lit the edges
of the stones beside them as well.

    python -X utf8 design/build_lava.py [preview.png]

Works on the finished files (run it after design/build_scene_life.py / cels/round2_bg.py): takes the old lava out of
scene/fg/life_{land,port}.webp, puts the new drawings in and writes their places to src/game/sceneLife.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixel_kit import colour, poly, replaced  # noqa: E402

APP = Path(__file__).resolve().parents[1]
SCENE = APP / 'static/assets/sprites/lootKnight/scene/fg'
N = 12
RAMP = [colour(c) for c in 'MROgGI']
LAVA = {colour(c)[:3] for c in 'OgG'}
WARM = LAVA | {colour('R')[:3]}
# where the lava is on each plate; the colours of it inside these lines are it
ZONES = {
    'land': ('base.png', [
        ('fall', 12, [(18, 57), (40, 61), (49, 69), (51, 105), (52, 160), (66, 178), (68, 222), (46, 229), (47, 190), (32, 168), (29, 88)]),
        ('fall', 12, [(439, 152), (466, 143), (470, 148), (460, 156), (457, 191), (437, 196), (435, 208), (434, 165)]),
        ('pool', 6, [(28, 236), (47, 229), (68, 222), (91, 224), (126, 235), (126, 262), (62, 262), (60, 248), (33, 254)]),
    ]),
    'port': ('base_portrait.png', [('pool', 6, [(0, 308), (36, 312), (36, 328), (0, 342)])]),
}


def field(shape, sigma, seed):
    a = nd.gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode='wrap')
    order = a.ravel().argsort().argsort().reshape(shape)
    return order / order.size  # every value as often as any other


def drawings(plate, kind, line, seed):
    h, w = plate.shape[:2]
    zone = poly((h, w), line)
    of = lambda colours: np.any([(plate[..., :3] == c).all(-1) for c in colours], 0)
    mask = nd.binary_opening(nd.binary_closing(zone & of(WARM), iterations=1) & zone, iterations=1)
    lab, n = nd.label(mask)
    mask = lab == 1 + np.argmax(nd.sum(mask, lab, range(1, n + 1)))
    y, x = np.nonzero(mask)
    box = (x.min(), y.min(), x.max() + 1, y.max() + 1)
    out = []
    edge = mask & ~nd.binary_erosion(mask)
    if kind == 'fall':
        # across the stream from its left bank, so that the streaks follow its bends
        left = np.array([np.argmax(r) if r.any() else 0 for r in mask], float)
        wide = np.maximum(1, mask.sum(1))
        rows = slice(box[1], box[3])
        left[rows] = nd.gaussian_filter1d(left[rows].astype(float), 3, mode='nearest')
        wide = wide.astype(float)
        wide[rows] = nd.gaussian_filter1d(wide[rows], 3, mode='nearest')
        lane = np.clip((x - left[y]) / wide[y] * 18, 0, 17.9).astype(int)
        streaks, glints = field((48, 18), (6, 0.7), seed), field((48, 18), (3.5, 0.45), seed + 1)
        foot = np.clip((y - box[3] + 16) / 16, 0, 1) * 0.16
        for f in range(N):
            at = (y - 4 * f) % 48
            v = streaks[at, lane] + foot
            step = np.where(v > 0.56, 3, 2)
            step[(glints[at, lane] > 0.9) & (v > 0.5)] = 4
            step[v < 0.07] = 1
            step[edge[y, x] & (v < 0.5)] = 1
            out.append(step)
    else:
        one, two = field((h, 48), (0.9, 5), seed), field((h, 36), (0.8, 3.5), seed + 1)
        for f in range(N):
            v = 0.55 * one[y, (x - 4 * f) % 48] + 0.45 * two[y, (x + 3 * f) % 36]
            step = np.where(v > 0.52, 3, 2)
            step[v > 0.79] = 4
            step[v < 0.2] = 1
            out.append(step)
    frames = []
    for step in out:
        a = np.zeros((h, w, 4), np.uint8)
        a[y, x] = np.array(RAMP, np.uint8)[step]
        frames.append(a[box[1]:box[3], box[0]:box[2]])
    return frames, box[:2]


def main():
    places = json.loads((APP / 'src/game/sceneLife.json').read_text('utf-8'))
    for name, (base, zones) in ZONES.items():
        plate = np.array(Image.open(SCENE / base).convert('RGBA'))
        made = [(kind, fps, *drawings(plate, kind, line, 7 + 10 * i)) for i, (kind, fps, line) in enumerate(zones)]
        if len(sys.argv) > 1:
            if name == 'land':
                shots = []
                for f in range(0, 6):
                    im = Image.fromarray(plate)
                    for _, _, frames, at in made:
                        im.alpha_composite(Image.fromarray(frames[f]), (int(at[0]), int(at[1])))
                    shots.append(im.crop((0, 50, 126, 264)))
                    if f == 0:
                        right = im.crop((397, 130, 512, 264))
                page = Image.new('RGB', (126 * 3 * 4 + 360, 214 * 3))
                for i, im in enumerate(shots[:4]):
                    page.paste(im.convert('RGB').resize((378, 642), 0), (i * 378, 0))
                page.paste(right.convert('RGB').resize((345, 402), 0), (1515, 0))
                page.save(sys.argv[1])
            continue
        path = SCENE / f'life_{name}.json'
        sheet = json.loads(path.read_text('utf-8'))
        art = Image.open(SCENE / f'life_{name}.webp').convert('RGBA')
        keys = list(sheet['frames'])
        plan = places[f'fg_{name}']
        old = {k for it in plan['items'] if it['type'] == 'lava' for k in it['frames']}
        keep = [i for i in range(len(keys)) if i not in old]
        cuts = [(sheet['frames'][keys[i]], art.crop((b := sheet['frames'][keys[i]]['frame'])['x'] and (b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']) or (b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']))) for i in keep]
        items = [{**it, 'frames': [keep.index(k) for k in it['frames']]} for it in plan['items'] if it['type'] != 'lava']
        lava = []
        for kind, fps, frames, at in made:
            first = len(cuts)
            cuts += [({'rotated': False, 'trimmed': False}, Image.fromarray(a)) for a in frames]
            lava.append({'type': 'lava', 'frames': list(range(first, first + N)), 'x': int(at[0]), 'y': int(at[1]), 'fps': fps})
        plan['items'] = [it for it in items if it['type'] == 'glow'] + lava + [it for it in items if it['type'] != 'glow']
        # shelves, tallest first
        order = sorted(range(len(cuts)), key=lambda i: -cuts[i][1].height)
        spots, px, py, row, W = {}, 0, 0, 0, 1020
        for i in order:
            im = cuts[i][1]
            if px + im.width > W:
                px, py, row = 0, py + row + 1, 0
            spots[i] = (px, py)
            px += im.width + 1
            row = max(row, im.height)
        out = Image.new('RGBA', (max(spots[i][0] + cuts[i][1].width for i in order), py + row))
        frames = {}
        prefix = keys[0].rsplit('_', 1)[0]
        for i, (old_frame, im) in enumerate(cuts):
            out.paste(im, spots[i])
            size = {'w': im.width, 'h': im.height}
            entry = {**old_frame, 'frame': {'x': spots[i][0], 'y': spots[i][1], **size}}
            entry.setdefault('spriteSourceSize', {'x': 0, 'y': 0, **size})
            entry.setdefault('sourceSize', size)
            entry.setdefault('anchor', {'x': 0, 'y': 0})
            frames[f'{prefix}_{i}'] = entry
        sheet['frames'] = frames
        sheet['meta']['size'] = {'w': out.width, 'h': out.height}
        if 'animations' in sheet:
            sheet['animations'] = {k: list(frames) for k in sheet['animations']}
        replaced(SCENE / f'life_{name}.webp', lambda p: out.save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True))
        replaced(path, lambda p: p.write_text(json.dumps(sheet), 'utf-8'))
        print(name, out.size)
    if len(sys.argv) < 2:
        replaced(APP / 'src/game/sceneLife.json', lambda p: p.write_text(json.dumps(places, indent=1) + '\n', 'utf-8'))


if __name__ == '__main__':
    main()
