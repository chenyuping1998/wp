"""KO Arcade 12-19 上機回饋 #4: the MG neon keeps shimmering and changes colour, and the water tower's rim light
(and the neon puddles on the floor) follow it. From the plates themselves (sprites/koArcade/scene/mg_far.png,
mg_port.png): every saturated pink / cyan pixel inside the sign, tower and puddle boxes is recoloured by family —
hue swapped, saturation and value kept — into overlay pictures that KoSceneLife switches between in hard steps:
  0 A dim   1 B (pink<->cyan swapped)   2 B dim   3 C (violet / lime)   4 C dim
(A itself is the plate: no overlay.) Only the changed pixels are opaque. Writes mg_neon_cycle_{far,port}.webp/.json.
"""
import colorsys, json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCENE = ROOT / 'static/assets/sprites/koArcade/scene'
BOXES = {
    # signs stop above the stall awning; the left puddles skip the barrel and crates
    'far': [(0, 0, 205, 130), (392, 50, 512, 240), (0, 262, 175, 300), (125, 236, 180, 262), (368, 225, 512, 300)],
    'port': [(0, 0, 140, 90), (208, 38, 292, 178), (0, 425, 292, 512)],
}
PINK = (0.84, 0.985)   # 302°–355°
CYAN = (0.45, 0.56)    # 162°–202°
VARIANTS = [  # (pink -> hue, cyan -> hue, value factor)
    (None, None, 0.72),
    (0.5, 0.915, 1.0),
    (0.5, 0.915, 0.72),
    (0.77, 0.31, 1.0),
    (0.77, 0.31, 0.72),
]

def family(h, s, v):
    if s < 0.35 or v < 0.3:
        return None
    if PINK[0] <= h <= PINK[1]:
        return 'p'
    if CYAN[0] <= h <= CYAN[1]:
        return 'c'
    return None

for name, plate in (('far', 'mg_far.png'), ('port', 'mg_port.png')):
    im = Image.open(SCENE / plate).convert('RGBA')
    W, H = im.size
    px = im.load()
    cells = []
    for x in range(W):
        for y in range(H):
            if not any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in BOXES[name]):
                continue
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            f = family(h, s, v)
            if f:
                cells.append((x, y, f, h, s, v))
    sheet = Image.new('RGBA', (len(VARIANTS) * (W + 2), H), (0, 0, 0, 0))
    sp = sheet.load()
    data = {'frames': {}, 'animations': {'neon': []}, 'meta': {'image': f'mg_neon_cycle_{name}.webp', 'size': {'w': sheet.width, 'h': H}, 'scale': '1'}}
    for k, (ph, ch, vf) in enumerate(VARIANTS):
        ox = k * (W + 2)
        for x, y, f, h, s, v in cells:
            nh = h if (ph if f == 'p' else ch) is None else (ph if f == 'p' else ch)
            r, g, b = colorsys.hsv_to_rgb(nh, s, v * vf)
            sp[ox + x, y] = (round(r * 255), round(g * 255), round(b * 255), 255)
        key = f'mg_neon_cycle_{name}_{k:02d}'
        data['frames'][key] = {'frame': {'x': ox, 'y': 0, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False,
                               'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'sourceSize': {'w': W, 'h': H}, 'anchor': {'x': 0, 'y': 0}}
        data['animations']['neon'].append(key)
    sheet.save(SCENE / f'mg_neon_cycle_{name}.webp', lossless=True)
    (SCENE / f'mg_neon_cycle_{name}.json').write_text(json.dumps(data), encoding='utf-8')
    print(name, len(cells), 'pixels', (SCENE / f'mg_neon_cycle_{name}.webp').stat().st_size, 'bytes')
