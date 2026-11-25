"""Plaque / card wells: flat cream rectangle -> paper with fibre and an inset shadow (review 2026-11-23,
"Low quality assets"; Stone picked option C in design/qa/review_1123/選項_外觀_1123.jpg).

The amount / count wells of the five big-win plaques, the FG intro and total cards and the DOSUKOI card were
painted as one flat cream fill. This keeps every pixel outside the well and the well's ink rule exactly, and
re-fills only the flat interior: low-contrast paper fibre (procedural, seeded per file) plus a soft inset shadow
along the top and left edges, so the well reads as a recessed paper panel the ink figures sit in.
Originals are backed up once to design/_backup_wells_1123/ and always read from there, so it re-runs safely.
    /Applications/anaconda3/bin/python3 design/texture_wells_1123.py [--sheet]"""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
APP = Path(__file__).resolve().parents[1]
SP = APP / 'static/assets/sprites/sumoV9'
BK = APP / 'design/_backup_wells_1123'
LAY = json.load(open(APP / 'src/game/sumoV9Layout.json'))
NAMES = ['win_big', 'win_super', 'win_mega', 'win_epic', 'win_max', 'fg_intro', 'fg_total', 'dosukoi']
BK.mkdir(exist_ok=True)
sheet = []
for i, n in enumerate(NAMES):
    src = BK / f'{n}.png'
    if not src.exists():
        shutil.copyfile(SP / f'{n}.png', src)
    im = Image.open(src).convert('RGBA'); arr = np.asarray(im).astype(np.float32)
    H, W = arr.shape[:2]
    x0, y0, x1, y1 = LAY[n]['well']
    ref = np.median(arr[(y0 + y1) // 2 - 20:(y0 + y1) // 2 + 20, (x0 + x1) // 2 - 60:(x0 + x1) // 2 + 60, :3].reshape(-1, 3), axis=0)
    m = np.zeros((H, W), bool); m[y0 + 3:y1 - 2, x0 + 3:x1 - 2] = True
    m &= (np.abs(arr[..., :3] - ref).sum(2) < 42) & (arr[..., 3] > 250)
    rng = np.random.default_rng(1123 + i)
    grain = np.asarray(Image.fromarray((rng.normal(0, 1, (H, W)) * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(np.float32) - 128
    streak = np.asarray(Image.fromarray((rng.normal(0, 1, (H, W // 4 + 1)) * 60 + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) - 128
    blot = np.asarray(Image.fromarray((rng.normal(0, 1, (H // 40 + 1, W // 40 + 1)) * 50 + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) - 128
    fib = grain * .5 + streak * .35 + blot * .12
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    shade = np.clip(1 - (Y - y0) / 20, 0, 1) ** 1.6 * 30 + np.clip(1 - (X - x0) / 20, 0, 1) ** 1.6 * 20 \
        + np.clip(1 - (y1 - Y) / 8, 0, 1) * -6
    out = arr.copy()
    # multiplicative, so the paper keeps its warm hue (an additive grey speckle read cold)
    k = (1 + (fib * .5 - 4 - shade) / 255)[..., None]
    out[..., :3] = np.where(m[..., None], np.clip(arr[..., :3] * k, 0, 255), arr[..., :3])
    Image.fromarray(out.astype(np.uint8)).save(SP / f'{n}.png', optimize=True)
    changed = int(m.sum())
    print(n, 'well px', changed, 'of', (x1 - x0) * (y1 - y0))
    if '--sheet' in sys.argv:
        a = Image.open(src).convert('RGBA').crop((x0 - 40, y0 - 40, x1 + 40, y1 + 40)); b = Image.open(SP / f'{n}.png').convert('RGBA').crop((x0 - 40, y0 - 40, x1 + 40, y1 + 40))
        for t in (a, b):
            bg = Image.new('RGB', t.size, (110, 106, 98)); bg.paste(t, (0, 0), t); t2 = bg.resize((520, round(520 * t.height / t.width))); sheet.append(t2)
if sheet:
    hh = max(s.height for s in sheet)
    S = Image.new('RGB', (1060, (hh + 10) * (len(sheet) // 2)), (255, 255, 255))
    for k, s in enumerate(sheet):
        S.paste(s, ((k % 2) * 530, (k // 2) * (hh + 10)))
    S.save(APP / 'design/qa/review_1123/wells_before_after.jpg', quality=85)
