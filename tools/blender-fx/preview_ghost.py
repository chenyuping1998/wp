"""Contact sheet: the mummy cat with its curse, a close-up of one soul, and the canopic jar act.
python tools/blender-fx/preview_ghost.py <out.png>"""
import sys
from PIL import Image
D = 'E:/stake/tmp/blender_fx/char_mummy/'
body = Image.open('E:/stake/wp/apps/MummyMayhem木乃伊/design/source/mummy_delivery/mascot/assembled.png').convert('RGBA').resize((256, 384))
s = Image.new('RGB', (256 * 3 + 384 * 2, 384), (30, 40, 50))
for k, i in enumerate((4, 12, 20)):
    c = Image.new('RGBA', (256, 384), (30, 40, 50, 255)); c.alpha_composite(body); c.alpha_composite(Image.open(D + f'aura_{i:02d}.png').convert('RGBA'))
    s.paste(c.convert('RGB'), (k * 256, 0))
j = Image.open('E:/stake/tmp/blender_fx/acts_mummy/h2_18.png').convert('RGBA')
c = Image.new('RGBA', (384, 384), (30, 40, 50, 255)); c.alpha_composite(j.crop((96, 0, 192, 96)).resize((384, 384), Image.LANCZOS)); s.paste(c.convert('RGB'), (768, 0))
c = Image.new('RGBA', (384, 384), (30, 40, 50, 255)); c.alpha_composite(j.resize((384, 384), Image.LANCZOS)); s.paste(c.convert('RGB'), (1152, 0))
s.save(sys.argv[1])
