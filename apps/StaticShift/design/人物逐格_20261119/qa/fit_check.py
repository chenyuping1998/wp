# compare the rig at idle t = 0 with drawing 0 in screen space (bounds from fit_check.mjs)
import json, sys
import numpy as np
from PIL import Image
d = sys.argv[1]
b = json.load(open(f'{d}/bounds.json'))
A = np.asarray(Image.open(f'{d}/view_rig_idle0.png').convert('RGBA')); B = np.asarray(Image.open(f'{d}/view_drawing0.png').convert('RGBA'))
x0 = int(min(b['A']['x'], b['B']['x'])) - 4; y0 = int(min(b['A']['y'], b['B']['y'])) - 4
W = int(max(b['A']['x'] + b['A']['w'], b['B']['x'] + b['B']['w'])) - x0 + 8; H = int(max(b['A']['y'] + b['A']['h'], b['B']['y'] + b['B']['h'])) - y0 + 8
def place(img, bx, by, bw):
    c = np.zeros((H, W), bool)
    k = img.shape[1] / bw  # extract canvas px per screen px
    m = np.asarray(Image.fromarray(img).resize((int(round(img.shape[1] / k)), int(round(img.shape[0] / k))), Image.LANCZOS))[..., 3] > 128
    ox, oy = int(round(bx - x0)), int(round(by - y0)); c[oy:oy + m.shape[0], ox:ox + m.shape[1]] = m; return c
ma = place(A, b['A']['x'], b['A']['y'], b['A']['w']); mb = place(B, b['B']['x'], b['B']['y'], b['B']['w'])
iou = (ma & mb).sum() / (ma | mb).sum()
best = max(((((ma & np.roll(np.roll(mb, dy, 0), dx, 1)).sum() / (ma | np.roll(np.roll(mb, dy, 0), dx, 1)).sum()), dx, dy) for dx in range(-8, 9) for dy in range(-8, 9)))
print('rig bounds', {k: round(v, 1) for k, v in b['A'].items()}); print('drawing bounds', {k: round(v, 1) for k, v in b['B'].items()})
print('silhouette IoU as placed %.3f; best %.3f at dx=%d dy=%d (screen px)' % (iou, *best))
ov = np.zeros((H, W, 3), np.uint8); ov[ma] = (255, 80, 80); ov[mb] = (80, 160, 255); ov[ma & mb] = (230, 230, 230)
Image.fromarray(ov).save(f'{d}/_overlay.png')
