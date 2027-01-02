"""讀取頁（components/ui/IntroFeatures.svelte）的零件與演員，只寫 ui/intro/ 與自己的資產登記。

    python design/cels/build_zombie_intro.py [總表.png]

horde：三種殭屍放大成和倖存者同高（RotSprite 重畫，不是把點拉大），走路 8 張、中槍後仰 2 張、翻滾飛走 8 張，錨點在腳底／身體中心。
bits：殭屍頭（波動度）、倍率數字、釘子。板子、木牌、膠帶、按鈕、進度條是 CSS border-image 用的九宮格，1 點＝畫面上 1 個 --d。
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build_zombie_game as g
import zombie_common as zc
import zombie_ko as ko

BIG = 2.06
GROUND = 20  # 腳踝（相對髖）踩地的高度


def walk_legs(p):
    """面朝左拖著腳走：踩地 60%、抬腳 40%"""
    out = []
    for q in (p % 1, (p + 0.5) % 1):
        if q < 0.6:
            x, lift = -11 + 22 * q / 0.6, 0
        else:
            u = (q - 0.6) / 0.4
            x, lift = 11 - 22 * u, 5 * np.sin(np.pi * u)
        out.append(((x / 2 - 2.5 - lift * 0.5, 10 - lift * 0.5), (x, GROUND - lift)))
    return out


def horde():
    fr = []
    for z, (back, front, thigh, shin, shoe) in ko.LOOK.items():
        look, acts = (thigh, shin, shoe), g.act_frames(z)
        rest = g.load(f'symbols/{z}') if (zc.CUT / f'symbols/{z}.png').exists() else g.load(z)
        mid = (ko.HIP[0], ko.HIP[1] - 14)

        def big(a, rot, sx=1.0, sy=1.0):
            return ko.turn(a, rot, BIG * sx, BIG * sy, 300, mid)
        for i in range(8):
            a = ko.body(rest, walk_legs(i / 8), look)[0]
            s = big(a, 2.5 * np.sin(2 * np.pi * i / 8))
            c, (ax, _) = ko.crop(s, 150)
            fr.append((f'zsHorde{z}w{i + 1}', c, (ax, c.shape[0] - 3)))
        kicks = [ko.body(acts[f'h{back + (i % 2)}'], ko.KICKS[i], look)[0] for i in (0, 1)]
        for i, (r, sx, sy) in enumerate(((-6, 0.9, 1.08), (10, 1.08, 0.94))):
            fr.append((f'zsHorde{z}h{i + 1}', *ko.crop(big(kicks[0], r, sx, sy), 150)))
        for i in range(8):
            fr.append((f'zsHorde{z}f{i + 1}', *ko.crop(big(kicks[i % 2], 20 + i * 45), 150)))
    return fr


class Pad:
    """在點格上塗方塊"""

    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)

    def box(self, x, y, w, h, c):
        self.a[y:y + h, x:x + w] = (*zc.rgb(c), 255) if c else 0
        return self

    def rim(self, x, y, w, h, top, low):
        """上、左亮，下、右暗"""
        return self.box(x, y, w, 1, top).box(x, y, 1, h, top).box(x, y + h - 1, w, 1, low).box(x + w - 1, y, 1, h, low)

    def nail(self, x, y):
        return self.box(x, y, 4, 4, 'ink0').box(x, y, 3, 3, 'steel1').box(x, y, 2, 2, 'steel2').box(x, y, 1, 1, 'white')


def card():
    """鋼板：切角、釘子、內凹的暗面。48×48，切 16"""
    p = Pad(48, 48)
    p.box(1, 0, 46, 48, 'ink0').box(0, 1, 48, 46, 'ink0')
    p.box(1, 1, 46, 46, 'steel1').rim(1, 1, 46, 46, 'steel2', 'steel0')
    p.box(5, 5, 38, 38, 'ink0').box(6, 6, 36, 36, 'ink1').box(6, 6, 36, 2, 'ink0').box(6, 41, 36, 1, 'night0')
    for x in (1, 42):
        for y in (1, 42):
            p.box(x, y, 5, 5, 'steel0')
            p.nail(x + 1, y + 1)
    return p.a


def plank():
    """釘在板子上的木牌：兩端是裂開的斷口和釘子。64×22，左右切 20"""
    p = Pad(64, 22)
    p.box(2, 1, 60, 18, 'ink0')
    p.box(3, 2, 58, 16, 'wood1').box(3, 2, 58, 1, 'wood2').box(3, 17, 58, 1, 'wood0')
    for y, x0, x1 in ((6, 5, 19), (13, 8, 18), (9, 44, 58), (14, 46, 60), (6, 20, 44), (13, 20, 44)):
        p.box(x0, y, x1 - x0, 1, 'wood0')
    # 斷口
    for y, cut in zip(range(1, 19), (1, 2, 0, 1, 3, 2, 0, 0, 2, 4, 3, 1, 0, 2, 1, 0, 1, 2)):
        for side in (0, 1):
            k = cut if side == 0 else (cut * 3 + y) % 5
            xs = slice(0, 2 + k) if side == 0 else slice(62 - k, 64)
            p.a[y, xs] = 0
            e = 2 + k if side == 0 else 61 - k
            p.a[y, e] = (*zc.rgb('ink0'), 255)
    p.nail(10, 8)
    p.nail(50, 8)
    # 木牌壓在板子上的影子
    m = p.a[..., 3] > 0
    for dy in (1, 2):
        under = np.zeros_like(m)
        under[dy:] = m[:-dy]
        p.a[under & (p.a[..., 3] == 0)] = (*zc.rgb('ink0'), 255)
    return p.a


def tag():
    """底部的小鋼牌。36×36，切 12"""
    p = Pad(36, 36)
    p.box(1, 0, 34, 36, 'ink0').box(0, 1, 36, 34, 'ink0')
    p.box(1, 1, 34, 33, 'steel0').rim(1, 1, 34, 33, 'steel1', 'ink1').box(4, 4, 28, 27, 'ink0').box(5, 5, 26, 25, 'ink1')
    for x in (2, 31):
        for y in (2, 30):
            p.box(x, y, 2, 2, 'steel2')
    return p.a


def button(face, light, dark, sunk=False):
    """萊姆綠的大按鈕，左右各一段警示斜紋。60×34，左右切 24、上下切 9"""
    p = Pad(60, 34)
    p.box(1, 0, 58, 34, 'ink0').box(0, 1, 60, 32, 'ink0')
    top = 3 if sunk else 1
    p.box(1, top, 58, 32 - top, dark).box(1, top, 58, 28 - (0 if sunk else 1), face).rim(1, top, 58, 27, light, dark)
    for x in range(3, 21):
        for y in range(top + 2, top + 25):
            for xx in (x, 59 - x):
                lean = (xx + y) if x == xx else (xx - y)
                p.a[y, xx] = (*zc.rgb('gold1' if lean % 10 < 5 else 'ink0'), 255)
    for x in (2, 21, 38, 57):
        p.box(x, top + 2, 1, 23, 'ink0')
    return p.a


def track():
    """進度條的槽。12×12，切 4"""
    p = Pad(12, 12)
    p.box(1, 0, 10, 12, 'ink0').box(0, 1, 12, 10, 'ink0').rim(1, 1, 10, 10, 'steel0', 'steel1').box(2, 2, 8, 8, 'ink0')
    return p.a


HEAD = '''
..kkk.kkk..
.khhhkhhhk.
khhhhhhhhhk
khggghgghhk
kggggggggGk
gkwwkgwwkGg
kgwkwgwkwGk
.kwwkgwwkG.
.kgggggggk.
.kgkrrkgGk.
.kggkkggGk.
..kkkkkkk..
'''.split()


def head(lit=True):
    tone = {'k': 'ink0', 'h': 'wood1', 'g': 'green2', 'G': 'green1', 'w': 'cream1', 'r': 'red1'} if lit else {c: 'steel0' for c in 'hgGwr'} | {'k': 'ink0'}
    a = np.zeros((len(HEAD), len(HEAD[0]), 4), np.uint8)
    for y, row in enumerate(HEAD):
        for x, c in enumerate(row):
            if c != '.':
                a[y, x] = (*zc.rgb(tone[c]), 255)
    return a


def number(text, fill):
    """倍率數字：點陣字原尺寸，不帶灰階"""
    font = ImageFont.truetype(str(g.APP / 'static/fonts/ZombieSiegePixels.ttf'), 20)
    im = Image.new('1', (80, 40))
    ImageDraw.Draw(im).text((8, 8), text, 1, font=font)
    m = np.array(im)
    ys, xs = np.nonzero(m)
    m = np.pad(m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 2)
    near = sum(np.roll(np.roll(m, i, 1), j, 0).astype(int) for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2)) > 0
    a = np.zeros((*m.shape, 4), np.uint8)
    a[near] = (*zc.rgb('ink0'), 255)
    a[m] = (*zc.rgb(fill), 255)
    return a


def cut_from(rel, names):
    """已經做好的圖集裡的幾張（含錨點）：讀取頁不必為了幾格去載整張大圖"""
    doc = json.loads((g.OUT / f'{rel}.json').read_text(encoding='utf-8'))
    a = np.array(Image.open(g.OUT / f'{rel}.webp').convert('RGBA'))
    out = []
    for n, f in doc['frames'].items():
        if not names(n):
            continue
        r, c = f['frame'], f.get('anchor') or {'x': 0.5, 'y': 0.5}
        out.append((n, a[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']], (c['x'] * r['w'], c['y'] * r['h'])))
    assert out, rel
    return out


FX = re.compile(r'zsFx_(mzSheriff|mzCheer|mzCourier|hitSheriff|hitCheer|hitCourier|goo|pow)\d+$')


def main():
    fr = horde()
    print('horde', len(fr), g.atlas('ui/intro/horde', fr, 'zsIntroHorde', width=1500))
    bits = [('head', head(), None), ('head_off', head(False), None)]
    bits += [(f'x{n}', number(f'x{n}', 'dusk2' if n == 8 else 'yellow'), None) for n in (2, 3, 4, 8)]
    bits += cut_from('scene/fx', FX.match)
    bits += cut_from('symbols/acts', re.compile(r'zsSVSHa\d+$|zsZOh[2-4]$').match)
    bits += cut_from('symbols/ko', re.compile(r'zsKoZOf\d+$').match)
    bits += cut_from('fx/parts', re.compile(r'zs(Pizza|Confetti)\d+$').match)
    bits += [(f'card_{n}', np.array(Image.open(g.OUT / f'cards/{n}.png').convert('RGBA')), None) for n in ('zombie', 'survivor', 'low')]
    bits += [(f'sym_{n}', np.array(Image.open(g.OUT / f'symbols/{n}.png').convert('RGBA')), None) for n in ('W', 'ZO', 'SVSH')]
    print('bits', len(bits), g.atlas('ui/intro/bits', bits, 'zsIntroBits', width=1024))
    kit = {'card': card(), 'plank': plank(), 'tag': tag(), 'track': track(), 'go': button('lime', 'yellow', 'green0'), 'go_lit': button('green2', 'white', 'green1'), 'go_down': button('leaf', 'green1', 'green0', True)}
    for n, a in kit.items():
        g.save(f'ui/intro/{n}.png', a)
    if len(sys.argv) > 1:
        W = Image.new('RGB', (1700, 1250), (90, 70, 120))
        x = y = h = 0
        for n, a, _ in fr:
            im = Image.fromarray(a)
            if x + im.width > 1690:
                x, y, h = 0, y + h + 4, 0
            W.paste(im, (x, y), im)
            x, h = x + im.width + 4, max(h, im.height)
        x, y = 0, y + h + 8
        for a in [*kit.values(), *[b[1] for b in bits[:6]]]:
            im = Image.fromarray(a)
            im = im.resize((im.width * 3, im.height * 3), 0)
            W.paste(im, (x, y), im)
            x += im.width + 10
        W.save(sys.argv[1])


if __name__ == '__main__':
    main()
