#!/usr/bin/env python3
"""Ahoy Sweetheart: a figure whose EVERY move is one Spine 4.3 rig (region pieces + weighted meshes) -> game assets.
12-29 (Stone: 「幫我把甜心那款也改成 spine … 要很順很專業」). The v23 set (static/assets/castSpine43 + castDrawn) stays as it is;
src/game/castSet.ts says per figure which set the game loads.

  /Applications/anaconda3/bin/python3 design/build_cast_spine.py            pack and measure
  /Applications/anaconda3/bin/python3 design/build_cast_spine.py --check    fail when the shipped files are stale (build gate, only where the art folder is)

Input  new-games/yacht-party/art/2026-12-28-spine-cast/<who>/{rig/<who>.json, rig/limbs.json, work/release.json, kit_in/layers, layers}
Output static/assets/castSpine/<who>/{cast.json, cast_atlas.json, cast_atlas.webp}, src/game/castSpineMeasure.ts (the numbers the stage places them by,
       the same fields as castMeasure.ts; every frame of every clip at 60 fps, from the opaque pixels)
Checks: atlas pixels = layer pixels; no opaque pixel outside a crop; every crop corner within 0.01 px of the full-canvas rig; no texture coordinate outside its crop.
"""
import hashlib, json, math, os, re, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.dirname(HERE); ROOT = os.path.abspath(APP + '/../../..')
ART = ROOT + '/new-games/yacht-party/art/2026-12-28-spine-cast'; OUT = APP + '/static/assets/castSpine'; TS = APP + '/src/game/castSpineMeasure.ts'
# flip: drawn facing the viewer's right, mirrored in the game (skeleton scaleX -1), measured mirrored
CAST = {'basegame': ('host', 'ypshost_', False), 'freegame': ('captain', 'ypscaptain_', True)}
PAD, GAP, ATLAS_W = 2, 2, 2048
PROPS = {'card', 'cork'}          # the thing that is thrown: not part of the figure's own reach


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


def poses(tool, rig, clips):
    """clip by clip: the rig posed by the game's own Spine core (four node processes at a time)"""
    clips = list(clips); run = {}
    for i, c in enumerate(clips):
        for q in clips[i:i + 4]:
            if q not in run: t = tempfile.mktemp(); run[q] = (t, subprocess.Popen(['node', tool, rig, t, '!' + q, '60', 'end'], stdout=subprocess.DEVNULL))
        t, p = run[c]
        if p.wait(): sys.exit(f'{c}: eval_rig failed')
        d = json.load(open(t)); os.remove(t); yield c, d


def quad(a):
    """a drawing on one stiff rectangle (a region, or the captain's sleeves: a mesh of four corners in the same order): its top-left corner and size in the picture, 0..1; else None"""
    if a.get('type') != 'mesh': return np.zeros(2), np.ones(2)
    u = np.array(a['uvs']).reshape(-1, 2); return (u[1], u[3] - u[1]) if len(u) == 4 and u[0, 0] == u[1, 0] and u[1, 1] == u[2, 1] and u[3, 0] == u[2, 0] and u[3, 1] == u[0, 1] else (None, None)


def samples(im, a):
    """where a drawing's paint is, on its own triangles: (triangle, weights) of opaque points along each triangle, so the reach is the ink's and not the mesh's"""
    H, W = im.shape[:2]; o = im[..., 3] > 100
    t, k = quad(a)
    if t is not None: return (cv2.approxPolyDP(cv2.convexHull(np.argwhere(o)[:, ::-1].astype(np.float32)), .6, True).reshape(-1, 2) / (W, H) - t) / k
    u = np.array(a['uvs']).reshape(-1, 2) * (W, H); T = np.array(a['triangles']).reshape(-1, 3); g = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6; P = np.einsum('gk,tkd->tgd', g, u[T]); x = P.round().astype(int); on = o[x[..., 1].clip(0, H - 1), x[..., 0].clip(0, W - 1)]
    t, q = np.nonzero(on); return T[t], g[q]


def outline(p, gap=5.):
    """points all along a closed outline, at most `gap` apart"""
    q = np.roll(p, -1, 0); return np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / gap) + 1))[:, None] for a, b in zip(p, q)])


def profile(P, step=16, pad=4):
    """the ink's reach at each height over every frame (bands of `step` above the origin): for the portrait BONUS, where she stands beside the logo (stageLayout.ts bonusStage)"""
    n = int(max(p[:, 1].max() for p in P) // step) + 1; lo, hi = np.full(n, np.inf), np.full(n, -np.inf)
    for p in P:
        k = (p[:, 1] // step).astype(int); ok = k >= 0; np.minimum.at(lo, k[ok], p[ok, 0]); np.maximum.at(hi, k[ok], p[ok, 0])
    r = lambda v: [None if not np.isfinite(x) else int(math.floor(x)) if v is lo else int(math.ceil(x)) for x in v]; return dict(step=step, pad=pad, left=r(lo), right=r(hi))


def build(who, prefix, flip):
    src = f'{ART}/{who}'; rf = f'{src}/rig/{who}.json'; rig = json.load(open(rf)); skin = rig['skins'][0]['attachments']; full = json.loads(json.dumps(rig)); ims, box = {}, {}
    if len(rig['skins']) != 1 or not rig['skeleton']['spine'].startswith('4.3.'): sys.exit('needs one skin, Spine 4.3')
    for atts in skin.values():
        for n, a in atts.items():
            p = next(q for q in (f'{src}/kit_in/layers/{n}.png', f'{src}/layers/{n}.png') if os.path.exists(q)); im = np.array(Image.open(p).convert('RGBA')); H, W = im.shape[:2]
            if abs(a['width'] / W - a['height'] / H) > .01 or (a.get('type') == 'mesh' and (W, H) != (a['width'], a['height'])): sys.exit(f'{n}: image size')      # (a region may be drawn smaller than its painting: the card)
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
            b, (w, h), (H, W) = box[n], size[n], ims[n].shape[:2]; k = a['width'] / W
            if a.get('type') == 'mesh':
                u = (np.array(a['uvs']).reshape(-1, 2) * (W, H) - b[:2]) / (w, h)
                if u.min() < 0 or u.max() > 1: sys.exit(f'{n}: texture coordinate outside the crop')
                a['uvs'] = [round(float(v), 6) for v in u.ravel()]
            else:
                f = full['skins'][0]['attachments'][s][n]; t = math.radians(a.get('rotation', 0)); dx, dy = k * (b[0] + w / 2 - W / 2), k * (H / 2 - (b[1] + h / 2))
                a['x'], a['y'] = round(a.get('x', 0) + dx * math.cos(t) - dy * math.sin(t), 4), round(a.get('y', 0) + dx * math.sin(t) + dy * math.cos(t), 4)
                R = lambda q, u, v: (q.get('x', 0) + u * math.cos(t) - v * math.sin(t), q.get('y', 0) + u * math.sin(t) + v * math.cos(t))
                for px, py in ((b[0], b[1]), (b[2], b[3])): worst = max(worst, math.dist(R(f, k * (px - W / 2), k * (H / 2 - py)), R(a, k * (px - b[0] - w / 2), k * (h / 2 - (py - b[1])))))
            a['width'], a['height'] = (w, h) if k == 1 else (round(w * k, 3), round(h * k, 3))
    if worst > .01: sys.exit(f'crop drift {worst}')
    # ---- the reach of every clip, from the ink (skeleton units, x right as the game shows it, y up)
    S = {n: samples(ims[n], a) for atts in full['skins'][0]['attachments'].values() for n, a in atts.items()}; Q = {n: quad(a) for atts in full['skins'][0]['attachments'].values() for n, a in atts.items()}; m = -1 if flip else 1; r1 = lambda v: round(float(v), 1); clips = {}; every = []; raise_ = [-1e9, -1e9]; head = (-1e9, -1e9); point = 0
    for c, d in poses(f'{src}/tools/eval_rig.mjs', rf, rig['animations']):
        R = []; lefts = []; mesh = []
        for i, fr in enumerate(d['frames']):
            pts = []
            for n, v, slot in fr['slots']:
                if slot in PROPS: continue
                v = np.array(v).reshape(-1, 2) * (m, 1); q = S[n]; p = v[1] + q[:, :1] * (v[2] - v[1]) + q[:, 1:] * (v[0] - v[1]) if len(v) == 4 else np.einsum('pk,pkd->pd', q[1], v[q[0]]); pts.append(p); mesh.append(v[:, 0].min() if len(v) > 4 else p[:, 0].min()); every.append(outline(p) if len(v) == 4 else p) if flip else None
                if c == 'idle' and i == 0 and slot in ('head', 'hat_back', 'hat_front'): head = (max(head[0], r1(-p[:, 0].min())), max(head[1], r1(p[:, 0].max())))
                if not flip and c.startswith('win_big') and slot == 'hand_r': raise_ = [max(raise_[0], -p[:, 0].min()), max(raise_[1], p[:, 0].max())]
            q = np.concatenate(pts)
            if flip and c.startswith('win_big') and (q[:, 1] > 1420).any(): h_ = q[q[:, 1] > 1420]; raise_ = [max(raise_[0], -h_[:, 0].min()), max(raise_[1], h_[:, 0].max())]      # the captain: all that rises over where her cap sits
            R.append((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()))
        R = np.array(R); lo = min(mesh) if c == 'gaze' else R[:, 0].min(); a = rig['animations'][c]; ev = [{'name': e['name'], 'at': round(e.get('time', 0), 4)} for e in a.get('events', [])]
        clips[c] = dict(duration=round((len(d['frames']) - 1) / 60, 4), events=ev, minX=r1(lo), maxX=r1(R[:, 1].max()), minY=r1(R[:, 2].min()), maxY=r1(R[:, 3].max()))
        if c == 'gaze': far = R[:, 0] < .7 * R[:, 0].min(); point = r1(R[far, 1].max())      # his far side while the arm is out (that is when he has stepped back)
    B = [v for c, v in clips.items() if c != 'gaze']; idle = clips['idle']; A = list(clips.values()); rel = json.load(open(f'{src}/work/release.json'))
    old = lambda k: float(re.findall(r'"%s": (-?[\d.]+)' % k, open(APP + '/src/game/castMeasure.ts').read())[0 if who == 'host' else 1]); sole, height = old('sole'), old('height')      # the v23 set's own: the same size on the same spot
    M = dict(name=who, sole=sole, height=height, jump=r1(max(b['maxY'] for b in A) - sole), bodyLeft=r1(max(-b['minX'] for b in B)), bodyRight=r1(max(b['maxX'] for b in B)), reachLeft=r1(max(-b['minX'] for b in A)), reachRight=r1(max(b['maxX'] for b in A)), pointRight=point,
             low=r1(min(b['minY'] for b in A)), headLeft=head[0], headRight=head[1], raiseLeft=r1(raise_[0]), raiseRight=r1(raise_[1]), fuse=None, inkProfile=profile(every) if flip else None, release=dict(at=rel['at'], turn=rel['turn'], size=rel['size'], x=r1(m * rel['x']), y=r1(rel['y'])), clips=clips)
    # ---- write
    limbs = json.load(open(f'{src}/rig/limbs.json')); rig['skeleton']['images'] = ''; h = hashlib.sha256(); [h.update(n.encode() + ims[n].tobytes()) for n in sorted(ims)]; h.update(json.dumps(full, sort_keys=True).encode()); h.update(json.dumps(limbs, sort_keys=True).encode())
    rig['yachtParty'] = {'who': who, 'prefix': prefix, 'flip': flip, 'source': f'2026-12-28-spine-cast/{who}', 'sourceSha256_16': h.hexdigest()[:16], 'poses': limbs, 'ink': {n: [round(float(x), 4) for x in (((Q[n][0] + S[n] * Q[n][1]) * ims[n].shape[1::-1] - box[n][:2]) / size[n]).ravel()] for n in S if not isinstance(S[n], tuple)}}      # ink: a region's painted outline in its crop, for the clamp at the housing (castSpine43.ts inkLeft)
    return M, rig, frames, atlas, sum(w * h for w, h in size.values()) / ATLAS_W / ah, worst


if __name__ == '__main__':
    check = '--check' in sys.argv; measures = {}; bad = []
    from concurrent.futures import ProcessPoolExecutor
    pool = ProcessPoolExecutor(2); built = {scene: pool.submit(build, *c) for scene, c in CAST.items() if os.path.exists(f'{ART}/{c[0]}/rig/{c[0]}.json')}      # the two figures side by side
    for scene, (who, prefix, flip) in CAST.items():
        if not os.path.exists(f'{ART}/{who}/rig/{who}.json'):
            if check and os.path.isdir(f'{OUT}/{who}'): print(f'{who}: art folder not here, not checked'); sys.exit(0)
            continue
        M, rig, frames, atlas, used, worst = built[scene].result(); measures[scene] = M; o = f'{OUT}/{who}'; files = {'cast.json': json.dumps(rig, separators=(',', ':')), 'cast_atlas.json': json.dumps({'frames': frames, 'meta': {'app': 'build_cast_spine.py', 'image': 'cast_atlas.webp', 'format': 'RGBA8888', 'size': {'w': ATLAS_W, 'h': atlas.shape[0]}, 'scale': '1'}})}
        if check:
            for f, t in files.items():
                if not os.path.exists(f'{o}/{f}') or open(f'{o}/{f}').read() != t: bad.append(f'{who}/{f}')
            if not os.path.exists(o + '/cast_atlas.webp') or np.any((np.array(Image.open(o + '/cast_atlas.webp').convert('RGBA')) != atlas) & (atlas[..., 3:] > 0)): bad.append(f'{who}/cast_atlas.webp')
            continue
        os.makedirs(o, exist_ok=True); [open(f'{o}/{f}', 'w').write(t) for f, t in files.items()]; Image.fromarray(atlas).save(o + '/cast_atlas.webp', lossless=True, quality=100, method=4, exact=False)
        if np.any((np.array(Image.open(o + '/cast_atlas.webp').convert('RGBA')) != atlas) & (atlas[..., 3:] > 0)): sys.exit('atlas pixels changed')
        print(f"{who}: {len(frames)} drawings, atlas {ATLAS_W}x{atlas.shape[0]} ({used:.0%}), {os.path.getsize(o + '/cast_atlas.webp') // 1024} KB + rig {os.path.getsize(o + '/cast.json') // 1024} KB, drift {worst:.4f} px"); print('  ' + ' '.join(f'{k} {v}' for k, v in M.items() if isinstance(v, float)), M['release'])
    text = '// GENERATED by design/build_cast_spine.py from new-games/yacht-party/art/2026-12-28-spine-cast - do not edit.\n// The Spine cast\'s reach in skeleton units (x right as shown, y UP, origin between the feet), every frame of every clip at 60 fps, from the ink.\nexport const CAST_SPINE_MEASURE = ' + json.dumps(measures, indent='\t') + ' as const;\n'
    if check:
        if not os.path.exists(TS) or open(TS).read() != text: bad.append('src/game/castSpineMeasure.ts')
        print('STALE: ' + ', '.join(bad) + ' - run design/build_cast_spine.py' if bad else 'OK: the Spine cast is current'); sys.exit(bool(bad))
    open(TS, 'w').write(text)
    # claude-review:after-render (house-rules B18b). The mesh rigs are reviewed from films: until both figures have one bound
    # (qc-hub/claude-review/pipeline.py bind-media) this ends in "stays unaccepted", with the packed files already saved.
    import runpy
    runpy.run_path('/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py')['after_render'](__file__)
