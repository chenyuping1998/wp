"""第 2 批參考圖：木屋牆改木頭褐、磚屋去掉外圈黑線。 python design/cels/make_refs_b2.py <暫存資料夾>"""
import colorsys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import pig_batch0 as P
DST = P.D / 'source' / 'batch-02'
BG = (214, 214, 214)
a, m = P.keyed(P.SRC / 'B2-wood-house.png')
f = a / 255.; v = f.max(2); d = v - f.min(2); s = d / np.maximum(v, 1e-6)
r, g, b = f[..., 0], f[..., 1], f[..., 2]
h = np.where(r >= np.maximum(g, b), ((g - b) / np.maximum(d, 1e-6)) % 6, 9) / 6
k = m & ((h < .1) | ((h > .95) & (h <= 1))) & (s > .45) & (v > .45)
# HSV→RGB，色相固定 .083（木頭褐）
S, V = s[k] * .72, np.minimum(1, v[k] * .97); q = .083 * 6
a[k] = np.round(np.stack([V, V * (1 - S * (1 - q)), V * (1 - S)], -1) * 255)
a[~m] = BG; Image.fromarray(a.astype(np.uint8)).save(DST / 'ref_B2.png')
a, m = P.keyed(P.SRC / 'B3-brick-house.png')
n = round(15.5 * 2); e = nd.distance_transform_cdt(np.pad(m, 1), 'chessboard')[1:-1, 1:-1] > n
a[~e] = BG; Image.fromarray(a.astype(np.uint8)).save(DST / 'ref_B3.png')
