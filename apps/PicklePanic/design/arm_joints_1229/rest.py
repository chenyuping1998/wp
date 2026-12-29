#!/usr/bin/env python3
"""castDrawn/<who>/rest.webp after pepper.py and cook.py: the drawn moves start and end on the rig's own rest picture (1 px = 1 rig unit), so
what changed in the rig at rest goes into it at the same place. Reads before/, writes the runtime pictures.   python3 rest.py"""
import json, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from draw import draw, page

HERE = Path(__file__).resolve().parent; APP = HERE.parents[1]; BOX = (-280, -900, 560, 920)
t = (APP / 'src/game/castDrawnData.ts').read_text(); DATA = json.loads(re.sub(r',(\s*[}\]])', r'\1', t[t.index('= {', t.index('CAST_DRAWN_DATA')) + 2:].rstrip().rstrip(';')))


def rest_of(folder, skip=()):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['node', str(HERE / 'pose.mjs'), str(folder), d + '/p.json'], check=True, stdout=subprocess.DEVNULL); f = json.load(open(d + '/p.json'))[0]
    a = draw(f, page(str(folder / 'cast.png')), 3, BOX, skip=skip, bg=None).astype(np.float32); al = a[..., 3:]; rgb = np.where(al > 1e-3, a[..., 2::-1] / np.maximum(al, 1e-3), 0)
    return np.dstack([rgb, al]).clip(0, 1) * 255


def main():
    for who, name in (('pepper', 'picklePepper'), ('cook', 'pickleBoss')):
        old, new = rest_of(HERE / 'before' / name), rest_of(APP / 'static/assets/spines' / name)
        rest = np.asarray(Image.open(HERE / 'before' / name / 'rest.webp').convert('RGBA'), np.float32); h, w = rest.shape[:2]
        f = next(f for c in DATA[who].values() for f in c['frames'] if f['name'] == 'r'); ox, oy = round(-BOX[0] - f['ax'] * w), round(-BOX[1] - f['ay'] * h)
        def cut(a, dx, dy): return np.pad(a, ((40, 40), (40, 40), (0, 0)))[40 + oy + dy:40 + oy + dy + h, 40 + ox + dx:40 + ox + dx + w]
        solid = rest[..., 3] > 250; best = min((float(np.abs(rest - cut(old, dx, dy))[solid].mean()), dx, dy) for dx in range(-4, 5) for dy in range(-4, 5))
        print(who, 'rest picture against the old rig: mean difference %.1f at %d, %d' % best); assert best[0] < 14, best
        o, n = cut(old, *best[1:]), cut(new, *best[1:]); ch = ((np.abs(o - n) * np.maximum(o, n)[..., 3:] / 255).max(-1) > 12).astype(np.uint8) * 255
        m = np.asarray(Image.fromarray(ch).filter(ImageFilter.MaxFilter(3)), np.float32)[..., None] / 255
        al = rest[..., 3:] * (1 - m) + n[..., 3:] * m; col = (rest[..., :3] * rest[..., 3:] * (1 - m) + n[..., :3] * n[..., 3:] * m) / np.maximum(al, 1e-3)
        out = APP / 'static/assets/pickle/castDrawn' / who / 'rest.webp'; Image.fromarray(np.clip(np.round(np.dstack([col, al])), 0, 255).astype(np.uint8)).save(out, quality=92, alpha_quality=100, method=6)
        print(out.name, out.stat().st_size, 'was', (HERE / 'before' / name / 'rest.webp').stat().st_size, 'changed px', int((m > 0).sum()))


if __name__ == '__main__': main()
