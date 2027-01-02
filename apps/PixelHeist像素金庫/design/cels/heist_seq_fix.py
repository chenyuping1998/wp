"""中間格切好後的逐段修補（道具連戲）。heist_inbetween.sequence() 會呼叫。格號從 0 起算，f 是色票索引陣列"""
import numpy as np
from scipy import ndimage as nd

import heist_common as hc

I = hc.NAMES.index
CUT = hc.CUT


def load(p):
    from PIL import Image
    a = np.array(Image.open(p).convert('RGBA'))
    f = hc.nearest(a[..., :3]).astype(int)
    f[a[..., 3] == 0] = -1
    return f


def move(f, dy, dx):
    g = np.full_like(f, -1)
    h, w = f.shape
    g[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = f[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return g


def over(dst, src):
    return np.where(src >= 0, src, dst)


def dm_dynamite(seq, tags):
    """起爆箱釘在地上：右緣一律第 132 點。手壓著的格整張挪，手沒碰到的格只挪箱子"""
    R, W = 132, 32
    body = {2: 3, 9: 4, 10: 4, 11: 4}  # 腳也順一下，免得蹲下時往後滑
    for i in range(2, 14):
        f = seq[i]
        r = int(np.nonzero((f[170:183] >= 0).any(0))[0].max())
        if 3 <= i <= 8:
            seq[i] = move(f, 0, R - r)
            continue
        box = np.full_like(f, -1)
        box[153:, r - W:r + 1] = f[153:, r - W:r + 1]
        lb, _ = nd.label(box >= 0, np.ones((3, 3)))  # 只留箱子和 T 把手，旁邊的靴尖留在身上
        ys, xs = np.nonzero(box >= 0)
        rest = f.copy()
        toe = box.copy()
        rest[153:, r - W:r + 1] = -1
        if i in (2, 9, 10, 11):
            keep = np.zeros_like(f, bool)
            keep[153:, r - W:r - W + 1] = True  # 靴子跟箱子只差一點外框
            rest = np.where(keep & (f >= 0), f, rest)
        g = move(rest, 0, body.get(i, 0))
        seq[i] = over(g, move(toe, 0, R - r))
    return seq, tags


def helmet():
    """從 DM-grand 拋帽那格拿一頂沒被手擋到的安全帽"""
    f = load(CUT / 'seq' / 'DM-grand' / 'f09.png') if (CUT / 'seq' / 'DM-grand' / 'f09.png').exists() else load(CUT / 'DM-grand' / 'k05.png')
    lb, k = nd.label(f >= 0, np.ones((3, 3)))
    top = lb[np.nonzero((f >= 0).any(1))[0][0]]
    j = top[top > 0][0]
    ys, xs = np.nonzero(lb == j)
    s = np.where(lb == j, f, -1)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    assert 20 < s.shape[0] < 36 and 40 < s.shape[1] < 56, s.shape
    return s


def goggles(f):
    """護目鏡白框的左上角，用來對頭"""
    ys, xs = np.nonzero(np.isin(f[:90], [I('white'), I('steel3')]))
    return int(np.median(ys)), int(np.median(xs))


def dm_sigh(seq, tags):
    """K3→K4 那格頭上和手上各一頂；K5 踢腿時整頂不見。改成：雙手摘帽→捧在胸前→拎在後手踢腿→戴回去"""
    a, k4 = seq[5], seq[6]
    (y0, x0), (y1, x1) = goggles(a), goggles(k4)
    head = move(k4, y0 - y1, x0 - x1)
    m = np.zeros(a.shape, bool)
    m[:85] = True
    m[:99, :70] = True
    seq[5] = np.where(m, head, a)
    s = np.rot90(helmet())  # 帽簷朝上給手抓，帽頂朝後
    for i in (7, 8):
        f = seq[i]
        skin = np.isin(f, [I(c) for c in ('skin0', 'skin1', 'orange2') if c in hc.NAMES])
        skin[:105] = skin[145:] = False
        skin[:, 75:] = False
        ys, xs = np.nonzero(skin)
        hy, hx = int(ys.max()), int(np.median(xs))
        g = np.full_like(f, -1)
        y, x = hy - 9, hx - s.shape[1] + 9
        g[y:y + s.shape[0], x:x + s.shape[1]] = s
        seq[i] = over(g, f)
    seq.insert(5, seq[9].copy())
    tags.insert(5, '·')
    return seq, tags


def hk_win_big(seq, tags):
    """筆電收起後，背包上的紫色機身要回來"""
    rest = seq[0]
    purple = [I(c) for c in ('purple0', 'purple1', 'purple2', 'steel2', 'steel3', 'white', 'ink0')]
    pad = np.full_like(rest, -1)
    pad[84:127, 49:60] = rest[84:127, 49:60]
    pad[~np.isin(pad, purple)] = -1
    ys, xs = np.nonzero(pad >= 0)
    for i in (9, 14):
        f = seq[i]
        col = np.nonzero((f[95:118] >= 0).sum(0) > 15)[0][0]
        rows = np.nonzero((f[70:140, col:col + 6] >= 0).sum(1) > 3)[0] + 70
        seq[i] = over(f, move(pad, int(rows.max()) - int(ys.max()), int(col) - int(xs.min())))
    return seq, tags


FIX = {'DM-dynamite': dm_dynamite, 'DM-sigh': dm_sigh, 'HK-win-big': hk_win_big}


def tile(f, key):
    """機關磚待機：整塊偏一點就挪回來，外框兩點寬一律用靜止圖"""
    best = min(((int(((move(f, dy, dx) >= 0) != (key >= 0)).sum()), abs(dy) + abs(dx), dy, dx) for dy in range(-2, 3) for dx in range(-2, 3)))
    g = move(f, *best[2:])
    m = key >= 0
    ring = ~nd.binary_erosion(m, iterations=2)
    return np.where(ring, key, np.where(g < 0, key, g))
