#!/usr/bin/env python3
"""Hairpin Heat: a figure whose EVERY move is one Spine 4.3 rig (region pieces + weighted meshes) -> game assets.
12-26 (Stone: 重做成完整 Spine, 保留還原空間). The v25 set (static/assets/cast43 + sprites/hairpinHeat/castbig) stays as it is;
game/castRig43.ts CAST_SPINE says per figure which set the game loads.

  /Applications/anaconda3/bin/python3 design/build_cast_spine.py

Input  new-games/hairpin-heat/art/2026-12-26-spine-cast/<who>/{rig/<who>.json, kit_out/images, layers}
Output static/assets/castSpine/{index.json, <who>/{cast.json, cast_atlas.json, cast_atlas.webp}}
cast.json castPack carries what the placement needs, so the game never re-measures it:
  place / restTop   the v25 rig's own numbers (static/assets/cast43/<who>/cast.json): same size, same spot as v25
  clips             every clip's ink reach in skeleton units (toward the board / away / top), 60 fps, from the opaque pixels
Checks: every crop corner within 0.01 px of the full-canvas rig; atlas pixels = layer pixels; no opaque pixel outside a crop;
no mesh texture coordinate outside its crop.
"""
import hashlib, json, math, os, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.dirname(HERE); ROOT = os.path.abspath(APP + '/../../..')
ART = ROOT + '/new-games/hairpin-heat/art/2026-12-26-spine-cast'; OUT = APP + '/static/assets/castSpine'; V25 = APP + '/static/assets/cast43'
CAST = {'driver': 'hh43mg_', 'rival': 'hh43fg_'}
PAD, GAP, ATLAS_W, BOARD = 2, 2, 2048, -1        # BOARD: rig x direction toward the board (castRig43.boardDir)


def pack(sizes, width):
    """shelves, tallest first, each piece on the first shelf with room"""
    shelves, pos, y = [], {}, 0
    for n in sorted(sizes, key=lambda n: (-sizes[n][1], -sizes[n][0], n)):
        w, h = sizes[n]
        for s in shelves:
            if s[1] + w <= width: break
        else:
            s = [y, 0]; shelves.append(s); y += h + GAP
        pos[n] = (s[1], s[0]); s[1] += w + GAP
    return pos, y - GAP


def poses(rig, clips, fps):
    """clip by clip: the rig posed by the game's own Spine core (four node processes at a time)"""
    clips = list(clips); run = {}
    for i, c in enumerate(clips):
        for q in clips[i:i + 4]:
            if q not in run: t = tempfile.mktemp(); run[q] = (t, subprocess.Popen(['node', f'{ART}/driver/tools/eval_rig.mjs', rig, t, '!' + q, str(fps)], stdout=subprocess.DEVNULL))
        t, p = run[c]
        if p.wait(): sys.exit(f'{c}: eval_rig failed')
        d = json.load(open(t)); os.remove(t); yield c, d


def reach(P): return (max(-P[:, 0] if BOARD < 0 else P[:, 0]), max(P[:, 0] if BOARD < 0 else -P[:, 0]), max(P[:, 1]))


def build(who, prefix):
    src = f'{ART}/{who}'; rig = json.load(open(f'{src}/rig/{who}.json')); skin = rig['skins'][0]['attachments']; full = json.loads(json.dumps(rig)); ims, box = {}, {}
    if len(rig['skins']) != 1 or not rig['skeleton']['spine'].startswith('4.3.'): sys.exit('needs one skin, Spine 4.3')
    for atts in skin.values():
        for n, a in atts.items():
            p = next(q for q in (f'{src}/kit_out/images/{n}.png', f'{src}/layers/{n}.png') if os.path.exists(q)); im = np.array(Image.open(p).convert('RGBA')); H, W = im.shape[:2]
            if (W, H) != (a['width'], a['height']): sys.exit(f'{n}: image size')
            im[im[..., 3] == 0] = 0; ys, xs = np.nonzero(im[..., 3]); b = [xs.min() - PAD, ys.min() - PAD, xs.max() + 1 + PAD, ys.max() + 1 + PAD]
            if a.get('type') == 'mesh':
                u = np.array(a['uvs']).reshape(-1, 2) * (W, H); b = [min(b[0], math.floor(u[:, 0].min())), min(b[1], math.floor(u[:, 1].min())), max(b[2], math.ceil(u[:, 0].max())), max(b[3], math.ceil(u[:, 1].max()))]
            b = [int(max(0, b[0])), int(max(0, b[1])), int(min(W, b[2])), int(min(H, b[3]))]; ims[n], box[n] = im, b
            o = im[..., 3].copy(); o[b[1]:b[3], b[0]:b[2]] = 0
            if o.any(): sys.exit(f'{n}: pixels outside the crop')
    size = {n: (b[2] - b[0], b[3] - b[1]) for n, b in box.items()}; pos, ah = pack(size, ATLAS_W); ah = (ah + 3) // 4 * 4; atlas = np.zeros((ah, ATLAS_W, 4), np.uint8); frames = {}
    for n, b in box.items():
        x, y = pos[n]; w, h = size[n]; atlas[y:y + h, x:x + w] = ims[n][b[1]:b[3], b[0]:b[2]]
        frames[prefix + n] = {'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    worst = 0
    for s, atts in skin.items():
        for n, a in atts.items():
            b, (w, h), (W, H) = box[n], size[n], (a['width'], a['height'])
            if a.get('type') == 'mesh':
                u = (np.array(a['uvs']).reshape(-1, 2) * (W, H) - b[:2]) / (w, h)
                if u.min() < 0 or u.max() > 1: sys.exit(f'{n}: texture coordinate outside the crop')
                a['uvs'] = [round(float(v), 6) for v in u.ravel()]
            else:
                f = full['skins'][0]['attachments'][s][n]; t = math.radians(a.get('rotation', 0)); dx, dy = b[0] + w / 2 - W / 2, H / 2 - (b[1] + h / 2)
                a['x'], a['y'] = round(a.get('x', 0) + dx * math.cos(t) - dy * math.sin(t), 4), round(a.get('y', 0) + dx * math.sin(t) + dy * math.cos(t), 4)
                R = lambda q, u, v: (q.get('x', 0) + u * math.cos(t) - v * math.sin(t), q.get('y', 0) + u * math.sin(t) + v * math.cos(t))
                for px, py in ((b[0], b[1]), (b[2], b[3])): worst = max(worst, math.dist(R(f, px - W / 2, H / 2 - py), R(a, px - b[0] - w / 2, h / 2 - (py - b[1]))))
            a['width'], a['height'] = w, h
    if worst > .01: sys.exit(f'crop drift {worst}')
    # ink reach of every clip: the outline of each drawing's opaque pixels carried through its quad / mesh
    hull = {n: cv2.convexHull(np.argwhere(im[..., 3] > 100)[:, ::-1].astype(np.float32)).reshape(-1, 2) for n, im in ims.items()}; clips = {}
    for c, d in poses(f'{src}/rig/{who}.json', rig['animations'], 60):
        r = []
        for fr in d['frames']:
            pts = []
            for n, v, _ in fr['slots']:
                v = np.array(v).reshape(-1, 2)
                if len(v) == 4:
                    H, W = ims[n].shape[:2]; q = hull[n] / (W, H); v = v[1] + q[:, :1] * (v[2] - v[1]) + q[:, 1:] * (v[0] - v[1])       # corners: 0 = (0,1), 1 = (0,0), 2 = (1,0)
                pts.append(v)
            r.append(reach(np.concatenate(pts)))
        clips[c] = dict(zip(('toward', 'away', 'top'), (round(float(x), 1) for x in np.max(r, 0))))
    # v25's own placement numbers (what castRig43.measureClip gives for its rig: quads, 30 fps, `enter` not counted sideways)
    old = f'{V25}/{who}/cast.json'; R = {c: np.array([reach(np.concatenate([np.array(s[1]).reshape(-1, 2) for s in f['slots']])) for f in d['frames']]) for c, d in poses(old, json.load(open(old))['animations'], 30)}
    side = np.max([v.max(0) for c, v in R.items() if c != 'enter'], 0); place = {'height': float(R['idle'][:, 2].max()), 'toward': float(side[0]), 'away': float(side[1]), 'top': float(max(v[:, 2].max() for v in R.values()))}
    rig['skeleton']['images'] = ''; h = hashlib.sha1(); [h.update(ims[n].tobytes()) for n in sorted(ims)]; h.update(json.dumps(full, sort_keys=True).encode())
    rig['castPack'] = {'prefix': prefix, 'source': f'2026-12-26-spine-cast/{who}', 'sha1': h.hexdigest(), 'place': {k: round(v, 2) for k, v in place.items()}, 'restTop': round(float(R['idle'][0, 2]), 2), 'clips': clips}
    o = f'{OUT}/{who}'; os.makedirs(o, exist_ok=True); Image.fromarray(atlas).save(o + '/cast_atlas.webp', lossless=True, quality=100, method=6, exact=False)
    if np.any((np.array(Image.open(o + '/cast_atlas.webp').convert('RGBA')) != atlas) & (atlas[..., 3:] > 0)): sys.exit('atlas pixels changed')
    json.dump({'frames': frames, 'meta': {'app': 'build_cast_spine.py', 'image': 'cast_atlas.webp', 'format': 'RGBA8888', 'size': {'w': ATLAS_W, 'h': ah}, 'scale': '1'}}, open(o + '/cast_atlas.json', 'w')); json.dump(rig, open(o + '/cast.json', 'w'), separators=(',', ':'))
    print(f"{who}: {len(ims)} drawings, atlas {ATLAS_W}x{ah} ({sum(w * h for w, h in size.values()) / ATLAS_W / ah:.0%}), {os.path.getsize(o + '/cast_atlas.webp') // 1024} KB + rig {os.path.getsize(o + '/cast.json') // 1024} KB, drift {worst:.4f}"); print('v25 place', rig['castPack']['place'], 'rest', rig['castPack']['restTop'])
    for c, v in clips.items(): print(f"  {c:12s} toward {v['toward']:6.1f}  away {v['away']:6.1f}  top {v['top']:7.1f}")
    return {'rig': f'{who}/cast.json', 'atlas': f'{who}/cast_atlas.json', 'prefix': prefix, 'sha1': rig['castPack']['sha1']}


figures = {w: build(w, p) for w, p in CAST.items()}; json.dump({'figures': figures}, open(OUT + '/index.json', 'w'), indent=1)
