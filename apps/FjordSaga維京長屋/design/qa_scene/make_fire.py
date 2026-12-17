"""Cel-animated fire for the backdrop (2026-11-25, user: 維京背景的火焰太假):

    python design/qa_scene/make_fire.py [appDir]

The longhouse's hearth, oil lamp and the deck torches were three still flame drawings warped and
cross-faded by the Blender tracks: a flame that sways like paper. Fire in this flat, outlined style is
animated as a flipbook of tongues that rise, split and break off. This draws one per flame group:

  field   a teardrop envelope (wide at the base, a point at the top) pushed sideways and broken up
          by fractal value noise that RISES through it; the noise lattice is periodic in x, y and time
          and the rise is exactly one y-period per loop, so the last frame runs into the first.
  shading four flat bands (deep red-orange → orange → yellow → cream core) in the drawing's OWN
          colours (quantised from <group>_a.png), and its dark outline around the outer band; islands
          of the field above the tip are embers breaking away.
  frames  20 per loop, played at 15 fps (cel fire is animated on twos), packed in a 5x4 sheet.

Writes static/assets/artBriefMotion/<scene>/fire/<group>.webp and src/game/fireFlipbook.json (where
each flame sits in scene px, which tracked meshes it replaces). SceneLife.svelte hides those meshes
and plays the sheet in their place.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

app = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
motion = app / 'static/assets/artBriefMotion'
FRAMES, COLS, FPS = 20, 5, 15
rng = np.random.default_rng(7)


def lattice(gx, gy, gt):
    return rng.random((gt, gy, gx)).astype(np.float32)


def vnoise(L, x, y, t):
    """periodic trilinear value noise: x, y, t in lattice units (any real), L shaped (gt, gy, gx)"""
    gt, gy, gx = L.shape
    xi, yi, ti = np.floor(x).astype(int), np.floor(y).astype(int), int(np.floor(t))
    fx, fy, ft = x - xi, y - yi, t - ti
    sx, sy, st = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), ft * ft * (3 - 2 * ft)
    out = 0
    for dt, wt in ((0, 1 - st), (1, st)):
        tt = (ti + dt) % gt
        a = L[tt, yi % gy, xi % gx] * (1 - sx) + L[tt, yi % gy, (xi + 1) % gx] * sx
        b = L[tt, (yi + 1) % gy, xi % gx] * (1 - sx) + L[tt, (yi + 1) % gy, (xi + 1) % gx] * sx
        out = out + wt * (a * (1 - sy) + b * sy)
    return out


def fbm(octaves, x, y, t):
    s, amp, norm = 0, 1.0, 0
    for k, L in enumerate(octaves):
        f = 2 ** k
        s = s + amp * vnoise(L, x * f, y * f, t)
        norm += amp
        amp *= 0.5
    return s / norm


def palette(img: Image.Image):
    a = np.asarray(img.convert('RGBA'))
    px = a[a[..., 3] > 200][:, :3]
    q = Image.fromarray(px.reshape(-1, 1, 3)).quantize(6, method=Image.Quantize.MEDIANCUT)
    cols = np.array(q.getpalette()[:18]).reshape(6, 3)
    counts = np.bincount(np.asarray(q).ravel(), minlength=6)
    cols = cols[counts > counts.sum() * 0.02]
    lum = cols @ np.array([0.299, 0.587, 0.114])
    cols = cols[np.argsort(lum)]
    outline = cols[0]
    fills = cols[1:]
    while len(fills) < 4:
        fills = np.vstack([fills, fills[-1]])
    if len(fills) > 4:
        fills = fills[[0, len(fills) // 3, 2 * len(fills) // 3, -1]]
    return outline, fills


def tongue(octaves, sway, u, v, rise, tt, off, lean, seed_scale):
    """one flame's field: u -1..1 across it, v 0 (its base) .. 1 (its tip); > 1 is above it"""
    n = fbm(octaves, (u + 1) * 3 * seed_scale + off * 5.3, (1 - v) * 3 * seed_scale + rise, tt + off)
    sw = vnoise(sway[0], np.full_like(u, 1.3 + off), 1 - v + rise * 4 / 6, tt) - 0.5
    vc = np.clip(v, 0, 1)
    uu = u - (0.55 * vc ** 1.3) * sw - lean * vc ** 2 - 0.3 * vc * (n - 0.5)
    # round at the bottom (it sits in the pit), widest low, a point on top
    base = np.sqrt(np.clip(v / 0.1, 0, 1))
    width = (0.5 * (1 - vc) ** 0.6 + 0.03) * (0.78 + 0.22 * base)
    env = np.exp(-(uu / width) ** 2) * np.clip(1 - v, 0, 1) ** 0.3 * (0.5 + 0.5 * base) * (v > -0.02)
    return env * (0.7 + 0.6 * n) - 0.42 * vc * (1 - n)


def render_group(W, H, outline, fills, lean, seed_scale, tongues=((0.0, 1.0, 1.0, 0.0),)):
    """frames of W x H (RGBA uint8) for one flame"""
    gt = FRAMES // 2
    octaves = [lattice(6 * 2 ** k, 6 * 2 ** k, gt) for k in range(3)]
    sway = [lattice(4, 4, gt)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / (W - 1)) * 2 - 1          # -1..1
    v = 1 - yy / (H - 1)                 # 0 bottom .. 1 top
    frames = []
    for f in range(FRAMES):
        tt = f / FRAMES * gt
        rise = f / FRAMES * 6.0          # one y-period of the base lattice per loop
        field = np.full(u.shape, -1.0, np.float32)
        # each tongue (centre, height, width, noise offset) is its own flame; the fire is their union
        for cu, hs, ws, off in tongues:
            field = np.maximum(field, tongue(octaves, sway, (u - cu) / ws, v / hs, rise, tt, off, lean, seed_scale))
        bands = [field > th for th in (0.2, 0.4, 0.6, 0.8)]
        img = np.zeros((H, W, 4), np.uint8)
        outer = Image.fromarray((bands[0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
        outer = np.asarray(outer) > 127
        ring = np.asarray(Image.fromarray((outer * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 127
        img[ring] = [*outline, 255]
        for k, b in enumerate(bands):
            m = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))) > 127
            if k == 0:
                m = outer
            img[m] = [*fills[k], 255]
        frames.append(Image.fromarray(img, 'RGBA'))
    return frames


scene_groups = {
    'mg': [('hearth_fire', ['hearth_fire_a', 'hearth_fire_b', 'hearth_fire_c'], 0.0),
           ('oil_lamp_flame', ['oil_lamp_flame_a', 'oil_lamp_flame_b', 'oil_lamp_flame_c'], 0.0)],
    'fg': [('torch_1_flame', ['torch_1_flame_a', 'torch_1_flame_b', 'torch_1_flame_c'], 0.12),
           ('torch_2_flame', ['torch_2_flame_b'], 0.12)],
}
spec = {}
for scene, groups in scene_groups.items():
    meta = json.loads((motion / scene / 'scene.json').read_text('utf8'))
    vals = np.fromfile(motion / scene / 'tracks.bin', dtype='<f4').reshape(meta['frames'], meta['stride'])
    by = {p['name']: p for p in meta['meshes']}
    out_dir = motion / scene / 'fire'
    out_dir.mkdir(exist_ok=True)
    spec[scene] = []
    for gname, meshes, lean in groups:
        meshes = [m for m in meshes if m in by]
        if not meshes:
            continue
        # the union of the drawings, in scene px (each mesh maps its whole texture onto its vertices)
        x0 = y0 = 1e9
        x1 = y1 = -1e9
        for m in meshes:
            p = by[m]
            v = vals[0, p['offset']:p['offset'] + p['count']].reshape(-1, 2)
            im = Image.open(motion / scene / p['image'])
            bb = im.getchannel('A').getbbox()
            mx0, my0 = v.min(0)
            mx1, my1 = v.max(0)
            sx, sy = (mx1 - mx0) / im.width, (my1 - my0) / im.height
            x0, y0 = min(x0, mx0 + bb[0] * sx), min(y0, my0 + bb[1] * sy)
            x1, y1 = max(x1, mx0 + bb[2] * sx), max(y1, my0 + bb[3] * sy)
        # a little more room above for tongues and embers
        h = y1 - y0
        y0 -= 0.25 * h
        y1 += 0.04 * h
        bw, bh = x1 - x0, y1 - y0
        k = max(1.0, 260 / max(bw, bh))   # draw the small ones bigger, the sheet is scaled down at runtime
        W, H = int(round(bw * k)) // 2 * 2, int(round(bh * k)) // 2 * 2
        outline, fills = palette(Image.open(motion / scene / by[meshes[0]]['image']))
        # the hearth is a fire of three tongues like its drawing; lamp and torches one flame each
        tongues = ((0.0, 0.95, 0.62, 0.0), (-0.42, 0.62, 0.48, 1.7), (0.4, 0.7, 0.48, 3.1)) if gname == 'hearth_fire' else ((0.0, 1.0, 1.0, 0.0),)
        frames = render_group(W, H, outline, fills, lean, 1.0, tongues)
        rows = (FRAMES + COLS - 1) // COLS
        sheet = Image.new('RGBA', (COLS * W, rows * H))
        for i, fr in enumerate(frames):
            sheet.paste(fr, ((i % COLS) * W, (i // COLS) * H))
        sheet.save(out_dir / f'{gname}.webp', 'WEBP', quality=88, method=6)
        spec[scene].append({'name': gname, 'replaces': meshes, 'atlas': f'fire/{gname}.webp', 'frames': FRAMES, 'cols': COLS,
                            'fps': FPS, 'cell': [W, H], 'box': [round(float(x0), 1), round(float(y0), 1), round(float(bw), 1), round(float(bh), 1)]})
        print(scene, gname, 'box', [round(float(x0)), round(float(y0)), round(float(bw)), round(float(bh))], 'cell', (W, H))
(app / 'src/game/fireFlipbook.json').write_text(json.dumps({'built': '2026-11-25', 'note': 'design/qa_scene/make_fire.py', 'scenes': spec}, indent=1), 'utf8')
