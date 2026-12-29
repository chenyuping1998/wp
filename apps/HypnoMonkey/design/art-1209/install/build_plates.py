# -*- coding: utf-8 -*-
"""催眠猴 12-09：牌子類（batch1，全部選 a 版；fs-counter-b 當盤面中間的 BASE WIN／MULTIPLIER 牌）。

    /Applications/anaconda3/bin/python3 design/art-1209/install/build_plates.py

  fs-counter-a      → hypnoUi/fs_counter_panel.png   FG 剩餘次數牌（FreeSpinCounter、FeatureIntro）
  fs-counter-b      → hypnoUi/readout_plaque.png     盤面中間 BASE WIN／MULTIPLIER 牌（MedusaThrow，取代程式畫的木牌）
  fs-sign-a         → hypnoUi/fs_sign.png            FG 開場／結束大招牌（FreeSpinAnimation）
  amount-plates-a   → hypnoUi/total_plate{,_mid,_high}.png  FG 累計倍數牌三階（同一張畫布、字區對齊）
  banner-<tier>-a   → hypnoWinBanners/<tier>.png     大獎牌（Win.svelte；字區寫進 src/game/medusaBannerLayout.json）

每張都從奶油色字區量位置（最大的奶油色連通塊），印出遊戲端要的比例。到貨幾張做幾張（epic、max 晚到）。
舊檔先備份到 _upload_backups/HypnoMonkey-before-1209-optimize/plates-old/。
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'style-frame'))
from mock import key  # noqa: E402

DELIV = os.path.join(HERE, '..', 'batch1', 'delivery')
UI = os.path.join(APP, 'static/assets/sprites/hypnoUi')
BANNERS = os.path.join(APP, 'static/assets/sprites/hypnoWinBanners')
LAYOUT = os.path.join(APP, 'src/game/medusaBannerLayout.json')
BACKUP = '/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/plates-old'
CREAM = np.array([245, 236, 214])


def backup(path):
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, os.path.relpath(path, os.path.join(APP, 'static/assets/sprites')).replace('/', '__'))
    if os.path.exists(path) and not os.path.exists(dst):
        shutil.copy(path, dst)


def objects(stem, min_px=5000):
    a = np.asarray(key(os.path.join(DELIV, stem + '.png')))
    solid = a[..., 3] > 24
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=8))
    found = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = (lab[sl] == i) & solid[sl]
        if m.sum() < min_px:
            continue
        crop = a[sl].copy()
        crop[..., 3] = np.where(m, crop[..., 3], 0)
        found.append((sl[1].start, crop))
    return [c for _, c in sorted(found, key=lambda t: t[0])]


def field(a):
    """the cream lettering field: (x0, y0, x1, y1) in px of `a`"""
    cream = (np.abs(a[..., :3].astype(int) - CREAM).sum(-1) < 75) & (a[..., 3] > 200)
    lab, n = ndimage.label(cream)
    sizes = ndimage.sum(cream, lab, range(1, n + 1))
    sl = ndimage.find_objects(lab)[int(np.argmax(sizes))]
    return sl[1].start, sl[0].start, sl[1].stop, sl[0].stop


def frac(a, f):
    h, w = a.shape[:2]
    x0, y0, x1, y1 = f
    return {'cx': round(((x0 + x1) / 2) / w - 0.5, 4), 'cy': round(((y0 + y1) / 2) / h - 0.5, 4),
            'w': round((x1 - x0) / w, 4), 'h': round((y1 - y0) / h, 4)}


def single(stem, pick, out, width):
    objs = objects(stem)
    a = objs[pick] if len(objs) > pick else objs[0]
    im = Image.fromarray(a)
    im = im.resize((width, round(width * im.size[1] / im.size[0])), Image.LANCZOS)
    a = np.asarray(im)
    backup(out)
    im.save(out)
    return {'size': list(im.size), 'field': frac(a, field(a))}


def tiers():
    objs = objects('amount-plates-a')
    assert len(objs) == 3, len(objs)
    fields = [field(o) for o in objs]
    fw = max(f[2] - f[0] for f in fields)
    # one canvas for all three: the burst tier's reach round its field, field centred
    reach_x = max(max((f[0] + f[2]) / 2, o.shape[1] - (f[0] + f[2]) / 2) for o, f in zip(objs, fields))
    reach_y = max(max((f[1] + f[3]) / 2, o.shape[0] - (f[1] + f[3]) / 2) for o, f in zip(objs, fields))
    W, H = int(2 * reach_x) + 4, int(2 * reach_y) + 4
    s = 512 / W
    out = {}
    for name, o, f in zip(('total_plate', 'total_plate_mid', 'total_plate_high'), objs, fields):
        k = fw / (f[2] - f[0])  # the same field width on every tier
        im = Image.fromarray(o).resize((round(o.shape[1] * k), round(o.shape[0] * k)), Image.LANCZOS)
        cx, cy = (f[0] + f[2]) / 2 * k, (f[1] + f[3]) / 2 * k
        canvas = Image.new('RGBA', (W, H))
        canvas.alpha_composite(im, (round(W / 2 - cx), round(H / 2 - cy)))
        canvas = canvas.resize((512, round(H * s)), Image.LANCZOS)
        path = os.path.join(UI, name + '.png')
        backup(path)
        canvas.save(path)
        out[name] = {'size': list(canvas.size), 'field': frac(np.asarray(canvas), field(np.asarray(canvas)))}
    return out


def banners():
    layout = json.load(open(LAYOUT))
    done = {}
    for tier, stem in (('big', 'banner-big-a'), ('superwin', 'banner-super-a'), ('mega', 'banner-mega-a'),
                       ('epic', 'banner-epic-a'), ('max', 'banner-max-a')):
        if not os.path.exists(os.path.join(DELIV, stem + '.png')):
            continue
        r = single(stem, 0, os.path.join(BANNERS, tier + '.png'), 1500)
        f = r['field']
        layout[tier] = {'width': r['size'][0], 'height': r['size'][1], 'textY': f['cy'], 'textHeight': f['h'], 'textWidth': f['w']}
        done[tier] = layout[tier]
    json.dump(layout, open(LAYOUT, 'w'), indent=2)
    open(LAYOUT, 'a').write('\n')
    return done


def main():
    nums = {
        'fs_counter_panel': single('fs-counter-a', 0, os.path.join(UI, 'fs_counter_panel.png'), 512),
        'readout_plaque': single('fs-counter-b', 0, os.path.join(UI, 'readout_plaque.png'), 640),
        'fs_sign': single('fs-sign-a', 0, os.path.join(UI, 'fs_sign.png'), 1200),
        'totals': tiers(),
        'banners': banners(),
    }
    print(json.dumps(nums, indent=1))


if __name__ == '__main__':
    main()
