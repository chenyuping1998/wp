"""兩隻新囚犯：製作用骨架（整張畫布的圖）-> 遊戲用骨架＋一張圖集（2026-12-22）。

    /Applications/anaconda3/bin/python3 -I design/cast_v7/tools/export_game.py
    node design/cast_v7/tools/finalize_game.mjs [--install]      # 量範圍、驗證、裝進 static/assets/castLayers/v7/<who>/

做四件事：
1. 只留上線的動作（SHIP），圖也只留這些動作用得到的。
2. 每張圖裁到有墨的範圍，掛點座標跟著平移（裁掉的偏移要照掛圖角度轉）；拼成一張圖集 cast_atlas.{png,json}。
3. 技師大獎三段（舉起＋循環＋放下）接成一段 `win_big`：遊戲的反應一次只播一段。
4. 換圖動作補尾巴：遊戲在動作結束前 mix.out 秒開始淡出，淡出那一刻換上的圖會立刻掉回底圖，
   所以最後一次換圖一定要在「長度 - mix.out」之前（出拳 0.742 換回，原長 0.86 -> 補到 1.0）。
5. 待機有動、反應沒動的骨頭，在反應裡補一個「不動」的 key：遊戲裡待機一直在底下跑，沒補的話待機的擺動會漏進反應
   （拳手出拳時護臉手會甩開 241 px；單獨播動作看不到）。
"""
import copy
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

D = Path(__file__).resolve().parents[1]
MIX = {'in': 0.12, 'out': 0.25}      # same as the v6 cast
PAD = 2                              # transparent px round each picture in the atlas
WHO = {
    # drawn facing right; the game flips him to face the board
    'bruiser': {
        'ship': ['idle', 'punch', 'hit', 'celebrate', 'thump', 'enter'], 'chain': {},
        'cast': {'mirror': True, 'blinkSwap': {'slot': 'head', 'closed': 'head_blink'},
                 'reactions': {'win': 'punch', 'winBig': 'thump', 'trigger': 'celebrate', 'wild': 'hit', 'enter': 'enter'},
                 # the fist is out at 0.342 s; the point is just ahead of the knuckles, in the picture as the game shows it (mirrored)
                 'throw': {'clip': 'punch', 'at': 0.342, 'point': [-190, 362]}},
        'extra': {'head': {'head_blink': ('head', 'poses/head_blink.png')}},
    },
    'digger': {
        'ship': ['idle', 'idle_fidget', 'win_big', 'dig', 'peek', 'throw', 'enter'], 'chain': {'win_big': ['win_big', 'win_big_end']},
        'cast': {'variants': ['idle_fidget'], 'variantEvery': [3, 5],
                 'reactions': {'win': 'throw', 'winBig': 'win_big', 'trigger': 'dig', 'wild': 'peek', 'enter': 'enter'},
                 # the spoon leaves the open hand at .30 s and is back in it at 1.17 s (WinLines times its flight to that)
                 'throw': {'clip': 'throw', 'at': 0.3, 'point': [292, 478]}},
        'extra': {},
    },
}
CHANNELS = {'rotate': ('value',), 'translate': ('x', 'y'), 'scale': ('x', 'y'), 'shear': ('x', 'y'),
            'translatex': ('value',), 'translatey': ('value',), 'scalex': ('value',), 'scaley': ('value',)}


def duration(anim):
    keys = [k.get('time', 0) for g in ('bones', 'slots') for tl in anim.get(g, {}).values() for ks in tl.values() for k in ks]
    return max(keys + [e.get('time', 0) for e in anim.get('events', [])] + [0])


def shift(keys, dt):
    out = copy.deepcopy(keys)
    for k in out:
        k['time'] = round(k.get('time', 0) + dt, 6)
        if isinstance(k.get('curve'), list):
            k['curve'] = [round(v + dt, 6) if i % 2 == 0 else v for i, v in enumerate(k['curve'])]
    return out


def chain(anims, names):
    """clips played one after the other as one clip; each must start in the pose the one before ends in (finalize checks)."""
    out, t = {'bones': {}, 'slots': {}, 'events': []}, 0.0
    for name in names:
        a = anims[name]
        for bone in set(out['bones']) | set(a.get('bones', {})):
            mine, new = out['bones'].setdefault(bone, {}), a.get('bones', {}).get(bone, {})
            for tl in set(mine) | set(new):
                rest = {c: (1 if tl.startswith('scale') else 0) for c in CHANNELS[tl]}
                have = mine.setdefault(tl, [] if t == 0 else [{'time': 0, **rest}])
                add = shift(new[tl], t) if tl in new else [{'time': t, **rest}]
                if t and add[0]['time'] > t + 1e-6:
                    add = [{**add[0], 'time': t, 'curve': 'stepped'}, *add]
                while have and add[0]['time'] <= have[-1]['time'] + 1e-6:
                    have.pop()          # the shared joint key: the next clip's own first key takes over
                have.extend(add)
        for slot, tls in a.get('slots', {}).items():
            have = out['slots'].setdefault(slot, {}).setdefault('attachment', [])
            assert set(tls) == {'attachment'}, (name, slot, list(tls))
            for k in shift(tls['attachment'], t):
                have.append(k)
        out['events'] += shift(a.get('events', []), t)
        t = round(t + duration(a), 6)
    for tls in out['slots'].values():   # drop keys that change nothing
        ks = tls['attachment']
        tls['attachment'] = [k for i, k in enumerate(ks) if i == 0 or k.get('name') != ks[i - 1].get('name')]
    if not out['events']:
        del out['events']
    return out


def hull(ink):
    """corner points of the ink's convex outline (pixel edges), monotone chain over each row's first and last pixel"""
    rows = np.nonzero(ink.any(1))[0]
    first, last = ink[rows].argmax(1), ink.shape[1] - ink[rows][:, ::-1].argmax(1)
    pts = sorted({(int(x), int(y) + d) for xs in (first, last) for x, y in zip(xs, rows) for d in (0, 1)})
    out = []
    for seq in (pts, pts[::-1]):
        half = []
        for p in seq:
            while len(half) > 1 and (half[-1][0] - half[-2][0]) * (p[1] - half[-2][1]) <= (half[-1][1] - half[-2][1]) * (p[0] - half[-2][0]):
                half.pop()
            half.append(p)
        out += half[:-1]
    return out


def last_swap(anim):
    return max([k.get('time', 0) for tl in anim.get('slots', {}).values() for k in tl.get('attachment', [])] + [0])


def pack(sizes):
    """free-rectangle packing (best short side), several orders and sheet widths; the smallest sheet up to 2048 x 2048 wins"""
    box = {n: (w + 2 * PAD, h + 2 * PAD) for n, (w, h) in sizes.items()}
    area, best = sum(w * h for w, h in box.values()), None
    orders = [sorted(box, key=k) for k in (lambda n: (-box[n][1], -box[n][0], n), lambda n: (-box[n][0] * box[n][1], n),
                                           lambda n: (-max(box[n]), -min(box[n]), n), lambda n: (-box[n][0], -box[n][1], n))]
    for W in range(max(768, max(w for w, _ in box.values())), 2049, 32):
        for order in orders:
            free, place, H = [(0, 0, W, 2048)], {}, 0
            for n in order:
                w, h = box[n]
                fit = [(max(y + h, H), min(fw - w, fh - h), y, x) for x, y, fw, fh in free if fw >= w and fh >= h]
                if not fit:
                    break
                _, _, y, x = min(fit)
                place[n], H, rest = (x + PAD, y + PAD), max(H, y + h), []
                for fx, fy, fw, fh in free:
                    if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                        rest.append((fx, fy, fw, fh))
                        continue
                    rest += [r for r in ((fx, fy, x - fx, fh), (x + w, fy, fx + fw - x - w, fh), (fx, fy, fw, y - fy), (fx, y + h, fw, fy + fh - y - h))
                             if r[2] > 0 and r[3] > 0]
                rest = sorted(set(rest))
                free = [a for a in rest if not any(b != a and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] for b in rest)]
            if len(place) == len(box) and (best is None or W * H < best[0]):
                best = (W * H, W, H, place)
    assert best, f'pictures need {area} px, no layout fits one 2048 x 2048 sheet'
    return best[1:]


for who, cfg in WHO.items():
    src = D / who / 'spine'
    rig = json.load(open(src / f'{who}.json'))
    assert not any('drawOrder' in a for a in rig['animations'].values())
    anims = {}
    for name in cfg['ship']:
        a = chain(rig['animations'], cfg['chain'][name]) if name in cfg['chain'] else copy.deepcopy(rig['animations'][name])
        need, dur = last_swap(a) + MIX['out'] + 0.008, duration(a)
        if name != 'idle' and last_swap(a) > 0 and need > dur:
            tail = next(tl for tl in a['bones'].values() for tl in [tl.get('rotate')] if tl)
            hold = {k: v for k, v in max(tail, key=lambda k: k.get('time', 0)).items() if k != 'curve'}
            tail.append({**hold, 'time': round(math.ceil(need * 100) / 100, 3)})
            print(f'{who} {name}: {dur} -> {duration(a)} s')
        anims[name] = a
    for name, a in anims.items():
        for bone, tls in anims['idle']['bones'].items() if name != 'idle' else ():
            for tl in tls:
                a['bones'].setdefault(bone, {}).setdefault(tl, [{'time': 0, **{c: (1 if tl.startswith('scale') else 0) for c in CHANNELS[tl]}}])
    used = {s['attachment'] for s in rig['slots'] if s.get('attachment')}
    used |= {k['name'] for a in anims.values() for tl in a.get('slots', {}).values() for k in tl.get('attachment', []) if k.get('name')}
    skin = next(s for s in rig['skins'] if s['name'] == 'default')['attachments']
    for slot, extras in cfg['extra'].items():
        for name, (like, _) in extras.items():
            skin[slot][name] = {k: v for k, v in skin[slot][like].items() if k != 'path'}
            used.add(name)
    crops, hulls, boxes = {}, {}, {}
    for slot in list(skin):
        for name in list(skin[slot]):
            if name not in used:
                del skin[slot][name]
                continue
            at = skin[slot][name]
            f = D / who / cfg['extra'][slot][name][1] if name in cfg['extra'].get(slot, {}) else src / 'images' / f"{at.pop('path', name)}.png"
            im = np.array(Image.open(f).convert('RGBA'))
            W, H = at['width'], at['height']
            assert im.shape[:2] == (H, W) and at.get('scaleX', 1) == at.get('scaleY', 1) == 1, (who, name)
            ys, xs = np.nonzero(im[..., 3])
            x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
            assert name not in crops, f'{who}: two drawings called {name}'
            crop = im[y0:y1, x0:x1].copy()
            crop[crop[..., 3] == 0] = 0
            crops[name], boxes[name] = crop, {'x': x0, 'y': y0}
            dx, dy = (x0 + x1) / 2 - W / 2, H / 2 - (y0 + y1) / 2          # y up
            r = math.radians(at.get('rotation', 0))
            at.update(x=round(at.get('x', 0) + dx * math.cos(r) - dy * math.sin(r), 4),
                      y=round(at.get('y', 0) + dx * math.sin(r) + dy * math.cos(r), 4), width=x1 - x0, height=y1 - y0)
            hulls[name] = [[round(x / crop.shape[1], 5), round(y / crop.shape[0], 5)] for x, y in hull(crop[..., 3] > 24)]
        if not skin[slot]:
            del skin[slot]
    dead = {s['name'] for s in rig['slots'] if s['name'] not in skin}
    rig['slots'] = [s for s in rig['slots'] if s['name'] not in dead]
    for a in anims.values():
        for s in dead & set(a.get('slots', {})):
            del a['slots'][s]
    rig['animations'] = anims
    fired = {e['name'] for a in anims.values() for e in a.get('events', [])}
    rig['events'] = {k: v for k, v in rig.get('events', {}).items() if k in fired}
    sk = rig['skeleton']
    sk.pop('images', None)
    rig['cast'] = {'origin': [-sk['x'], sk['height'] + sk['y']], 'idle': 'idle', 'layering': 'overlay', 'mix': MIX,
                   'speed': {}, **cfg['cast']}
    if any((D / who / 'poses').glob('*.standin')):
        rig['cast']['standIn'] = True          # pose guides in place of drawings still to come: finalize refuses to install
    W, H, place = pack({n: (c.shape[1], c.shape[0]) for n, c in crops.items()})
    sheet = np.zeros((H, W, 4), np.uint8)
    frames = {}
    for n in sorted(place):
        (x, y), c = place[n], crops[n]
        h, w = c.shape[:2]
        assert not sheet[y - PAD:y + h + PAD, x - PAD:x + w + PAD].any(), (who, n)
        sheet[y:y + h, x:x + w] = c
        frames[n] = {'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                     'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    out = D / 'out' / who
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(out / 'cast_atlas.png', optimize=True)
    json.dump({'frames': frames, 'meta': {'app': 'export_game.py', 'image': 'cast_atlas.png', 'size': {'w': W, 'h': H}, 'scale': '1'}},
              open(out / 'cast_atlas.json', 'w'), indent=1)
    json.dump(rig, open(out / 'rig.json', 'w'))
    json.dump(hulls, open(out / 'hulls.json', 'w'))
    json.dump(boxes, open(out / 'crops.json', 'w'))
    print(who, 'sheet', (W, H), f'{W * H * 4 / 2**20:.1f} MB', len(frames), 'pictures', 'png', (out / 'cast_atlas.png').stat().st_size,
          {n: duration(a) for n, a in anims.items()}, 'unused slots', sorted(dead))
