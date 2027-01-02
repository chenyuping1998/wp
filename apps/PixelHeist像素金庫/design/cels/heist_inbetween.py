"""中間格、待機、眨眼收圖（12-26）→ cut/seq/<代號>/f01.png…（整段動作，關鍵格也在裡面）＋ report.json

    python design/cels/heist_inbetween.py [代號 …]      # 不給就全部；四個程序平行

每張 -a.png 的做法：
  1. 對位：拿圖上的關鍵格去對 cut/keys 的關鍵格，找出縮放和偏移（生圖會整張縮放、偏一兩點）
  2. 鎖色：只准用兩張關鍵格裡有的色，邊緣殘留的綠不投票
  3. 貼回：兩張關鍵格相同、周圍也幾乎相同的點，用關鍵格的點，沒動的地方才不會閃
  4. 檢查：太像其中一張、超出兩張之間、對位分數低、碰到畫布邊 → 印出來人工看
"""
import json
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import build_heist_inputs as bi
import heist_common as hc
import heist_seq_fix as fix
import heist_parts as hp
import heist_people_fix as pf

INB, KEYS, SEQ = bi.INB, bi.KEYS, hc.CUT / 'seq'
GREEN = [hc.NAMES.index(n) for n in hc.GREENS]
INK = hc.NAMES.index('ink0')
OFFS = sorted(((q, p) for q in range(-6, 7) for p in range(-6, 7)), key=lambda v: (v[0] ** 2 + v[1] ** 2, v))


def load(p):
    return pf.index(np.array(Image.open(p).convert('RGBA')))


def remap(allowed):
    """色號 → 允許的最近色；不在名單上的綠 → 99（有東西，但不投票）"""
    al = np.array(sorted(allowed))
    d = ((hc.PAL_LAB[:, None] - hc.PAL_LAB[al][None]) ** 2).sum(-1)
    t = np.append(al[d.argmin(1)], -1)
    for g in GREEN:
        if g not in allowed:
            t[g] = 99
    return t


def point(n, y0, x0, ky, kx, h, w):
    y = np.clip((y0 + (np.arange(h) + .5) * ky).astype(int), 0, n.shape[0] - 1)
    x = np.clip((x0 + (np.arange(w) + .5) * kx).astype(int), 0, n.shape[1] - 1)
    return n[np.ix_(y, x)]


def shifted(f, dy, dx):
    out = np.full_like(f, -1)
    h, w = f.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = f[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def register(n, key, y0, x0, ky, kx):
    best = fine(n, key, y0, x0, ky, kx)
    if best[0] < .9:  # 生圖把整格平移了：先用整點粗找，再細找
        h, w = key.shape
        m = key >= 0
        big = (best[0], 0, 0)
        for q in range(-8, 9):
            for p in range(-24, 25):
                v = point(n, y0 + q * ky, x0 + p * kx, ky, kx, h, w)
                sc = ((v == key) & m).sum() / max(1, (m | (v >= 0)).sum())
                if sc > big[0]:
                    big = (sc, q, p)
        if big[0] > best[0] + .02:
            b = fine(n, key, y0 + big[1] * ky, x0 + big[2] * kx, ky, kx)
            if b[0] > best[0]:
                return b[0], b[1] + big[1] * ky, b[2] + big[2] * kx, b[3]
    return best


def anchor(f, a, b, y):
    """人物：腳（y 列以下 26 列）對齊關鍵格。生圖常把中間那格整個左右挪幾點，站著不動的腳就會滑"""
    s = slice(max(0, y - 26), y + 2)

    def score(g):
        out = 0
        for k in (a, b):
            u = (g[s] >= 0) | (k[s] >= 0)
            out = max(out, ((g[s] == k[s]) & u).sum() / max(1, u.sum()))
        return out
    now = score(f)
    best = (now, 0, 0)
    for dx in range(-12, 13):
        for dy in range(-3, 4):
            v = score(shifted(f, dy, dx)) - (abs(dx) + abs(dy)) * 1e-4
            if v > best[0]:
                best = (v, dy, dx)
    if best[0] > .6 and best[0] > now + .04:
        return shifted(f, best[1], best[2]), best[1:]
    return f, (0, 0)


def fine(n, key, y0, x0, ky, kx):
    """→ (分數, dy, dx, 縮放)。分數＝聯集裡同色的比例"""
    h, w = key.shape
    m = key >= 0
    best = (-1,)
    for s in (1, .995, 1.005, .99, 1.01):
        for q, p in OFFS:  # 由近到遠，夠準就停
            dy, dx = q * ky / 3, p * kx / 3
            yy, xx = y0 + dy + h * ky * (1 - s) / 2, x0 + dx + w * kx * (1 - s) / 2
            v = point(n, yy, xx, ky * s, kx * s, h, w)
            u = m | (v >= 0)
            sc = ((v == key) & u).sum() / max(1, u.sum()) - (abs(q) + abs(p)) * 1e-4 - abs(s - 1) * 1e-3
            if sc > best[0]:
                best = (float(sc), float(dy), float(dx), s)
            elif best[0] > .96 and max(abs(q), abs(p)) > 2:
                return best
        if best[0] > .9:
            break
    return best


def sample(n, y0, x0, ky, kx, h, w):
    f = hp.grid(np.where(n == 99, INK, n), y0, x0, ky, kx, w, h)
    if (n == 99).any():  # 綠邊當外框色，但同一點裡只要有別的色過三成就用別的色
        g = hp.grid(np.where(n == 99, -1, n), y0, x0, ky, kx, w, h)
        f = np.where((f == INK) & (g >= 0), g, f)
    return f


def settle(f, a, b, win=5, th=.72, size=5):
    same = a == b
    agree = nd.uniform_filter(((f == a) & same).astype(float), win)
    base = nd.uniform_filter(same.astype(float), win)
    ch = same & (f != a)
    lb, k = nd.label(f != a, np.ones((3, 3)))
    small = np.bincount(lb.ravel())[lb] <= size
    put = ch & (small | (agree >= th * np.maximum(base, .4)))
    return np.where(put, a, f)


def clean(f, *keys):
    """拿掉關鍵格沒有的小碎塊，補一點的破洞"""
    near = np.any([nd.binary_dilation(k >= 0, iterations=1) for k in keys], 0)
    lb, n = nd.label(f >= 0, np.ones((3, 3)))
    for i in range(1, n + 1):
        s = lb == i
        if s.sum() <= 5 and not (s & near).any():
            f = np.where(s, -1, f)
    hole = (f < 0) & (nd.convolve((f >= 0).astype(int), [[0, 1, 0], [1, 0, 1], [0, 1, 0]], mode='constant') == 4)
    if hole.any():
        up = np.roll(f, 1, 0)
        f = np.where(hole & np.all([k >= 0 for k in keys], 0), up, f)
    return f


def panels(name):
    m = json.loads((INB / f'{name}.json').read_text(encoding='utf-8'))
    a = np.asarray(Image.open(INB / f'{name}-a.png').convert('RGB')).astype(np.int16)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    if bi.bg_rgba(m['code'])[1]:
        bg = G - np.maximum(R, B) > 60
    else:
        bg = (np.minimum(R, B) - G > 120) & (R > 180) & (B > 180)
    n = hc.nearest(a).astype(np.int16)
    n[bg] = -1
    y0, y1, x0, x1 = m['box']
    h, w = y1 - y0, x1 - x0
    ky, kx = a.shape[0] / (h * m['rows']), a.shape[1] / (w * m['cols'])
    return m, n, (y0, y1, x0, x1), h, w, ky, kx


def at(m, i, h, w, ky, kx):
    return (i // m['cols']) * h * ky, (i % m['cols']) * w * kx


def diff(a, b):
    return int((a != b).sum())


def pair(code, k, A, B):
    """→ [中間格…]（畫布大小的色號圖）、檢查數字"""
    s0 = bi.SPEC[code]
    m, n, (y0, y1, x0, x1), h, w, ky, kx = panels(f'{code}-{k}')
    P = m['pad']
    a, b = (np.pad(f, P, constant_values=-1)[y0:y1, x0:x1] for f in (A, B))
    allowed = {int(c) for f in (A, B) for c, q in zip(*np.unique(f[f >= 0], return_counts=True)) if q >= 3}
    t = remap(allowed)
    n = t[n]
    N = m['cols'] * m['rows']
    ra = register(n, a, *at(m, 0, h, w, ky, kx), ky, kx)
    rb = register(n, b, *at(m, N - 1, h, w, ky, kx), ky, kx)
    if rb[0] < .8 <= ra[0]:  # 快散光的格子對不準，用另一端的
        rb = (rb[0], *ra[1:])
    out, info = [], []
    for i in range(1, N - 1):
        u = i / (N - 1)
        dy, dx, s = (ra[q] * (1 - u) + rb[q] * u for q in (1, 2, 3))
        oy, ox = at(m, i, h, w, ky, kx)
        f = sample(n, oy + dy + h * ky * (1 - s) / 2, ox + dx + w * kx * (1 - s) / 2, ky * s, kx * s, h, w)
        mv = (0, 0)
        if s0.get('rest_h'):
            f, mv = anchor(f, a, b, s0['foot'] + P - y0)
        f = clean(settle(f, a, b), a, b)
        ab = max(1, diff(a, b))
        full = np.full((A.shape[0] + 2 * P, A.shape[1] + 2 * P), -1)
        full[y0:y1, x0:x1] = f
        lost = int((full >= 0).sum() - (full[P:-P, P:-P] >= 0).sum())
        g = full[P:-P, P:-P]

        def c(z):
            ys, xs = np.nonzero(z >= 0)
            return ys.mean(), xs.mean(), ys.max(), ys.min(), len(ys)
        ca, cb, cm = c(A), c(B), c(g)
        over = [max(0, min(p, q) - r, r - max(p, q)) for p, q, r in zip(ca[:4], cb[:4], cm[:4])]
        info.append(dict(name=f'{code}-{k}' + ('' if N == 3 else f'.{i}'), reg=[round(ra[0], 3), round(rb[0], 3)], off=[round((ra[q] - rb[q]) / kx, 1) for q in (1, 2)],
                         ra=round(diff(a, f) / ab, 2), rb=round(diff(f, b) / ab, 2), ab=ab, over=[round(float(v), 1) for v in over], lost=lost, mv=[int(v) for v in mv],
                         area=round(cm[4] / ((ca[4] + cb[4]) / 2), 2)))
        out.append(g)
    return out, info


def sequence(code):
    s = bi.SPEC[code]
    K = [load(KEYS / code / f'k{i + 1:02d}.png') for i in range(s['n'])]
    pairs = {a: (k, b) for k, (a, b, _) in enumerate(s['pairs'], 1)}
    seq, tags, info = [], [], []
    for i in range(1, s['n'] + 1):
        seq.append(K[i - 1]); tags.append(f'K{i}')
        if i in pairs:
            k, b = pairs[i]
            fs, inf = pair(code, k, K[i - 1], K[b - 1])
            seq += fs; tags += ['·'] * len(fs); info += inf
    if code.endswith('-act'):
        seq.append(K[0]); tags.append('K1')
    assert len(seq) == s['total'], (code, len(seq), s['total'])
    if code in fix.FIX:
        seq, tags = fix.FIX[code](seq, tags)
    return seq, tags, info


def idle(sym):
    """獎圖待機 12 格：第 1、12 格就是靜止圖"""
    rest = load(hc.CUT / f'{sym}.png')
    m, n, box, h, w, ky, kx = panels(f'{sym}-idle-motion')
    P = m['pad']
    key = np.pad(rest, P, constant_values=-1)
    light = {hc.NAMES.index(x) for x in ('white', 'cream', 'gold1', 'steel3', 'purple2', 'marble1', 'cyan2', 'orange2')}
    allowed = {int(c) for c in np.unique(rest[rest >= 0])}
    n = remap(allowed | {c for c in light if sym not in ('L1', 'L2', 'L3', 'L4', 'D') or c in allowed or c == hc.NAMES.index('orange2')})[n]
    regs = [register(n, key, *at(m, i, h, w, ky, kx), ky, kx) for i in (0, 11)]
    out, info = [], []
    for i in range(12):
        if i in (0, 11):
            f = key.copy()
        else:
            u = i / 11
            dy, dx, s = (regs[0][q] * (1 - u) + regs[1][q] * u for q in (1, 2, 3))
            oy, ox = at(m, i, h, w, ky, kx)
            f = sample(n, oy + dy + h * ky * (1 - s) / 2, ox + dx + w * kx * (1 - s) / 2, ky * s, kx * s, h, w)
            f = clean(settle(f, key, key, th=2, size=3), key)
            if sym in ('W', 'V1', 'V2', 'V3', 'K', 'D'):
                f = fix.tile(f, key)
        out.append(f)
    d = [diff(out[i], out[i - 1]) for i in range(1, 12)]
    info.append(dict(name=f'{sym}-idle-motion', reg=[round(r[0], 3) for r in regs], off=[round((regs[0][q] - regs[1][q]) / kx, 1) for q in (1, 2)], step=d))
    return out, ['靜'] + [str(i) for i in range(2, 12)] + ['靜'], info


def blink(who):
    """三格：睜、半閉、閉。只收眼睛附近的改動，其餘一點不動"""
    rest = load(hc.CUT / f'{who}.png')
    m, n, (y0, y1, x0, x1), h, w, ky, kx = panels(f'{who}-idle-blink')
    P = m['pad']
    key = np.pad(rest, P, constant_values=-1)[y0:y1, x0:x1]
    n = remap({int(c) for c in np.unique(rest[rest >= 0])})[n]
    out, regs = [rest], []
    for i in (1, 2):
        oy, ox = at(m, i, h, w, ky, kx)
        r = register(n, key, oy, ox, ky, kx)
        regs.append(round(r[0], 3))
        f = sample(n, oy + r[1] + h * ky * (1 - r[3]) / 2, ox + r[2] + w * kx * (1 - r[3]) / 2, ky * r[3], kx * r[3], h, w)
        d = (f != key)
        d[h * 45 // 100:] = False
        dens = nd.uniform_filter(d.astype(float), 7)
        cy, cx = np.unravel_index(dens.argmax(), dens.shape)
        box = np.zeros_like(d)
        box[max(0, cy - 8):cy + 9, max(0, cx - 11):cx + 12] = True
        g = np.where(box, settle(f, key, key, 3, 2, 1), key)
        full = np.pad(rest, P, constant_values=-1)
        full[y0:y1, x0:x1] = g
        out.append(full[P:-P, P:-P])
    return out, ['睜', '半', '閉'], [dict(name=f'{who}-idle-blink', reg=regs, eye=[int(cy), int(cx)], step=[diff(out[0], out[1]), diff(out[1], out[2])])]


def work(name):
    seq, tags, info = blink(name[:2]) if name.endswith('-blink') else idle(name.split('-')[0]) if name.endswith('-idle-motion') else sequence(name)
    d = SEQ / name
    for p in d.glob('f*.png'):  # 上一輪自己切的，張數可能不同
        p.unlink()
    for i, f in enumerate(seq):
        hc.save(hc.to_rgba(f), d / f'f{i + 1:02d}.png')
    (d / 'tags.json').write_text(json.dumps(tags, ensure_ascii=False), encoding='utf-8')
    return info


def names():
    return [f'{w}-idle-blink' for w in bi.ws.PEOPLE] + [f'{s}-idle-motion' for s in bi.IDLE] + list(bi.SPEC)


def main(argv):
    todo = argv or names()
    with Pool(4) as p:
        res = [x for r in p.imap_unordered(work, todo, 1) for x in r]
    res.sort(key=lambda x: x['name'])
    rep = SEQ / 'report.json'
    old = {x['name']: x for x in json.loads(rep.read_text(encoding='utf-8'))} if rep.exists() else {}
    old.update({x['name']: x for x in res})
    rep.write_text(json.dumps([old[k] for k in sorted(old)], ensure_ascii=False, indent=0), encoding='utf-8')
    for x in res:
        why = []
        if min(x['reg']) < .85:
            why.append('對位分數低')
        if 'ab' in x:
            if min(x['ra'], x['rb']) < .15 and x['ab'] > 250:
                why.append('幾乎等於關鍵格')
            if max(x['ra'], x['rb']) > 1.15:
                why.append('超出兩張之間')
            if max(x['over']) > 2.5:
                why.append('重心或上下緣超出')
            if x['lost']:
                why.append('出畫布')
            if abs(x['area'] - 1) > .12:
                why.append('大小變了')
        elif min(x['step']) < 8 and 'motion' in x['name']:
            why.append('有格沒動')
        if why:
            print('、'.join(why), x)
    print(len(res), '項', len(todo), '組')


if __name__ == '__main__':
    main(sys.argv[1:])
