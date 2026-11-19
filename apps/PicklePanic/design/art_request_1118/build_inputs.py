"""Context crops for the 11-18 review art order: each crop is the real plate at 1:1 with a magenta box
where the new object will sit, so the generator matches ink weight, palette and scale."""
from PIL import Image, ImageDraw
import os
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(H, '../../static/assets/pickle')
mg = Image.open(os.path.join(A, 'bg_base.webp')).convert('RGB'); fg = Image.open(os.path.join(A, 'bg_feature_v2.webp')).convert('RGB')
def ctx(img, crop, boxes, name):
    im = img.crop(crop).copy(); d = ImageDraw.Draw(im)
    for b in boxes: d.rectangle((b[0]-crop[0], b[1]-crop[1], b[2]-crop[0], b[3]-crop[1]), outline=(255, 0, 255), width=6)
    im.save(os.path.join(H, 'inputs', name)); print(name, im.size)
ctx(mg, (1380, 0, 1920, 560), [(1540, 0, 1720, 330)], 'ctx_mg_lamp.png')
ctx(mg, (1560, 60, 1920, 380), [(1690, 130, 1860, 300)], 'ctx_mg_clock.png')
ctx(mg, (0, 0, 760, 520), [(60, 40, 260, 130)], 'ctx_mg_window.png')
ctx(mg, (0, 300, 600, 900), [(330, 560, 470, 700)], 'ctx_mg_steam.png')
ctx(fg, (1380, 0, 1920, 560), [(1560, 0, 1740, 330)], 'ctx_fg_lamp.png')
ctx(fg, (1500, 180, 1920, 640), [(1700, 230, 1880, 410)], 'ctx_fg_fan.png')
ctx(fg, (0, 0, 700, 700), [(40, 80, 200, 400)], 'ctx_fg_drip.png')
mg.save(os.path.join(H, 'inputs', 'plate_mg_1920.png')); fg.save(os.path.join(H, 'inputs', 'plate_fg_1920.png'))
