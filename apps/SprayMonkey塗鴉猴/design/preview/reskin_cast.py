"""Spray Monkey cast preview: WildAlchemy's two rigs, re-textured.

  alchemist  -> "OG"  : old graffiti master monkey (beanie, denim long coat,
                         cargo pants, wheat work boots, red spray can)
  homunculus -> "Kid" : young monkey (bucket hat, purple track coat, black
                         boots, cyan spray can)

Clothes are recoloured per material (ink kept, shading kept as a ratio of the
material's reference value) and get a few paint splatters; head / beard /
prop are redrawn (monkey_svg.py) on the original canvas sizes so they drop
onto the same quads. Output: out/parts_<who>/*.png + composites.

usage: python reskin_cast.py   (run dump_pose.mjs first; see make_preview.sh)
"""
import colorsys, json, os, random, subprocess, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from assemble_cast import load_regions
from monkey_svg import head, spray_can, svg, p, INK

APP = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'out')


def hx(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def material(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    hd = h * 360
    if v < 0.33:
        return 'ink', v
    if s < 0.33 and v > 0.78:
        return 'light', v
    if 33 <= hd <= 52 and s > 0.55 and v > 0.62:
        return 'gold', v
    if 100 <= hd <= 175:
        return 'green', v
    if 180 <= hd <= 240:
        return 'blue', v
    if 5 <= hd <= 45:
        return 'brown', v
    return 'other', v


SPLAT = ['#ff3d8b', '#a6e22e', '#2ec4e6', '#ffd23f']


def recolor(img, table, ref, splat=0, seed=0):
    img = img.copy()
    px = img.load()
    mask = Image.new('L', img.size, 0)
    mp = mask.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            m, v = material(r / 255, g / 255, b / 255)
            if m in table:
                t = hx(table[m])
                k = min(1.25, v / ref.get(m, 0.6))
                px[x, y] = tuple(int(max(0, min(1, c * k)) * 255) for c in t) + (a,)
                if m in ('brown', 'green'):
                    mp[x, y] = 255
    if splat:
        rnd = random.Random(seed)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(splat):
            cx, cy = rnd.uniform(0, img.width), rnd.uniform(0, img.height)
            col = SPLAT[rnd.randrange(4)]
            r0 = rnd.uniform(3, 9)
            d.ellipse((cx - r0, cy - r0, cx + r0, cy + r0), fill=col)
            for _ in range(rnd.randrange(2, 5)):
                ox, oy, rr = rnd.uniform(-3, 3) * r0, rnd.uniform(-3, 3) * r0, rnd.uniform(1, 3)
                d.ellipse((cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr), fill=col)
            if rnd.random() < 0.5:  # drip
                ln = rnd.uniform(10, 30)
                d.rounded_rectangle((cx - r0 * 0.35, cy, cx + r0 * 0.35, cy + ln), r0 * 0.35, fill=col)
        a = lay.getchannel('A')
        lay.putalpha(Image.fromarray(__import__('numpy').minimum(__import__('numpy').array(a), __import__('numpy').array(mask))))
        img.alpha_composite(lay)
    return img


def render(svg_text, path):
    tmp = path[:-4] + '.svg'
    open(tmp, 'w', encoding='utf-8').write(svg_text)
    return tmp


GOATEE = (p('M 22 6 C 40 18, 96 18, 114 6 C 118 40, 98 70, 86 96 L 80 84 L 70 128 '
            'L 62 92 L 54 104 C 40 80, 18 44, 22 6 Z', '#d6cfc1', sw=5)
          + p('M 56 30 C 62 60, 66 80, 68 100', 'none', stroke='#a59d8f', sw=3)
          + p('M 82 30 C 80 52, 78 66, 76 80', 'none', stroke='#a59d8f', sw=3))

CASTS = {
    'alchemist': dict(
        tag='mg',
        head=dict(old=True, hat='beanie'),
        prop=dict(body='#e23b3b', label='#ffd23f', tag='#2ec4e6'),
        coat={'brown': '#3a4c69', 'gold': '#f08a2c', 'light': '#f3efe6'},
        legs={'brown': '#6f7046'}, feet={'brown': '#c48a3a'},
        neck={'light': '#7a4a2a', 'brown': '#4a2a18'}, hands={'light': '#c48d5c'},
        ref={'brown': 0.6, 'gold': 0.85, 'light': 0.97, 'green': 0.6, 'blue': 0.45},
    ),
    'homunculus': dict(
        tag='fg',
        head=dict(fur='#9a6232', fur_shade='#7a4a24', hat='bucket', smudge='#ff4fa0'),
        prop=dict(body='#2ec4e6', label='#ff3d8b', tag='#ffd23f'),
        coat={'green': '#7b4bb3', 'light': '#f6f3ec', 'blue': '#ffd23f'},
        legs={'blue': '#3a3a48'}, feet={'brown': '#34343e'},
        neck={'light': '#9a6232'}, hands={'light': '#d1a06c'},
        ref={'brown': 0.4, 'gold': 0.85, 'light': 0.97, 'green': 0.6, 'blue': 0.42},
    ),
}

COAT = ('robe', 'arm_', 'torso')
LEGS = ('leg_', 'pelvis')


def build(who):
    c = CASTS[who]
    cast_dir = os.path.join(APP, 'static/assets/castSpine43', who)
    regions = load_regions(cast_dir)
    prefix = json.load(open(os.path.join(cast_dir, 'cast.json')))['wildAlchemy']['prefix']
    out = os.path.join(OUT, 'parts_' + c['tag'])
    os.makedirs(out, exist_ok=True)
    svgs = []
    for full, img in regions.items():
        name = full[len(prefix):]
        w, h = img.size
        if name.startswith('head_'):
            expr = name.split('_')[1]
            svgs.append(render(svg(w, h, f'<g transform="scale({w/252} {h/228})">{head(expr, **c["head"])}</g>'), os.path.join(out, name + '.png')))
            continue
        if name == 'beard_1':
            svgs.append(render(svg(w, h, f'<g transform="translate({w*0.1} 62) scale({w/135*0.8} 0.8)">{GOATEE}</g>'), os.path.join(out, name + '.png')))
            continue
        if name == 'prop':
            svgs.append(render(svg(w, h, spray_can(w, h, **c['prop'])), os.path.join(out, name + '.png')))
            continue
        if name.startswith(COAT):
            res = recolor(img, c['coat'], c['ref'], splat=6 if name.startswith('robe') else 2, seed=hash(name) & 0xffff)
        elif name.startswith(LEGS):
            res = recolor(img, {**c['coat'], **c['legs']}, c['ref'])
        elif name.startswith('foot'):
            res = recolor(img, c['feet'], c['ref'])
        elif name == 'neck':
            res = recolor(img, c['neck'], c['ref'])
        elif name.startswith('hand'):
            res = recolor(img, c['hands'], c['ref'])
        else:
            res = img
        res.save(os.path.join(out, name + '.png'))
    return out, svgs


if __name__ == '__main__':
    dirs = []
    for who in CASTS:
        out, svgs = build(who)
        dirs.append(out)
    for d in dirs:
        subprocess.run(['node', os.path.join(HERE, 'render_svg.mjs'), d], check=True)
