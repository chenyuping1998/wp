"""Hero Squad batch 3 scenes (2026-12-11): the far plates, the moving objects, the multiplier plates, the level
star and the skill banner -> game art.

Source: E:/stake/proposals/HeroSquad英雄小隊/cels/batch3/<code>.png (the top-level file is the pick), from
HEROSQUAD_獎圖場景介面生圖單 §2-3. Plates: fitted to 512x288 (landscape) / 240x427 (portrait) and snapped to the
Hero Squad palette with no dither, like the main game's camp (build_hero_cels.scene). Objects: one drawing per
column, keyed, mode-downscaled to the height they stand at on the plate (OBJECTS), packed as one pixi sheet per
object; their placement is game/heroSceneLife.json (BackgroundLife.svelte).

A drawn lamp / lantern that the object replaces is painted out of the plate first (PAINT_OUT: the plate's
own pixels around it, row by row), so the swinging object never shows a still twin behind it.

    python design/cels/build_hero_scene.py [--preview]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

import build_hero_cels as B

SRC = Path('E:/stake/proposals/HeroSquad英雄小隊/cels/batch3')
APP = B.APP
LIFE = APP / 'src/game/heroSceneLife.json'
PREVIEW = Path('D:/AI-work/temp/hs-scene')
B.PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in B.PALETTE + [h for g in B.PALETTE_EXTRA.values() for h in g]], np.int32)

# plate: (source code, size, crop centring)
PLATES = {
    'mg/base_portrait': ('BG-mg-port-far', (240, 427), (0.1, 0.5)),
    'fg/base': ('BG-fg-land-far', (512, 288), (0.5, 0.5)),
    'fg/base_portrait': ('BG-fg-port-far', (240, 427), (0.5, 0.5)),
    'sfg/base': ('BG-sfg-land-far', (512, 288), (0.5, 0.5)),
    'sfg/base_portrait': ('BG-sfg-port-far', (240, 427), (0.5, 0.5)),
}
# boxes (plate px, x0 y0 x1 y1) where the plate's own drawn copy of a moving object is painted out
PAINT_OUT = {
    'fg/base': [(95, 55, 119, 96)],
    'fg/base_portrait': [(90, 0, 111, 23)],
    'mg/base': [(107, 113, 128, 146)],
    'mg/base_portrait': [(20, 44, 39, 67)],
}
# object: (source code, columns, art height on the plate)
OBJECTS = {
    'flag_a': ('BG-mg-obj-flag_a', 4, 26),
    'flag_b': ('BG-mg-obj-flag_b', 4, 26),
    'tent_flap': ('BG-mg-obj-tent_flap', 4, 40),
    'lantern': ('BG-mg-obj-lantern', 4, 30),
    'crystal': ('BG-fg-obj-crystal_a', 4, 34),
    'drip': ('BG-fg-obj-drip', 6, 46),
    'lamp': ('BG-fg-obj-lamp', 4, 34),
    'coin_slide': ('BG-sfg-obj-coin_slide', 4, 28),
    'lava_bubble': ('BG-sfg-obj-lava_bubble', 4, 24),
    'tail': ('BG-sfg-obj-tail', 6, 22),
}
# where each object stands (plate px, the drawing's anchor: x centre, y = 'top' for hanging things, else bottom),
# its frame rate and how it plays: loop (ping-pong for swings), or a one-shot every `every` s
# (12-11 preview: the crystal object came out grey-teal beside the plate's violet crystals and the tail tip read
# as a second head on the drawn curl, so neither is placed; both sheets are still cut)
LAYOUT = {
    'mg_land': [
        {'obj': 'lantern', 'x': 118, 'y': 104, 'hang': True, 'fps': 3, 'swing': True},
        {'obj': 'flag_b', 'x': 34, 'y': 201, 'fps': 5},
        # 12-13: flag_a stood on the old signpost (x 430), beside the side hero's shoulder once the post moved left: removed
    ],
    'mg_port': [
        {'obj': 'lantern', 'x': 30, 'y': 36, 'hang': True, 'fps': 3, 'swing': True},
        {'obj': 'flag_a', 'x': 122, 'y': 71, 'fps': 5},
    ],
    'fg_land': [
        {'obj': 'lamp', 'x': 108, 'y': 50, 'hang': True, 'fps': 3, 'swing': True},
        {'obj': 'drip', 'x': 468, 'y': 0, 'hang': True, 'fps': 7, 'every': 4.5},
        {'obj': 'drip', 'x': 84, 'y': 0, 'hang': True, 'fps': 7, 'every': 6.2, 'phase': 2.4},
    ],
    'fg_port': [
        {'obj': 'lamp', 'x': 100, 'y': -4, 'hang': True, 'fps': 3, 'swing': True},
        {'obj': 'drip', 'x': 200, 'y': 0, 'hang': True, 'fps': 7, 'every': 5.0},
    ],
    'sfg_land': [
        {'obj': 'coin_slide', 'x': 140, 'y': 176, 'fps': 5, 'every': 3.6},
        {'obj': 'lava_bubble', 'x': 455, 'y': 262, 'fps': 6, 'every': 2.8},
        {'obj': 'lava_bubble', 'x': 410, 'y': 284, 'fps': 6, 'every': 3.7, 'phase': 1.3},
    ],
    'sfg_port': [
        {'obj': 'coin_slide', 'x': 118, 'y': 112, 'fps': 5, 'every': 3.6},
        {'obj': 'lava_bubble', 'x': 70, 'y': 418, 'fps': 6, 'every': 2.8},
        {'obj': 'lava_bubble', 'x': 196, 'y': 410, 'fps': 6, 'every': 3.9, 'phase': 1.4},
    ],
}


def quantize(img):
    pal = Image.new('P', (1, 1))
    flat = [v for c in B.PAL for v in c]
    pal.putpalette(flat + list(B.PAL[0]) * (256 - len(B.PAL)))
    return img.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGBA')


def paint_out(img, boxes):
    """fill each box from its own left and right edges, row by row (the backdrop behind a lamp is rock / bark)"""
    a = np.asarray(img).copy()
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1):
            left, right = a[y, x0 - 1].copy(), a[y, x1].copy()
            for x in range(x0, x1):
                a[y, x] = left if (x - x0) < (x1 - x0) / 2 else right
    return Image.fromarray(a)


def plates():
    out = {}
    for rel, (code, size, centre) in PLATES.items():
        image = Image.open(SRC / f'{code}.png').convert('RGB')
        crop = ImageOps.fit(image, size, Image.Resampling.BOX, centering=centre)
        q = quantize(crop)
        if rel in PAINT_OUT:
            q = paint_out(q, PAINT_OUT[rel])
        B.emit(q, f'scene/{rel}.png')
        out[rel] = q
    # Recreate the camp's landscape plate before applying the handoff edit.
    camp_src = Image.open(B.src('BG-mg-land-far')).convert('RGB')
    camp = paint_out(quantize(ImageOps.fit(camp_src, (512, 288), Image.Resampling.BOX, centering=(0.5, 0.5))), PAINT_OUT['mg/base'])
    camp = B.relocate_camp_signpost(camp)
    B.emit(camp, 'scene/mg/base.png')
    out['mg/base'] = camp
    return out


def objects():
    sheets = {}
    used = {it['obj'] for items in LAYOUT.values() for it in items}
    for name, (code, n, height) in OBJECTS.items():
        if name not in used:
            continue
        cols = B.columns(B.key(SRC / f'{code}.png'), n)
        ref_h = max(c.shape[0] for c, _ in cols)
        s = height / ref_h
        arts = [B.pixelize(c, s) for c, _ in cols]
        boxes = [b for _, b in cols]
        # every drawing on one canvas, placed where it was on the sheet relative to its column's top / centre
        top = min(b[1] for b in boxes)
        w = max(a.shape[1] for a in arts) + 2
        h = max(round((b[3] - top) * s) for b in boxes) + 2
        frames = []
        for a, b in zip(arts, boxes):
            layer = Image.new('RGBA', (w, h))
            y = round((b[1] - top) * s)
            layer.alpha_composite(Image.fromarray(a), ((w - a.shape[1]) // 2, min(y, h - a.shape[0])))
            frames.append(layer)
        sheet = Image.new('RGBA', (w * n, h))
        meta = {}
        for i, f in enumerate(frames):
            sheet.alpha_composite(f, (i * w, 0))
            meta[f'hs_{name}_{i}'] = {'frame': {'x': i * w, 'y': 0, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                                      'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
        B.emit(sheet, f'scene/obj/{name}.png')
        (B.OUT / f'scene/obj/{name}.json').write_text(json.dumps({'frames': meta, 'animations': {name: list(meta)},
            'meta': {'image': f'{name}.png', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1', 'source': code}},
            separators=(',', ':')), encoding='utf-8')
        sheets[name] = frames
    return sheets


def preview(plates_out, sheets):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for scene, items in LAYOUT.items():
        sc, orient = scene.split('_')
        plate = plates_out[f'{sc}/base' + ('' if orient == 'land' else '_portrait')].copy()
        for it in items:
            f = sheets[it['obj']][0]
            x = it['x'] - f.width // 2
            y = it['y'] if it.get('hang') else it['y'] - f.height
            plate.alpha_composite(f, (x, y))
        k = 3 if orient == 'land' else 2
        plate.resize((plate.width * k, plate.height * k), Image.NEAREST).save(PREVIEW / f'{scene}.png')


# ── §2 mechanism parts ──────────────────────────────────────────────────────────────────────────────────────────
PLATE_H = 20        # shield height, art px (HeroStage draws it at one art px per board art px)
STAR_H = 8          # level star, art px (the brightest drawing is a pixel bigger)
BANNER_K = 2        # the banner is drawn at 2 board art px per banner px (its source grid is that coarse)
BANNER_S = 0.35      # banner px per source px: the cloth comes out ~2 cells tall at BANNER_K
BANNER_W = 186      # open width, banner px: board width + 0.8 cell = 371 board art px / BANNER_K
BANNER_OPEN = [0, 0, 0.6, 0.86, 1, 1, 1, 1]   # each drawing's width as a share of BANNER_W (0 = keep its own)


def sheet_out(frames, rel, prefix):
    w, h = frames[0].size
    sheet = Image.new('RGBA', (w * len(frames), h))
    meta = {}
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (i * w, 0))
        meta[f'{prefix}_{i}'] = {'frame': {'x': i * w, 'y': 0, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                                 'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    B.emit(sheet, f'{rel}.png')
    (B.OUT / f'{rel}.json').write_text(json.dumps({'frames': meta, 'animations': {prefix: list(meta)},
        'meta': {'image': f'{Path(rel).name}.png', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}},
        separators=(',', ':')), encoding='utf-8')


def widen(a, width):
    """repeat one plain parchment column (30% in, left of the drawn fold shadow) until the drawing is `width` wide"""
    h, w = a.shape[:2]
    if width <= w:
        return a
    x = round(w * 0.3)
    return np.concatenate([a[:, :x], np.repeat(a[:, x:x + 1], width - w, axis=1), a[:, x:]], axis=1)


def mechanism():
    sizes = {}
    # multiplier shields: bronze, silver, gold
    for i, (c, _) in enumerate(sorted(B.blobs(B.key(SRC / 'plate-a.png'), 2000), key=lambda t: t[1][0])):
        art = B.pixelize(c, PLATE_H / c.shape[0])
        B.emit(Image.fromarray(art), f'board/mult_plate_{i}.png')
        sizes[f'mult_plate_{i}'] = [art.shape[1], art.shape[0]]
    # level star: 8 drawings centred on one canvas
    stars = sorted(B.blobs(B.key(SRC / 'star-a.png'), 300), key=lambda t: t[1][0])
    ref = stars[1][0].shape[0]
    arts = [B.pixelize(c, STAR_H / ref) for c, _ in stars]
    side = max(max(a.shape[:2]) for a in arts) + 1
    frames = []
    for a in arts:
        f = Image.new('RGBA', (side, side))
        f.alpha_composite(Image.fromarray(a), ((side - a.shape[1]) // 2, (side - a.shape[0]) // 2))
        frames.append(f)
    sheet_out(frames, 'board/level_star', 'hs_star')
    sizes['level_star'] = [side, side]
    # banner: unrolls from the left roller to the board's width; tassels swing; rests
    bl = sorted(B.blobs(B.key(SRC / 'banner-a.png'), 300), key=lambda t: t[1][0])
    top = min(b[1] for _, b in bl)
    arts, ys = [], []
    for (c, b), share in zip(bl, BANNER_OPEN):
        a = B.pixelize(c, BANNER_S)
        if share:
            a = widen(a, round(BANNER_W * share))
        arts.append(a)
        ys.append(round((b[1] - top) * BANNER_S))
    h = max(y + a.shape[0] for a, y in zip(arts, ys))
    frames = []
    for a, y in zip(arts, ys):
        f = Image.new('RGBA', (BANNER_W, h))
        f.alpha_composite(Image.fromarray(a), (0, y))
        frames.append(f)
    sheet_out(frames, 'board/banner', 'hs_banner')
    sizes['banner'] = [BANNER_W, h, BANNER_K]
    (Path(__file__).parent / 'mechanism_sizes.json').write_text(json.dumps(sizes, indent=1) + '\n', encoding='utf-8')
    return sizes


if __name__ == '__main__':
    p = plates()
    o = objects()
    print(mechanism())
    LIFE.write_text(json.dumps(LAYOUT, indent=1) + '\n', encoding='utf-8')
    if '--preview' in sys.argv:
        preview(p, o)
    print('\n'.join(B.report) or 'ok')
