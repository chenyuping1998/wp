"""Pack render_wa_light.py's passes into a Wild Alchemy reskin (2026-11-23):

    python tools/blender-fx/pack_wa_light.py <app dir> <spray|gallery|fjord> <work dir>

Per pass: crop the half-size render to where that light falls, multiply by the masks that keep it natural
  - radial falloff round each source (`radial` = cx, cy, r), so light dies away naturally and no crop edge shows
  - side fade: nothing over the board (left 1 -> 0 across x 380-600, right 0 -> 1 across 1340-1560), and the right
    band (where the cast stands) only at `right` of the left's strength
  - vertical mask (`v`): a lamp does not light the sky, a deck torch does not light the far mountains
  - a 40 px feather on every crop edge that is not the screen edge, so no box ever shows
then normalise (99.5th percentile of the brightest channel -> 0.85; a flicker's second render uses the first's
factor so the two stay matched), soften a touch and write <app>/static/assets/artBriefMotion/<scene>/light/<id>.webp.
<app>/src/game/sceneLight.json gets the runtime spec (game/sceneLight.ts): where each texture goes, how it moves,
how strong — strengths are low on purpose (the user found earlier light effects heavy-handed).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

app, game, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
CANVAS_W, CANVAS_H = 1920, 1080

# box = [x, y, w, h] canvas px; v = [[y, alpha], ...] piecewise-linear by canvas y; right = gain right of the board
CONFIG = {
    'spray': {
        'mg': dict(passes=[
            dict(id='lamp', box=[1360, 200, 560, 560], radial=[1638, 330, 380], v=[[215, 0], [262, 1]], mode='breathe', period=5.5, strength=0.28, buzz=[16, 30]),
            dict(id='sweep', box=[0, 420, 640, 660], mode='sweep', every=[14, 24], dur=2.6, size=[480, 250], path=[-180, 800, 700], strength=0.4, tint=0xfff1d6),
        ]),
        'fg': dict(passes=[
            dict(id='neon', box=[0, 430, 640, 650], radial=[210, 760, 430], mode='breathe', period=2.6, strength=0.34, buzz=[9, 16]),
            dict(id='beacon', box=[1380, 280, 160, 150], radial=[1460, 352, 70], mode='blink', period=2.4, strength=0.45),
        ]),
    },
    'gallery': {
        'mg': dict(hide=['moonlight_beam'], passes=[
            dict(id='moon', box=[0, 0, 640, 1080], radial=[120, 200, 820], mode='breathe', period=10, strength=0.5),
            dict(id='chandelier', box=[1300, 0, 620, 760], radial=[1280, 190, 420], mode='breathe', period=7.5, strength=0.25),
            dict(id='sweep', box=[0, 300, 640, 700], mode='sweep', every=[13, 22], dur=3.4, size=[380, 330], path=[-120, 620, 640], strength=0.38, tint=0xe6efff),
        ]),
        'fg': dict(passes=[
            dict(id='moon', box=[0, 0, 640, 1080], radial=[0, 0, 950], mode='breathe', period=12, strength=0.26),
        ]),
    },
    'fjord': {
        'mg': dict(passes=[
            dict(id='hearth', box=[0, 380, 1920, 700], radial=[797, 930, 1100], mode='flicker', strength=0.42, right=0.55),
            dict(id='lamp', box=[1300, 60, 620, 600], radial=[1333, 262, 340], mode='flicker', strength=0.32),
        ]),
        'fg': dict(passes=[
            dict(id='torch1', box=[0, 600, 520, 480], radial=[127, 960, 300], v=[[905, 0], [960, 1]], mode='flicker', strength=0.45),
            dict(id='torch2', box=[1360, 640, 400, 440], radial=[1470, 980, 260], v=[[905, 0], [960, 1]], mode='flicker', strength=0.3),
            dict(id='aurora', box=[0, 0, 640, 1080], radial=[200, 250, 800], mode='breathe', period=8, strength=0.26),
        ]),
    },
}

smooth = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))


def mask_for(p):
    x, y, w, h = p['box']
    xs = np.arange(x, x + w, 2, dtype=float)[None, :] + 1
    ys = np.arange(y, y + h, 2, dtype=float)[:, None] + 1
    # long, gentle fades that finish under the board's edges (a short one read as a vertical cut)
    left = 1 - smooth((xs - 380) / 220)
    right = smooth((xs - 1340) / 220) * p.get('right', 1.0)
    m = np.maximum(left, right) * np.ones_like(ys)
    if 'radial' in p:
        # every source falls off round itself, to nothing well inside the crop: no box edge can show
        cx, cy, r = p['radial']
        d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / r
        m = m * np.clip(1 - d * d, 0, 1) ** 2
    if 'v' in p:
        pts = p['v']
        m = m * np.interp(ys, [q[0] for q in pts], [q[1] for q in pts])
    F = 40
    if x > 0:
        m = m * smooth((xs - x) / F)
    if x + w < CANVAS_W:
        m = m * smooth((x + w - xs) / F)
    if y > 0:
        m = m * smooth((ys - y) / F)
    if y + h < CANVAS_H:
        m = m * smooth((y + h - ys) / F)
    return m


def crop(path, p):
    x, y, w, h = p['box']
    im = np.array(Image.open(path).convert('RGB')).astype(np.float32)
    return im[y // 2:(y + h) // 2, x // 2:(x + w) // 2]


spec = {}
total = 0
for sc, cfg in CONFIG[game].items():
    src = work / sc
    out_dir = app / 'static/assets/artBriefMotion' / sc / 'light'
    out_dir.mkdir(parents=True, exist_ok=True)
    passes = []
    for p in cfg['passes']:
        m = mask_for(p)
        a = crop(src / f"{p['id']}.png", p)
        m = m[: a.shape[0], : a.shape[1]]
        a = a * m[..., None]
        k = 0.85 * 255 / max(1.0, float(np.percentile(a.max(axis=2), 99.5)))
        names = [('', a)]
        b_path = src / f"{p['id']}_b.png"
        if p['mode'] == 'flicker' and b_path.exists():
            names.append(('_b', crop(b_path, p) * m[..., None]))
        entry = {'id': p['id'], 'mode': p['mode'], 'box': p['box'], 'strength': p['strength'], 'tex': f"light/{p['id']}.webp"}
        for suffix, arr in names:
            img = Image.fromarray(np.clip(arr * k, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
            dst = out_dir / f"{p['id']}{suffix}.webp"
            img.save(dst, 'WEBP', quality=82, method=6)
            total += dst.stat().st_size
            if suffix:
                entry['texB'] = f"light/{p['id']}{suffix}.webp"
        for key in ('period', 'buzz', 'every', 'dur', 'size', 'path', 'tint'):
            if key in p:
                entry[key] = p[key]
        passes.append(entry)
    spec[sc] = {'passes': passes, **({'hide': cfg['hide']} if 'hide' in cfg else {})}
dst = app / 'src/game/sceneLight.json'
dst.write_text(json.dumps(spec, indent=1) + '\n', 'utf8')
print(dst, f'{total / 1024:.0f} KB of light textures')
