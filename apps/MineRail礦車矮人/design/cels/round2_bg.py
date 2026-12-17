"""Loot Knight round 2 backgrounds (2026-12-12): the delivered layers -> landscape plates + drawn prop loops.

  bg/<scene>-far.png    the clean room                 \\  composed, the moving props left out, pixelized to the
  bg/<scene>-props.png  the props, in place, on magenta /  32-colour palette at 512 x 288 -> scene/<scene>/base.png
  bg/loop-<name>.png    2 x 6 cells, one prop's 12-drawing loop -> frames in scene/<scene>/life_land (sceneLife
                        'loop' items), placed on the prop it replaces (hanging props by their top, the rest by their
                        bottom) at the prop's height

The torch, brazier and candle fires are loops on the props' holders. Glows and lava colour cycling come from
build_scene_life.py on the new plates (its landscape boxes were moved to these plates). Portrait keeps round 1.

    python design/cels/round2_bg.py          (then it runs build_scene_life.py and appends the loops)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import cels_common as cc  # noqa: E402
import build_cast_cels as bc  # noqa: E402
import build_scene_life as life  # noqa: E402
import round2 as r2  # noqa: E402

BG = r2.OUT / 'bg'
ART = life.ART
W, H = 512, 288
PREVIEW = Path('D:/AI-work/temp/lk-r2')

# Loops per scene: (loop sheet, anchor, x, y, height) in props-image px (1659 x 948). anchor 'top' = (x, y) is the
# prop's top centre (it hangs), 'bottom' = its bottom centre. `cut`: props-image boxes taken out of the plate (the
# still drawing of the prop the loop replaces). `embers`: sparks off the fire's tip.
LOOPS = {
    'mg': {
        'cut': [(226, 72, 436, 512), (1315, 72, 1378, 328), (1012, 168, 1233, 527)],
        'items': [
            ('cage', 'top', 330, 79, 426, {}),
            ('chain', 'top', 1346, 79, 241, {}),
            ('banner', 'top', 1122, 176, 343, {}),
            ('flame-torch', 'bottom', 120, 350, 70, {'embers': True}),
            ('flame-torch', 'bottom', 1302, 350, 70, {'embers': True}),
        ],
    },
    'fg': {
        'cut': [],
        'items': [
            ('flame-brazier', 'bottom', 380, 610, 75, {'embers': True}),
            ('flame-brazier', 'bottom', 1275, 630, 75, {'embers': True}),
        ],
    },
    'sfg': {
        'cut': [(171, 182, 511, 445), (1147, 182, 1488, 445), (1356, 565, 1551, 743)],
        'items': [
            ('purple-banner', 'top', 260, 190, 247, {}),
            ('purple-banner', 'top', 422, 190, 247, {}),
            ('purple-banner', 'top', 1236, 190, 247, {}),
            ('purple-banner', 'top', 1398, 190, 247, {}),
            ('flame-torch', 'bottom', 91, 408, 70, {'embers': True}),
            ('flame-torch', 'bottom', 1568, 408, 70, {'embers': True}),
            ('flame-candle', 'bottom', 334, 478, 22, {}),
            ('flame-candle', 'bottom', 1273, 478, 22, {}),
            ('cauldron', 'bottom', 1453, 735, 162, {}),
        ],
    },
}
# build_scene_life's landscape boxes on the new plates: no flames cut from the plate (the fires are loops),
# glows round the fires, lava zones on the falls and pools
LAND = {
    ('mg', 'land'): {'flames': [], 'glow': [(37, 100, 40), (402, 100, 40)], 'lava': []},
    ('fg', 'land'): {'flames': [], 'glow': [(117, 182, 34), (393, 188, 34)],
                     'lava': [(0, 30, 120, 288), (400, 120, 512, 288)]},
    ('sfg', 'land'): {'flames': [], 'glow': [(28, 118, 34), (484, 118, 34)], 'lava': []},
}


def plate_pixelize(rgb):
    """an opaque image -> W x H on the palette (the commonest palette colour of each block)"""
    h, w = rgb.shape[:2]
    idx = bc.snap(rgb)
    by = np.minimum((np.arange(h) * H) // h, H - 1)
    bx = np.minimum((np.arange(w) * W) // w, W - 1)
    counts = np.zeros((H, W, len(bc.PAL)), np.int32)
    np.add.at(counts, (by[:, None], bx[None, :], idx), 1)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = bc.PAL[counts.argmax(-1)]
    out[..., 3] = 255
    return out


def plate(sc):
    far = np.asarray(Image.open(BG / f'{sc}-far.png').convert('RGB')).copy()
    props = cc.key(BG / f'{sc}-props.png')
    if props.shape[:2] != far.shape[:2]:
        props = np.asarray(Image.fromarray(props).resize(far.shape[1::-1], Image.NEAREST))
    keep = props[..., 3] > 0
    for x0, y0, x1, y1 in LOOPS[sc]['cut']:
        keep[y0:y1, x0:x1] = False
    far[keep] = props[keep][:, :3]
    return plate_pixelize(far), far.shape[1] / W


def loop_drawings(name, height):
    """12 drawings of a loop sheet at `height` plate px for cell 1, on one canvas (aligned on the cells' grid)"""
    path = BG / f'loop-{name}.png'
    rgba = cc.key(path)
    h, w = rgba.shape[:2]
    cells = []
    for r in range(2):
        part = rgba[round(h / 2 * r):round(h / 2 * (r + 1))]
        cw = part.shape[1] / 6
        for c in range(6):
            cell = part[:, round(cw * c):round(cw * (c + 1))]
            cells.append(cell)
    ys, xs = np.nonzero(cells[0][..., 3] > 0)
    s = height / (ys.max() - ys.min() + 1)
    # one box over all cells (cell coordinates), so a swing keeps its pivot
    boxes = []
    for cell in cells:
        ys, xs = np.nonzero(cell[..., 3] > 0)
        boxes.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    out = [bc.pixelize(np.ascontiguousarray(cell[y0:y1, x0:x1]), s) for cell in cells]
    th = min(o.shape[0] for o in out); tw = min(o.shape[1] for o in out)
    out = [o[:th, :tw] for o in out]
    # where cell 1's ink sits in the canvas (the anchor is taken from it)
    first = out[0][..., 3] > 0
    ys, xs = np.nonzero(first)
    ref = {'top': ((xs.min() + xs.max() + 1) / 2, ys.min()), 'bottom': ((xs.min() + xs.max() + 1) / 2, ys.max() + 1)}
    return out, ref


def main():
    previews = []
    loops = {}
    for sc in LOOPS:
        base, k = plate(sc)
        Image.fromarray(base).save(ART / sc / 'base.png')
        frames, items = {}, []
        for i, (name, anchor, px, py, ph, opt) in enumerate(LOOPS[sc]['items']):
            ds, ref = loop_drawings(name, ph / k)
            ax, ay = ref[anchor]
            x, y = round(px / k - ax), round(py / k - ay)
            for f, d in enumerate(ds):
                frames[f'loop{i}_{f}'] = d
            item = {'type': 'loop', 'frames': [f'loop{i}_{f}' for f in range(len(ds))], 'x': x, 'y': y,
                    'fps': {'cage': 6, 'chain': 6, 'banner': 8, 'purple-banner': 8, 'cauldron': 8}.get(name, 12),
                    'phase': i * 5}
            if opt.get('embers'):
                item['emberX'], item['emberY'] = round(px / k), round(py / k - ph / k)
            items.append(item)
        loops[sc] = (frames, items)
        prev = Image.fromarray(base)
        for it in items:
            prev.alpha_composite(Image.fromarray(frames[it['frames'][0]]), (it['x'], it['y']))
        previews.append(prev)
        print(sc, 'plate + loops', len(items))
    PREVIEW.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGBA', (W * 2, H * 3 * 2))
    for i, p in enumerate(previews):
        sheet.paste(p.resize((W * 2, H * 2), Image.NEAREST), (0, i * H * 2))
    sheet.save(PREVIEW / 'bg_preview.png')

    # build_scene_life on the new plates, then append the loops to the landscape sheets
    life.SCENES.update(LAND)
    life.main()
    layout_path = life.APP / 'src/game/sceneLife.json'
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    for sc, (frames, items) in loops.items():
        key = f'{sc}_land'
        old = layout[key]
        # the existing life frames, back out of their sheet
        have = {}
        if old['sheet']:
            meta = json.loads((ART / f"{old['sheet']}.json").read_text(encoding='utf-8'))
            im = np.asarray(Image.open(ART / f"{old['sheet']}.webp").convert('RGBA'))
            prefix = 'lk_' + old['sheet'].replace('/', '_') + '_'
            for n, fr in meta['frames'].items():
                f = fr['frame']
                have[n.removeprefix(prefix)] = im[f['y']:f['y'] + f['h'], f['x']:f['x'] + f['w']]
        names = list(have)
        all_frames = {**have, **frames}
        order = list(all_frames)
        for it in old['items']:
            it['frames'] = [order.index(names[i]) for i in it['frames']]
        for it in items:
            it = dict(it)
            it['frames'] = [order.index(n) for n in it['frames']]
            old['items'].append(it)
        life.pack(f'{sc}/life_land', all_frames)
        old['sheet'] = f'{sc}/life_land'
    layout_path.write_text(json.dumps(layout, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
