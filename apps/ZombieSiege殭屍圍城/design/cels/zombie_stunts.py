"""側邊三位角色的絕活（打中多隻時的收尾）：沿用手繪畫格，整身旋轉、擠壓、拆件後重畫在同一個點格上。

    python design/cels/zombie_stunts.py D:/AI-work/temp/zombie/stunts.png    # 只出檢查用總表

build_zombie_game.py 的 stunts() 呼叫 build()：每人一張圖集 cast/<sh|ch|cr>_stunt，走位與時間寫進 src/game/crewStunts.ts。
  警長    左輪：後座力把人往後推、帽子彈飛翻兩圈，抬頭看著它掉回頭上；散彈槍：整個人往後翻一圈
  啦啦隊長 砲的後座力把她掀起來，後空翻落地，舉砲；大聲公：吼到自己彈起來兩下
  外送員  手搭涼棚看披薩盒飛遠，跳起來在空中接住它；鍋子：抱著鍋彈兩下
走位（dx、dy）不畫進畫格，遊戲裡以螢幕更新率補間後取整數點。每列 [畫格, dx, dy, 停幾個 60fps 影格]。
"""
import sys

import numpy as np
from PIL import Image

import zombie_common as zc
from zombie_symbol_motion import clean, despeck, epx

FOOT = (92, 186)
SIZE = 340  # 畫布；腳底中心在 (170, 256)
AT = (170, 256)


def pose(a, rot=0, sx=1, sy=1, pivot=(0, 0)):
    """繞 pivot（相對腳底中心，y 往下）轉 rot 度、縮放，回傳 SIZE 畫布"""
    o = np.zeros((SIZE, SIZE, 4), np.uint8)
    b = epx(epx(epx(a)))
    px, py = FOOT[0] + pivot[0], FOOT[1] + pivot[1]
    y, x = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    x, y = x - AT[0] - pivot[0], y - AT[1] - pivot[1]
    r = np.deg2rad(rot)
    x, y = (x * np.cos(r) + y * np.sin(r)) / sx, (-x * np.sin(r) + y * np.cos(r)) / sy
    ix, iy = np.floor((x + px) * 8).astype(int), np.floor((y + py) * 8).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < b.shape[1]) & (iy < b.shape[0])
    o[ok] = b[iy[ok], ix[ok]]
    return despeck(o)


# ── 警長的帽子 ────────────────────────────────────────────────────────────
#           帽簷下緣（畫格座標，左到右）                                       頭頂半橢圓：圓心 x、y、半徑 x、y
HAT = {
    6: ([(18, 78), (40, 75), (50, 71), (58, 66), (72, 64), (92, 65), (98, 69), (108, 69), (122, 58)], (77, 68, 24, 20)),
    8: ([(18, 72), (40, 71), (46, 69), (54, 62), (70, 57), (88, 56), (92, 60), (101, 57), (116, 44)], (74, 61, 24, 20)),
}


def hat_off(f, n):
    """(光頭的人, 帽子)"""
    line, (cx, cy, rx, ry) = HAT[n]
    y, x = np.mgrid[0:f.shape[0], 0:f.shape[1]]
    edge = np.interp(x[0], [p[0] for p in line], [p[1] for p in line], left=-1, right=-1)
    up = (y <= edge[None, :]) & (f[..., 3] > 0)
    hat = np.where(up[..., None], f, 0).astype(np.uint8)
    man = np.where(up[..., None], 0, f).astype(np.uint8)
    # 帽簷內側的咖啡色殘塊
    for x0, y0, x1, y1 in ((0, 60, 52, 80), (106, 60, 116, 72)) if n == 6 else ((0, 60, 46, 76), (90, 40, 110, 63)):
        q = man[y0:y1, x0:x1]
        c = q[..., :3].astype(int)
        q[(c[..., 0] < 0xd0) & (c[..., 0] > c[..., 2] + 20) | (c.sum(-1) < 150) & (q[..., 3] > 0) & (x0 > 0)] = 0
    # 頭頂：亮面在左上、右緣一圈影，外面一點墨線
    e = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
    top = (e < 1) & (y <= cy + 2)
    lit = ((x + 0.5 - cx + 6) / (rx * 0.5)) ** 2 + ((y + 0.5 - cy + 9) / (ry * 0.3)) ** 2 < 1
    shade = ((x + 0.5 - cx + 4) / rx) ** 2 + ((y + 0.5 - cy - 3) / ry) ** 2 > 1
    free = man[..., 3] == 0
    for m, c in ((top, (0xfd, 0xb0, 0x7d)), (top & shade, zc.rgb('dusk1')), (top & lit, (0xfd, 0xe5, 0xb9))):
        man[m & free] = (*c, 255)
    a = np.pad(top, 1)
    ring = (a[:-2, 1:-1] | a[2:, 1:-1] | a[1:-1, :-2] | a[1:-1, 2:]) & ~top & (y < cy) & free
    man[ring] = (*zc.rgb('ink0'), 255)
    # 帽簷留下的墨線：旁邊沒有顏色的拿掉
    dark = (man[..., :3].astype(int).sum(-1) < 130) & (man[..., 3] > 0)
    c = np.pad((man[..., 3] > 0) & ~dark, 1)
    near = sum(c[1 + j:c.shape[0] - 1 + j, 1 + i:c.shape[1] - 1 + i].astype(int) for j in (-1, 0, 1) for i in (-1, 0, 1)) > 0
    band = (y > edge[None, :] - 2) & (y < edge[None, :] + 8) & (edge[None, :] > 0)
    man[dark & ~near & band] = 0
    return man, hat


def over(*layers):
    o = layers[0].copy()
    for a in layers[1:]:
        m = a[..., 3] > 0
        o[m] = a[m]
    return o


def lift(a, dx, dy):
    """整層平移（點）"""
    o = np.zeros_like(a)
    h, w = a.shape[:2]
    dx, dy = round(dx), round(dy)
    o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return o


class Act:
    def __init__(self, who, tag):
        self.who, self.tag, self.art, self.rows, self.seen = who, tag, [], [], {}

    def add(self, key, make, dx=0, dy=0, hold=2):
        if key not in self.seen:
            self.seen[key] = len(self.art)
            self.art.append(make())
        self.rows.append((self.seen[key], round(dx), round(dy), hold))


def sheriff(fr):
    """後座力：往後滑，帽子翻著飛上去，他抬頭看，掉回頭上壓一下"""
    a = Act('sh', 'shoot')
    off6, off8 = hat_off(fr[6], 6), hat_off(fr[8], 8)
    hat = off8[1]
    ys, xs = np.nonzero(hat[..., 3])
    mid = ((xs.min() + xs.max() + 1) / 2 - FOOT[0], (ys.min() + ys.max() + 1) / 2 - FOOT[1])
    # 後滑：身體後仰，帽子剛離開頭
    back = [(0, -12, 2, 5), (-4, -14, 5, 15), (-9, -12, 7, 27), (-13, -9, 8, 38)]
    for i, (dx, rot, hx, hy) in enumerate(back):
        a.add(f's{i}', lambda: over(pose(off6[0], rot, 1, 1), lift(pose(off6[1], rot * 1.4, 1, 1, mid), -hx * 0.4, -hy)), dx, 0, 2)
    # 抬頭看帽子翻兩圈；T 秒內上去再下來
    n = 20
    for i in range(n):
        u = (i + 1) / n
        hy = 38 + 42 * 4 * u * (1 - u) - 38 * u
        lean = -7 * (1 - u) + 3 * np.sin(u * 9)
        a.add(f'w{i}', lambda: over(pose(off8[0], lean, 1, 1), lift(pose(hat, -720 * u - 40 * (1 - u), 1, 1, mid), -8 * (1 - u) + 2 * np.sin(u * 6), -hy)), -13 - 2 * np.sin(u * 3.1), 0, 2)
    # 掉回頭上：壓扁、彈起、站定
    for i, (sx, sy, src, hold) in enumerate(((1.1, 0.86, 8, 3), (1.05, 0.93, 8, 2), (0.96, 1.05, 8, 3), (1, 1, 8, 8))):
        a.add(f'd{i}', lambda: pose(fr[src], 0, sx, sy), -13, 0, hold)
    for src, dx, hold in ((9, -11, 4), (11, -7, 4), (12, -3, 4), (13, 0, 4), (14, 0, 4), (15, 0, 6)):
        a.add(f'e{src}', lambda: pose(fr[src]), dx, 0, hold)
    return a


def roll(fr):
    """散彈槍把人整個掀翻：往後滾一圈站起來"""
    a = Act('sh', 'reshoot')
    hip = (-4, -58)
    for i, (src, rot, dx, dy, sx, sy) in enumerate(((7, -10, -4, 0, 1, 1), (8, -24, -9, -6, 1, 1))):
        a.add(f's{i}', lambda: pose(fr[src], rot, sx, sy), dx, dy, 2)
    n = 15
    for i in range(n):
        u = (i + 1) / n
        rot = -24 - 336 * (u * u * (3 - 2 * u) * 0.4 + u * 0.6)
        a.add(f'r{i}', lambda: pose(fr[8], rot, 1, 1, hip), -9 - 5 * np.sin(u * np.pi), -6 * (1 - u) - 36 * 4 * u * (1 - u), 2)
    for i, (sx, sy, hold) in enumerate(((1.16, 0.78, 3), (1.08, 0.88, 2), (0.95, 1.06, 3), (1, 1, 5))):
        a.add(f'd{i}', lambda: pose(fr[10], 0, sx, sy), -8, 0, hold)
    for src, dx, hold in ((11, -6, 5), (12, -4, 5), (13, -2, 4), (14, 0, 4), (15, 0, 6)):
        a.add(f'e{src}', lambda: pose(fr[src]), dx, 0, hold)
    return a


def flip(fr):
    """啦啦隊後空翻"""
    a = Act('ch', 'shoot')
    hip = (-4, -66)
    for i, (src, rot, dx, sx, sy, hold) in enumerate(((7, -5, -3, 1, 1, 2), (8, -4, -6, 1.06, 0.92, 2), (8, 0, -7, 1.14, 0.8, 4), (9, -6, -7, 0.94, 1.1, 2))):
        a.add(f's{i}', lambda: pose(fr[src], rot, sx, sy), dx, 0 if i < 3 else -8, hold)
    n = 16
    for i in range(n):
        u = (i + 1) / n
        tuck = 1 - 0.14 * np.sin(u * np.pi)
        a.add(f'r{i}', lambda: pose(fr[9 if u < 0.5 else 10], -360 * u, tuck, tuck, hip), -7 - 3 * np.sin(u * np.pi), -8 * (1 - u) - 54 * 4 * u * (1 - u), 2)
    for i, (src, sx, sy, hold) in enumerate(((11, 1.16, 0.78, 3), (11, 1.08, 0.88, 2), (12, 0.95, 1.06, 3), (12, 1, 1, 12))):
        a.add(f'd{i}', lambda: pose(fr[src], 0, sx, sy), -6, 0 if i != 2 else -4, hold)
    for src, dx, hold in ((13, -4, 4), (14, -2, 4), (15, 0, 6)):
        a.add(f'e{src}', lambda: pose(fr[src]), dx, 0, hold)
    return a


def hops(who, fr, srcs, end):
    """站著彈兩下（大聲公、鍋子的餘震）：壓扁、拉長、落地，一下比一下小"""
    a = Act(who, 'reshoot')
    for j, (high, src) in enumerate(zip((26, 14), srcs)):
        for i, (sx, sy, hold) in enumerate(((1.12, 0.84, 3), (0.92, 1.12, 2))):
            a.add(f's{j}{i}', lambda: pose(fr[src], 0, sx, sy), -3, 0 if i == 0 else -5, hold)
        n = 7 if j == 0 else 5
        for i in range(n):
            u = (i + 1) / (n + 1)
            a.add(f'h{j}{"u" if u < 0.5 else "d"}', lambda: pose(fr[src], -5 if u < 0.5 else 4, 0.97, 1.04, (0, -60)), -3 - 3 * np.sin(u * np.pi), -high * 4 * u * (1 - u), 2)
    a.add('l0', lambda: pose(fr[srcs[-1]], 0, 1.1, 0.88), -3, 0, 3)
    a.add('l1', lambda: pose(fr[srcs[-1]], 0, 0.97, 1.04), -2, 0, 3)
    for src, hold in end:
        a.add(f'e{src}', lambda: pose(fr[src]), 0, 0, hold)
    return a


CATCH = 61  # 出手到接住，60fps 影格（基本速度兩拍）；等待那格的長度在遊戲裡照音樂伸縮


def catch(fr):
    """外送員：追看盒子，跳起來空中接住，落地轉身站好"""
    a = Act('cr', 'shoot')
    used = 0

    def add(*args, **kw):
        nonlocal used
        a.add(*args, **kw)
        used += a.rows[-1][3]
    add('f7', lambda: pose(fr[7]), 2, 0, 4)
    add('f8', lambda: pose(fr[8], 3, 1, 1), 5, 0, 5)
    add('f9', lambda: pose(fr[9]), 3, 0, 4)
    jump = 3 + 2 + 6 * 2
    a.wait = len(a.rows)
    add('f10', lambda: pose(fr[10]), 2, 0, CATCH - used - jump)  # 手搭涼棚
    add('c0', lambda: pose(fr[10], 0, 1.14, 0.8), 2, 0, 3)
    add('c1', lambda: pose(fr[9], 6, 0.9, 1.14), 4, -8, 2)
    n = 12
    for i in range(n):
        u = (i + 1) / n
        y = -8 * (1 - u) - 46 * 4 * u * (1 - u)
        if u <= 0.5:
            add(f'u{i // 2}', lambda: pose(fr[9], 6 + 8 * u, 0.96, 1.06, (0, -60)), 4 + 6 * u, y, 2)
        else:
            a.add(f'g{i // 2}', lambda: pose(fr[14], 14 - 22 * (u - 0.5) * 2, 0.98, 1.03, (0, -60)), 10 - 14 * (u - 0.5), y, 2)
    assert used == CATCH, used
    for i, (sx, sy, hold) in enumerate(((1.16, 0.78, 3), (1.08, 0.88, 2), (0.95, 1.06, 3), (1, 1, 10))):
        a.add(f'd{i}', lambda: pose(fr[14], 0, sx, sy), 3, 0 if i != 2 else -3, hold)
    a.add('e15', lambda: pose(fr[15]), 1, 0, 6)
    a.add('e0', lambda: pose(fr[15]), 0, 0, 6)
    return a


def build(seq):
    sh, shr, ch, chr_, cr, crr = (list(map(clean, seq(f'{w}-{c}'))) for w in ('SH', 'CH', 'CR') for c in ('shoot', 'reshoot'))
    return [sheriff(sh), roll(shr), flip(ch), hops('ch', chr_, (8, 7), ((11, 5), (12, 8), (13, 4), (14, 4), (15, 6))),
            catch(cr), hops('cr', crr, (8, 9), ((10, 5), (12, 5), (13, 4), (14, 4), (15, 6)))]


if __name__ == '__main__':
    import build_zombie_game as g
    acts = build(g.seq)
    cols, w, h = 12, 190, 250
    out = []
    for a in acts:
        line = Image.new('RGB', (cols * w, -(-len(a.rows) // cols) * h), (60, 45, 90))
        for i, (n, dx, dy, hold) in enumerate(a.rows):
            im = Image.fromarray(a.art[n])
            line.paste(im.crop((0, 26, SIZE, 276)), (i % cols * w + w // 2 - AT[0] + dx, i // cols * h + dy), im.crop((0, 26, SIZE, 276)))
        out.append(line)
        print(a.who, a.tag, len(a.art), '張', sum(r[3] for r in a.rows) / 60, '秒')
    for a, im in zip(acts, out):
        im.save(f'{sys.argv[1][:-4]}_{a.who}_{a.tag}.png')
