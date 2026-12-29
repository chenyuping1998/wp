"""The boss's lower forearm was cut off square behind the crossed arm: a corner 16 x 25 canvas px showed under it on the jacket, in every
clip (12-23, seen next to the new flick drawings). Batch 8's painter closed it, so the strip right of the cuff line comes from
boss-flick-hold-a, soft into the jacket below. Changes src/prisoner/fore_under.png and full.png; the cut originals stay beside them as *.cut.png.
Run after compose.py, before build_v6.py:   /Applications/anaconda3/bin/python3 design/cast_v6/mend_cuff.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = Path(__file__).resolve().parent; ORD = D.parent / 'cast_brief/inmates_1221/batch8'; SRC = D / 'src/prisoner'
STRIP = [(522, 672), (692, 700), (679, 729), (640, 737), (560, 742), (522, 743)]      # canvas px; its top runs under the crossed arm
P = json.load(open(ORD / 'pose.json'))['boss-flick-hold']; X0, Y0, X1, Y1 = P['crop']; rgb = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
inp, dl = rgb(ORD / 'inputs/boss-flick-hold-input.png'), rgb(ORD / 'delivery/boss-flick-hold-a.png'); bg = lambda a: (a[..., 0] > 180) & (a[..., 2] > 180) & (a[..., 1] < 110)
gr = (inp[..., 1] > 200) & (inp[..., 0] < 80) & (inp[..., 2] < 80); cloth = ndi.binary_erosion(~bg(inp) & ~bg(dl) & ~gr, iterations=6) & ndi.binary_dilation(gr, iterations=70)
dl = np.clip(dl + np.median(inp[cloth] - dl[cloth], 0), 0, 255).astype(np.uint8); H, W = 2048, 1024; C = np.zeros((H, W, 3), np.float32); C[Y0:Y1, X0:X1] = np.asarray(Image.fromarray(dl).resize((X1 - X0, Y1 - Y0), Image.LANCZOS))
from PIL import ImageDraw
m = Image.new('L', (W * 4, H * 4)); ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in STRIP], fill=255); m = np.asarray(m.resize((W, H), Image.BOX)).astype(np.float32) / 255
y, x = np.mgrid[:H, :W]; soft = np.clip(ndi.distance_transform_edt(m > .5) / 5, 0, 1); a = np.where(x < 527, m, soft) * m * np.clip((694 - x) / 60, 0, 1) ** .8      # straight against the cuff's own line, soft everywhere else; the shadow runs out towards the elbow instead of ending in an edge when the arms lift
for n in ('fore_under', 'full'):
    keep = SRC / f'{n}.cut.png'
    if not keep.exists(): (SRC / f'{n}.png').rename(keep)
    # the shadow under the cuff's left half ran out in a step at the join: it narrows to nothing there instead
    shade = np.clip(np.interp(x, [440, 522], [746, 732]) - y + .5, 0, 1); shade = np.where((x > 440) & (x < 523) & (y > 726), shade, 1)
    q = np.asarray(Image.open(keep).convert('RGBA')).astype(np.float32); al = q[..., 3] / 255; t = a.copy()
    if n == 'fore_under': corner = (x > 521) & (y > 699) & (al > 0); al = np.where(corner, 0, al); al = al * shade; col = q[..., :3]      # the square corner itself goes
    else:
        body = np.asarray(Image.open(SRC / 'body.png').convert('RGBA')).astype(np.float32); col = q[..., :3] * shade[..., None] + body[..., :3] * (1 - shade[..., None]); over = np.asarray(Image.open(SRC / 'fore_over.png').convert('RGBA'))[..., 3] / 255.; t *= 1 - over
    out = t + al * (1 - t); rgbo = np.where(out[..., None] > 0, (C * t[..., None] + col * (al * (1 - t))[..., None]) / np.maximum(out, 1e-3)[..., None], 0)
    Image.fromarray(np.dstack([rgbo, out * 255]).round().clip(0, 255).astype(np.uint8)).save(SRC / f'{n}.png', optimize=True); print(n, 'strip px', int((t > .02).sum()))
