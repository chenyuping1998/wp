"""The Blender creatures pasted onto the real background plates at game size, to judge style match.

    python tools/blender-fx/preview_in_scene.py <life frames dir> <out.png>
"""
import sys
from pathlib import Path
from PIL import Image
L = Path(sys.argv[1]); A = Path(__file__).resolve().parents[2] / 'apps'
def fr(n, i): return Image.open(L / f'{n}_{i:02d}.png').convert('RGBA')
def plate(rel): return Image.open(A / rel).convert('RGBA').resize((1920, 1080))
m = plate('MummyMayhem木乃伊/static/assets/sprites/mummyBackground/bg_base.webp')
for k, (x, y, s, rot) in enumerate([(150, 968, 62, -90), (330, 1012, 78, 90), (60, 700, 52, 0)]):
    im = fr('scarab', k * 5).resize((s, s), Image.LANCZOS).rotate(rot, expand=True); m.alpha_composite(im, (x - im.width // 2, y - im.height // 2))
o = plate('CaptainOcto深海潛艇/static/assets/sprites/octoBackground/bg_base.webp')
for k, (x, y, s) in enumerate([(580, 520, 62), (660, 480, 52), (700, 560, 70), (560, 585, 58)]):
    o.alpha_composite(fr('fish', k * 5).resize((int(s * 224 / 128), s), Image.LANCZOS), (x, y))
for k, (x, y, s) in enumerate([(600, 250, 150), (760, 330, 110)]):
    o.alpha_composite(fr('jelly', k * 9).resize((int(s * 160 / 256), s), Image.LANCZOS), (x, y))
v = plate('VoltMonster科學怪人/static/assets/sprites/voltBackground/bg_base_far.webp')
for k, (x, y, s) in enumerate([(1200, 200, 30), (1290, 250, 26), (1240, 300, 22)]):
    v.alpha_composite(fr('moth', k * 3).resize((s, s), Image.LANCZOS).rotate(40 * k, expand=True), (x, y))
out = Image.new('RGB', (2100, 780))
out.paste(m.crop((0, 560, 700, 1080)).convert('RGB'), (0, 0)); out.paste(o.crop((280, 180, 980, 700)).convert('RGB'), (700, 0))
out.paste(v.crop((1040, 60, 1390, 320)).resize((700, 520)).convert('RGB'), (1400, 0))
big = Image.new('RGBA', (2100, 260), (40, 50, 60, 255))
for k, (n, i) in enumerate([('scarab', 0), ('scarab', 6), ('fish', 0), ('fish', 8), ('jelly', 0), ('jelly', 12), ('moth', 0), ('moth', 4)]):
    im = fr(n, i); im = im.resize((int(im.width * 240 / im.height), 240)); big.alpha_composite(im, (k * 262, 10))
out.paste(big.convert('RGB'), (0, 520)); out.save(sys.argv[2]); print(out.size)
