"""獎圖拆件演出（2027-01-02，做法參考殭屍圍城 zombie_symbol_parts.py，戲碼是本款自己的）：贓物想逃跑。

    python design/cels/heist_capers.py out.png H1_d,H1_w [欄數 倍率]    # 一段動作逐格檢查

標籤：w 中獎（1.3 秒）、d 每次停輪（1.3 秒，沒中獎也演）、j 待機（約 1 秒）。30 fps，走位、旋轉、擠壓全部重畫在同一個點格。
停輪的時間：轉輪停下後整排還會彈約 0.35 秒，所以 0–330 砸扁蓄力 → 330–760 跳起來演自己的戲 → 760 一定落地（DOWN）→ 留在格子裡的餘波。
座標：格子中心是 (0, 0)，y 往下；零件來自 treasures.mjs 的 p_*，放在 (0, 0) 就是靜止圖上的位置。
build_heist_game.symbols() 呼叫 build()。
"""
import base64
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PAL = {k: (*(int(v[i:i + 2], 16) for i in (1, 3, 5)), 255) for k, v in json.loads((HERE.parent / 'palette_heist.json').read_text(encoding='utf-8')).items()}
C = 184
H = C // 2
YY, XX = np.mgrid[0:C, 0:C] + 0.5
XX, YY = XX - H, YY - H
STEP = 1000 / 30
DOWN = 760
END = 1300
TAU = 2 * np.pi
OBJECTS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4']
VAULTS = ['V1', 'V2', 'V3']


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


def hop(t, a, b, h):
    u = (t - a) / (b - a)
    return -4 * h * u * (1 - u) if 0 < u < 1 else 0.0


def sway(t, t0, period, amp, fade):
    return 0.0 if t < t0 else float(amp * np.sin((t - t0) / period * TAU) * np.exp(-(t - t0) / fade))


def ss(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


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


PART = {}


@lru_cache(maxsize=256)
def big(key):
    return epx(epx(epx(PART[key])))


def M(x=0, y=0, rot=0, sx=1, sy=1, at=(0, 0), bend=0, tall=36):
    """一層動作：繞 at 擠壓、彎曲（由 at 往上算）、旋轉，再平移"""
    return dict(x=x, y=y, rot=rot, sx=sx, sy=sy, at=at, bend=bend, tall=tall)


class Shot:
    def __init__(self, t):
        self.t = t
        self.cv = np.zeros((C, C, 4), np.uint8)
        self.lift = 0  # 離底牌多高，影子用

    def put(self, key, *ms, clip=None, flip=False):
        """ms 由內到外；全是整數平移就直接貼，不重新取樣"""
        a = PART[key]
        h, w = a.shape[:2]
        if all(abs((m['rot'] + 180) % 360 - 180) < 0.7 and abs(m['sx'] - 1) < 0.012 and abs(m['sy'] - 1) < 0.012 and abs(m['bend']) < 0.4 for m in ms):
            dx, dy = round(sum(m['x'] for m in ms)), round(sum(m['y'] for m in ms))
            g = np.zeros_like(self.cv)
            y0, x0 = H - h // 2 + dy, H - w // 2 + dx
            s = a[:, ::-1] if flip else a
            yy, xx = np.nonzero(s[..., 3])
            ok = (yy + y0 >= 0) & (yy + y0 < C) & (xx + x0 >= 0) & (xx + x0 < C)
            g[yy[ok] + y0, xx[ok] + x0] = s[yy[ok], xx[ok]]
        else:
            x, y = XX, YY
            for m in reversed(ms):
                (ax, ay), r = m['at'], np.deg2rad(m['rot'])
                u, v = x - ax - round(m['x']), y - ay - round(m['y'])
                u, v = u * np.cos(r) + v * np.sin(r), -u * np.sin(r) + v * np.cos(r)
                v = v / m['sy']
                u = (u - m['bend'] * np.clip(-v / m['tall'], 0, 1.5) ** 1.6) / m['sx']
                x, y = u + ax, v + ay
            if flip:
                x = -x
            b = big(key)
            ix, iy = np.floor((x + w / 2) * 8 + 1e-6).astype(int), np.floor((y + h / 2) * 8 + 1e-6).astype(int)
            ok = (ix >= 0) & (iy >= 0) & (ix < w * 8) & (iy < h * 8)
            g = np.zeros_like(self.cv)
            g[ok] = b[iy[ok], ix[ok]]
        on = g[..., 3] > 0
        if clip is not None:
            on &= clip
        self.cv[on] = g[on]

    def set(self, m, c):
        self.cv[m] = PAL[c]

    def under(self, m, c):
        self.cv[m & (self.cv[..., 3] == 0)] = PAL[c]

    def disc(self, x, y, r, c, k=1.0):
        self.set(np.hypot(XX - x, (YY - y) / k) < r, c)

    def band(self, pts, w, base, light=None, rim='ink0'):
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
        if rim:
            self.set(best < w / 2 + 1, rim)
        self.set(best < w / 2, base)
        if light:
            self.set((best < w / 2) & (side > w * 0.1), light)

    def coin(self, x, y, turn):
        """一枚金幣；turn 是翻面角（弧度）"""
        x, y = round(x), round(y)
        k = max(0.3, abs(np.cos(turn)))
        d = np.hypot((XX - x) / k, YY - y)
        self.set(d < 5.2, 'ink0')
        self.set(d < 4.2, 'gold0')
        self.set((np.hypot((XX - x + 0.8) / k, YY - y + 0.8) < 3.4) & (d < 4.2), 'gold1')
        if k > 0.6:
            self.set((abs(XX - x) < 1) & (abs(YY - y) < 2), 'orange1')

    def bill(self, x, y, turn):
        """一張鈔票；turn 翻面"""
        x, y = round(x), round(y)
        h = max(1.2, 3.6 * abs(np.cos(turn)))
        tilt = 1.6 * np.sin(turn)
        u, v = XX - x, YY - y + tilt * (XX - x) / 7
        self.set((abs(u) < 7.5) & (abs(v) < h + 1), 'ink0')
        self.set((abs(u) < 6.5) & (abs(v) < h), 'green')
        self.set((abs(u) < 6.5) & (abs(v) < h) & (v < 0), 'green2')
        if h > 2.4:
            self.set(np.hypot(u, v) < 1.7, 'cream')

    def puffs(self, balls, light='steel3', shade='steel2', hi='white'):
        balls = [(round(x * 2) / 2, round(y * 2) / 2, r) for x, y, r in balls if r > 0.7]
        if not balls:
            return
        d = np.min([np.hypot(XX - x, YY - y) - r for x, y, r in balls], 0)
        self.set(d < 1, 'ink1')
        self.set(d < 0, shade)
        self.set((np.min([np.hypot(XX - x + 0.22 * r, YY - y + 0.28 * r) - 0.78 * r for x, y, r in balls], 0) < 0) & (d < 0), light)
        self.set((np.min([np.hypot(XX - x + 0.4 * r, YY - y + 0.45 * r) - 0.32 * r for x, y, r in balls], 0) < 0) & (d < 0), hi)

    def rays(self, x, y, turn, r0, r1, n, width, colors):
        """寶石折射出來的光：繞著中心轉的色帶，畫在最底層，邊緣隔點淡出"""
        d, a = np.hypot(XX - x, YY - y), np.arctan2(YY - y, XX - x)
        k = ((a - turn) / TAU * n) % 1
        beam = (k < width) & (d > r0) & (d < r1)
        which = np.floor((a - turn) / TAU * n).astype(int) % len(colors)
        thin = d > r0 + (r1 - r0) * 0.6
        grid = (np.floor(XX) + np.floor(YY)) % 2 == 0
        for i, c in enumerate(colors):
            self.under(beam & (which == i) & (~thin | grid), c)


# ── 停輪共用的身體曲線 ────────────────────────────────────────────────
def squash(t, foot, more=1.0):
    """砸扁 → 小彈 → 蹲低 → 起跳拉長 → 落地壓扁 → 回彈"""
    sx = kf(t, (0, 1.2), (110, .95), (230, 1.13), (305, 1.17), (385, .9), (480, 1), (735, 1), (760, 1.17), (850, .95), (945, 1.05), (1050, 1))
    sy = kf(t, (0, .72), (110, 1.07), (230, .8), (305, .76), (385, 1.14), (480, 1), (735, 1), (760, .76), (850, 1.08), (945, .94), (1050, 1))
    return M(sx=1 + (sx - 1) * more, sy=1 + (sy - 1) * more, at=(0, foot))


def leap(t, h):
    return kf(t, (0, 0), (110, -3), (210, 0)) + hop(t, 330, DOWN, h) + hop(t, 770, 920, 4)


# ── 金條：上面那條翻圈上天，下面兩條互換位置，像猜杯子 ─────────────────
BARS = {'T': (0, 0), 'L': (-10, 13), 'R': (10, 13)}


def bar(s, x, y, rot=0, sq=None):
    """(x, y) 是金條中心在靜止圖上的位移（以頂上那條為 0, 0）；金條中心在 (-1, -5)"""
    s.put('p_H1_bar', *( [sq] if sq else []), M(x=x, y=y, rot=rot, at=(-1, -5)))


def h1_d(s):
    t = s.t
    flat = kf(t, (0, 1), (110, -.3), (230, .7), (310, .9), (380, 0))
    sq = M(sx=1 + .12 * flat, sy=1 - .2 * flat, at=(-1, 2))
    u = ss(t, 345, 700)
    arc = hop(t, 335, 720, 13)
    under = hop(t, 335, 720, 4)
    land = hop(t, 725, 830, 3)
    bar(s, -10 + 20 * u, 13 + arc + land, 0, sq)      # 左邊那條從上面翻過去
    bar(s, 10 - 20 * u, 13 + under + land, 0, sq)     # 右邊那條貼地滑過來
    y = flat * 3 + kf(t, (0, 0), (110, -4), (230, 0)) + hop(t, 325, DOWN, 31)
    rot = kf(t, (330, 0), (DOWN - 20, 360)) + sway(t, DOWN, 210, 15, 170)
    bar(s, 0, y + hop(t, 765, 880, 5), rot, sq)
    s.lift = max(0, -arc)


def h1_w(s):
    """三條輪流拋接兩圈，一條一條疊回去，最後整堆蹦一下"""
    t = s.t
    flat = kf(t, (0, 0), (90, 1), (170, 0))
    sq = M(sx=1 + .14 * flat, sy=1 - .22 * flat, at=(-1, 2))
    home = {'L': (870, 0), 'R': (770, 1), 'T': (980, 2)}
    for k in ('L', 'R', 'T'):
        end, i = home[k]
        bx, by = BARS[k]
        if t < 170:
            bar(s, bx, by + flat * (3 if k == 'T' else 0), 0, sq)
            continue
        a = (t - 170) / 560 * TAU + {'L': 0, 'R': 2.1, 'T': 4.2}[k]
        ox, oy = 17 * np.cos(a + np.pi), -13 - 15 * np.sin(a)
        go, back = ss(t, 170, 290), ss(t, end - 170, end)
        x = bx + (ox - bx) * go * (1 - back)
        y = by + (oy - by) * go * (1 - back) + hop(t, end, end + 110, 4)
        rot = (t - 170) / 560 * 360 * go * (1 - back)
        last = hop(t, 1060, 1200, 9 if k == 'T' else 4)
        bar(s, x, y + last, rot if back < 1 else sway(t, end, 180, 9, 110))
    s.lift = 14 * ss(t, 170, 290) * (1 - ss(t, 780, 900))


def h1_j(s):
    t = s.t
    y = hop(t, 250, 620, 12)
    d = kf(t, (0, 0), (190, 1), (270, 0))
    bar(s, -10 - round(hop(t, 250, 620, 2) * -1), 13)
    bar(s, 10 + round(hop(t, 250, 620, 2) * -1), 13)
    bar(s, 0, y + 2 * d, kf(t, (260, 0), (600, 360)) + sway(t, 620, 200, 11, 160))


# ── 鑽石：高速自轉升空，落地用尖端站著像陀螺，晃到停 ───────────────────
def gem(s, turn, *ms):
    c = np.cos(turn)
    w = int(np.clip(round(19 * abs(c)), 2, 21))
    s.put(f'p_H2_w{w}', *ms, flip=c < 0)


TIP = (-1, 17)


def h2_d(s):
    t = s.t
    turn = kf(t, (290, 0), (700, 3 * TAU), (1060, 4.5 * TAU), (1250, 5 * TAU))
    lean = sway(t, DOWN, 260, 19, 230) + kf(t, (330, 0), (430, -8), (640, 6), (740, 0))
    y = leap(t, 27)
    s.lift = -y
    gem(s, turn, squash(t, 17), M(y=y, rot=lean, at=TIP))


def h2_w(s):
    """兩段跳，越轉越快，最高點折射出光，倒著鑽下來再彈正"""
    t = s.t
    turn = kf(t, (60, 0), (360, 2 * TAU), (760, 5.5 * TAU), (980, 6.5 * TAU), (1180, 7 * TAU))
    y = hop(t, 90, 380, 13) + kf(t, (400, 0), (560, -27), (790, -27), (900, 0)) + hop(t, 905, 1060, 8) + hop(t, 1060, 1160, 3)
    f = kf(t, (0, 0), (70, 1), (140, -.5), (250, 0), (375, 0), (395, 1), (460, -.6), (560, 0), (885, 0), (905, 1.1), (970, -.3), (1050, .4), (1120, 0))
    rot = kf(t, (400, 0), (560, -14), (680, 14), (790, 0)) + sway(t, 905, 200, 10, 130)
    k = 1 + .22 * (ss(t, 420, 600) - ss(t, 790, 890))
    gem(s, turn, M(sx=k * (1 + .17 * f), sy=k * (1 - .24 * f), at=TIP), M(y=y, rot=rot, at=TIP))
    if 520 < t < 850:
        r = 30 * ss(t, 520, 640) * (1 - ss(t, 770, 850))
        s.rays(0, y, t / 300, 17, 17 + r, 7, .26, ['cyan2', 'blue', 'purple2', 'cyan1', 'blue', 'purple1', 'cyan2'])
    s.lift = -y


def h2_j(s):
    t = s.t
    gem(s, kf(t, (140, 0), (700, TAU), (900, TAU)), M(y=hop(t, 180, 560, 9), rot=sway(t, 560, 240, 9, 170), at=TIP))


# ── 腕錶：錶帶當翅膀拍三下飛起來，落地鬧鈴響 ─────────────────────────
def watch(s, hands, *ms, top=0, bot=0, lid=True):
    """top／bot：錶帶往外甩的角度；ms 是整支錶的動作"""
    s.put('p_H3_top', M(rot=top, at=(-1, -9)), *ms)
    s.put('p_H3_bottom', M(rot=bot, at=(-1, 9)), *ms)
    s.put(f'p_H3_case{int(round(hands)) % 24}' if lid else 'p_H3_back', *ms)


def h3_d(s):
    t = s.t
    flap = np.sin((t - 330) / 145 * TAU) * (330 < t < DOWN) * kf(t, (330, 1), (DOWN, .7))
    y = leap(t, 24) + (2.5 * flap if 330 < t < DOWN else 0)
    ring = (1 if int((t - 850) / 42) % 2 else -1) * kf(t, (850, 1), (1150, .25)) if 850 <= t < 1160 else 0
    body = M(x=ring * 3, y=y - abs(ring) * 2, rot=ring * 11 + kf(t, (330, 0), (460, -9), (620, 9), (DOWN, 0)))
    hands = kf(t, (300, 0), (720, 48), (1160, 72))
    a = kf(t, (330, 0), (400, 62), (690, 62), (DOWN, 0))
    watch(s, hands, squash(t, 20), body, top=a * (.35 + .65 * flap), bot=-a * (.35 + .65 * flap))
    if ring:
        for side in (-1, 1):
            for k in (0, 1):
                r = 21 + 5 * k + (int(t / 42) % 2) * 2
                d, v = np.hypot(XX, YY + 2), np.arctan2(YY + 2, side * XX)
                s.under((abs(d - r) < 1.1) & (abs(v + .5) < .36), 'gold1' if k == 0 else 'cream')
    s.lift = -y


def coil(s, x0, y0, x1, y1, n=7, w=7):
    pts = [(x0, y0)]
    for i in range(1, 2 * n):
        u = i / (2 * n)
        pts.append((x0 + (x1 - x0) * u + (w if i % 2 else -w), y0 + (y1 - y0) * u))
    s.band(pts + [(x1, y1)], 2, 'steel2', 'steel3')


def h3_w(s):
    """錶面彈開，發條把錶盤頂上天左右甩，轉兩圈收回去扣上"""
    t = s.t
    f = kf(t, (0, 0), (90, 1), (160, 1), (230, -.5), (330, 0), (900, 0), (950, 1.1), (1030, -.4), (1110, 0))
    base = M(sx=1 + .13 * f, sy=1 - .18 * f, at=(0, 20))
    jump = M(y=hop(t, 1000, 1160, 6), rot=sway(t, 950, 170, 9, 130), at=(0, 20))
    out = kf(t, (170, 0), (290, 1.12), (380, .95), (460, 1.02), (800, 1), (930, 0))
    if out > .02:
        watch(s, 0, base, jump, lid=False)
        x = 15 * np.sin((t - 230) / 380 * TAU) * out
        y = -30 * out + 5 * abs(np.sin((t - 230) / 380 * TAU)) * out
        coil(s, -1, 0, -1 + x, y + 9)
        s.put(f'p_H3_case{int(t / 22) % 24}', M(x=x, y=y, rot=x * 1.9, at=(-1, -1)))
        s.lift = 0
    else:
        watch(s, kf(t, (930, 0), (1200, 24)), base, jump)


def h3_j(s):
    t = s.t
    a = 26 * np.sin((t - 200) / 190 * TAU) * (200 < t < 770) * kf(t, (200, 1), (770, .3))
    watch(s, kf(t, (150, 0), (900, 24)), M(y=hop(t, 200, 490, 6) + hop(t, 490, 770, 3)), top=a, bot=-a)


# ── 珠寶盒：盒蓋啪地關上、項鍊竄出來像蛇，被一口吞回去 ─────────────────
PEARLS = [(x, y) for x, y in ((-13, -5), (-12, 0), (-9, 4), (-5, 6))]
NECK = PEARLS + [(0, 9)] + [(-x, y) for x, y in reversed(PEARLS)]


def chain(s, pts, *ms):
    """pts：九顆的位置（第 5 顆是墜子），盒子的 ms 之外另外排"""
    for i, (x, y) in enumerate(pts):
        if i != 4:
            s.put('p_H4_pearl', M(x=x, y=y), *ms)
    s.put('p_H4_gem', M(x=pts[4][0], y=pts[4][1] - 7), *ms)


def case(s, lid, *ms):
    """lid 0 全開 … 12 快關上 … 13 關緊"""
    s.put('p_H4_shut' if lid > 12.4 else f'p_H4_box{int(np.clip(round(lid), 0, 12))}', *ms)


def h4_d(s):
    t = s.t
    lid = kf(t, (0, 4), (90, 13), (330, 13), (390, 0), (660, 0), (740, 13), (930, 13), (1010, 3), (1090, 0))
    rattle = (1 if int(t / 40) % 2 else -1) * (2 if 150 < t < 320 else 1.5 if 800 < t < 920 else 0)
    y = leap(t, 13)
    body = M(x=rattle, y=y, rot=rattle * 2)
    sq = squash(t, 19)
    case(s, lid, sq, body)
    s.lift = -y
    if lid > 12.4:
        return
    if 330 < t < 760:  # 整條竄出去，扭著往上，再被吸回盒裡
        up = kf(t, (345, 0), (520, 1), (590, 1), (735, 0))
        pts = []
        for i in range(9):
            k = (8 - i) / 8
            pts.append((9 * np.sin(k * 5.5 + t / 75) * up * (.4 + k) + 1, y + 6 - 44 * up * k))
        for i, (px, py) in enumerate(pts):
            if i:
                s.put('p_H4_pearl', M(x=px, y=py))
        s.put('p_H4_gem', M(x=pts[0][0], y=pts[0][1] - 7, rot=14 * np.sin(t / 75)))
    else:
        drop = kf(t, (930, 7), (1020, -5), (1100, 1), (1170, 0))
        chain(s, [(x, max(y0, -2 - 0 * i) + drop * (1 if i == 4 else .6)) for i, (x, y0) in enumerate(NECK)] if t < 1090 else NECK, sq, body)


def h4_w(s):
    """項鍊飛出來在頭上轉兩圈，盒子跟著跳、張嘴等，接住、關上、再開"""
    t = s.t
    lid = kf(t, (0, 0), (90, 9), (170, 0), (880, 0), (950, 13), (1080, 13), (1150, 2), (1210, 0))
    f = kf(t, (0, 0), (90, 1), (170, -.5), (260, 0), (940, 0), (955, 1.1), (1040, -.4), (1120, 0))
    y = hop(t, 180, 390, 5) + hop(t, 410, 620, 5) + hop(t, 640, 850, 5) + hop(t, 1000, 1110, 5)
    sq, body = M(sx=1 + .13 * f, sy=1 - .2 * f, at=(0, 19)), M(y=y, rot=kf(t, (180, 0), (280, -7), (390, 0), (510, 7), (620, 0), (740, -7), (850, 0)), at=(0, 19))
    case(s, lid, sq, body)
    if lid > 12.4:
        return
    go, back = ss(t, 120, 300), ss(t, 780, 920)
    k = go * (1 - back)
    if k <= 0:
        chain(s, NECK, sq, body)
        return
    a0 = (t - 120) / 330 * TAU
    ring = []
    for i, (x, y0) in enumerate(NECK):
        a = a0 + i / 9 * TAU
        ring.append((x + (20 * np.cos(a) - x) * k, y0 + (-31 + 8 * np.sin(a) - y0) * k, np.sin(a)))
    for i in sorted(range(9), key=lambda i: ring[i][2]):
        s.put('p_H4_gem' if i == 4 else 'p_H4_pearl', M(x=ring[i][0], y=ring[i][1] - (7 if i == 4 else 0)))


def h4_j(s):
    t = s.t
    lid = kf(t, (120, 0), (260, 6), (330, 6), (420, 0), (520, 4), (600, 0))
    case(s, lid, M(y=hop(t, 330, 520, 3)))
    b = hop(t, 340, 640, 7) + hop(t, 640, 800, 2)
    chain(s, [(x, y + b * (1 if i == 4 else .25 + .5 * abs(4 - abs(i - 4)) / 4)) for i, (x, y) in enumerate(NECK)])


# ── 四顆寶石鎖盤：寶石各用各的方式逃出底座 ───────────────────────────
def rim(s, n, k, *ms):
    s.put(f'p_L{n}_rim{int(round(k)) % 6}', *ms)


def jolt(t, t0, a=1.0):
    """寶石撞回底座，整個鎖盤被撞扁再彈回"""
    f = kf(t, (t0 - 1, 0), (t0 + 15, 1), (t0 + 95, -.45), (t0 + 185, .25), (t0 + 270, 0)) * a
    return M(sx=1 + .15 * f, sy=1 - .2 * f, at=(0, 18))


def sock(t):
    """鎖盤自己的停輪：砸扁、蹲、等寶石回來"""
    f = kf(t, (0, 1), (110, -.3), (230, .7), (305, .9), (375, -.3), (460, 0))
    return M(sx=1 + .15 * f, sy=1 - .2 * f, at=(0, 18))


def l1_d(s):  # 紅寶石：滾出來沿著外圈跑一圈，像輪盤的珠子
    t = s.t
    k = kf(t, (330, 0), (DOWN, 24), (1080, 32))
    rim(s, 1, k, sock(t), jolt(t, DOWN), M(rot=sway(t, DOWN, 200, 8, 150)))
    a = -np.pi / 2 + kf(t, (345, 0), (660, TAU), (700, TAU))
    r = kf(t, (320, 0), (400, 21), (640, 21), (DOWN, 0))
    x, y = r * np.cos(a), r * .92 * np.sin(a) - 1 * (r > 1)
    s.put('p_L1_gem', sock(t), M(rot=kf(t, (330, 0), (700, 420), (DOWN, 360)), at=(-1, 0)), M(x=x, y=y + sway(t, DOWN, 190, 2.4, 130)))
    s.lift = 0


def l1_w(s):  # 彈珠台：在底牌四邊彈來彈去，鎖盤轉到底，最後一桿進洞
    t = s.t
    rim(s, 1, kf(t, (60, 0), (900, 60), (1150, 72)), jolt(t, 50, .7), jolt(t, 930, 1.3), M(rot=sway(t, 930, 190, 12, 150)))
    way = [(70, 0, 0), (190, 24, -15), (330, -24, -22), (470, 25, 9), (610, -25, 13), (760, 0, -36), (930, 0, 0)]
    x, y = (float(np.interp(t, [p[0] for p in way], [p[i] for p in way])) for i in (1, 2))
    y += hop(t, 190, 330, 6) + hop(t, 470, 610, 7)
    near = min((abs(t - p[0]), i) for i, p in enumerate(way[1:-2], 1))
    f = max(0, 1 - near[0] / 45) * (near[1] < 5)
    s.put('p_L1_gem', M(sx=1 - .22 * f, sy=1 + .14 * f), M(rot=kf(t, (70, 0), (930, 1080)), at=(-1, 0)), M(x=x, y=y + hop(t, 935, 1080, 5)))


def l1_j(s):
    t = s.t
    rim(s, 1, kf(t, (150, 0), (700, 12), (900, 12)))
    a = -np.pi / 2 + kf(t, (150, 0), (800, TAU))
    r = kf(t, (120, 0), (260, 5), (700, 5), (860, 0))
    s.put('p_L1_gem', M(x=r * np.cos(a), y=r * np.sin(a)))


def l2_d(s):  # 藍寶石：像骰子拋起來翻兩圈，用尖角站住，再倒進底座
    t = s.t
    rim(s, 2, kf(t, (330, 0), (DOWN, 6)), sock(t), jolt(t, DOWN, .7), jolt(t, 950, .8))
    rot = kf(t, (330, 0), (700, 405), (DOWN, 405), (860, 399), (930, 360)) + (sway(t, DOWN, 120, 7, 90) if t < 870 else 0)
    y = kf(t, (0, 0), (110, -3), (230, 0)) + hop(t, 325, DOWN, 30) + kf(t, (DOWN - 90, 0), (DOWN, -5), (870, -5), (945, 0)) + hop(t, 950, 1060, 3)
    s.put('p_L2_gem', sock(t), M(rot=rot, at=(0, 0)), M(x=kf(t, (330, 0), (540, 5), (DOWN, 0)), y=y))
    s.lift = 0


def l2_w(s):  # 魔術方塊：切成四塊飛開繞一圈，啪地拼回去
    t = s.t
    rim(s, 2, kf(t, (100, 0), (1000, 30), (1100, 36)), jolt(t, 60, .7), jolt(t, 900, 1.3))
    out = kf(t, (110, 0), (300, 1), (640, 1), (900, 0))
    lift = kf(t, (110, 0), (330, -12), (700, -14), (900, 0)) + hop(t, 930, 1100, 7)
    if out < .01:
        s.put('p_L2_gem', M(y=lift, sx=1 + .1 * hop(t, 930, 1100, -1) * 0))
        return
    a = kf(t, (110, 0), (900, 450 - 90))
    for q, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        r, b = 13 * out, np.deg2rad(a + 45 + 90 * q + 180)
        s.put(f'q{q}', M(rot=a * 1 + 0, at=(sx * 5, sy * 5)), M(x=r * 1.5 * np.cos(b) + 5 * sx * (out * -1 + 0), y=lift + r * 1.5 * np.sin(b) + 5 * sy * (out * -1 + 0)))


def l2_j(s):
    t = s.t
    rim(s, 2, 0)
    s.put('p_L2_gem', M(rot=kf(t, (200, 0), (560, 90)), at=(0, 0)), M(y=hop(t, 170, 600, 12) + hop(t, 600, 740, 3)))


def l3_d(s):  # 祖母綠：當火箭射出去，掉頭俯衝插回來
    t = s.t
    rim(s, 3, 0, sock(t), jolt(t, DOWN, 1.15), M(y=hop(t, 790, 920, 4)))
    y = kf(t, (0, 0), (110, -3), (230, 2), (320, 3)) * (t < 330) + kf(t, (330, 3), (510, -37), (590, -36), (DOWN, 0))
    rot = kf(t, (500, 0), (600, 180), (700, 180), (DOWN - 10, 360))
    if 345 < t < 560:
        b = [(3 * np.sin(i * 2.4), y + 15 + i * 6, (5.5 - i) * (1 - ss(t, 470, 560))) for i in range(5) if y + 15 + i * 6 < 24]
        s.puffs(b, 'green2', 'green', 'white')
    s.put('p_L3_gem', sock(t), M(rot=rot, at=(0, 3)), M(y=y + hop(t, 790, 920, 4) + hop(t, 930, 1030, 2)))
    s.lift = 0


def l3_w(s):  # 鑽頭：轉著撞三下，鎖盤被撞得跳起來，第三下衝上天再插回來
    t = s.t
    hits = [250, 430, 610]
    j = [jolt(t, h, .8) for h in hits] + [jolt(t, 980, 1.4)]
    ry = sum(hop(t, h, h + 150, 5) for h in hits) + hop(t, 1000, 1150, 7)
    rim(s, 3, 0, *j, M(y=ry))
    y = kf(t, (60, 0), (170, -17), (250, 0), (340, -17), (430, 0), (520, -17), (610, 0), (790, -42), (850, -42), (980, 0)) + hop(t, 1000, 1150, 7)
    wide = abs(np.cos(kf(t, (60, 0), (980, 7 * np.pi)))) if 60 < t < 980 else 1
    rot = 180 * (ss(t, 100, 170) - ss(t, 620, 700)) + 180 * (ss(t, 800, 860) - ss(t, 900, 970))
    if 620 < t < 900:
        b = [(3 * np.sin(i * 2.4), y + 15 + i * 7, (6 - i) * (1 - ss(t, 780, 900))) for i in range(6) if y + 15 + i * 7 < 24]
        s.puffs(b, 'green2', 'green', 'white')
    s.put('p_L3_gem', M(sx=max(.3, wide), at=(0, 3)), M(rot=rot, at=(0, 3)), M(y=y))


def l3_j(s):
    t = s.t
    rim(s, 3, 0, jolt(t, 560, .5))
    wide = abs(np.cos(kf(t, (170, 0), (560, 2 * np.pi))))
    s.put('p_L3_gem', M(sx=max(.3, wide), at=(0, 3)), M(y=kf(t, (100, 0), (360, -13), (560, 0)) + hop(t, 570, 690, 3)))


def l4_d(s):  # 星星：當飛鏢甩出去，繞一圈飛回來插回底座
    t = s.t
    rim(s, 4, kf(t, (330, 0), (DOWN, 10), (1060, 18)), sock(t), jolt(t, DOWN), M(rot=-sway(t, DOWN, 210, 9, 150)))
    u = kf(t, (330, 0), (DOWN, 1))
    a = np.pi * .75 - TAU * u
    x, y = 27 * np.sin(np.pi * u) * np.cos(a + .2), -30 * np.sin(np.pi * u) * abs(np.sin(np.pi * u * .9)) + 9 * np.sin(TAU * u)
    spin = kf(t, (320, 0), (DOWN, 1080), (1100, 1224))
    k = 1 + .16 * np.sin(np.pi * u)
    for j in range(5, 0, -1):
        v = max(0, u - .03 * j)
        if 0 < u < 1 and v > 0:
            a2 = np.pi * .75 - TAU * v
            px, py = 27 * np.sin(np.pi * v) * np.cos(a2 + .2), -30 * np.sin(np.pi * v) * abs(np.sin(np.pi * v * .9)) + 9 * np.sin(TAU * v)
            s.disc(px, py, 5 - .6 * j, ['gold0', 'orange2', 'orange1', 'orange0', 'red0'][j - 1])
    s.put('p_L4_gem', sock(t), M(rot=spin, sx=k, sy=k, at=(-1, 0)), M(x=x, y=y))
    s.lift = 0


def l4_w(s):  # 星星繞著鎖盤飛兩圈越轉越大，停在上空，砸下來
    t = s.t
    rim(s, 4, -kf(t, (100, 0), (900, 42), (1150, 48)), jolt(t, 60, .7), jolt(t, 940, 1.4), M(rot=sway(t, 940, 190, 12, 150)))
    def at(tt):
        a = np.pi / 2 + kf(tt, (90, 0), (700, 2 * TAU))
        r = kf(tt, (90, 0), (230, 24), (600, 28), (720, 0))
        return r * np.cos(a), r * .8 * np.sin(a) + kf(tt, (600, 0), (760, -34), (840, -36), (940, 0))
    x, y = at(t)
    if 120 < t < 740:
        for j in range(7, 0, -1):
            px, py = at(t - 13 * j)
            s.disc(px, py, 5.6 - .6 * j, ['gold0', 'orange2', 'orange2', 'orange1', 'orange1', 'orange0', 'red0'][j - 1])
    k = 1 + .3 * (ss(t, 560, 780) - ss(t, 860, 940))
    s.put('p_L4_gem', M(rot=kf(t, (60, 0), (940, 1440)), sx=k, sy=k, at=(-1, 0)), M(x=x, y=y + hop(t, 945, 1090, 6)))


def l4_j(s):
    t = s.t
    rim(s, 4, kf(t, (200, 0), (800, 6)))
    s.put('p_L4_gem', M(rot=kf(t, (150, 0), (700, 432)), at=(-1, 0)), M(y=hop(t, 190, 580, 11) + hop(t, 580, 720, 3)))


# ── WILD：蒙面人躲在窗台後面 ───────────────────────────────────────
WINDOW = (YY < 8) & (abs(XX) < 27)          # 窗台以上
ABOVE = (YY < 8) & (abs(XX) < 27) | (YY < -19)


def wild(s, y, eyes, x=0, rot=0, sq=1.0, hands=0):
    s.put('p_W_back')
    s.put('p_W_head_' + eyes, M(sx=2 - sq if sq < 1 else 1 / sq, sy=sq, at=(-1, 24)), M(x=x, y=y, rot=rot, at=(-1, 20)), clip=(YY < 8))
    s.put('p_W_sill', M(y=hands))


def w_d(s):
    """停輪先縮下去躲，竄出來左看右看，被發現又縮回去，再慢慢探頭"""
    t = s.t
    y = kf(t, (0, 9), (110, 20), (320, 30), (420, -13), (480, -10), (680, -11), (DOWN, 31), (900, 31), (1000, 18), (1120, 17), (1230, 0))
    sq = kf(t, (320, .9), (400, 1.16), (480, .94), (560, 1), (700, 1.05), (DOWN, .9), (900, 1))
    eyes = 'c' if t < 430 else 'l' if t < 545 else 's' if t < 575 else 'r' if t < 680 else 's' if t < DOWN else 'r' if t < 1060 else 'l' if t < 1160 else 'c'
    wild(s, y, eyes, x=kf(t, (430, 0), (470, -5), (550, -5), (600, 5), (680, 5), (DOWN, 0), (900, 6), (1110, 6), (1230, 0)), rot=kf(t, (430, 0), (480, -8), (550, -8), (610, 8), (690, 8), (DOWN, 0)), sq=sq, hands=1 if 750 < t < 800 else 0)


def w_w(s):
    """跳出來，護目鏡發光，光柱掃過去，跟著拍子晃三下"""
    t = s.t
    y = kf(t, (0, 0), (110, 24), (240, -20), (330, -12), (460, -18), (590, -11), (720, -18), (850, -11), (980, -16), (1120, 3), (1200, 0))
    x = kf(t, (240, 0), (400, -7), (530, 7), (660, -7), (790, 7), (930, 0))
    eyes = 'c' if t < 130 else 's' if t < 200 else 'f' if t < 1040 else 's' if t < 1090 else 'c'
    wild(s, y, eyes, x=x, rot=x * 1.4, sq=kf(t, (110, .88), (200, 1.18), (300, .92), (400, 1), (1080, 1.05), (1130, .9), (1220, 1)), hands=2 if 90 < t < 160 else 0)
    if eyes == 'f':
        on = ss(t, 200, 300) * (1 - ss(t, 960, 1040))
        for side in (-1, 1):
            ex, ey = -1 + side * 9 + x, y - 2
            a = -np.pi / 2 + side * (.5 + .22 * np.sin(t / 130)) + x * .02
            d, v = np.hypot(XX - ex, YY - ey), np.arctan2(YY - ey, XX - ex)
            cone = (abs((v - a + np.pi) % TAU - np.pi) < .2) & (d > 6) & (d < 8 + 42 * on)
            grid = (np.floor(XX) + np.floor(YY)) % 2 == 0
            s.under(cone & (d < 26), 'gold1')
            s.under(cone & grid & (d < 40), 'cream')


def w_j(s):
    t = s.t
    y = kf(t, (60, 0), (240, 15), (420, 15), (520, -3), (600, 0))
    eyes = 'c' if t < 260 else 'l' if t < 420 else 'c' if t < 640 else 'r' if t < 830 else 's' if t < 880 else 'c'
    wild(s, y, eyes, x=kf(t, (240, 0), (300, -4), (420, -4), (520, 0), (640, 0), (700, 4), (830, 4), (920, 0)))


# ── 金庫：裡面的東西想出來 ─────────────────────────────────────────
def vault_land(name):
    def act(s):
        t = s.t
        shake = (1 if int(t / 36) % 2 else -1)
        if t < 300:      # 落地震、轉盤飛轉
            s.put(f'{name}i{int(t / 40) % 7 + 1}', M(x=shake * (t < 110)))
            return
        if t >= 720:     # 砰地關上、門閂射出來
            k = 5 if t < 780 else 6 if t < 900 else 7 if t < 1060 else 8
            s.put(f'{name}k{k}', M(x=shake * (t < 830)))
            return
        u = (t - 300) / 420
        # 門：V1 撞兩下開條縫；V2、V3 被撞開，東西跳起來
        if name == 'V1':
            k = [2, 3, 3, 2, 3, 3, 3, 2][min(7, int(u * 8))]
        else:
            k = [3, 4, 5, 6, 6, 5, 4, 3][min(7, int(u * 8))]
        s.put(f'{name}o{k}', M(x=shake * (u < .2 or u > .85)))
        for i in range(3 if name == 'V1' else 5):
            v = (t - 330 - i * 28) / 380
            if not 0 < v < 1 or (name == 'V1' and k != 3 and v < .2):
                continue
            x0 = -20 if name == 'V1' else 6
            x = x0 + (i - (1 if name == 'V1' else 2)) * (13 if name == 'V1' else 9) * np.sin(np.pi * v)
            y = -8 - (26 + 5 * (i % 2)) * np.sin(np.pi * v)
            if name == 'V1':
                s.bill(x, y, v * 9 + i)
            elif name == 'V2' or i % 2:
                s.coin(x, y, v * 12 + i)
            else:
                s.put(f'mini{int(abs(np.cos(v * 9 + i)) * 2.99)}', M(x=x, y=y))
    return act


def vault_idle(name):
    def act(s):
        t = s.t
        knock = 380 < t < 440 or 560 < t < 620 or 700 < t < 780
        k = f'{name}o{3 if name != "V1" or t > 690 else 2}' if knock else f'{name}i{min(12, int(t / 90) + 1) if t > 800 else 1 + int(t / 60) % 6}'
        s.put(k, M(x=(1 if int(t / 33) % 2 else -1) if knock else 0))
        if 700 < t < 1010:  # 掉出一張／一枚，又被吸回去
            v = (t - 700) / 310
            x, y = -20 + 7 * np.sin(np.pi * v), -8 - 15 * np.sin(np.pi * v)
            (s.bill if name == 'V1' else s.coin)(x, y, v * 9)
    return act


ACTS = {}
for _n in OBJECTS + ['W']:
    for _tag, _ms in (('w', END), ('d', END), ('j', 1000)):
        ACTS[f'{_n}_{_tag}'] = (globals()[f'{_n.lower()}_{_tag}'], _ms)
for _n in VAULTS:
    ACTS[f'{_n}_d'] = ACTS[f'{_n}_w'] = (vault_land(_n), END)
    ACTS[f'{_n}_j'] = (vault_idle(_n), 1100)


def load(art):
    """art：treasures.mjs 的輸出 {鍵: RGBA}；金庫另外讀 cut/seq"""
    for k, a in art.items():
        if k.startswith('p_'):
            a = a.copy()
            a[a[..., 3] == 0] = 0
            PART[k] = np.ascontiguousarray(a)
    a = PART['p_L2_gem']
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] + .5
    for q, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):  # 切四塊，切口補外框
        m = ((x - 29 + .5) * sx >= 0) & ((y - 29 + .5) * sy >= 0) if sx < 0 else ((x - 28.5) * sx >= 0) & ((y - 28.5) * sy >= 0)
        g = np.where(m[..., None], a, 0).astype(np.uint8)
        solid = g[..., 3] > 0
        edge = solid & ((abs(x - 28.5 - sx * .5) < .6) | (abs(y - 28.5 - sy * .5) < .6))
        g[edge] = PAL['blue']
        PART[f'q{q}'] = np.ascontiguousarray(g)
    for i, w in enumerate((5, 12, 19)):  # 小鑽石
        b = PART[f'p_H2_w{w}']
        PART[f'mini{i}'] = np.ascontiguousarray(np.pad(b[1::3, 1::3], ((19, 19), (19, 19), (0, 0))))


def build(art, seqs, only=None):
    """seqs：{'V1i1': 圖 …}。回傳 (圖集用 [(鍵, 圖, 錨點)], {動作: [(鍵, w, h, 錨點 x, 錨點 y, 離地)]})"""
    load(art)
    for k, a in seqs.items():
        a = a.copy()
        a[a[..., 3] == 0] = 0
        PART[k] = np.ascontiguousarray(a)
    atlas, table, seen = [], {}, {}
    for name, (act, ms) in ACTS.items():
        if only and name not in only:
            continue
        rows, n = [], int(round(ms / STEP))
        for i in range(n):
            s = Shot(i * STEP)
            act(s)
            o = s.cv
            a = np.pad(o[..., 3] > 0, 1)
            near = sum(a[1 + j:C + 1 + j, 1 + k:C + 1 + k].astype(int) for j in (-1, 0, 1) for k in (-1, 0, 1)) - 1
            o[(o[..., 3] > 0) & (near == 0)] = 0
            ys, xs = np.nonzero(o[..., 3])
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            assert y0 > 0 and x0 > 0 and y1 < C and x1 < C, (name, i, '超出畫布')
            g = np.ascontiguousarray(o[y0:y1, x0:x1])
            sig = (g.tobytes(), g.shape, H - x0, H - y0)
            if sig not in seen:
                seen[sig] = f'phm{len(seen) + 1}'
                atlas.append((seen[sig], g, (H - x0, H - y0)))
            rows.append((seen[sig], int(x1 - x0), int(y1 - y0), int(H - x0), int(H - y0), int(round(s.lift))))
        table[name] = rows
    return atlas, table


def treasures():
    packed = json.loads(subprocess.check_output(['node', str(HERE / 'treasures.mjs')]))
    return {k: np.frombuffer(base64.b64decode(b), np.uint8).reshape(h, w, 4) for k, (w, h, b) in packed.items()}


if __name__ == '__main__':
    import build_heist_game as g
    names = sys.argv[2].split(',')
    cols, z = (int(v) for v in (sys.argv[3:5] + ['13', '2'][len(sys.argv) - 3:])[:2])
    at, tb = build(treasures(), g.vault_cels(), names)
    img = {k: a for k, a, _ in at}
    cw, ch = 88, 100
    rows = [(n, tb[n][i:i + cols], i) for n in names for i in range(0, len(tb[n]), cols)]
    s = Image.new('RGB', (cols * cw, len(rows) * ch), (58, 42, 70))
    for j, (n, r, i0) in enumerate(rows):
        for i, (k, w, h, ax, ay, _) in enumerate(r):
            s.paste((84, 66, 104), (i * cw + 14, j * ch + 43, i * cw + 74, j * ch + 87))
            p = Image.fromarray(img[k])
            s.paste(p, (i * cw + 44 - ax, j * ch + 65 - ay), p)
    s.resize((s.width * z, s.height * z), 0).save(sys.argv[1])
    print(len(at), '張', round(sum(a.shape[0] * a.shape[1] for _, a, _ in at) * 4 / 1e6, 2), 'MB')
