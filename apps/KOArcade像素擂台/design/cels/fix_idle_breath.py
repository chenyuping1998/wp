"""12-12 (錄影回饋「三個人物呼吸都會破圖」): rebuild the 14-drawing idles from the rest drawing alone.

The idles build_hero_cels.breathing() made pasted cloth pixels lifted out of a generated sway drawing onto the
rest pose; where the sway drawing sat a pixel or two off, the paste left a second shield, a second plume, a
doubled robe hem and a bent scarf (knight 5-8, mage 1-4, archer 3-4), and every drawing differed from the rest
pose by 2000-3300 pixels, so the outline boiled. And the chest lift went to 2 px, stretching the shield and
kinking the bow where they cross the belt.

Now: drawing 0 = the rest pose, 1-11 = the rest pose with everything above the belt raised 1 px on the inhale
(drawings 2-6; the row under the seam repeated, so nothing tears), 12-13 = the blink drawings unchanged (they
differ from the rest pose only in the eyes). Only pixels above the belt change, and only by one row.

Writes people/<hero>_idle and people/<hero>_pick_idle in place (lossless webp, same rects); the originals are
copied to D:/AI-work/temp/hs-video/orig first. build_hero_cels.breathing() makes the same thing now, so a full
re-run gives these drawings too; run this after it only if that function is changed back.
"""
import json, pathlib, shutil
import numpy as np
from PIL import Image

APP = pathlib.Path(__file__).resolve().parents[2]
PEOPLE = APP / 'static/assets/sprites/heroSquad/people'
BACKUP = pathlib.Path('D:/AI-work/temp/hs-video/orig')
LIFT = [0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0]


def lift_above(a, row, n):
    out = a.copy()
    if n > 0:
        out[:row - n] = a[n:row]
        out[row - n:row] = a[row - 1]
    return out


for hero in ('knight', 'mage', 'archer'):
    for kind in ('idle', 'pick_idle'):
        js = PEOPLE / f'{hero}_{kind}.json'
        doc = json.loads(js.read_text(encoding='utf-8'))
        img_path = PEOPLE / doc['meta']['image']
        BACKUP.mkdir(parents=True, exist_ok=True)
        if not (BACKUP / img_path.name).exists():
            shutil.copy2(img_path, BACKUP / img_path.name)
        atlas = np.array(Image.open(BACKUP / img_path.name).convert('RGBA'))
        names = sorted(doc['frames'])
        rects = [doc['frames'][n]['frame'] for n in names]
        cut = lambda r: atlas[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']].copy()
        rest = cut(rects[0])
        rows = np.nonzero((rest[..., 3] > 0).any(1))[0]
        top, bottom = rows[0], rows[-1]
        belt = top + round((bottom - top + 1) * 0.58)
        out = atlas.copy()
        for i, r in enumerate(rects):
            if i < 12:
                d = lift_above(rest, belt, LIFT[i])
            else:
                d = cut(r)  # the blink
            out[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']] = d
        Image.fromarray(out).save(img_path, lossless=True, exact=True, quality=100, method=6)
        back = np.array(Image.open(img_path).convert('RGBA'))
        assert (back == out).all(), img_path
        changed = [int((np.abs(cut(r).astype(int) - out[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']].astype(int)).sum(-1) > 0).sum()) for r in rects]
        print(f'{hero}_{kind}: belt row {belt}, pixels changed per drawing {changed}')
