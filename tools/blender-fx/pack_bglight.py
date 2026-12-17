"""Prep and pack for render_bglight.py.

    python tools/blender-fx/pack_bglight.py prep <work>     masks and crops from the paintings
    python tools/blender-fx/pack_bglight.py pack <work>     composite + pack the renders into game atlases

prep
  volt_crop.png      the window crop of Volt's base painting, 1920 space box (28,44,248,580)
  volt_mask.png      where the painted SKY is (soft): clouds by colour, the keep and town by brightness, inside the
                     glass arch. Lightning is only ever added here, so the keep stays a silhouette in front of it.
  volt_mask_cut.png  the window OPENING (sky + keep, minus mullions), which the light passes through into the room
  fang_crop.png / fang_mask_cut.png   the same for Fang's tall left window, 1672 space box (60,100,250,680); the
                     candelabra stays solid so it casts its shadow into the shafts.
pack (into <work>/packed)
  volt_storm_<near|far|sheet>.webp  6x4 atlas of 165x402 frames, add-blended over the 220x536 window
  volt_storm.json                   per-frame room brightness for each strike
  volt_floor.webp                   the window light on the floor (cropped; box in the json)
  fang_shafts.webp                  8x4 atlas, add-blended over the left of the hall; mirrored for the right window
  fang_candles_<l|r>.webp           6x4 atlases
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

VOLT_BG = r'E:/stake/wp/apps/VoltMonster科學怪人/static/assets/sprites/voltBackground/bg_base_far.webp'
FANG_BG = r'E:/stake/wp/apps/FangFrenzy吸血鬼/static/assets/sprites/fangIntro/castle_loading_far_v1.png'
VOLT_BOX, FANG_BOX = (28, 44, 248, 580), (60, 100, 250, 680)


def opening(sky, cols_from, cols_to, low_from):
    """Sky mask -> opening: below `low_from` the town is behind the glass too, so take every column that is not a
    mullion (mullion columns are the ones that stay dark through a band of open sky)."""
    band = sky[cols_from:cols_to]; mullion = (band > 0.5).mean(0) < 0.35
    out = sky > 0.5; low = np.zeros_like(out); low[low_from:] = True
    inside = np.zeros_like(out)
    for x in range(out.shape[1]):
        ys = np.nonzero(out[:low_from, x])[0]
        if len(ys): inside[ys.min():, x] = True
    return out | (low & inside & ~mullion[None, :])


def prep(work):
    work.mkdir(parents=True, exist_ok=True)
    c = Image.open(VOLT_BG).convert('RGB').crop(VOLT_BOX); c.save(work / 'volt_crop.png')
    a = np.asarray(c).astype(float); R, G, B = a[..., 0], a[..., 1], a[..., 2]; H, W = B.shape; yy, xx = np.mgrid[0:H, 0:W]
    col = np.clip((B - R - 28) / 45, 0, 1); bright = np.clip((B - 88) / 40, 0, 1); low = np.clip((yy - 300) / 40, 0, 1)
    m = col * (1 - low) + np.minimum(col, bright) * low
    arch = np.where(yy < 170, np.abs(xx - 110) <= 101 * np.sqrt(np.clip(1 - ((170 - yy) / 158) ** 2, 0, 1)), True)
    m = m * ((xx >= 9) & (xx <= 211) & (yy >= 8) & (yy <= 524) & arch)
    Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.7)).save(work / 'volt_mask.png')
    cut = opening(col * ((xx >= 9) & (xx <= 211) & (yy >= 8) & (yy <= 524) & arch), 170, 280, 300)
    Image.fromarray((cut * 255).astype('uint8')).save(work / 'volt_mask_cut.png')

    c = Image.open(FANG_BG).convert('RGB').crop(FANG_BOX); c.save(work / 'fang_crop.png')
    a = np.asarray(c).astype(float); R, G = a[..., 0], a[..., 1]
    sky = np.clip((G - R - 8) / 30, 0, 1)
    cut = opening(sky, 120, 230, 260)
    cut[455:] = sky[455:] > 0.5                       # the candelabra and sill stay solid
    cut[:, :26] = False; cut[:, 167:] = False; cut[:24] = False   # the cyan-lit stone round the window is not glass
    Image.fromarray((cut * 255).astype('uint8')).save(work / 'fang_mask_cut.png')
    prep_volt_extra(work)
    print('prep ok')


VOLT_EXTRA = {   # scene: painting, crop box in 1920 space, render size (render_bglight.STORM_SCENES)
    'feature': ('bg_feature_far', (40, 0, 420, 230), (285, 173)),
    'hold': ('bg_holdandspin_far', (30, 30, 240, 420), (158, 293)),
}


def prep_volt_extra(work):
    from PIL import ImageDraw
    d = VOLT_BG.rsplit('/', 1)[0]
    # free spins: the hole in the wall. Its outline is drawn by hand (the broken stones are as cyan as the sky);
    # inside it, sky by colour, the keep dark by brightness.
    c = Image.open(f'{d}/bg_feature_far.webp').convert('RGB').crop(VOLT_EXTRA['feature'][1]); c.save(work / 'volt_feature_crop.png')
    a = np.asarray(c).astype(float); R, B = a[..., 0], a[..., 2]
    poly = Image.new('L', c.size, 0)
    ImageDraw.Draw(poly).polygon([(60, 35), (110, 15), (200, 10), (260, 18), (290, 30), (268, 46), (258, 75), (262, 108), (240, 140),
                                  (230, 185), (170, 190), (80, 180), (45, 150), (40, 100), (50, 60)], fill=255)
    poly = np.asarray(poly.filter(ImageFilter.GaussianBlur(4))).astype(float) / 255
    m = np.clip((B - R - 28) / 45, 0, 1) * np.clip((B - 72) / 40, 0, 1) * poly
    Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.7)).save(work / 'volt_feature_mask.png')
    # hold and spin: the base window's method with this window's arch
    c = Image.open(f'{d}/bg_holdandspin_far.webp').convert('RGB').crop(VOLT_EXTRA['hold'][1]); c.save(work / 'volt_hold_crop.png')
    a = np.asarray(c).astype(float); R, B = a[..., 0], a[..., 2]; H, W = B.shape; yy, xx = np.mgrid[0:H, 0:W]
    col = np.clip((B - R - 28) / 45, 0, 1); bright = np.clip((B - 88) / 40, 0, 1); low = np.clip((yy - 235) / 30, 0, 1)
    m = col * (1 - low) + np.minimum(col, bright) * low
    arch = np.where(yy < 150, np.abs(xx - 104) <= 80 * np.sqrt(np.clip(1 - ((150 - yy) / 132) ** 2, 0, 1)), True)
    m = m * ((xx >= 24) & (xx <= 184) & (yy <= 356) & arch)
    Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.7)).save(work / 'volt_hold_mask.png')


def storm_frames(work, prefix, name, mask, res):
    frames, room = [], []
    for f in range(24):
        clouds = lum(work / f'storm/{prefix}{name}_clouds_{f:02d}.png')
        bp = work / f'storm/{prefix}{name}_bolt_{f:02d}.png'
        glow = 0
        if bp.exists():
            b = lum(bp); glow = (b + blur(b, 2.5) * 1.3 + blur(b, 8) * 0.9) * np.array([0.85, 0.95, 1.0])
        frames.append((clouds * 1.15 + glow) * mask); room.append(float((clouds * mask).mean() / max(1e-6, mask.mean())))
    return frames, room


def pack_volt_extra(work):
    out = work / 'packed'; out.mkdir(exist_ok=True); meta = {}
    d = VOLT_BG.rsplit('/', 1)[0]
    for scene, (paint, box, res) in VOLT_EXTRA.items():
        mask = np.asarray(Image.open(work / f'volt_{scene}_mask.png').resize(res, Image.LANCZOS)).astype(float)[..., None] / 255
        sm = {}; rooms = {}
        for name in ('near', 'far', 'sheet'):
            frames, room = storm_frames(work, f'{scene}_', name, mask, res)
            sm[name] = atlas(frames, 6, out / f'volt_{scene}_storm_{name}.webp'); rooms[name] = room
        peak = max(max(r) for r in rooms.values()) or 1
        for name in rooms: sm[name]['room'] = [round(r / peak, 3) for r in rooms[name]]
        # the room still: sky taken out (the sequence covers it), cropped to where the light lands
        rl = lum(work / f'storm/{scene}_room.png')                     # 960 x 540
        full = Image.new('L', (1920, 1080), 0); full.paste(Image.open(work / f'volt_{scene}_mask.png'), box[:2])
        sky = np.asarray(full.resize((960, 540), Image.LANCZOS)).astype(float)[..., None] / 255
        rl = rl * (1 - sky); g = rl.max(2); ys, xs = np.nonzero(g > 0.04 * g.max())
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        crop = rl[y0:y1, x0:x1]; crop = crop / max(1e-6, crop.max())
        Image.fromarray((np.clip(crop, 0, 1) * 255).astype('uint8')).save(out / f'volt_{scene}_room.webp', quality=82, method=6)
        sm['window'] = list(box); sm['room_box1920'] = [x0 * 2, y0 * 2, (x1 - x0) * 2, (y1 - y0) * 2]
        meta[scene] = sm
    (out / 'volt_storm_extra.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: {kk: (vv if kk not in ('near', 'far', 'sheet') else {a: b for a, b in vv.items() if a != 'room'}) for kk, vv in v.items()} for k, v in meta.items()}))


def lum(path): return np.asarray(Image.open(path).convert('RGB')).astype(float) / 255


def atlas(frames, cols, path, quality=82):
    h, w = frames[0].shape[:2]; rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rows * h, cols * w, 3))
    for i, f in enumerate(frames): sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = f
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype('uint8')).save(path, quality=quality, method=6)
    return {'cols': cols, 'rows': rows, 'frameW': w, 'frameH': h, 'frames': len(frames)}


def blur(x, r): return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def pack(work):
    out = work / 'packed'; out.mkdir(exist_ok=True); meta = {}
    mask = np.asarray(Image.open(work / 'volt_mask.png').resize((165, 402), Image.LANCZOS)).astype(float)[..., None] / 255
    for name in ('near', 'far', 'sheet'):
        frames, room = [], []
        for f in range(24):
            clouds = lum(work / f'storm/{name}_clouds_{f:02d}.png')
            bp = work / f'storm/{name}_bolt_{f:02d}.png'
            if bp.exists():
                b = lum(bp); glow = b + blur(b, 2.5) * 1.3 + blur(b, 8) * 0.9
                glow = glow * np.array([0.85, 0.95, 1.0])
            else: glow = 0
            frame = (clouds * 1.15 + glow) * mask
            frames.append(frame); room.append(float((clouds * mask).mean() / max(1e-6, mask.mean())))
        meta[name] = atlas(frames, 6, out / f'volt_storm_{name}.webp')
        peak = max(room) or 1; meta[name]['room'] = [round(r / peak, 3) for r in room]; meta[name]['roomPeak'] = round(peak, 4)
    # floor: crop to where the light is
    fl = lum(work / 'storm/floor.png'); g = fl.max(2); ys, xs = np.nonzero(g > 0.02)
    x0, x1, y0, y1 = max(0, xs.min() - 6), min(g.shape[1], xs.max() + 7), max(0, ys.min() - 6), min(g.shape[0], ys.max() + 7)
    crop = fl[y0:y1, x0:x1]; crop = crop / max(1e-6, crop.max())
    Image.fromarray((crop * 255).astype('uint8')).save(out / 'volt_floor.webp', quality=85, method=6)
    meta['floor'] = {'box1920': [int(v) * 2 for v in (x0, y0, x1, y1)]}
    (out / 'volt_storm.json').write_text(json.dumps(meta, indent=1))

    sh = [lum(work / f'shafts/shaft_{f:02d}.png') for f in range(32)]
    peak = max(s.max() for s in sh); sh = [s / peak for s in sh]
    m2 = {'shafts': atlas(sh, 8, out / 'fang_shafts.webp')}
    for side in ('l', 'r'):
        fr = [lum(work / f'candles/candle_{side}_{f:02d}.png') for f in range(24)]
        # the relight reaches the whole crop; keep it to a pool round the candelabra (centre in crop px), which is
        # what a few candles light on dark stone
        h, w = fr[0].shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; cx = 125 if side == 'l' else 176
        pool = np.exp(-(((xx - cx) / 85.0) ** 2 + ((yy - 150) / 75.0) ** 2))[..., None]
        fr = [x * pool for x in fr]
        p = max(x.max() for x in fr); m2[f'candles_{side}'] = atlas([x / p for x in fr], 6, out / f'fang_candles_{side}.webp')
    (out / 'fang_light.json').write_text(json.dumps(m2, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'room'} for k, v in {**meta, **m2}.items()}))


FANG_GLOW_REGIONS = {   # mirrors render_bglight.FANG_GLOW: region -> (box, light centre in 1672 px, pool radius)
    'feature': {'lantern_l': ((20, 300, 300, 580), (151, 425), (80, 95)), 'lantern_r': ((1372, 300, 1652, 580), (1522, 425), (80, 95))},
    'hold': {'sconce_l': ((0, 170, 290, 460), (126, 300), (90, 80)), 'sconce_m': ((185, 40, 475, 330), (329, 175), (90, 80)),
             'sconce_r': ((1400, 170, 1672, 460), (1546, 300), (90, 80)), 'orb': ((1460, 470, 1672, 700), (1590, 598), (60, 55))},
}


def pack_fang_extra(work):
    out = work / 'packed'; out.mkdir(exist_ok=True); meta = {}
    for scene, regions in FANG_GLOW_REGIONS.items():
        for name, (box, (cx, cy), (rx, ry)) in regions.items():
            fr = [lum(work / f'glow/{scene}_{name}_{f:02d}.png') for f in range(24)]
            h, w = fr[0].shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
            pool = np.exp(-(((xx - (cx - box[0])) / rx) ** 2 + ((yy - (cy - box[1])) / ry) ** 2))[..., None]
            fr = [x * pool for x in fr]; peak = max(x.max() for x in fr)
            meta[f'{scene}_{name}'] = {**atlas([x / peak for x in fr], 6, out / f'fang_{scene}_{name}.webp'), 'box': [box[0], box[1], box[2] - box[0], box[3] - box[1]]}
    # moonwash: keep the halo and the lit stone, take the moon's own disc out (it is painted, and would blow out)
    m = lum(work / 'glow/feature_moon.png').mean(2)           # 836 x 470, half size
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]; r = np.hypot(xx - 593, yy - 98)
    m = m * np.clip((r - 34) / 22, 0, 1)
    m = m / np.percentile(m, 99.7); ys, xs = np.nonzero(m > 0.03)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    Image.fromarray((np.clip(m[y0:y1, x0:x1], 0, 1) * 255).astype('uint8')).save(out / 'fang_feature_moon.webp', quality=82, method=6)
    meta['feature_moon'] = {'box': [x0 * 2, y0 * 2, (x1 - x0) * 2, (y1 - y0) * 2]}
    (out / 'fang_light_extra.json').write_text(json.dumps(meta, indent=1)); print(json.dumps(meta))


{'prep': prep, 'pack': pack, 'prep_volt_extra': prep_volt_extra, 'pack_volt_extra': pack_volt_extra, 'pack_fang_extra': pack_fang_extra}[sys.argv[1]](Path(sys.argv[2]))
