"""放大看幾格：python heist_zoom.py 出檔 倍率 x0,y0,x1,y1 代號:格,格 …"""
import sys
from PIL import Image
import heist_common as hc
out, z, box = sys.argv[1], int(sys.argv[2]), tuple(map(int, sys.argv[3].split(',')))
L = [(c.split(':')[0], int(f)) for c in sys.argv[4:] for f in c.split(':')[1].split(',')]
w, h = (box[2] - box[0]) * z, (box[3] - box[1]) * z
n = min(len(L), max(1, 2000 // w))
o = Image.new('RGB', (n * w, -(-len(L) // n) * h), hc.rgb('steel1'))
for i, (c, f) in enumerate(L):
    im = Image.open(hc.CUT / 'seq' / c / f'f{f:02d}.png').crop(box).resize((w, h), 0)
    o.paste(im, (i % n * w, i // n * h), im)
o.save(out)
