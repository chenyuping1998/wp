"""Build every hands-and-face frame of a clip and lay the clip out in play order on light and dark paper.

    /Applications/anaconda3/bin/python3 review_hf.py <who>-<sheet> [--pick f4=pilot:a,m_f4_f5=redo:a] [--no-build]
      -> ../frames_hf/<who>-<sheet>/<name>.png, review/<who>-<sheet>.jpg
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from notes import ORDER  # noqa: E402

PY = '/Applications/anaconda3/bin/python3'


def main():
    clip = sys.argv[1]
    who, sheet = clip.split('-')
    picks = {}
    if '--pick' in sys.argv:
        for kv in sys.argv[sys.argv.index('--pick') + 1].split(','):
            k, v = kv.split('=')
            picks[k] = v
    if '--no-build' not in sys.argv:
        groups = {}
        for n in ORDER:
            v = picks.get(n, 'a')
            d, letter = (('delivery_' + v.split(':')[0], v.split(':')[1]) if ':' in v else ('delivery', v))   # pilot:a, redo:a
            groups.setdefault((d, letter), []).append(n)
        for (d, letter), names in groups.items():
            stems = [f'{who}-{sheet}-{n}-{letter}' for n in names]
            r = subprocess.run([PY, os.path.join(HERE, 'hf_build.py'), os.path.join(HERE, d)] + stems, capture_output=True, text=True, cwd=HERE)
            print(r.stdout.strip())
            if r.returncode:
                print(r.stderr[-2000:])
                sys.exit(1)
            for n in names:   # hf_build writes <name>-<letter>.png for a lettered stem: that is the pick
                src = os.path.join(UP, 'frames_hf', clip, f'{n}-{letter}.png')
                os.replace(src, os.path.join(UP, 'frames_hf', clip, f'{n}.png'))
    R = json.load(open(os.path.join(UP, 'frames', f'rest_{who}.json')))
    ox = int(R['ox'])
    box = (ox - 330, 300, ox + 330, int(R['sole']) + 12)
    font = ImageFont.truetype('/System/Library/Fonts/PingFang.ttc', 22)
    seq = ['r'] + ORDER + ['r']
    tiles = []
    for bg in [(236, 226, 200), (52, 58, 84)]:
        for n in seq:
            p = os.path.join(UP, 'frames', f'rest_{who}.png') if n == 'r' else os.path.join(UP, 'frames_hf', clip, n + '.png')
            im = Image.open(p).convert('RGBA').crop(box)
            b = Image.new('RGBA', im.size, bg + (255,))
            b.alpha_composite(im)
            b = b.convert('RGB').resize((im.width // 2, im.height // 2), Image.LANCZOS)
            ImageDraw.Draw(b).text((6, 4), n, font=font, fill=(200, 40, 40))
            tiles.append(b)
    w, h = tiles[0].size
    cols = len(seq)
    c = Image.new('RGB', (w * cols, h * 2))
    for i, t in enumerate(tiles):
        c.paste(t, ((i % cols) * w, (i // cols) * h))
    os.makedirs(os.path.join(HERE, 'review'), exist_ok=True)
    out = os.path.join(HERE, 'review', clip + '.jpg')
    c.save(out, quality=88)
    print(out, c.size)


if __name__ == '__main__':
    main()
