"""動作預覽 GIF（約 12 格／秒，頭尾停一下）＋連續畫格總表 → 樣張/第2批動作_*.gif、第2批中間格_*.png
    python design/cels/heist_seq_gif.py HK|LS|DM|SYM"""
import sys

from PIL import Image, ImageDraw

import heist_common as hc
import heist_seq_sheet as q

OUT = hc.PROP / '樣張'
ZH = dict(watch='盯盤', collect='收錢', dynamite='炸藥', key='鑰匙', alarm='警報', flourish='招牌小動作', sigh='落空', grand='GRAND')
ZH.update({'win-small': '小贏', 'win-big': '大贏', 'win-big-low': '大贏（不跳）'})


def gif(codes, names, z, cols, out, crop=None, ms=80):
    L = []
    for c in codes:
        fs = [Image.open(p) for p in sorted((q.SEQ / c).glob('f*.png'))]
        L.append([f.crop(crop) if crop else f for f in fs])
    w, h = max(f[0].width for f in L) * z + 8, max(f[0].height for f in L) * z + 26
    n = max(map(len, L)) + 6
    F = []
    for i in range(n):
        o = Image.new('RGB', (cols * w, -(-len(L) // cols) * h), hc.rgb('night1'))
        d = ImageDraw.Draw(o)
        for k, fs in enumerate(L):
            f = fs[min(i, len(fs) - 1)]
            f = f.resize((f.width * z, f.height * z), 0)
            x, y = k % cols * w + 4, k // cols * h
            d.text((x + 4, y + 3), names[k], font=q.font, fill='white')
            o.paste(f, (x, y + 22), f)
        F.append(o.quantize(64, dither=0))
    F[0].save(out, save_all=True, append_images=F[1:], duration=ms, loop=0)
    print(out.name, F[0].size, n, out.stat().st_size // 1024, 'KB')


def main(w):
    if w == 'SYM':
        s = ('H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4')
        t = ('W', 'V1', 'V2', 'V3', 'K', 'D')
        gif([f'{x}-act' for x in s] + [f'{x}-idle-motion' for x in s], [f'{x} 中獎' for x in s] + [f'{x} 待機' for x in s], 3, 8, OUT / '第2批動作_獎圖.gif')
        gif([f'{x}-idle-motion' for x in t] + ['W-act', 'K-collect', 'A-spin'], [f'{x} 待機' for x in t] + ['W 中獎', 'K 收集', 'A 轉燈'], 4, 3, OUT / '第2批動作_機關.gif')
        q.page([f'{x}-act' for x in s] + [f'{x}-idle-motion' for x in s], OUT / '第2批中間格_獎圖.png', 2)
        q.page(['W-act', 'K-collect', 'A-spin', 'D-blast'] + [f'{x}-idle-motion' for x in t], OUT / '第2批中間格_機關.png', 2, False)
        return
    c = [f'{w}-{a}' for a in q.ACTS]
    name = dict(HK='駭客', LS='開鎖手', DM='爆破手')[w]
    gif(c, [ZH[a] for a in q.ACTS], 2, 4, OUT / f'第2批動作_{name}.gif', (14, 4, 170, 190))
    q.page(c, OUT / f'第2批中間格_{name}.png')


main(sys.argv[1])
