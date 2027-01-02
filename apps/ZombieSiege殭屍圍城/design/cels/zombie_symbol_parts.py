"""獎圖拆件演出（2027-01-01，對照奪寶騎士 build_symbol_stops.py）：槍會折開退殼、繃帶探頭、罐頭拋接、汽水噴射升空……
零件、煙、繃帶、閃電都畫進同一個點格；整張的走位仍用 zombie_symbol_motion.py 的表。

    python design/cels/zombie_symbol_parts.py out.png H1_d,H1_w [欄數 倍率]    # 一段動作逐格檢查

ACTS[(獎圖, 標籤)] = (起 ms, 迄 ms, 函式, 走位烘進畫格?)。起迄之外播整張手繪畫格。函式 f(s)：s.t 現在、s.p 現在的身體姿勢。
座標：零件與支點用原圖點座標，其他（煙、彈殼、地面）用格子中心為原點、走位後的點座標。
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

PAL = {k: (int(v[1:3], 16), int(v[3:5], 16), int(v[5:7], 16), 255)
       for k, v in json.loads((Path(__file__).resolve().parents[1] / 'palette_zombie.json').read_text(encoding='utf-8')).items()}
PAL['tape'] = (200, 195, 204, 255)
C = 184
H = C // 2
YY, XX = np.mgrid[0:C, 0:C] + 0.5
XX, YY = XX - H, YY - H
FLOOR = 19


def kf(t, *pts):
    """(時間, 值) 之間單調三次內插；頭尾外持平"""
    T, V = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    if t <= T[0]:
        return float(V[0])
    if t >= T[-1]:
        return float(V[-1])
    h, d = np.diff(T), np.diff(V) / np.diff(T)
    m = np.zeros(len(V))
    for i in range(1, len(V) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = int(np.searchsorted(T, t, 'right') - 1)
    u = (t - T[i]) / h[i]
    return float((2 * u**3 - 3 * u**2 + 1) * V[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * V[i + 1] + (u**3 - u**2) * h[i] * m[i + 1])


def ss(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def hop(t, a, b, h):
    u = (t - a) / (b - a)
    return -4 * h * u * (1 - u) if 0 < u < 1 else 0


def sway(t, t0, period, amp, fade):
    """t0 起的衰減擺動"""
    return 0 if t < t0 else amp * np.sin((t - t0) / period * 2 * np.pi) * np.exp(-(t - t0) / fade)


def epx(a):
    u = a.view(np.uint32)[..., 0]
    p = np.pad(u, 1)
    A, B, Cc, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]
    h, w = u.shape
    o = np.zeros((h * 2, w * 2), np.uint32)
    o[::2, ::2] = np.where((Cc == A) & (Cc != D) & (A != B), A, u)
    o[::2, 1::2] = np.where((A == B) & (A != Cc) & (B != D), B, u)
    o[1::2, ::2] = np.where((D == Cc) & (D != B) & (Cc != A), Cc, u)
    o[1::2, 1::2] = np.where((B == D) & (B != A) & (D != Cc), D, u)
    return np.ascontiguousarray(o)[..., None].view(np.uint8).reshape(h * 2, w * 2, 4)


def clean(a):
    a = np.ascontiguousarray(a).copy()
    a[a[..., 3] == 0] = 0
    return a


def grid_of(a):
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    return x, y


def edged(o, was):
    """切口補上外框（只在原圖有東西的地方）"""
    ink = np.array(PAL['ink0'], np.uint8)
    solid = o[..., 3] > 0
    bright = np.pad(solid & (o[..., :3].astype(int).sum(-1) > 190), 1)
    rim = ~solid & (was[..., 3] > 0) & (bright[:-2, 1:-1] | bright[2:, 1:-1] | bright[1:-1, :-2] | bright[1:-1, 2:])
    o[rim] = ink
    return o


class Rig:
    """一張獎圖：手繪畫格＋切出來的零件"""

    def __init__(self, name, frames, rest):
        self.name = name
        self.fr = {k: clean(v) for k, v in frames.items()}
        r = self.fr[rest]
        ys, xs = np.nonzero(r[..., 3])
        self.h, self.w = r.shape[:2]
        self.foot = ys.max() + 1 - self.h / 2
        self.mid = (ys.min() + ys.max() + 1) / 2 - self.h / 2
        self.cx = (xs.min() + xs.max() + 1) / 2 - self.w / 2
        self.tall = ys.max() + 1 - ys.min()
        self.big = {}
        if name in CUTS:
            CUTS[name](self)

    def cut(self, key, src, mask, leave=None, fill=None, edge=True):
        """src 裡 mask(x, y) 的點切成零件 key；leave：剩下的存成另一張，fill(圖, 遮罩) 補被蓋住的地方"""
        a = self.fr[src]
        x, y = grid_of(a)
        m = mask(x, y) & (a[..., 3] > 0)
        o = np.where(m[..., None], a, 0).astype(np.uint8)
        self.fr[key] = edged(o, a) if edge else clean(o)
        if leave:
            b = np.where(m[..., None], 0, a).astype(np.uint8)
            b = edged(b, a) if edge else clean(b)
            if fill:
                fill(b, m)
            self.fr[leave] = clean(b)

    def up(self, key):
        if key not in self.big:
            self.big[key] = epx(epx(epx(clean(self.fr[key]))))
        return self.big[key]

    def inv(self, p, x, y):
        """畫布點 → 原圖點"""
        x, y = x - p['dx'] - self.cx, y - p['dy'] - self.mid
        r = np.deg2rad(p['rot'])
        x, y = x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)
        f = self.foot - self.mid
        y = f + (y - f) / p['sy']
        x = (x - p['bend'] * np.clip((f - y) / self.tall, 0, 1.4) ** 1.6) / p['sx']
        return x + self.cx + self.w / 2, y + self.mid + self.h / 2

    def fwd(self, p, x, y):
        x, y = x - self.cx - self.w / 2, y - self.mid - self.h / 2
        f = self.foot - self.mid
        x = x * p['sx'] + p['bend'] * np.clip((f - y) / self.tall, 0, 1.4) ** 1.6
        y = f + (y - f) * p['sy']
        r = np.deg2rad(p['rot'])
        return float(x * np.cos(r) - y * np.sin(r) + self.cx + p['dx']), float(x * np.sin(r) + y * np.cos(r) + self.mid + p['dy'])


def L(at, rot=0, sx=1, sy=1, dx=0, dy=0, bend=0, tall=20):
    """零件在原圖座標裡的動作；支點 at，彎曲由支點往上算"""
    return dict(at=at, rot=rot, sx=sx, sy=sy, dx=dx, dy=dy, bend=bend, tall=tall)


def l_inv(l, x, y):
    (ax, ay), r = l['at'], np.deg2rad(l['rot'])
    x, y = x - ax - l['dx'], y - ay - l['dy']
    x, y = x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)
    y = y / l['sy']
    x = (x - l['bend'] * np.clip(-y / l['tall'], 0, 2) ** 1.6) / l['sx']
    return x + ax, y + ay


def l_fwd(l, x, y):
    (ax, ay), r = l['at'], np.deg2rad(l['rot'])
    x, y = x - ax, y - ay
    x, y = x * l['sx'] + l['bend'] * max(0, min(2, -y / l['tall'])) ** 1.6, y * l['sy']
    return x * np.cos(r) - y * np.sin(r) + ax + l['dx'], x * np.sin(r) + y * np.cos(r) + ay + l['dy']


class Shot:
    """一張畫格"""

    def __init__(self, rig, t, pose, baked):
        self.r, self.t, self.pose = rig, t, pose  # pose(t) → (來源, 姿勢)
        self.src, p = pose(t)
        self.p = {**p, 'dx': round(p['dx']), 'dy': round(p['dy'])}
        self.cv = np.zeros((C, C, 4), np.uint8)
        self.off = (0, 0)
        if not baked:
            self.off = (round(p['dx'], 1), round(p['dy'], 1))
            self.p |= {'dx': 0, 'dy': 0}

    def put(self, key=None, l=None, p=None):
        """畫一張圖或零件（跟著身體；l 是它自己的動作）"""
        b = self.r.up(key or self.src)
        x, y = self.r.inv(p or self.p, XX, YY)
        for one in ([l] if isinstance(l, dict) else l or []):
            x, y = l_inv(one, x, y)
        self._sample(b, x, y)

    def _sample(self, b, x, y):
        ix, iy = np.floor(x * 8 + 1e-6).astype(int), np.floor(y * 8 + 1e-6).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (ix < b.shape[1]) & (iy < b.shape[0])
        g = np.zeros_like(self.cv)
        g[ok] = b[iy[ok], ix[ok]]
        on = g[..., 3] > 0
        self.cv[on] = g[on]

    def at(self, x, y, l=None, p=None):
        """零件上一點現在在哪"""
        for one in reversed([l] if isinstance(l, dict) else l or []):
            x, y = l_fwd(one, x, y)
        return self.r.fwd(p or self.p, x, y)

    def stamp(self, rows, x, y, rot=0, sx=1, sy=1):
        """小點陣圖，中心放在 (x, y)"""
        a = tiny(rows)
        r = np.deg2rad(rot)
        u, v = XX - round(x), YY - round(y)
        u, v = (u * np.cos(r) + v * np.sin(r)) / sx, (-u * np.sin(r) + v * np.cos(r)) / sy
        self._sample(a, u + a.shape[1] / 16, v + a.shape[0] / 16)

    def set(self, m, c):
        self.cv[m] = PAL[c]

    def puffs(self, balls, light='cream1', shade='cream0', hi='white', rim='ink0'):
        """一團煙或泡沫：聯集外框＋受光面"""
        balls = [(round(x * 2) / 2, round(y * 2) / 2, r) for x, y, r in balls if r > 0.7]
        if not balls:
            return
        d = np.min([np.hypot(XX - x, YY - y) - r for x, y, r in balls], 0)
        self.set(d < 1, rim)
        self.set(d < 0, shade)
        self.set((np.min([np.hypot(XX - x + 0.22 * r, YY - y + 0.28 * r) - 0.78 * r for x, y, r in balls], 0) < 0) & (d < 0), light)
        self.set((np.min([np.hypot(XX - x + 0.4 * r, YY - y + 0.45 * r) - 0.32 * r for x, y, r in balls], 0) < 0) & (d < 0), hi)

    def band(self, pts, w, base, light, shade=None, rim='ink0'):
        """沿折線的帶子"""
        pts = [np.array(p, float) for p in pts]
        best, side = np.full((C, C), 1e9), np.zeros((C, C))
        for a, b in zip(pts, pts[1:]):
            v = b - a
            n = max(1e-6, float(v @ v))
            u = np.clip(((XX - a[0]) * v[0] + (YY - a[1]) * v[1]) / n, 0, 1)
            d = np.hypot(XX - a[0] - u * v[0], YY - a[1] - u * v[1])
            s = ((XX - a[0]) * v[1] - (YY - a[1]) * v[0]) / n**0.5
            hit = d < best
            best, side = np.where(hit, d, best), np.where(hit, s, side)
        self.set(best < w / 2 + 1, rim)
        self.set(best < w / 2, base)
        self.set((best < w / 2) & (side > w * 0.12), light)
        if shade:
            self.set((best < w / 2) & (side < -w * 0.28), shade)

    def bolt(self, a, b, seed):
        """兩點間的電弧"""
        rng = np.random.default_rng(seed)
        a, b = np.array(a, float), np.array(b, float)
        v = b - a
        n = np.array([-v[1], v[0]]) / max(1, np.hypot(*v))
        k = max(3, int(np.hypot(*v) / 5))
        pts = [a] + [a + v * i / k + n * ((-1) ** i * rng.uniform(1.5, 4)) for i in range(1, k)] + [b]
        self.band(pts, 2.2, 'gold1', 'yellow')

    def loop(self, x, y, turn=0.0, r=3.4):
        """一顆圈圈麥片；turn 是翻轉角（弧度）"""
        x, y = round(x), round(y)
        k = max(0.6, abs(np.cos(turn)))
        d = np.hypot(XX - x, (YY - y) / k)
        self.set(d < r + 1, 'ink0')
        self.set(d < r, 'wood2')
        self.set((np.hypot(XX - x + 0.7, (YY - y) / k + 0.9) < r - 0.5) & (d < r), 'cream1')
        if k > 0.5:
            self.set(d < 1.1, 'wood0')


LETTERS = {'i': 'ink0', 'r': 'red1', 'd': 'red0', 'g': 'gold1', 'o': 'gold0', 'w': 'white', 'c': 'cream1', 's': 'steel2'}


@lru_cache(maxsize=32)
def tiny(rows):
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                a[j, i] = PAL[LETTERS[ch]]
    return epx(epx(epx(a)))


SHELL = ('.iiii.', 'irrddi', 'irrddi', 'irrddi', 'irrddi', 'iggooi', 'iggooi', '.iiii.')


# ── 切件 ─────────────────────────────────────────────────────────────
def near(a, *names):
    return np.any([np.abs(a[..., :3].astype(int) - PAL[n][:3]).sum(-1) < 24 for n in names], 0) & (a[..., 3] > 0)


def comp(m, x, y):
    """遮罩裡含 (x, y) 的那一塊（8 向）"""
    o = np.zeros_like(m)
    o[y, x] = m[y, x]
    while True:
        p = np.pad(o, 1)
        g = m & np.any([p[1 + j:p.shape[0] - 1 + j, 1 + i:p.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
        if (g == o).all():
            return o
        o = g


def tidy(a):
    """只留最大的一塊色面和它自己的外框（切口帶到的鄰件邊線拿掉）"""
    lit = (a[..., 3] > 0) & (a[..., :3].astype(int).sum(-1) > 150)
    best, left = np.zeros_like(lit), lit.copy()
    while left.any():
        y, x = np.argwhere(left)[0]
        o = np.zeros_like(lit)
        o[y, x] = True
        while True:
            q = np.pad(o, 1)
            g = left & (q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])
            if (g == o).all():
                break
            o = g
        left &= ~o
        if o.sum() > best.sum():
            best = o
    q = np.pad(best, 1)
    rim = np.any([q[1 + j:q.shape[0] - 1 + j, 1 + i:q.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
    o = np.where((rim | inner(best))[..., None], a, 0).astype(np.uint8)
    o[rim & (o[..., 3] == 0) & ~best] = PAL['ink0']
    return clean(o)


def inner(m):
    """每列頭尾之間"""
    return np.maximum.accumulate(m, 1) & np.maximum.accumulate(m[:, ::-1], 1)[:, ::-1]


def c_gun(r):
    front = lambda x, y: (x - 30) * 0.91 - (y - 24) * 0.41 >= 0
    r.cut('barrel', 'a1', front, 'stock')


def c_kit(r):
    for s in ('a1', 'a13'):
        a = r.fr[s]
        red = near(a, 'red0', 'red1') | (np.abs(a[..., :3].astype(int) - (250, 115, 80)).sum(-1) < 60)
        x, y = grid_of(a)
        red &= (y >= 32) & (y <= 48)
        p = np.pad(red, 1)
        fat = np.any([p[1 + j:p.shape[0] - 1 + j, 1 + i:p.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
        r.cut(f'heart_{s}', s, lambda x, y: fat, f'plain_{s}', lambda b, m: b.__setitem__(m, PAL['cream1']), edge=False)
    for s in ('a4', 'a5', 'a6', 'a7', 'a8', 'a9', 'a10'):
        r.cut(f'front_{s}', s, lambda x, y: y >= 31, edge=False)


def c_cans(r):
    for s in ('a11',):
        r.cut('canL', s, lambda x, y: (y >= 32) & (x < 31))
        r.cut('canR', s, lambda x, y: (y >= 32) & (x >= 31))
        r.cut('canT', s, lambda x, y: y < 32)


def c_radio(r):
    r.cut('mast', 'a1', lambda x, y: (y <= 20) & (x >= 29), 'set', edge=False)
    r.cut('mouth', 'a1', lambda x, y: np.hypot(x - 30.5, y - 35.5) < 6.4, edge=False)


def c_box(r):
    r.cut('face', 'a1', lambda x, y: y >= 21, edge=False)


def c_cells(r):
    left = lambda x, y: x < 35.8 - (y - 14) * 0.17
    r.cut('A', 'a10', left)
    r.cut('B', 'a10', lambda x, y: ~left(x, y))
    for k in 'AB':
        r.fr[k] = tidy(r.fr[k])


def c_flare(r):
    for s, low in (('a5', 42), ('a6', 41), ('a7', 38), ('a8', 44), ('a9', 44), ('a10', 44), ('a1', 44)):
        r.cut(f'rocket_{s}', s, lambda x, y: y <= low)


def stump(b, cx, y, w=9, deep=5):
    """領口裡的脖子斷面"""
    for j in range(deep):
        half = w / 2 - (0.8 if j == 0 else 0)
        for x in range(round(cx - half - 1), round(cx + half + 2)):
            if b[y + j, x, 3] == 0 or j < 2:
                edge = x < cx - half or x > cx + half
                b[y + j, x] = PAL['ink0' if edge or j == 0 else 'red0' if j == 1 else 'green1']


def c_office(r):  # ZO：頭（頭髮＋臉）可以整顆掉下來
    head = lambda x, y: ((y <= 33) & (x >= 26) & ~((y >= 33) & (x >= 48))) | ((y <= 37) & (x >= 32) & (x <= 44))
    r.cut('head', 'i1', head, 'trunk', lambda b, m: stump(b, 41, 35, 9, 4))


def c_granny(r):
    head = lambda x, y: ((y <= 33) & (x >= 22)) | ((y <= 35) & (x >= 47)) | ((y <= 37) & (x >= 31) & (x <= 42))
    r.cut('head', 'i1', head, 'trunk', lambda b, m: stump(b, 40, 35, 9, 4))


def c_jogger(r):
    a = r.fr['i1']
    x, y = grid_of(a)
    for k, x0, x1, y0, y1, c in (('eyeL', 29, 35, 22, 29, (32, 25)), ('eyeR', 36, 42, 24, 32, (39, 27))):  # 眼白＋外圈
        m = comp(near(a, 'cream1', 'white', 'cream0') & (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1), *c)
        q = np.pad(m, 1)
        m |= np.any([q[1 + j:q.shape[0] - 1 + j, 1 + i:q.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
        r.cut(k, 'i1', lambda u, v, m=m: m, edge=False)
        e = r.fr[k]
        e[m & ~near(e, 'cream1', 'white', 'cream0')] = PAL['ink0']
    b = r.fr['i1'].copy()
    x, y = grid_of(b)
    for cx, cy in ((32, 25.5), (39, 27.5)):  # 空眼窩
        b[(np.hypot(x - cx, (y - cy) * 0.9) < 3.4)] = PAL['ink0']
        b[(np.hypot(x - cx, (y - cy) * 0.9) < 2.2)] = PAL['red0']
    r.fr['blank'] = b


def c_sheriff(r):
    hat = lambda x, y: (y <= 20) | ((y <= 22) & (x >= 21)) | ((y <= 24) & ((x <= 31) | (x >= 45))) | ((y <= 29) & (x <= 27))

    def dome(b, m):
        y, x = np.mgrid[0:b.shape[0], 0:b.shape[1]]
        d = np.hypot((x - 37.5) / 9.5, (y - 26) / 9)
        up = (y <= 25) & (b[..., 3] == 0) | ((y <= 24) & (x > 28) & (x < 47))
        b[(d < 1.12) & up] = PAL['ink0']
        b[(d < 1) & up] = PAL['skin1']
        b[(d < 1) & up & (x - y * 0.4 < 22.5)] = PAL['white']
        b[(np.hypot(x - 39, y - 20) < 1.6) & up] = PAL['cream1']
    r.cut('hat', 'a1', hat, 'bald', dome)
    gun = lambda x, y: (x >= 51) & (y <= 44) & ((y <= 41) | (x >= 56))
    a = r.fr['a1']
    x, y = grid_of(a)
    m = gun(x, y) & ~near(a, 'skin0', 'skin1', 'wood1') & (np.abs(a[..., :3].astype(int) - (246, 116, 80)).sum(-1) > 60)
    r.cut('colt', 'a1', lambda x, y: m, edge=False)
    r.fr['colt'] = tidy(r.fr['colt'])
    r.fr['bald'][m] = 0


def c_courier(r):
    box = lambda x, y: (x >= 45) & (y >= 41) & (y <= 48) | (x >= 54) & (y == 49)
    r.cut('pizza', 'a1', box, 'empty')


def c_poster(r):
    a = r.fr['i1']
    x, y = grid_of(a)
    lime = np.abs(a[..., :3].astype(int) - a[20, 15, :3]).sum(-1) < 20
    ring = near(a, 'gold1', 'yellow', 'gold0') & (np.hypot((x - 37.5) / 15.5, (y - 28) / 15.5) > 1)
    inside = (np.hypot((x - 37.5) / 14.6, (y - 27) / 15.2) < 1) | ((x >= 37) & (x <= 44) & (y >= 38) & (y <= 45))
    m = comp(inside & ~lime & ~ring & ~((y >= 43) & ((x < 38) | (x > 43))), 34, 25)
    r.cut('face', 'i1', lambda x, y: m, 'hole', lambda b, k: b.__setitem__(k, a[20, 15]), edge=False)


CUTS = {'H1': c_gun, 'H2': c_kit, 'H3': c_cans, 'H4': c_radio, 'L2': c_box, 'L3': c_cells, 'S': c_flare,
        'ZO': c_office, 'ZC': c_granny, 'ZJ': c_jogger, 'SVSH': c_sheriff, 'SVCR': c_courier, 'W': c_poster}


# ── 演出 ─────────────────────────────────────────────────────────────
def gun(s, angle, shells=(), smoke=None):
    """槍管從鉸鏈折下來 angle 度"""
    l = L((31.5, 31), rot=angle)
    for x, y, rot in shells:
        s.stamp(SHELL, x, y, rot)
    s.put('barrel', l)
    s.put('stock')


def thrown(s, t0, x, y, vx, vy, g=1.9):
    k = (s.t - t0) / 100
    return x + vx * k, y + vy * k + g * k * k / 2


def breech(s, t0):
    """退殼那一刻槍膛的位置"""
    _, p = s.pose(t0)
    return s.at(31, 27, p={**p, 'dx': round(p['dx']), 'dy': round(p['dy'])})


def h1_stop(s):
    t = s.t
    shells = []
    for t0, vx, vy, w in ((415, -7.5, -6.5, -95), (445, -4.5, -8.5, -75)):
        if t0 <= t < t0 + 560:
            shells.append((*thrown(s, t0, *breech(s, t0), vx, vy, 4.4), (t - t0) * w / 100))
    gun(s, kf(t, (330, 0), (410, 58), (520, 66), (600, 52), (690, 0)) + sway(t, 690, 120, -5, 70), shells)


def h1_win(s):
    t = s.t
    shells = []
    for i, (a, b) in enumerate(((120, 250), (190, 310))):
        if a <= t < b:
            bx, by = s.at(31, 27)
            u = (t - a) / (b - a)
            shells.append((bx + (14 - 6 * i) * (1 - u) ** 1.4, by - 26 * (1 - u * u), 240 * (1 - u) + s.p['rot'] + 60))
    gun(s, kf(t, (40, 0), (140, 60), (310, 66), (375, 0)) + sway(t, 375, 110, -5, 70), shells)
    if t > 915:
        mx, my = s.at(50, 19, p={**s.pose(900)[1]})
        balls = []
        for i, (wait, x, r) in enumerate(((0, 1, 5.5), (70, -5, 4.2), (120, 5, 4.6), (190, 0, 3.4))):
            a = t - 915 - wait
            if 0 < a < 300:
                u = a / 300
                balls.append((mx + x * (0.5 + u) + 2.5 * np.sin(u * 5 + i), my - 4 - 25 * u**0.8, r * np.sin(np.pi * min(1, 0.35 + u * 0.65))))
        s.puffs(balls, 'steel2', 'steel1', 'white')


def h1_idle(s):
    t = s.t
    gun(s, kf(t, (150, 0), (330, 44), (620, 50), (760, 0)) + sway(t, 760, 120, -4, 90))


def snake(s, src_front, base, tall, lean, look, blink=False):
    """急救箱裡的繃帶像蛇一樣探頭：base 箱口（原圖座標）"""
    if tall < 3:
        return
    bx, by = s.at(*base)
    n = 9
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((bx + lean * u**1.5 + 4.2 * np.sin(u * 5.2 - s.t / 75) * min(1, tall / 22) * u**0.6, by + 3 - (tall + 3) * u))
    s.band(pts, 6, 'white', 'white', 'steel2')
    hx, hy = pts[-1]
    hx, hy = round(hx + look), round(hy)
    d = np.hypot((XX - hx) / 1.15, YY - hy)
    s.set(d < 6.2, 'ink0')
    s.set(d < 5.2, 'steel2')
    s.set((np.hypot((XX - hx + 1) / 1.15, YY - hy + 1) < 4.6) & (d < 5.2), 'white')
    for row in (-3, 3):  # 一圈圈的繃帶紋
        s.set((np.abs(YY - hy - row) < 0.6) & (d < 5.2) & (np.abs(XX - hx) > 1.4), 'steel2')
    for e in (-2, 2):
        m = (np.abs(XX - hx - e - look * 0.5) < 1.1) & (np.abs(YY - hy) < (0.6 if blink else 1.6))
        s.set(m, 'ink0')
    s.put(src_front)


def heart(s, k):
    """盒面上的愛心自己跳"""
    src = s.src if f'plain_{s.src}' in s.r.fr else 'a1'
    s.put(f'plain_{src}')
    s.put(f'heart_{src}', L((32, 42), sx=k, sy=k))


def h2_stop(s):
    t = s.t
    if t < 800:
        s.put()
        front = f'front_{s.src}'
        if front in s.r.fr and 380 < t:
            snake(s, front, (32, 29), kf(t, (385, 0), (500, 22), (640, 24), (750, 4)), kf(t, (440, -5), (560, 9), (680, -4)), kf(t, (480, -2), (560, 2), (640, -1)))
    else:
        heart(s, kf(t, (930, 1), (1000, 1.5), (1065, 0.95), (1130, 1.42), (1220, 1)))


def h2_win(s):
    t = s.t
    if t < 920:
        s.put()
        front = f'front_{s.src}'
        if front in s.r.fr and t > 190:
            snake(s, front, (32, 29), kf(t, (195, 0), (310, 27), (420, 18), (540, 30), (660, 20), (770, 28), (870, 0)),
                  kf(t, (250, -4), (350, -11), (480, 10), (600, 12), (720, -10), (840, 0)), kf(t, (260, -2), (420, 2), (600, 2), (720, -2), (860, 0)), 560 < t < 620)
    else:
        heart(s, kf(t, (930, 1), (1000, 1.75), (1060, 1), (1120, 1.6), (1185, 0.95), (1240, 1.15), (1290, 1)))


def h2_idle(s):
    t = s.t
    if t < 520:
        heart(s, kf(t, (40, 1), (120, 1.4), (190, 0.95), (270, 1.45), (350, 0.97), (430, 1)))
    else:
        s.put()
        front = f'front_{s.src}'
        if front in s.r.fr:
            snake(s, front, (32, 29), kf(t, (560, 0), (690, 11), (900, 12), (1000, 0)), kf(t, (640, -3), (760, -4), (880, 4)), kf(t, (700, -2), (790, -2), (850, 2)), 800 < t < 840)


def cans(s, moves):
    for key, at, m in moves:
        s.put(key, L(at, rot=m[2], dx=m[0], dy=m[1], sx=m[3] if len(m) > 3 else 1, sy=m[4] if len(m) > 4 else 1))


CAN = {'canL': (21.5, 43), 'canR': (42, 43), 'canT': (32, 20)}


def h3_win(s):
    """三罐輪流拋：彈起 → 兩圈拋接 → 一罐一罐落回原位"""
    t = s.t
    w = ss(t, 190, 330) * (1 - ss(t, 840, 950))
    moves = []
    for i, k in enumerate(('canT', 'canR', 'canL')):
        cx, cy = CAN[k]
        th = (t - 250) / 320 + i / 3
        ox, oy = 15 * np.sin(2 * np.pi * th), -9 - 17 * np.cos(2 * np.pi * th)  # 相對格子中心
        home = (0, 6 if k == 'canT' else 0)
        tx, ty = ox + 32 - cx, oy + 32 - cy
        late = {'canL': 0, 'canR': 30, 'canT': 60}[k]
        ww = ss(t, 190, 330) * (1 - ss(t, 830 + late, 930 + late))
        spin = kf(t, (210, 0), (870 + late, 720 if k != 'canR' else -720))
        moves.append((oy, (k, CAN[k], (home[0] + (tx - home[0]) * ww, home[1] + (ty - home[1]) * ww - 7 * np.sin(np.pi * ww) * (t > 800), spin))))
    cans(s, [m for _, m in sorted(moves, key=lambda v: v[0])])


def mast(s, k, bend):
    """天線伸縮 k 倍、尾端甩 bend"""
    s.put('mast', L((33, 21), sy=k, bend=bend, tall=10))


def radio(s, k, bend, mouth):
    mast(s, k, bend)
    s.put('set')
    if mouth > 1.02:
        s.put('mouth', L((30.5, 35.5), sx=mouth, sy=mouth))
        if mouth > 1.18:
            x, y = s.at(26.5, 23)
            s.set(np.hypot(XX - x, YY - y) < 3.2, 'ink0')
            s.set(np.hypot(XX - x, YY - y) < 2.3, 'yellow')


def ringing(t, a, b, n, top):
    return 1 + (top - 1) * abs(np.sin((t - a) / (b - a) * np.pi * n)) if a < t < b else 1


def h4_stop(s):
    t = s.t
    radio(s, kf(t, (330, 0.7), (430, 2.7), (560, 2.9), (690, 2.2), (760, 1.1), (830, 1.7), (960, 1.5), (1160, 1.5), (1260, 1)),
          kf(t, (340, 0), (430, -7), (530, 9), (640, -9), (750, 6), (830, -7)) + sway(t, 830, 170, 7, 240), ringing(t, 840, 1180, 4, 1.5))


def h4_win(s):
    t = s.t
    radio(s, kf(t, (110, 0.6), (220, 3), (1000, 2.7), (1080, 0.9), (1160, 1.5), (1270, 1)),
          kf(t, (200, 0), (300, 10), (420, -12), (540, 12), (650, -12), (760, 12), (870, -11), (980, 8), (1080, 0)) + sway(t, 1080, 120, 5, 90), ringing(t, 300, 1000, 7, 1.6))


def h4_idle(s):
    t = s.t
    radio(s, kf(t, (120, 1), (260, 2.1), (900, 2), (1020, 0.85), (1120, 1)), kf(t, (200, 0), (320, 6), (450, -7), (580, 7), (710, -6), (850, 4), (980, 0)), ringing(t, 560, 940, 4, 1.35))


def trail(s, mouth, t0, t1, every, life, r, drift, src=None):
    """mouth 沿路吐出的泡沫（留在空中、變小）"""
    balls = []
    n = int((t1 - t0) / every)
    for i in range(n + 1):
        b = t0 + i * every
        a = s.t - b
        if 0 <= a < life:
            _, p = s.pose(b)
            x, y = s.at(*mouth, p={**p, 'dx': round(p['dx']), 'dy': round(p['dy'])})
            u = a / life
            rot = np.deg2rad(p['rot'])
            x, y = x + np.sin(rot) * drift * u, y - np.cos(rot) * drift * u + 7 * u * u
            balls.append((x + 2 * np.sin(i * 2.4), y + 2 * np.cos(i * 1.7), r * (1 - u) ** 0.7 * (0.8 + 0.25 * (i % 3))))
    return balls


def l1_stop(s):
    s.puffs(trail(s, (32, 12), 405, 745, 22, 230, 4.6, 9))
    s.put()


def l1_win(s):
    """噴射：先朝天噴一口，翻過來被泡沫頂上天，沒氣了掉回來"""
    t = s.t
    s.puffs(trail(s, (32, 12), 655, 1005, 17, 250, 6.2, 26))
    if 660 < t < 1060:  # 噴柱打到地面濺開
        x, y = s.at(32, 12)
        k = kf(t, (660, 0), (740, 1), (990, 1), (1060, 0))
        s.puffs([(x + sx * (9 + 5 * ((t / 70 + i) % 1)) * k, FLOOR - 1 - 3 * ((t / 90 + i * 0.4) % 1), (3.8 - i % 2) * k) for i, sx in enumerate((-1, -1.5, 1, 1.5, -0.3, 0.4))])
    s.put()


def pour_arc(t, t0, t1, a, b, h):
    u = (t - t0) / (t1 - t0)
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - 4 * h * u * (1 - u)


def l2_stop(s):
    """麥片全拋上天，左一把右一把接回來"""
    t = s.t
    s.put()
    flying = False
    for i in range(9):
        t0, t1 = 405 + i * 11, (870, 905, 985, 1010)[i % 4] + i * 3
        if t0 <= t < t1:
            a = s.at(31 + (i % 3 - 1) * 3, 17, p=s.pose(t0)[1])
            b = s.at(31 + (i % 3 - 1) * 2, 19, p=s.pose(t1)[1])
            x, y = pour_arc(t, t0, t1, a, b, 20 + (i * 5) % 13)
            s.loop(x + np.sin(np.pi * (t - t0) / (t1 - t0)) * ((i * 7) % 9 - 4) * 2.6, y, (t - t0) / 60 + i)
            flying = True
    if flying and s.src == 'a1':
        s.put('face')


def l2_win(s):
    """倒一地，麥片自己一顆顆跳回盒子"""
    t = s.t
    s.put()
    for i in range(10):
        t0 = 320 + i * 34
        down, up = t0 + 190, 850 + i * 24
        land = (9 + (i * 7) % 24 - (12 if i % 4 == 3 else 0), FLOOR - 1 - (i % 2))
        if t0 <= t < down:
            a = s.at(44, 21, p=s.pose(t0)[1])
            x, y = pour_arc(t, t0, down, a, land, 3)
            s.loop(x, y, t / 55 + i)
        elif down <= t < up:
            a = t - down
            y = land[1] + (hop(a, 0, 120, 5) if a < 120 else 0) + (hop(t, up - 90, up, -2))
            s.loop(land[0], y, 0.9 if a > 120 else t / 50)
        elif up <= t < up + 150:
            b = s.at(31, 19, p=s.pose(up + 150)[1])
            x, y = pour_arc(t, up, up + 150, land, b, 20)
            s.loop(x, y, t / 50 + i)
    if t > 840 and s.src in ('a1', 'a11', 'a12', 'a14', 'a15'):
        s.put('face') if s.src == 'a1' else None


def l2_idle(s):
    """一顆跳出來，翻一圈掉回去"""
    t = s.t
    s.put()
    up = False
    for i, (t0, t1, dx) in enumerate(((330, 690, 2), (400, 760, -3), (480, 850, 1))):
        if t0 <= t < t1:
            x, y = s.at(31, 18)
            s.loop(x + dx * np.sin(np.pi * (t - t0) / (t1 - t0)) * 2.5, y + hop(t, t0, t1, 15 + 3 * i), (t - t0) / 55)
            up = True
    if up:
        s.put('face')


def cells(s, a, b, arc):
    la, lb = L((25, 31), rot=a[2], dx=a[0], dy=a[1]), L((40, 34), rot=b[2], dx=b[0], dy=b[1])
    s.put('A', la)
    s.put('B', lb)
    if arc:
        k = int(s.t // 50)
        s.bolt(s.at(28, 13, la), s.at(43, 17, lb), k)
        if arc > 1:
            s.bolt(s.at(21, 47, la), s.at(35, 50, lb), k + 77)


def l3_stop(s):
    t = s.t
    g = lambda *v: kf(t, *zip((330, 430, 530, 640, 745), v))
    cells(s, (g(0, -10, -13, -9, 0), g(0, -17, -24, -14, 0), g(0, 70, 130, 290, 360)), (g(0, 10, 13, 9, 0), g(0, -18, -25, -15, 0), g(0, -70, -130, -290, -360)), 1 if 400 < t < 600 or t > 690 else 0)


def l3_win(s):
    """兩顆繞著對方轉、電弧拉在中間，啪地併攏"""
    t = s.t
    th = kf(t, (110, 0), (200, 40), (430, 400), (500, 540)) * np.pi / 180
    w = ss(t, 110, 210) * (1 - ss(t, 440, 510))
    mx, my = 32.5, 32.5
    out = []
    for (cx, cy), sg in (((25, 31), 1), ((40, 34), -1)):
        rx, ry = (cx - mx) * sg, (cy - my) * sg
        x = mx + sg * 15 * np.cos(th + np.pi) * 1.1
        y = my - 8 + sg * 10 * np.sin(th + np.pi)
        out.append(((x - cx) * w, (y - cy) * w, sg * 30 * np.sin(2 * th) * w))
    cells(s, out[0], out[1], 2 if w > 0.5 else 0)


def l3_idle(s):
    """兩顆像活塞交替打，擦出火花"""
    t = s.t
    e = ss(t, 40, 200) * (1 - ss(t, 900, 1060))
    k = np.sin(t / 250 * 2 * np.pi) * e
    cells(s, (-1.5 * e, -5 * k, -4 * k), (1.5 * e, 5 * k, 4 * k), 1 if 520 < t < 640 or 760 < t < 860 else 0)


def strip(s, a, b, slack=0.0, w=6):
    """拉出來的一段膠帶：a 在卷上、b 黏在地上"""
    n = 8
    pts = [(a[0] + (b[0] - a[0]) * i / n + slack * np.sin(np.pi * i / n) * np.sin(s.t / 40 + i * 0.8), a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    s.band(pts, w, 'tape', 'tape', 'steel2')
    s.band([(b[0] - 4, b[1]), (b[0] + 5, b[1])], 2.4, 'tape', 'steel2')


def l4_stop(s):
    """溜溜球：卷彈上天，膠帶頭黏在地上被拉長，再收回來"""
    t = s.t
    if 350 < t < 755:
        strip(s, s.at(32, 38), (7, FLOOR - 1), 3 * ss(t, 560, 700))
    s.put()


def l4_win(s):
    """滾到左邊把膠帶鋪在地上，滾回來收起，再飛起來扯一條"""
    t = s.t
    if 130 < t < 800:
        x, _ = s.at(32, 32)
        x0 = 15
        if abs(x0 - x) > 3:
            s.band([(x, FLOOR - 1), (x0, FLOOR - 1)], 3.4, 'tape', 'steel2')
    if 830 < t < 1090:
        strip(s, s.at(32, 38), (9, FLOOR - 1), 3 * ss(t, 960, 1060))
    s.put()


def flame(s, l=None, k=1.0):
    """噴嘴下的火"""
    key = f'rocket_{s.src}'
    x, y = s.at(31.5, {'a6': 41, 'a7': 38}.get(s.src, 44))
    r = np.deg2rad(s.p['rot'])
    f = 1 + 0.25 * ((int(s.t // 34)) % 2)
    for n, c in ((0, 'red1'), (1, 'dusk2'), (2, 'yellow')):
        balls = [(x - np.sin(r) * d * k * f, y + np.cos(r) * d * k * f, (rad - n * 1.1) * k) for d, rad in ((1, 3.6), (4, 3.1), (8, 2.2), (11, 1.4))]
        m = np.min([np.hypot(XX - a, YY - b) - q for a, b, q in balls if q > 0.3] or [np.full((C, C), 9.0)], 0)
        if n == 0:
            s.set(m < 1, 'ink0')
        s.set(m < 0, c)


def smoke(s, t0, t1, every, life, r):
    balls = []
    for i in range(int((t1 - t0) / every) + 1):
        b = t0 + i * every
        a = s.t - b
        if 0 <= a < life:
            _, p = s.pose(b)
            x, y = s.at(31.5, 46, p={**p, 'dx': round(p['dx']), 'dy': round(p['dy'])})
            u = a / life
            balls.append((x + 3.4 * np.sin(i * 2.1) * (0.5 + u), min(FLOOR - 2, y + 3 * u), r * np.sin(np.pi * (0.25 + 0.75 * u)) * (0.85 + 0.3 * (i % 2))))
    return balls


def ground(s, t0, t1, r=7):
    """發射留在地上的煙團"""
    u = (s.t - t0) / (t1 - t0)
    if not 0 < u < 1:
        return []
    out = []
    for dx, q, end in ((-13, 0.6, 0.62), (-7, 0.85, 0.85), (0, 1, 0.74), (6, 0.8, 1), (13, 0.55, 0.7)):
        v = u / end
        if v < 1:
            out.append((dx * (0.6 + 0.9 * u), FLOOR - 3 - q * 2 - 7 * v * v * q, r * q * np.sin(np.pi * (0.25 + 0.75 * v)) ** 0.7))
    return out


def rocket(s, swing=0):
    s.put(f'rocket_{s.src}')


def s_stop(s):
    t = s.t
    s.puffs(ground(s, 335, 760) + smoke(s, 360, 560, 20, 300, 4.6))
    if s.src in ('a6', 'a7'):
        flame(s)
    rocket(s)


def chute(s, k, tilt):
    """降落傘：k 張開程度"""
    nx, ny = s.at(31.5, 20)
    r = np.deg2rad(tilt)
    u, v = XX - nx, YY - ny
    u, v = u * np.cos(r) + v * np.sin(r), -u * np.sin(r) + v * np.cos(r)
    top, rx, ry = -11, 4 + 13 * k, 5 + 7 * k
    for e in (-0.85, -0.3, 0.3, 0.85):  # 傘繩
        a, b = np.array([e * rx, top]), np.array([0, 0])
        q = np.clip(((u - a[0]) * -a[0] + (v - a[1]) * -a[1]) / (a @ a), 0, 1)
        s.set(np.hypot(u - a[0] + q * a[0], v - a[1] + q * a[1]) < 0.55, 'cream0')
    low = top + 1.6 * np.abs(np.sin(u / rx * np.pi * 2)) - 1
    body = lambda g: (np.hypot(u / (rx + g), (v - top) / (ry + g)) < 1) & (v < low + g)
    s.set(body(1.1), 'ink0')
    m = body(0)
    s.set(m, 'red1')
    s.set(m & (np.floor((np.arcsin(np.clip(u / rx, -1, 1)) / np.pi + 0.5) * 6).astype(int) % 2 == 0), 'white')
    s.set(m & (u > rx * 0.62), 'red0')


def s_win(s):
    t = s.t
    s.puffs(ground(s, 255, 720, 8) + smoke(s, 280, 500, 17, 340, 5))
    if s.src in ('a6', 'a7'):
        flame(s, k=1.15)
    if 690 < t < 1060:
        chute(s, kf(t, (690, 0), (770, 1.15), (850, 1), (990, 1), (1060, 0.1)), -s.p['rot'] * 0.8)
    rocket(s)


def neck(s, a, b, w=7):
    ax, ay = a
    bx, by = b
    n = 7
    pts = [(ax + (bx - ax) * (i / n) ** 1.3 + 2.2 * np.sin(np.pi * i / n) * np.sin(s.t / 50), ay + (by - ay) * i / n) for i in range(n + 1)]
    s.band(pts, w, 'green2', 'lime', 'green1')


def zo_head(s, dx, dy, rot):
    """頭彈離脖子"""
    s.put('trunk')
    l = L((40, 26), rot=rot, dx=dx, dy=dy)
    s.put('head', l)


def zo_stop(s):
    t = s.t
    dy = hop(t, 395, 720, 23)
    zo_head(s, kf(t, (395, 0), (520, -5), (640, -2), (720, 0)), dy + sway(t, 720, 110, 3, 60), kf(t, (395, 0), (720, -360)) + sway(t, 720, 130, 12, 90))


def zo_idle(s):
    """頭歪掉快掉下來，自己扶正"""
    t = s.t
    zo_head(s, kf(t, (150, 0), (420, -4), (700, -5), (800, 2), (900, 0)), kf(t, (150, 0), (420, -3), (700, -2), (790, -6), (880, 1), (960, 0)), kf(t, (150, 0), (420, -24), (700, -30), (820, 10), (930, -3), (1000, 0)))


def zc_head(s, dx, dy, rot):
    s.put('trunk')
    l = L((39, 30), rot=rot, dx=dx, dy=dy)
    if np.hypot(dx, dy) > 3:
        neck(s, s.at(40.5, 38), s.at(40, 33, l))
    s.put('head', l)


def zc_stop(s):
    t = s.t
    zc_head(s, kf(t, (395, 0), (480, -6), (570, -11), (660, 9), (740, 0)), kf(t, (395, 0), (480, -20), (570, -17), (660, -19), (740, 0)) + sway(t, 740, 120, -3, 80), kf(t, (395, 0), (480, 12), (570, -14), (660, 16), (740, 0)) + sway(t, 740, 130, 8, 110))


def zc_idle(s):
    t = s.t
    zc_head(s, kf(t, (160, 0), (360, -6), (560, -7), (720, 6), (880, 5), (980, 0)), kf(t, (160, 0), (360, -10), (560, -9), (720, -11), (880, -10), (980, 1), (1050, 0)), kf(t, (160, 0), (360, -10), (560, -12), (720, 12), (880, 10), (980, 0)))


def eyes(s, k, out):
    """眼珠連著神經彈出來"""
    if k < 1.03 and out < 1:
        s.put()
        return
    s.put('blank')
    wob = 1.5 * np.sin(s.t / 35) if out > 2 else 0
    for key, at, root, ax, ay in (('eyeR', (39, 28), (39, 27.5), 0.5, 0.95), ('eyeL', (32, 26), (32, 25.5), 1, 0.15)):
        l = L(at, sx=k, sy=k, dx=-out * ax, dy=-out * ay + wob * (1 if ax == 1 else -1))
        if out > 3:
            a, b = s.at(*root), s.at(*at, l)
            m = ((a[0] + b[0]) / 2 + 1, (a[1] + b[1]) / 2 + 2.5)
            s.band([a, m, b], 2, 'pink1' if 'pink1' in PAL else 'red1', 'skin1')
        s.put(key, l)


def zj_stop(s):
    t = s.t
    eyes(s, kf(t, (400, 1), (470, 2.0), (540, 1.7), (620, 1.95), (700, 1.6), (745, 1)), kf(t, (400, 0), (470, 15), (540, 11), (620, 14), (700, 8), (745, 0)))


def zj_idle(s):
    t = s.t
    eyes(s, kf(t, (300, 1), (420, 1.6), (700, 1.5), (800, 0.95), (860, 1)), kf(t, (300, 0), (420, 7), (700, 6), (800, 0)))


def sh_stop(s):
    """帽子彈飛、左輪在指頭上轉三圈，帽子剛好扣回頭上"""
    t = s.t
    s.put('bald')
    s.put('colt', L((53, 42), rot=kf(t, (395, 0), (690, -1080))))
    s.put('hat', L((37, 21), rot=kf(t, (395, 0), (480, -18), (600, 14), (720, 0)), dx=kf(t, (395, 0), (540, -3), (720, 0)), dy=hop(t, 395, 720, 21)))


def cr_stop(s):
    """披薩盒拋起來翻一圈接住"""
    t = s.t
    s.put('empty')
    s.put('pizza', L((55, 45), rot=kf(t, (400, 0), (710, 360)), dy=hop(t, 400, 715, 31) + sway(t, 715, 110, 3, 60), dx=kf(t, (400, 0), (500, 6), (620, 6), (715, 0))))


def w_win(s):
    """海報上的殭屍從紙裡探出頭來"""
    t = s.t
    k = kf(t, (120, 1), (230, 1.42), (330, 1.3), (760, 1.34), (880, 1))
    y = kf(t, (120, 0), (230, -7), (760, -6), (880, 0))
    s.put('hole')
    if k > 1.06:
        x0, y0 = s.at(37.5, 29)
        d = np.hypot((XX - x0) / 15, (YY - y0) / 12.5) + 0.07 * np.sin(np.arctan2(YY - y0, XX - x0) * 11)
        g = min(1, (k - 1) / 0.25)
        s.set(d < 0.98 * g, 'cream1')
        s.set(d < 0.84 * g, 'ink0')
    s.put('face', L((37.5, 40), sx=k, sy=k, dy=y, dx=kf(t, (230, 0), (330, -3), (460, 4), (600, -4), (740, 3), (860, 0)), rot=kf(t, (200, 0), (320, -12), (450, 12), (590, -12), (730, 9), (860, 0))))


ACTS = {
    ('H1', 'd'): (330, 1010, h1_stop, True), ('H1', 'w'): (40, 1290, h1_win, True), ('H1', 'j'): (150, 1050, h1_idle, False),
    ('H2', 'd'): (380, 1260, h2_stop, True), ('H2', 'w'): (190, 1290, h2_win, True), ('H2', 'j'): (40, 1040, h2_idle, True),
    ('H3', 'w'): (190, 990, h3_win, True),
    ('H4', 'd'): (330, 1280, h4_stop, False), ('H4', 'w'): (110, 1280, h4_win, False), ('H4', 'j'): (120, 1130, h4_idle, False),
    ('L1', 'd'): (400, 990, l1_stop, True), ('L1', 'w'): (640, 1290, l1_win, True),
    ('L2', 'd'): (400, 1050, l2_stop, True), ('L2', 'w'): (310, 1290, l2_win, True), ('L2', 'j'): (320, 860, l2_idle, True),
    ('L3', 'd'): (330, 745, l3_stop, True), ('L3', 'w'): (110, 510, l3_win, True), ('L3', 'j'): (40, 1060, l3_idle, True),
    ('L4', 'd'): (340, 760, l4_stop, True), ('L4', 'w'): (120, 1100, l4_win, True),
    ('S', 'd'): (335, 755, s_stop, True), ('S', 'w'): (255, 1070, s_win, True),
    ('ZO', 'd'): (395, 850, zo_stop, True), ('ZO', 'j'): (150, 1010, zo_idle, True),
    ('ZC', 'd'): (395, 900, zc_stop, True), ('ZC', 'j'): (160, 1060, zc_idle, True),
    ('ZJ', 'd'): (395, 750, zj_stop, True), ('ZJ', 'j'): (300, 870, zj_idle, True),
    ('SVSH', 'd'): (395, 725, sh_stop, True), ('SVCR', 'd'): (395, 800, cr_stop, True),
    ('W', 'w'): (120, 890, w_win, True),
}


def frames(rig, tag, keys, T, sample):
    """{第幾張: (畫布, dx, dy, 離地點數)}"""
    spec = ACTS.get((rig.name, tag))
    if not spec:
        return {}
    t0, t1, f, baked = spec

    def pose(t):
        return sample(keys, np.array([float(t)]))[0]
    out = {}
    for i, t in enumerate(T):
        if t0 <= t <= t1:
            s = Shot(rig, t, pose, baked)
            f(s)
            out[i] = (s.cv, *s.off, max(0, -round(pose(t)[1]['dy'])) if baked else None)
    return out


if __name__ == '__main__':
    import build_zombie_game as g
    import zombie_symbol_motion as zm
    out, wanted = sys.argv[1], sys.argv[2].split(',')
    cols, z = int(sys.argv[3]) if len(sys.argv) > 3 else 10, int(sys.argv[4]) if len(sys.argv) > 4 else 2
    rows = []
    for w in wanted:
        name, tag = w.split('_')
        at, tb = zm.build(g.act_frames, only=(name, tag))
        img = {k: Image.fromarray(a) for k, a, _ in at}
        cells = []
        for i, row in enumerate(tb[w]):
            key, _, _, ax, ay, dx, dy = row[:7]
            c = Image.new('RGB', (96, 104), (66, 48, 80))
            c.paste((96, 74, 116), (16, 42, 80, 90))
            c.paste(img[key], (48 - ax + round(dx), 66 - ay + round(dy)), img[key])
            cells.append(c)
        rows += [cells[k:k + cols] for k in range(0, len(cells), cols)]
    s = Image.new('RGB', (cols * 96, len(rows) * 104))
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            s.paste(c, (i * 96, j * 104))
    s.resize((s.width * z, s.height * z), 0).save(out)
