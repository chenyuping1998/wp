"""機甲小隊的獎圖動作（2027-01-01，做法照奪寶騎士 build_symbol_stops.py）：從靜止圖拆出零件，各自演，一秒 30 張。

    python design/cels/mecha_symbol_motion.py D:/AI-work/temp/mecha/motion [H1,H2] [d|w|j]   # 只出檢查用接觸表

build_mecha_game.py 呼叫 build()。標籤：d 停輪（每次停輪都演）、w 中獎、j 待機。零件直接從靜止圖切，所以開頭和結尾跟盤面上的圖一模一樣；
靜止圖沒有的內容（打開的面罩、張開的手、蓋子）才用手繪格。時間（ms，1 拍＝507）：停輪 0 砸扁 → 330 起跳 → 760 落地 → 1300 靜止；
中獎的重點落在 253 的倍數。身體的位移另存，遊戲內以 60 fps 補間；其餘全部畫在點格裡。

    H1 頭盔   空中翻一圈，面罩掀開，裡面兩顆眼睛左看右看，蓋上      H2 電鑽   鑽頭真的在轉，翻一圈，往前鑽兩下
    H3 機械手 拳頭噴火射出去再裝回手腕，動動手指                  H4 遙控器 搖桿打左打右，機身跟著跳，天線甩
    H5 油壺   空中傾倒，落地壓幫浦噴油                            L1 齒輪   側翻像硬幣，落地左右滾
    L2 彈簧   壓扁、彈高翻一圈、抖到停                            L3 扳手   拋起翻一圈，卡住螺帽扳兩下
    L4 磁鐵   把螺絲從下面吸上來                                  S 紅按鈕  蓋子開合，按鈕壓下再彈起
    CORE 核心 光球在玻璃裡彈跳、鎖桿轉一圈                         W 鋼板    只有中獎、待機（停輪用手繪的 8 張）
"""
import json
import math
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

STEP = 1000 / 30
N, C = 150, 75
DOWN = 760
END = {'d': 1300, 'w': 1600, 'j': 1300}
INK = (0x2A, 0x07, 0x07)
_art = {}


def setup(load, frames):
    """load(名字) → 靜止圖；frames(代號) → 64×72 畫布的手繪格（腳底線 55）"""
    _art.update(load=load, frames=frames)


# ── 圖 ────────────────────────────────────────────────────────────────────────────
class Piece:
    """一塊零件；ox, oy＝它的左上角在靜止圖座標的位置"""

    def __init__(self, a, ox=0, oy=0):
        a = np.ascontiguousarray(a).copy()
        a[a[..., 3] == 0] = 0
        self.a, self.ox, self.oy = a, ox, oy
        self._big = None

    @property
    def big(self):
        if self._big is None:
            self._big = epx(epx(epx(self.a)))
        return self._big


def epx(a):
    """Scale2x：放大兩倍、階梯變平、不產生新色"""
    u = np.ascontiguousarray(a).view(np.uint32)[..., 0]
    p = np.pad(u, 1)
    A, B, L, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]
    o = np.repeat(np.repeat(u, 2, 0), 2, 1)
    o[::2, ::2] = np.where((L == A) & (L != D) & (A != B), A, u)
    o[::2, 1::2] = np.where((A == B) & (A != L) & (B != D), B, u)
    o[1::2, ::2] = np.where((D == L) & (D != B) & (L != A), L, u)
    o[1::2, 1::2] = np.where((B == D) & (B != A) & (D != L), D, u)
    return o[..., None].view(np.uint8).reshape(a.shape[0] * 2, a.shape[1] * 2, 4)


def ring(a):
    """切口補外框（只往透明處加一點）"""
    a = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    s = (a[..., 3] > 0) & (a[..., :3].astype(int).sum(-1) > sum(INK) + 60)
    p = np.pad(s, 1)
    edge = (a[..., 3] == 0) & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    a[edge] = (*INK, 255)
    return a


def cut(a, mask, outline=True):
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    o = np.where(mask(x, y)[..., None], a, 0).astype(np.uint8)
    return Piece(ring(o), -1, -1) if outline else Piece(o)


def text(rows, ink, ox=0, oy=0):
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.':
                v = INK if c == '#' else ink[c]
                a[j, i] = (*(v if isinstance(v, tuple) else ((v >> 16) & 255, (v >> 8) & 255, v & 255)), 255)
    return Piece(a, ox, oy)


@lru_cache(None)
def still(s):
    return _art['load'](s)


@lru_cache(None)
def cels(code):
    return _art['frames'](code)


@lru_cache(None)
def cel(s, act, i):
    """手繪格，換算到靜止圖座標"""
    h, w = still(s).shape[:2]
    return Piece(cels(f'{s}-{act}')[i], -((64 - w) // 2), -(55 - h))


# ── 幾何：3×3 仿射，靜止圖座標 ──────────────────────────────────────────────────────────
def T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def M(px, py, rot=0, sx=1, sy=1, dx=0, dy=0, skew=0):
    """繞 (px, py) 先縮放再順時針轉，再位移"""
    r = math.radians(rot)
    R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    S = np.array([[sx, -skew, 0], [0, sy, 0], [0, 0, 1]])
    return T(px + dx, py + dy) @ R @ S @ T(-px, -py)


I3 = np.eye(3)


class Scene:
    def __init__(self, s):
        h, w = still(s).shape[:2]
        self.o = np.zeros((N, N, 4), np.uint8)
        self.X, self.Y = C + (64 - w) // 2 - 32, C + (42 - h) // 2 - 21

    def draw(self, p, m=I3):
        h, w = p.a.shape[:2]
        L = m[:2, :2]
        if np.allclose(L, np.eye(2), atol=0.008):
            x, y = self.X + p.ox + round(m[0, 2] + (L[0, 0] - 1) * 0), self.Y + p.oy + round(m[1, 2])
            x0, y0, x1, y1 = max(0, x), max(0, y), min(N, x + w), min(N, y + h)
            if x1 > x0 and y1 > y0:
                a = p.a[y0 - y:y1 - y, x0 - x:x1 - x]
                on = a[..., 3] > 0
                self.o[y0:y1, x0:x1][on] = a[on]
            return
        if abs(np.linalg.det(L)) < 1e-3:
            return
        inv = np.linalg.inv(m)
        y, x = np.mgrid[0:N, 0:N] + 0.5
        x, y = x - self.X, y - self.Y
        u = inv[0, 0] * x + inv[0, 1] * y + inv[0, 2] - p.ox
        v = inv[1, 0] * x + inv[1, 1] * y + inv[1, 2] - p.oy
        ix, iy = np.floor(u * 8).astype(int), np.floor(v * 8).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (ix < w * 8) & (iy < h * 8)
        a = np.zeros_like(self.o)
        a[ok] = p.big[iy[ok], ix[ok]]
        on = a[..., 3] > 0
        self.o[on] = a[on]


# ── 時間 ───────────────────────────────────────────────────────────────────────────
def k(t, *keys):
    """關鍵值之間用單調三次內插（不過衝）；keys: (ms, 值)"""
    ts, vs = zip(*keys)
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    h = [b - a for a, b in zip(ts, ts[1:])]
    d = [(b - a) / q for a, b, q in zip(vs, vs[1:], h)]
    m = [0.0] * len(ts)
    for i in range(1, len(ts) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    u = (t - ts[i]) / h[i]
    return (2 * u**3 - 3 * u**2 + 1) * vs[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * vs[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]


def at(t, *keys):
    """換格：最後一個已經到的"""
    return [v for s, v in keys if s <= t][-1]


def buzz(t, a, b, size, every=33):
    """a..b 之間每張左右一次"""
    return size * (1 if int(t / every) % 2 else -1) if a <= t < b else 0


def B(*rows):
    """身體的關鍵姿勢：(ms, dx, dy, 轉, sx, sy)"""
    return lambda t: [k(t, *[(r[0], r[i]) for r in rows]) for i in range(1, 6)]


# 停輪共用的前三分之一：砸扁 → 小彈 → 蓄力蹲低（轉輪這時還在彈，大動作要等它停）
IN = [(0, 0, 2, 0, 1.2, .72), (110, 0, -3, 0, .95, 1.08), (230, 0, 1, 0, 1.15, .8), (310, 0, 1, 0, 1.18, .76)]
OFF = (1300, 0, 0, 0, 1, 1)


class Rig:
    """一張獎圖：body 給身體姿勢，parts 畫零件（m＝身體的矩陣）"""
    s = ''
    body = {}

    def frame(self, tag, t):
        h, w = still(self.s).shape[:2]
        sc = Scene(self.s)
        dx, dy, rot, sx, sy = self.body[tag](t)
        foot = h - 1
        m = M(w / 2, h / 2, rot) @ M(w / 2, foot, 0, sx, sy)
        sc.travel = (round(dx), round(dy))
        self.parts(tag, t, sc, m)
        return sc

    def parts(self, tag, t, sc, m):
        sc.draw(Piece(still(self.s)), m)


# ── H1 飛行頭盔 ───────────────────────────────────────────────────────────────────────
class H1(Rig):
    s = 'H1'
    EYES = text(['ww...ww', 'cc...cc', 'cc...cc'], {'w': 0xFDFDFD, 'c': 0x5AC2C5})
    WINK = text(['.......', 'cc...cc', '.......'], {'c': 0x5AC2C5})
    HAPPY = text(['.c...c.', 'c.c.c.c', '.......'], {'c': 0x5AC2C5})
    body = {
        'd': B(*IN, (410, -2, -14, 80, .97, 1.05), (510, 0, -21, 200, 1, 1), (620, 2, -14, 310, 1, 1), (DOWN, 0, 1, 360, 1.18, .78), (860, 0, -4, 357, .96, 1.06), (950, -2, 0, 352, 1, 1),
               (1060, 2, 0, 367, 1, 1), (1130, 0, 1, 360, 1.1, .88), (1210, 0, -1, 360, .98, 1.03), (1300, 0, 0, 360, 1, 1)),
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, 2, 0, 1.18, .76), (253, 0, -15, 0, .92, 1.14), (380, -4, -13, -14, 1, 1), (507, -6, 1, -16, 1.12, .86), (630, 0, -10, 2, .97, 1.05), (760, 6, 1, 16, 1.12, .86),
               (890, 2, -10, 2, .97, 1.05), (1013, 0, 1, -6, 1.14, .84), (1130, 0, -7, 0, .96, 1.07), (1267, 0, 2, 0, 1.2, .76), (1360, 0, -3, 0, .97, 1.05), (1470, 0, 0, 0, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (160, 0, 1, 0, 1.05, .93), (280, 0, -3, -3, .98, 1.04), (420, 0, 0, -6, 1, 1), (640, 0, 0, -6, 1, 1), (760, 0, 0, 7, 1, 1), (960, 0, 0, 7, 1, 1), (1060, 0, 1, 0, 1.08, .9), (1170, 0, -1, 0, .99, 1.02), OFF),
    }
    VISOR = {'d': ((0, 0), (430, 1), (470, 2), (520, 3), (1080, 2), (1110, 1), (1140, 0)), 'w': ((0, 0), (190, 1), (220, 2), (253, 3), (1200, 2), (1235, 1), (1267, 0)),
             'j': ((0, 0), (200, 1), (240, 2), (290, 3), (980, 2), (1015, 1), (1050, 0))}

    def parts(self, tag, t, sc, m):
        v = at(t, *self.VISOR[tag])
        sc.draw([Piece(still('H1')), cel('H1', 'act', 9), cel('H1', 'act', 8), cel('H1', 'act', 5)][v], m)
        if v == 3:
            look = {'d': k(t, (760, 0), (850, -4), (940, -4), (1010, 4), (1080, 4)), 'w': k(t, (380, 0), (507, -3), (760, 3), (1013, 0)), 'j': k(t, (330, 0), (420, -4), (640, -4), (740, 4))}[tag]
            face = self.EYES
            if tag == 'w' and (507 <= t % 507 + 507 < 700) or tag == 'j' and 540 <= t < 600 or tag == 'd' and 960 <= t < 1000:
                face = self.HAPPY if tag == 'w' else self.WINK
            sc.draw(face, m @ T(14 + round(look), 15))


# ── H2 鑽頭槍 ────────────────────────────────────────────────────────────────────────
def drill_bit(phase):
    """會轉的鑽頭：螺紋沿著圓錐往前走。軸心從夾頭 (19, 9.5) 到尖端 (39.5, 3.5)"""
    w, h = 46, 26
    y, x = np.mgrid[0:h, 0:w] + 0.5
    ax, ay, bx, by = 19.5, 14.6, 39.8, 8.6
    L = math.hypot(bx - ax, by - ay)
    cx, cy = (bx - ax) / L, (by - ay) / L
    u, v = (x - ax) * cx + (y - ay) * cy, -(x - ax) * cy + (y - ay) * cx
    f = ((u + v * 0.55) / 5.2 - phase) % 1
    r = 6.3 * (1 - u / L) + 1.1
    on = (u >= -1) & (u <= L) & (abs(v) <= r - 1.3 * (f < 0.3))
    q = v / np.maximum(r, 1)
    a = np.zeros((h, w, 4), np.uint8)
    col = np.where((f < 0.22)[..., None], (0x3A, 0x33, 0x38), np.where((q < -0.35)[..., None], (0xFD, 0xFD, 0xFD), np.where((q < 0.15)[..., None], (0xB9, 0xC1, 0xBF), np.where((q < 0.6)[..., None], (0x8B, 0x8F, 0x94), (0x7E, 0x80, 0x76)))))
    a[on, :3], a[on, 3] = col[on], 255
    return Piece(ring(a), -1, -6)


class H2(Rig):
    s = 'H2'
    body = {
        'd': B(*IN, (410, -3, -13, -70, 1, 1), (510, -2, -21, -190, 1, 1), (620, 0, -14, -305, 1, 1), (DOWN, -3, 1, -366, 1.16, .8), (887, 8, 0, -356, 1, 1), (945, -4, -1, -364, 1, 1), (1013, 7, 0, -357, 1, 1),
               (1120, -2, -1, -362, 1, 1), (1210, 0, 0, -360, 1.03, .97), (1300, 0, 0, -360, 1, 1)),
        'w': B((0, 0, 0, 0, 1, 1), (150, -8, 1, 10, .95, 1), (253, 9, 0, 8, 1.08, .94), (420, 8, 0, 9, 1, 1), (507, -8, -4, -18, .96, 1.04), (630, 10, 1, 10, 1.1, .92), (880, 9, 0, 9, 1, 1), (1013, -4, -13, -120, 1, 1),
               (1130, 0, -15, -250, 1, 1), (1267, 0, 1, -364, 1.16, .8), (1360, 0, -3, -356, .97, 1.05), (1470, 0, 0, -360, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (200, -2, 0, -9, 1, 1), (380, -1, 0, -12, 1, 1), (900, -1, 0, -12, 1, 1), (1010, 2, 0, 3, 1, 1), (1120, 0, 0, -1, 1, 1), OFF),
    }
    SPIN = {'d': (290, 1220), 'w': (90, 1420), 'j': (260, 1060)}

    def parts(self, tag, t, sc, m):
        a, b = self.SPIN[tag]
        biting = {'d': ((860, 930), (985, 1090)), 'w': ((253, 440), (630, 900)), 'j': ((420, 880),)}[tag]
        j = sum(buzz(t, x, y, 1) for x, y in biting)
        m = T(0, j) @ m
        if not a <= t < b:
            return sc.draw(Piece(still('H2')), m)
        sc.draw(_bit(int(k(t, (a, 0), (a + 260, 5), (b - 260, 5 + (b - a - 520) / 42), (b, 9 + (b - a - 520) / 42))) % 5), m @ T(1.5 if j else 0, -.5 if j else 0))
        sc.draw(_h2_body(), m)


@lru_cache(None)
def _bit(i):
    return drill_bit(-i / 5)


@lru_cache(None)
def _h2_body():
    return cut(still('H2'), lambda x, y: (x < 19) | (y > 16), False)


# ── H3 機械手 ────────────────────────────────────────────────────────────────────────
@lru_cache(None)
def hand(which):
    """手掌，手腕接點在靜止圖 (13, 22)"""
    if which == 'fist':
        return cut(still('H3'), lambda x, y: y < 22)
    act, i = {'open': ('land', 0), 'two': ('land', 3), 'half': ('land', 4), 'close': ('land', 5), 'wide': ('act', 2), 'palm': ('act', 8)}[which]
    a = cels(f'H3-{act}')[i]
    rgb = a[..., :3].astype(int)
    warm = (a[..., 3] > 0) & (rgb[..., 0] - rgb[..., 2] > 90) & (rgb[..., 0] > 150)
    rows = np.nonzero(warm.sum(1) > 9)[0]
    last = rows[0]
    while last + 1 in rows:
        last += 1
    o = a.copy()
    o[last + 2:] = 0
    cuff = np.nonzero(a[last + 4:last + 8, :, 3].any(0))[0]
    mid = (cuff.min() + cuff.max() + 1) / 2
    return Piece(ring(o), round(12.5 - mid) - 1, 22 - (last + 2) - 1)


FLAME = [text(['.yyyy.', 'oywwyo', 'oyyyyo', '.oyyo.', '..oo..'], {'y': 0xFCAD13, 'o': 0xFB6538, 'w': 0xFDE5C4}),
         text(['.ywwy.', 'oyyyyo', '.oyyo.', '..oy..', '..o...', '..o...'], {'y': 0xFCAD13, 'o': 0xFB6538, 'w': 0xFDE5C4})]
SOCKET = text(['..########..', '.#kkkkkkkk#.', '..########..'], {'k': 0x4B4D50}, 7, 20)


class H3(Rig):
    s = 'H3'
    body = {
        'd': B(*IN, (410, 0, -6, 0, .94, 1.1), (520, 0, -4, 0, 1, 1), (640, 0, 0, 0, 1.05, .94), (700, 0, -2, 0, .97, 1.05), (DOWN, 0, 2, 0, 1.22, .74), (860, 0, -4, 0, .95, 1.08), (970, -1, 0, -4, 1.04, .96), (1090, 1, 0, 4, 1, 1), (1200, 0, 0, 0, 1.03, .97), OFF),
        'w': B((0, 0, 0, 0, 1, 1), (130, 0, 1, 0, 1.1, .86), (253, 0, -5, 0, .94, 1.12), (400, 0, 0, 0, 1, 1), (480, 0, 1, 0, 1.14, .82), (560, 0, -1, 0, .96, 1.06), (760, 0, 1, 0, 1.12, .84), (1013, 0, -3, 0, .96, 1.06), (1160, 0, 0, 0, 1, 1),
               (1267, 0, 2, 0, 1.2, .76), (1360, 0, -3, 0, .97, 1.06), (1470, 0, 0, 0, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (200, 0, 0, -5, 1, 1), (420, 0, 0, 6, 1, 1), (680, 0, 0, -6, 1, 1), (900, 0, 1, 0, 1.06, .92), (1020, 0, -2, 0, .97, 1.05), (1150, 0, 0, 0, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        if tag == 'd':
            which = at(t, (0, 'close'), (110, 'half'), (230, 'fist'), (870, 'half'), (930, 'open'), (1040, 'two'), (1110, 'half'), (1170, 'close'), (1230, 'fist'))
            hx, hy, hr, hs = 0, k(t, (330, 0), (420, -17), (520, -27), (620, -22), (700, -9), (DOWN, 0)), k(t, (360, 0), (520, 190), (700, 350), (DOWN, 360)), 1
            burn = 345 <= t < 560
        elif tag == 'w':
            which = at(t, (0, 'fist'), (100, 'half'), (190, 'open'), (253, 'wide'), (400, 'half'), (440, 'fist'), (1060, 'half'), (1110, 'open'), (1240, 'half'), (1267, 'fist'))
            # 兩記飛拳：直衝鏡頭變大，收回來裝好
            hs = k(t, (480, 1), (560, 1.62), (650, 1.5), (760, 1), (820, 1), (887, 1.48), (960, 1.4), (1013, 1))
            hx, hy, hr = k(t, (480, 0), (560, 2), (760, 0)), k(t, (440, 0), (480, 3), (560, -9), (650, -8), (760, 0), (820, 2), (887, -7), (960, -6), (1013, 0)), k(t, (480, 0), (560, -8), (760, 0), (820, 0), (887, 9), (1013, 0))
            burn = 500 <= t < 660 or 830 <= t < 960
        else:
            which = at(t, (0, 'fist'), (160, 'close'), (230, 'half'), (310, 'two'), (420, 'half'), (500, 'close'), (580, 'fist'), (660, 'close'), (720, 'half'), (790, 'open'), (900, 'half'), (940, 'close'), (980, 'fist'))
            hx, hy, hr, hs, burn = 0, k(t, (900, 0), (1000, -4), (1100, 0)), 0, 1, False
        if which == 'fist' and hs == 1 and abs(hy) < .5 and hr % 360 == 0:
            return sc.draw(Piece(still('H3')), m)
        sc.draw(_cuff(), m)
        if hy < -2:
            sc.draw(SOCKET, m)
        h = m @ M(12.5, 12, hr, hs, hs, hx, hy)
        if burn:
            sc.draw(FLAME[int(t / 50) % 2], h @ M(0, 0, 0, 1.4, 1.5) @ T(6, 14))
        sc.draw(hand(which), h)


@lru_cache(None)
def _cuff():
    return cut(still('H3'), lambda x, y: y >= 21)


# ── H4 遙控器 ────────────────────────────────────────────────────────────────────────
@lru_cache(None)
def _h4():
    a = still('H4')
    ant, stick = (lambda x, y: (x <= 8) & (y <= 13)), (lambda x, y: (x >= 12) & (x <= 25) & (y <= 15) & ~((y >= 13) & (x < 16)) & ~((y >= 13) & (x > 21)))
    return cut(a, ant, False), cut(a, stick, False), cut(a, lambda x, y: ~ant(x, y) & ~stick(x, y))


class H4(Rig):
    s = 'H4'
    body = {
        'd': B(*IN, (410, -3, -13, -24, .97, 1.06), (520, 0, -20, 10, 1, 1), (640, 3, -12, 24, 1, 1), (DOWN, 0, 1, 0, 1.18, .78), (860, -5, -3, -12, 1, 1), (940, -5, 0, -9, 1.04, .95), (1040, 5, -3, 12, 1, 1), (1120, 4, 0, 8, 1.03, .96), (1220, 0, -1, 0, 1, 1), OFF),
        'w': B((0, 0, 0, 0, 1, 1), (130, 0, 2, 0, 1.15, .8), (253, -8, -7, -16, 1, 1), (380, -8, 0, -8, 1.08, .9), (507, 8, -8, 16, 1, 1), (630, 8, 0, 8, 1.08, .9), (760, -7, -8, -16, 1, 1), (890, -4, 0, -6, 1.08, .9), (1013, 0, -16, 180, 1, 1),
               (1150, 0, -12, 300, 1, 1), (1267, 0, 1, 360, 1.18, .78), (1360, 0, -3, 360, .97, 1.05), (1470, 0, 0, 360, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (200, -2, 0, -4, 1, 1), (400, -2, 0, -4, 1, 1), (520, 2, 0, 5, 1, 1), (760, 2, 0, 5, 1, 1), (900, 0, 0, 0, 1.04, .95), (1020, 0, -1, 0, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        ant, stick, box = _h4()
        sr, ar, al = {
            'd': lambda: (k(t, (0, 0), (110, 14), (230, -12), (410, 34), (520, -10), (640, -34), (DOWN, 0), (850, -36), (950, -34), (1040, 36), (1130, 30), (1210, -10), (1270, 0)),
                          k(t, (0, -34), (110, 26), (230, -20), (410, 42), (520, 0), (640, -42), (DOWN, 34), (860, -30), (960, 24), (1060, -26), (1160, 14), (1240, -5), (1290, 0)), k(t, (0, .7), (110, 1), (310, .8), (430, 1.35), (640, 1.2), (DOWN, .75), (860, 1))),
            'w': lambda: (k(t, (100, 0), (253, -40), (400, -38), (507, 40), (650, 38), (760, -40), (900, -30), (1013, 20), (1150, -20), (1267, 0)),
                          k(t, (0, 0), (150, 20), (253, 44), (380, -20), (507, -44), (630, 20), (760, 44), (900, -24), (1013, 20), (1267, -28), (1360, 18), (1450, 0)), k(t, (0, 1), (150, .7), (253, 1.5), (900, 1.5), (1267, .8), (1380, 1.1), (1470, 1))),
            'j': lambda: (k(t, (60, 0), (200, -34), (400, -32), (520, 34), (760, 32), (880, -12), (980, 5), (1060, 0)), k(t, (60, 0), (200, 22), (300, -12), (400, 0), (520, -24), (640, 14), (760, 0), (880, 12), (1000, -6), (1100, 0)), 1),
        }[tag]()
        if abs(sr) < .4 and abs(ar) < .4 and abs(al - 1) < .01:
            return sc.draw(Piece(still('H4')), m)
        sc.draw(ant, m @ M(6.5, 14.5, ar, 1, al))
        sc.draw(box, m)
        sc.draw(stick, m @ M(19, 16.5, sr))


# ── H5 油壺 ─────────────────────────────────────────────────────────────────────────
@lru_cache(None)
def _h5():
    a = still('H5')
    top, spout = (lambda x, y: (y <= 8) & (x >= 13) & (x <= 25)), (lambda x, y: (x >= 26) & (y <= 12))
    return cut(a, top, False), cut(a, spout, False), cut(a, lambda x, y: ~top(x, y) & ~spout(x, y))


OIL = text(['.##..', '#kk#.', '#hkk#', '#kkk#', '.###.'], {'k': 0xE08A0E, 'h': 0xFDE5C4})


class H5(Rig):
    s = 'H5'
    body = {
        'd': B(*IN, (410, 2, -14, -18, .97, 1.05), (520, 3, -20, 42, 1, 1), (620, 2, -13, 50, 1, 1), (DOWN, 0, 1, 0, 1.18, .78), (820, 0, -3, -6, .97, 1.06), (887, 0, 1, 4, 1.16, .8), (1013, 0, -3, -6, .96, 1.07), (1140, 0, 1, 2, 1.12, .85), (1220, 0, -1, 0, .99, 1.02), OFF),
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, -3, -8, .95, 1.08), (253, 0, 1, 7, 1.2, .74), (380, -1, -6, -10, .95, 1.1), (507, 0, 1, 8, 1.2, .74), (640, -2, -8, -14, .94, 1.12), (760, 0, 1, 9, 1.24, .7), (890, 0, -12, 90, 1, 1), (1013, 0, -18, 200, 1, 1),
               (1140, 0, -12, 310, 1, 1), (1267, 0, 1, 360, 1.2, .76), (1360, 0, -3, 360, .97, 1.05), (1470, 0, 0, 360, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (200, 0, 0, -6, 1, 1), (330, 0, 0, 9, 1.05, .94), (520, 0, 0, 9, 1, 1), (680, 0, 0, -5, 1, 1), (800, 0, 1, 2, 1.08, .9), (920, 0, -1, 0, .98, 1.03), (1050, 0, 0, 0, 1, 1), OFF),
    }
    PUMP = {'d': (887, 1140), 'w': (253, 507, 760), 'j': (330, 800)}

    def parts(self, tag, t, sc, m):
        top, spout, can = _h5()
        down = max(max(0, 1 - abs(t - p) / 90) for p in self.PUMP[tag])
        kick = sum(k(t, (p - 30, 0), (p + 40, -22), (p + 110, 12), (p + 200, 0)) for p in self.PUMP[tag])
        if tag == 'd':
            kick += k(t, (0, 24), (110, -16), (230, 14), (310, 10), (430, -20), (620, 14), (DOWN, 20), (830, 0))
        if down < .05 and abs(kick) < .5:
            sc.draw(Piece(still('H5')), m)
        else:
            sc.draw(top, m @ T(0, round(4 * down)))
            sc.draw(spout, m @ M(26.5, 11.5, kick))
            sc.draw(can, m)
        for p in self.PUMP[tag]:  # 噴出去的油：離開畫布點格就不見
            a = t - p - 20
            if 0 <= a < 330 and tag != 'j':
                x, y = 38 + a * .055, -2 - a * .09 + (a / 100) ** 2 * 3.2
                sc.draw(OIL, T(x - 2, y - 2) @ M(2.5, 2.5, 0, 1 if a < 220 else .7, 1 if a < 220 else .7))


# ── L1 齒輪 ─────────────────────────────────────────────────────────────────────────
class L1(Rig):
    s = 'L1'
    body = {
        'd': B(*IN, (410, 0, -13, 90, .9, 1.08), (460, 0, -18, 130, .24, 1.06), (510, 0, -21, 180, 1, 1), (560, 0, -20, 225, .24, 1), (620, 0, -14, 280, 1, 1), (DOWN, 0, 1, 360, 1.16, .8), (880, -11, 0, 315, 1, 1), (1040, 9, 0, 390, 1, 1), (1170, -3, 0, 350, 1, 1), (1300, 0, 0, 360, 1, 1)),
        'w': B((0, 0, 0, 0, 1, 1), (150, 3, 1, 14, 1.06, .94), (253, -8, -2, -45, 1, 1), (507, -8, 0, 90, 1, 1), (760, -8, 0, 270, 1, 1), (1013, -8, 0, 450, 1, 1), (1080, -6, -9, 510, .95, 1.06), (1160, -2, -13, 600, 1, 1), (1267, 0, 1, 720, 1.18, .78), (1360, 0, -3, 720, .97, 1.05), (1470, 0, 0, 720, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (260, -9, 0, -29, 1, 1), (620, 8, 0, 26, 1, 1), (880, -4, 0, -13, 1, 1), (1080, 2, 0, 6, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        g = Piece(still('L1'))
        h, w = g.a.shape[:2]
        if tag == 'w' and 200 < t < 1130:  # 右下咬上一顆小齒輪，反方向轉
            z = k(t, (200, .1), (300, .62), (1020, .6), (1130, .1))
            turn = self.body['w'](t)[2]
            sc.draw(g, M(w / 2, h / 2, -turn * 1.6 + 11, z, z, 27 + 8, 6))
        sc.draw(g, m)


# ── L2 彈簧 ─────────────────────────────────────────────────────────────────────────
def coil(s, bend):
    """頂蓋和底座不變形，中間的圈整列伸縮；bend＝頂端往旁邊偏幾點"""
    a = still('L2')
    h, w = a.shape[:2]
    cap, base = 8, 5
    mid = h - cap - base
    n = max(4, round(mid * s))
    H = n + cap + base
    rows = list(range(cap)) + [cap + min(mid - 1, int((i + .5) * mid / n)) for i in range(n)] + list(range(h - base, h))
    o = np.zeros((H, w + 60, 4), np.uint8)
    for j, r in enumerate(rows):
        x = 30 + round(bend * ((H - 1 - max(j, cap / 2)) / H) ** 1.7)
        o[j, x:x + w] = a[r]
    return Piece(o, -30, h - H)


class L2(Rig):
    s = 'L2'
    flat = (1, 1)
    body = {
        'd': B((0, 0, 0, 0, 1.1, 1), (110, 0, -3, 0, 1, 1), (310, 0, 0, 0, 1.12, 1), (410, 0, -15, 60, 1, 1), (520, 0, -22, 190, 1, 1), (640, 0, -12, 320, 1, 1), (DOWN, 0, 0, 360, 1.12, 1), (870, 0, -5, 360, 1, 1), (960, 0, 0, 360, 1, 1), (1300, 0, 0, 360, 1, 1)),
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, 0, 0, 1.1, 1), (253, 0, -12, 0, 1, 1), (400, 0, 0, 0, 1, 1), (900, 0, 0, 0, 1.1, 1), (1013, 0, -17, -130, 1, 1), (1140, 0, -14, -270, 1, 1), (1267, 0, 0, -360, 1.12, 1), (1370, 0, -3, -360, 1, 1), (1470, 0, 0, -360, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), OFF),
    }
    S = {'d': ((0, .3), (110, 1.35), (230, .5), (310, .3), (400, 1.55), (520, .75), (640, 1.3), (DOWN, .28), (870, 1.5), (970, .6), (1070, 1.25), (1160, .85), (1240, 1.06), (1300, 1)),
         'w': ((0, 1), (150, .3), (253, 1.65), (400, .45), (507, 1.5), (630, 1.05), (760, 1.5), (900, .3), (1013, 1.4), (1140, .7), (1267, .28), (1370, 1.35), (1450, .8), (1530, 1.05), (1590, 1)),
         'j': ((0, 1), (180, .55), (300, 1.3), (420, .75), (540, 1.15), (900, 1.1), (1020, .8), (1120, 1.08), (1220, 1))}
    BEND = {'d': ((0, 0), (110, 5), (230, -3), (310, 0), (DOWN, 0), (870, -8), (970, 6), (1070, -5), (1160, 3), (1260, 0)),
            'w': ((0, 0), (400, 0), (507, -17), (630, 0), (760, 17), (900, 0), (1267, 0), (1370, 6), (1450, -3), (1540, 0)),
            'j': ((0, 0), (300, 0), (540, -9), (720, 9), (900, -6), (1020, 3), (1150, 0))}

    def parts(self, tag, t, sc, m):
        s, b = k(t, *self.S[tag]), k(t, *self.BEND[tag])
        sc.draw(Piece(still('L2')) if abs(s - 1) < .02 and abs(b) < .5 else coil(s, b), m)


# ── L3 扳手 ─────────────────────────────────────────────────────────────────────────
NUT = text(['...####...', '..#aaaa#..', '.#aabbba#.', '#aab##bba#', '#bb#..#bc#', '#bb#..#bc#', '#bbb##bcc#', '.#bbbccc#.', '..#cccc#..', '...####...'], {'a': 0xFDE5C4, 'b': 0xF0CCA2, 'c': 0xA99076})


class L3(Rig):
    s = 'L3'
    body = {
        'd': B(*IN, (410, -3, -14, 80, 1, 1), (510, 0, -22, 200, 1, 1), (620, 2, -14, 310, 1, 1), (DOWN, 0, 1, 360, 1.14, .82), (840, 0, -3, 360, .98, 1.04), (900, 0, 0, 360, 1, 1), (1300, 0, 0, 360, 1, 1)),
        'w': B((0, 0, 0, 0, 1, 1), (900, 0, 0, 0, 1, 1), (1013, 0, -14, 120, 1, 1), (1140, 0, -14, 260, 1, 1), (1267, 0, 1, 360, 1.14, .82), (1360, 0, -3, 360, .98, 1.04), (1470, 0, 0, 360, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        h, w = still('L3').shape[:2]
        jaw = (w - 10.5, 9.5)
        r = {'d': k(t, (880, 0), (940, 16), (1020, -24), (1080, 14), (1170, -18), (1240, 3), (1290, 0)),
             'w': k(t, (0, 0), (150, 24), (253, -28), (380, 22), (507, -30), (640, 24), (760, -32), (880, 0)),
             'j': k(t, (60, 0), (220, 18), (330, -16), (480, 14), (590, -18), (740, 10), (840, -12), (980, 3), (1080, 0))}[tag]
        a, b = {'d': (880, 1270), 'w': (90, 900), 'j': (100, 1060)}[tag]
        if a <= t < b:  # 卡在開口裡的黃銅螺帽，往回拉的時候才轉
            z = k(t, (a, .2), (a + 70, 1), (b - 70, 1), (b, .2))
            pulls = {'d': ((940, 0), (1020, -60), (1080, -60), (1170, -120)), 'w': ((150, 0), (253, -60), (380, -60), (507, -120), (640, -120), (760, -180)), 'j': ((220, 0), (330, -60), (480, -60), (590, -120), (740, -120), (840, -180))}[tag]
            sc.draw(NUT, T(jaw[0] - 5 + 4, jaw[1] - 5 - 4) @ M(5, 5, k(t, *pulls), z, z))
        sc.draw(Piece(still('L3')), m @ M(*jaw, r))


# ── L4 磁鐵 ─────────────────────────────────────────────────────────────────────────
@lru_cache(None)
def _bolt():
    a = cels('L4-act')[12]
    o = a[53:68, 20:45].copy()
    return Piece(o, -o.shape[1] // 2, -o.shape[0] // 2)


class L4(Rig):
    s = 'L4'
    body = {
        'd': B(*IN, (410, -2, -15, -20, .96, 1.07), (520, 0, -21, 14, 1, 1), (620, 1, -16, -6, 1, 1), (DOWN, 0, 1, 0, 1.16, .8), (840, 0, -5, 6, .97, 1.05), (930, 0, 0, -7, 1, 1), (1030, 0, -2, 6, 1, 1), (1120, 0, 0, -3, 1, 1), (1210, 0, -1, 0, 1, 1), OFF),
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, -4, 10, .97, 1.05), (253, -3, -2, -20, 1, 1), (400, 0, -7, 4, 1, 1), (507, 3, -3, 20, 1, 1), (640, 0, -9, 0, .97, 1.06), (760, 0, -7, 0, 1.04, .96), (1013, 0, -9, 0, 1, 1), (1130, 0, -12, 0, .94, 1.1), (1267, 0, 2, 0, 1.2, .76), (1360, 0, -3, 0, .97, 1.05), (1470, 0, 0, 0, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (180, 0, 0, -9, 1, 1), (400, 0, 0, 9, 1, 1), (600, 0, -2, -5, 1, 1), (760, 0, 1, 0, 1.06, .93), (900, 0, -2, 3, .98, 1.03), (1030, 0, 0, 0, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        h, w = still('L4').shape[:2]
        sh = buzz(t, 760, 1000, 1) if tag == 'w' else 0
        m = T(sh, 0) @ m
        sc.draw(Piece(still('L4')), m)
        pole = lambda x: m @ T(x, h + 2)  # noqa: E731
        b = _bolt()

        def fly(t0, t1, x0, y0, x, r0, r1, off, ex, ey):
            """t0 從 (x0, y0) 被吸過去，t1 貼上磁極 x，off 掉下去往 (ex, ey)"""
            if not t0 <= t < off + 190:
                return
            end = pole(x) @ M(0, 0, r1)
            if t < t1:
                u = ((t - t0) / (t1 - t0)) ** 2
                px, py = end[0, 2], end[1, 2]
                z = min(1, .35 + (t - t0) / 90)
                sc.draw(b, T(x0 + (px - x0) * u, y0 + (py - y0) * u) @ M(0, 0, r0 + (r1 - r0) * u, z, z))
            elif t < off:
                sc.draw(b, end)
            else:
                u = (t - off) / 190
                z = 1 - .7 * u
                sc.draw(b, T(end[0, 2] + ex * u, end[1, 2] + ey * u * u - 5 * u * (1 - u) * 2) @ M(0, 0, r1 + 160 * u, z, z))

        if tag == 'd':
            fly(460, 633, 10, h + 30, w / 2, -200, 0, 1090, 6, 20)
        elif tag == 'w':
            fly(120, 253, -22, h + 4, 6, -160, 80, 1130, -20, 16)
            fly(374, 507, w + 22, h + 4, w - 6, 160, 100, 1130, 20, 16)


# ── S 大紅按鈕 ────────────────────────────────────────────────────────────────────────
class S(Rig):
    s = 'S'
    body = {
        'd': B(*IN, (410, 0, -15, -10, .93, 1.14), (520, 0, -22, 6, 1, 1), (640, 0, -13, 10, 1, 1), (DOWN, 0, 1, 0, 1.2, .76), (850, 0, -6, -5, .95, 1.1), (950, 0, 1, 3, 1.1, .88), (1050, 0, -2, 0, .98, 1.03), (1150, 0, 0, 0, 1.03, .97), OFF),
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, -4, 0, .95, 1.1), (253, 0, 2, 0, 1.24, .7), (380, 0, -14, -12, .94, 1.12), (507, 0, 2, 0, 1.24, .7), (630, 0, -16, 12, .94, 1.12), (760, 0, 2, 0, 1.26, .68), (900, 0, -22, -8, .92, 1.14), (1013, 0, -24, 8, 1.06, 1.06), (1150, 0, -14, 0, 1, 1),
               (1267, 0, 2, 0, 1.22, .72), (1360, 0, -4, 0, .96, 1.07), (1470, 0, 0, 0, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), (150, 0, 1, 0, 1.06, .92), (260, 0, -3, 0, .97, 1.06), (420, 0, 1, 0, 1.1, .88), (560, 0, -2, 0, .98, 1.04), (760, 0, 1, 0, 1.08, .9), (880, 0, -3, 0, .97, 1.05), (1020, 0, 0, 0, 1, 1), OFF),
    }
    LID = {'d': ((0, 'shut'), (110, 'mid'), (230, 'shut'), (380, 'open'), (560, 'mid'), (620, 'shut'), (700, 'mid'), (740, 'open'), (DOWN, 'press'), (850, 'glow'), (950, 'press'), (1030, 'glow'), (1100, 'open'), (1160, 'mid'), (1220, 'rest')),
           'w': ((0, 'rest'), (60, 'mid'), (110, 'open'), (253, 'press'), (350, 'glow'), (507, 'press'), (600, 'glow'), (760, 'press'), (850, 'glow'), (1180, 'open'), (1267, 'shut'), (1350, 'mid'), (1420, 'rest')),
           'j': ((0, 'rest'), (200, 'mid'), (250, 'open'), (420, 'press'), (510, 'glow'), (620, 'open'), (720, 'mid'), (760, 'shut'), (870, 'mid'), (940, 'rest'))}

    def parts(self, tag, t, sc, m):
        which = at(t, *self.LID[tag])
        sc.draw({'rest': lambda: Piece(still('S')), 'shut': lambda: cel('S', 'land', 1), 'mid': lambda: cel('S', 'land', 2), 'open': lambda: cel('S', 'act', 2), 'press': lambda: cel('S', 'act', 6), 'glow': lambda: cel('S', 'act', 8)}[which](), m)


# ── CORE 能量核心 ──────────────────────────────────────────────────────────────────────
@lru_cache(None)
def _core():
    a = still('CORE')
    rgb = a[..., :3].astype(int)
    y, x = np.mgrid[0:30, 0:60]
    pink = (rgb[..., 0] - rgb[..., 1] > 60) & (rgb[..., 2] - rgb[..., 1] > 50)
    ex, ey, fx, fy = 26.5, 28.0, 37.0, 1.5
    L = math.hypot(fx - ex, fy - ey)
    d = ((x + .5 - ex) * (fy - ey) - (y + .5 - ey) * (fx - ex)) / L
    bar = (abs(d) <= 4.6) & ~pink & (a[..., 3] > 0)
    bar |= (a[..., 3] > 0) & ((y < 4) | (y > 25)) & (x > 20) & (x < 43)
    shell = a.copy()
    shell[6:24, 19:44] = np.where((rgb[6:24, 19:44].min(-1) > 245)[..., None] & (x[6:24, 19:44] < 26)[..., None], a[6:24, 19:44], 0)
    shell[:4, 18:45] = 0
    shell[26:, 18:45] = 0
    for yy, c in ((4, (*INK, 255)), (5, (0xB9, 0xC1, 0xBF, 255)), (24, (0xB9, 0xC1, 0xBF, 255)), (25, (*INK, 255))):
        shell[yy, 18:44] = c
    p = np.where(bar[..., None], a, 0).astype(np.uint8)
    yy, xx = np.mgrid[0:18, 0:18] + .5
    q = np.hypot(xx - 9, yy - 9)
    ball = np.zeros((18, 18, 4), np.uint8)
    lit = np.hypot(xx - 6.5, yy - 6.5)
    for on, c in ((q < 8.9, INK), (q < 8, (0x6B, 0x1A, 0x5E)), ((q < 7.2) & (lit < 8.6), (0xD1, 0x36, 0x9B)), ((q < 7) & (lit < 4.8), (0xFF, 0x94, 0xD4)), (lit < 1.9, (0xFD, 0xFD, 0xFD))):
        ball[on] = (*c, 255)
    return Piece(shell), Piece(ball, -9, -9), Piece(p)


class CORE(Rig):
    s = 'CORE'
    body = {
        'd': B(*IN, (410, 0, -10, -10, .97, 1.07), (520, 0, -15, 8, 1, 1), (640, 0, -9, 6, 1, 1), (DOWN, 0, 1, 0, 1.1, .82), (860, 0, -3, -4, .98, 1.05), (970, 0, 0, 3, 1, 1), (1090, 0, -1, -1, 1, 1), OFF),
        'j': B((0, 0, 0, 0, 1, 1), (240, 0, 0, -4, 1, 1), (520, 0, 0, 4, 1, 1), (800, 0, 0, -2, 1, 1), (1000, 0, 0, 0, 1, 1), OFF),
    }

    def parts(self, tag, t, sc, m):
        if t <= 0 and tag == 'j' or t >= 1290:
            return sc.draw(Piece(still('CORE')), m)
        shell, ball, bar = _core()
        if tag == 'd':
            x = k(t, (310, 0), (430, -8), (540, 8), (650, -7), (DOWN, 0), (870, 8), (980, -7), (1100, 5), (1200, -2), (1290, 0))
            y = k(t, (0, 4), (110, -3), (310, 3), (430, -2), (600, 2), (DOWN, 5), (840, -4), (930, 3), (1020, -2), (1120, 1), (1290, 0))
            r, s = k(t, (310, 0), (DOWN, 360), (900, 335), (1040, 372), (1160, 356), (1280, 360)), k(t, (0, .8), (110, 1.05), (310, .84), (430, 1), (700, 1), (DOWN, .76), (850, 1.08), (950, .94), (1050, 1))
        else:
            x = k(t, (0, 0), (280, -9), (580, 9), (850, -6), (1070, 3), (1290, 0))
            y, s = k(t, (0, 0), (140, -2), (280, 1), (430, -3), (580, 1), (720, -2), (850, 1), (1100, 0)), 1 + .05 * math.sin(t / 90)
            r = k(t, (120, 0), (300, -20), (760, 380), (900, 352), (1040, 360))
        sc.draw(ball, m @ T(30 + x, 15 + y) @ M(0, 9 if y > 0 else 0, 0, 2 - s, s) @ M(0, 0, 0, .93, .93))
        sc.draw(shell, m)
        sc.draw(bar, m @ M(31.7, 14.8, r))


# ── W 鋼板 ─────────────────────────────────────────────────────────────────────────
HOT = {(0xC8, 0x32, 0x25): (0xFB, 0x65, 0x38), (0xFB, 0x65, 0x38): (0xFC, 0xAD, 0x13), (0xA0, 0x23, 0x1D): (0xC8, 0x32, 0x25)}


@lru_cache(None)
def plate(hot):
    """hot：點亮的部位（0 掌心、1–3 三根手指），None＝平常"""
    a = still('W').copy()
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    c = a[..., :3].astype(int)
    red = (c[..., 0] - c[..., 2] > 90) & (c[..., 0] - c[..., 1] > 70) & (c[..., 0] > 120)
    zone = np.where(x < 28, 0, np.where(y < 16, 1, np.where(y < 25, 2, 3)))
    for z in hot:
        on = red & (zone == z)
        v = a[on].astype(int)
        v[:, 0], v[:, 1], v[:, 2] = np.minimum(255, v[:, 0] + 60), np.minimum(255, v[:, 1] * 1.3 + 55), np.minimum(255, v[:, 2] + 8)
        # 收回兩個色票色
        pal = np.array([(0xFB, 0x65, 0x38), (0xFC, 0xAD, 0x13)])
        v[:, :3] = pal[np.argmin(((v[:, None, :3] - pal[None]) ** 2).sum(-1), 1)]
        a[on] = v
    return Piece(a)


class W(Rig):
    s = 'W'
    body = {
        'w': B((0, 0, 0, 0, 1, 1), (150, 0, 0, 0, .92, .88), (253, 0, 0, 0, 1.08, 1.1), (380, 0, 0, 0, 1, 1), (507, 0, 0, 0, 1.07, 1.09), (630, 0, 0, 0, 1, 1), (760, 0, 0, 0, 1.07, 1.09), (890, 0, 0, 0, 1, 1), (1013, 0, 0, 0, 1.08, 1.1), (1160, 0, 0, 0, 1, 1)),
        'j': B((0, 0, 0, 0, 1, 1), OFF),
    }

    def frame(self, tag, t):  # 鋼板從中心縮放
        sc = Scene('W')
        dx, dy, rot, sx, sy = self.body[tag](t)
        sc.travel = (0, 0)
        if tag == 'w':
            hot = (0, 1, 2, 3) if any(p <= t < p + 130 for p in (253, 507, 760, 1013)) else ()
        else:
            hot = at(t, (0, ()), (200, (0,)), (330, (0, 1)), (430, (0, 1, 2)), (530, (0, 1, 2, 3)), (760, (1, 2, 3)), (830, (2, 3)), (900, (3,)), (970, ()))
        sc.draw(plate(hot), M(32, 21, rot, sx, sy))
        return sc


RIGS = {r.s: r for r in (H1, H2, H3, H4, H5, L1, L2, L3, L4, S, CORE, W)}


def despeck(o):
    a = np.pad(o[..., 3] > 0, 1)
    n = sum(a[1 + j:a.shape[0] - 1 + j, 1 + i:a.shape[1] - 1 + i].astype(int) for j in (-1, 0, 1) for i in (-1, 0, 1)) - 1
    o[(o[..., 3] > 0) & (n == 0)] = 0
    return o


def act(job):
    """→ (名字, 標籤, [(圖, 中心 x, 中心 y, dx, dy)])"""
    s, tag = job
    rig, rows = RIGS[s](), []
    n = round(END[tag] / STEP)
    for i in range(n + 1):
        t = i * STEP
        if i == n or (tag != 'd' and i == 0):  # 頭尾就是盤面上的那張圖
            sc = Scene(s)
            sc.draw(Piece(still(s)))
            sc.travel = (0, 0)
        else:
            sc = rig.frame(tag, t)
        o = despeck(sc.o)
        ys, xs = np.nonzero(o[..., 3])
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        assert y0 > 0 and x0 > 0 and y1 < N and x1 < N, (s, tag, round(t), '畫出畫布')
        rows.append((np.ascontiguousarray(o[y0:y1, x0:x1]), int(C - x0), int(C - y0), *sc.travel))
    return s, tag, rows


def in_palette(a, pal):
    """自己取的顏色收回本款色票裡最近的"""
    c, back = np.unique(a[..., :3].reshape(-1, 3), axis=0, return_inverse=True)
    near = pal[np.argmin(((c[:, None].astype(int) - pal[None]) ** 2).sum(-1), 1)].astype(np.uint8)
    o = np.dstack([near[back.ravel()].reshape(*a.shape[:2], 3), a[..., 3]])
    o[o[..., 3] == 0] = 0
    return np.ascontiguousarray(o)


def _init(load, frames):
    setup(load, frames)


def build(load, frames, names=None, tags='dwj'):
    """→ {(名字, 標籤): rows}"""
    jobs = [(s, tag) for s, r in RIGS.items() for tag in r.body if tag in tags and (not names or s in names)]
    with Pool(8, _init, (load, frames)) as p:
        got = p.map(act, jobs, chunksize=1)
    hexes = json.loads((Path(__file__).resolve().parents[1] / 'palette_mecha.json').read_text(encoding='utf-8'))
    pal = np.array([[int(str(v).lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)] for v in hexes.values()])
    return {(s, tag): [(in_palette(r[0], pal), *r[1:]) for r in rows] for s, tag, rows in got}


def sheet(acts, out):
    out.mkdir(parents=True, exist_ok=True)
    for (s, tag), rows in acts.items():
        cw, ch, cols = 92, 104, 14
        pick = rows[::1]
        im = Image.new('RGB', (cols * cw, -(-len(pick) // cols) * ch), (30, 44, 48))
        for i, (a, ax, ay, dx, dy) in enumerate(pick):
            x, y = i % cols * cw + cw // 2, i // cols * ch + ch // 2 + 8
            im.paste((44, 70, 66), (x - 32, y - 21, x + 32, y + 21))
            g = Image.fromarray(a)
            im.paste(g, (x - ax + dx, y - ay + dy), g)
        im = im.resize((im.width * 3 // 2, im.height * 3 // 2), 0)
        im.save(out / f'{s}_{tag}.png')


if __name__ == '__main__':
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
    import build_mecha_game as g
    a = build(g.load, g.frames, sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else None, sys.argv[3] if len(sys.argv) > 3 else 'dwj')
    seen = {r[0].tobytes() + bytes(str(r[0].shape), 'ascii'): r[0].shape for v in a.values() for r in v}
    print(len(a), '個動作', len(seen), '張不同的圖', round(sum(h * w for h, w, _ in seen.values()) * 4 / 1e6, 1), 'MB')
    sheet(a, Path(sys.argv[1]))
