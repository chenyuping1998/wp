"""第 2 批的參考圖：2×2 隼和泰坦的喙改成琥珀色（1×1 已經是），存到 batch2/ref_*.png。原圖不動。

    python design/cels/mecha_refs.py
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

import mecha_common as mc

B0, B2 = mc.SRC / 'batch0', mc.SRC / 'batch2'
# 輸出: (原圖, 喙裡面的一點 x, y)
REFS = {'ref_M2-mid.png': ('M2-direction.png', 753, 463), 'ref_TI.png': ('M4-direction-v2.png', 765, 440)}


def main():
    B2.mkdir(parents=True, exist_ok=True)
    for out, (src, x, y) in REFS.items():
        a = np.array(Image.open(B0 / src).convert('RGB'))
        luma = a @ [.299, .587, .114]
        lb, _ = nd.label(luma > 110)
        m = lb == lb[y, x]
        assert lb[y, x] and 500 < m.sum() < 12000, (out, m.sum())
        v = luma[m]
        for lo, c in ((0, 'amber0'), (165, 'amber1'), (222, 'amber2')):
            a[m & (luma >= lo)] = mc.rgb(c)
        Image.fromarray(a).save(B2 / out)
        print(out, int(m.sum()), 'px', v.min().round(), v.max().round())


if __name__ == '__main__':
    main()
