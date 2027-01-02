"""看過連續畫格後的修補。FIX[代號](seq, tags) → (seq, tags)，zombie_inbetween.sequence() 會呼叫。"""
import numpy as np
from scipy import ndimage as nd

FIX = {}


def move(f, dy, dx):
    out = np.full_like(f, -1)
    h, w = f.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = f[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def tile(f, key):
    """整塊牌的待機：偏一點就挪回來，外框兩點寬一律用靜止圖"""
    best = min((int(((move(f, dy, dx) >= 0) != (key >= 0)).sum()), abs(dy) + abs(dx), dy, dx) for dy in range(-2, 3) for dx in range(-2, 3))
    g = move(f, *best[2:])
    m = key >= 0
    ring = ~nd.binary_erosion(m, iterations=2)
    return np.where(ring, key, np.where(g < 0, key, g))
