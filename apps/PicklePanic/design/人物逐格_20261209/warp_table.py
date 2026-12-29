# -*- coding: utf-8 -*-
"""In-between warps for the cooks' hand-drawn big moves (2026-12-29), Static Shift's port (12-28) of Sumo Monkey's method
(approved 12-03). motion_life.py counted 10 jumps on a 25.8x win (book 28498): a drawing stood still for its hold and was
cut to the next one. For every two drawings that follow each other, a coarse displacement mesh (optical flow on the shipped
pictures); the game (src/game/castWarp.ts, src/components/CastDrawing.svelte) pushes the drawing on screen along it over its
last frames and starts the next one pulled back toward it: one drawing on screen at a time, never two blended, no new art.

The body, legs and apron are the rig's own pixels in every drawing (12-22, only arms and head are redrawn), so where two
neighbouring drawings are the same picture the mesh must not move: `hold_still` pins those cells.

Reads static/assets/pickle/castDrawn/<who>/*.webp and src/game/castDrawnData.ts, writes static/assets/pickle/castDrawn/warp.json.
Re-run after any drawing or hold changes; design/check_cast_warp.mjs (build gate) fails a stale table.
    /Applications/anaconda3/bin/python3 design/人物逐格_20261209/warp_table.py      (about a minute)
"""
import base64, hashlib, importlib.util, json, re, sys
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[2]
ART = APP / 'static/assets/pickle/castDrawn'
_s = importlib.util.spec_from_file_location('sumo_warp', APP.parent / 'SumoMonkey/design/sumo_frames/warp_table.py')
W = importlib.util.module_from_spec(_s); _s.loader.exec_module(W)          # grey, safe, push, grid size: read only
_t = importlib.util.spec_from_file_location('static_warp', APP.parent / 'StaticShift/design/人物逐格_20261209/warp_table.py')
S = importlib.util.module_from_spec(_t); _t.loader.exec_module(S)          # flows, mesh, left_over: read only
EDGE_S = 0.05                                                              # castWarp.ts WARP_EDGE (3 frames at 60 fps)


def data():
    t = (APP / 'src/game/castDrawnData.ts').read_text()
    j = t[t.index('= {', t.index('CAST_DRAWN_DATA')) + 2:].rstrip().rstrip(';')
    return json.loads(re.sub(r',(\s*[}\]])', r'\1', j))


def sheet_of(who, key):
    """ppCastDrawn_cook_bigwin_m_r_f2 -> bigwin; the rest drawing belongs to every sheet"""
    m = re.match(rf'ppCastDrawn_{who}_(bigwin|trigger|levelup)_', key)
    return m and m.group(1)


def hold_still(g, a, b, cw, ch):
    """no push where the two drawings are the same picture (the rig's own body pixels)"""
    same = (np.abs(a - b).max(-1) < 24).astype(np.float32)
    ry, rx = ch / (W.GY - 1) / 2, cw / (W.GX - 1) / 2
    for j, y in enumerate(np.linspace(0, ch - 1, W.GY)):
        for i, x in enumerate(np.linspace(0, cw - 1, W.GX)):
            block = same[int(max(0, y - ry)):int(y + ry) + 1, int(max(0, x - rx)):int(x + rx) + 1]
            ink = a[int(max(0, y - ry)):int(y + ry) + 1, int(max(0, x - rx)):int(x + rx) + 1, 3]
            if (ink > 128).mean() > .25 and block.mean() > .97: g[j, i] = 0
    return g


STRETCH = 1.6                                                              # hardest a mesh may pull a drawn part, see calm()


def pull(g, s, ink):
    """the largest local stretch of the drawn cells when the mesh is pushed `s` of the way"""
    h, w = ink.shape; dx, dy = (w - 1) / (W.GX - 1), (h - 1) / (W.GY - 1)
    ux, uy = np.diff(g * s, axis=1)[:-1] / dx, np.diff(g * s, axis=0)[:, :-1] / dy
    J = np.stack([np.stack([1 + ux[..., 0], uy[..., 0]], -1), np.stack([ux[..., 1], 1 + uy[..., 1]], -1)], -2)
    on = np.array([[(ink[int(j * dy):int((j + 1) * dy) + 1, int(i * dx):int((i + 1) * dx) + 1] > 128).mean() > .3
                    for i in range(W.GX - 1)] for j in range(W.GY - 1)])
    return float(np.linalg.svd(J, compute_uv=False)[..., 0][on].max())


def calm(g, s, ink):
    """12-29: past STRETCH a limb tears its shading out with it (pepper: a black lump under the elbow, a swollen forearm).
    Such a mesh goes less far; the swap keeps a little more of its step."""
    for k in np.arange(1, .15, -.05):
        if pull(g * k, s, ink) <= STRETCH: return g * k
    return g * 0


def share(ha, hb):
    ma, mb = min(EDGE_S, ha / 2), min(EDGE_S, hb / 2)
    return ma / (ma + mb), mb / (ma + mb)


def sheets_of():
    """(who, sheet) -> its drawings and every swap the game's tracks make"""
    out = {}
    for who, clips in data().items():
        for clip in clips.values():
            fr, holds = clip['frames'], clip['holds']
            sheet = next(filter(None, (sheet_of(who, f['key']) for f in fr)))
            e = out.setdefault((who, sheet), {'frames': {}, 'swaps': []})
            for f in fr: e['frames'][f['name']] = f
            for a, b, ha, hb in zip(fr, fr[1:], holds, holds[1:]):
                if a['name'] != b['name']: e['swaps'].append((a['name'], b['name'], ha, hb))
    return out


def one(job):
    (who, sheet), e = job; report = []
    files = {n: ART / who / ('rest.webp' if n == 'r' else f'{sheet}_{n}.webp') for n in e['frames']}
    im = {n: Image.open(p).convert('RGBA') for n, p in files.items()}
    box = {n: (e['frames'][n]['ax'] * im[n].width, e['frames'][n]['ay'] * im[n].height) for n in im}
    px, py = (int(max(b[k] for b in box.values())) + 20 for k in (0, 1))
    cw = int(max(px - box[n][0] + im[n].width for n in im)) + 20
    ch = int(max(py - box[n][1] + im[n].height for n in im)) + 20
    pic = {}
    for n in im:
        c = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); c.paste(im[n], (round(px - box[n][0]), round(py - box[n][1])))
        a = np.asarray(c).astype(np.float32); pic[n] = a
    grid, best, dropped = {}, {}, set()
    for a, b, ha, hb in e['swaps']:
        pair = frozenset((a, b)); sa, sb = share(ha, hb)
        if pair in best and (a, b) in grid: continue
        for f, r in zip(S.flows(pic[a], pic[b]), S.flows(pic[b], pic[a])):
            g = hold_still(S.mesh(f, cw, ch), pic[a], pic[b], cw, ch); back = hold_still(S.mesh(r, cw, ch), pic[b], pic[a], cw, ch)
            g, back = calm(g, sa, pic[a][..., 3]), calm(back, sb, pic[b][..., 3])
            left = S.left_over(W.push(pic[a], g, sa, cw, ch), W.push(pic[b], back, sb, cw, ch))
            if left < best.get(pair, 9): best[pair] = left; grid[a, b], grid[b, a] = g, back
        cut = S.left_over(pic[a], pic[b])
        if best[pair] > cut: dropped.add(tuple(sorted((a, b))))              # a plain cut is better
        report.append((who, sheet, f'{a}>{b}', cut, best[pair]))
    return who, sheet, report, {
        'art': {n: hashlib.sha256(files[n].read_bytes()).hexdigest()[:16] for n in files},
        'canvas': [cw, ch, px, py], 'grid': [W.GX, W.GY], 'unit': W.UNIT,
        'pairs': {f'{a}>{b}': base64.b64encode(np.round(g / W.UNIT).astype(np.int8).tobytes()).decode()
                  for (a, b), g in grid.items() if tuple(sorted((a, b))) not in dropped},
        'dropped': [f'{a}>{b}' for a, b in sorted(dropped)]}


def build():
    with Pool(2) as pool: done = pool.map(one, sheets_of().items(), 1)
    table = {}
    for who, sheet, report, entry in done:
        table.setdefault(who, {})[sheet] = entry
        for r in report: print('%-7s%-9s%-13s 直接換 %.3f  補格後 %.3f' % r)
    out = ART / 'warp.json'; out.write_text(json.dumps(table, separators=(',', ':')))
    print(out.relative_to(APP), round(out.stat().st_size / 1024), 'KB')


if __name__ == '__main__': build()
