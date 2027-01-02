"""E、F 段畫面樣張 → 樣張/第2批EF_*.png。先跑 heist_scenes.py、heist_inbetween.py"""
import json
import sys

import numpy as np
from PIL import Image

import heist_batch1 as b1
import heist_batch2_mock as mock
import heist_common as hc

OUT = hc.PROP / '樣張'
BX, BY = 480, 190
RECT = json.loads((hc.CUT / 'ui' / 'rects.json').read_text(encoding='utf-8'))


def L(n):
    return mock.load(n)


def tiles():
    t = {**{s: mock.on(mock.HIGH, s) for s in ('H1', 'H2', 'H3', 'H4')}, **{s: mock.on(mock.LOW, s) for s in ('L1', 'L2', 'L3', 'L4')}}
    t.update(W=L('W'), V1=b1.amount(L('V1'), '5x', 'ink0'), V2=b1.amount(L('V2'), '25x', 'ink0'), V3=b1.amount(L('V3'), '500x', 'ink0'),
             K=b1.amount(L('K'), '1000x', 'cyan2'), D=L('D'), A=L('A'), X=L('D-spent'))
    t['.'] = L('HS-slot-empty')
    return t


MG = ['H1 L1 H4 L2 H2', 'L3 W L4 V2 H3', 'H2 H3 V1 W L1', 'L4 L2 H1 L3 V3']
HS = ['V1 . K . V2', '. D V1 V2 .', 'V3 . A . X', '. V1 . . V2']


def draw(name, bg, board, who, frame, objs=(), seq=None, dim=0, down=0):
    cut = {n: L(n) for n in ('HK', 'LS', 'DM', 'lamp-off', 'lamp-on', 'lamp-alarm')}
    cut['frame'], cut['bg-mg'] = L(frame), L(f'scene/{bg}').copy()
    b = Image.fromarray(cut['bg-mg'])
    for o, x, y in objs:
        b.alpha_composite(Image.fromarray(L(f'scene/{o}')), (x, y))
    a = np.array(b)
    if dim:  # 只壓場景，盤面和人物不壓
        a[..., :3] = (a[..., :3] * (1 - dim)).astype(np.uint8)
    cut['bg-mg'] = np.roll(a, down, 0)  # 場景往下挪幾點，警示燈才不會被 16:9 裁掉
    if seq:
        f = L(f'seq/{seq}')
        cut[who] = np.zeros((196, 220, 4), np.uint8)
        cut[who][:, 22:198] = f
        cut[who] = cut[who][36:, 30:190] if not f[:36].any() else cut[who][36:, 30:190]
    t = tiles()
    cv = b1.stage(cut, {(c, r): t[s] for r, row in enumerate(board) for c, s in enumerate(row.split())}, who, name)
    if board is HS:
        for r, row in enumerate(HS):
            for c, s in enumerate(row.split()):
                if s in ('V1', 'V2', 'V3', 'K'):
                    b1.paste(cv, L('HS-slot-lock'), BX + c * 192, BY + r * 144, 3)
    cv.convert('RGB').save(OUT / name)
    return cv


def centre(cv, art, y, z):
    b1.paste(cv, art, (cv.width - art.shape[1] * z) // 2, y, z)


def full(bg):
    cv = Image.new('RGBA', (1920, 1080))
    b1.paste(cv, L(f'scene/{bg}')[15:285, 16:496], 0, 0, 4)
    return cv


def wins():
    for bg, w, who, f in (('bigwin-bg-1', 'word-big-win', 'HK', 'HK-win-big/f09'), ('bigwin-bg-2', 'word-mega-win', 'LS', 'LS-win-big/f09'), ('bigwin-bg-3', 'word-max-win', 'DM', 'DM-win-big/f09')):
        cv = full(bg)
        centre(cv, L(f'ui/{w}'), 170, 4)
        centre(cv, L('ui/ui-win-plate'), 400, 4)
        b1.paste(cv, L(f'seq/{f}'), 60, 1040 - 186 * 4, 4)
        cv.convert('RGB').save(OUT / f'第2批EF_大獎_{w[5:-4]}.png')


def load():
    cv = full('load-bg')
    cv.alpha_composite(Image.new('RGBA', cv.size, hc.rgb('ink0') + (120,)))
    centre(cv, L('ui/logo-252'), 20, 3)
    for i, who in enumerate(('LS', 'HK', 'DM')):
        b1.paste(cv, L(who), 960 - 240 + (i - 1) * 520, 1060 - 150 * 3, 3)
    cv.convert('RGB').save(OUT / '第2批EF_讀取頁.png')


def result():
    cv = Image.open(OUT / '第2批EF_HoldSpin.png').convert('RGBA')
    cv.alpha_composite(Image.new('RGBA', cv.size, hc.rgb('ink0') + (150,)))
    centre(cv, L('ui/ui-result'), 200, 4)
    centre(cv, L('ui/word-hold-spin'), 50, 4)
    cv.convert('RGB').save(OUT / '第2批EF_結算.png')


def port():
    o = Image.new('RGBA', (1080 * 4 + 60, 1920))
    t = tiles()
    for i, (bg, board, frame) in enumerate((('BG-mg-port', MG, 'frame'), ('BG-hs-port', HS, 'HS-frame'), ('BG-cb-port', HS, 'HS-frame'), ('load-port', None, None))):
        cv = Image.new('RGBA', (1080, 1920))
        b1.paste(cv, L(f'scene/{bg}')[16:496, 11:281], 0, 0, 4)
        if board:
            whole = b1.stage({**{n: L(n) for n in ('HK', 'lamp-off', 'lamp-on')}, 'HK': np.zeros((150, 160, 4), np.uint8), 'frame': L(frame), 'bg-mg': L('scene/BG-mg-far')},
                             {(c, r): t[s] for r, row in enumerate(board) for c, s in enumerate(row.split())}, 'HK', '_tmp.png')
            cv.alpha_composite(whole.crop((441, 148, 1479, 806)), (21, 620))
            b1.paste(cv, L('HK'), 700, 1790 - 150 * 2, 2)
        else:
            centre(cv, L('ui/logo-252'), 60, 4)
            for k, who in enumerate(('LS', 'HK', 'DM')):
                b1.paste(cv, L(who), 540 - 240 + (k - 1) * 340, 1860 - 450, 3)
        o.alpha_composite(cv, (i * 1100, 0))
    (OUT / '_tmp.png').unlink(missing_ok=True)
    o.convert('RGB').resize((o.width // 2, o.height // 2), Image.BOX).save(OUT / '第2批EF_直式.png')


def main(which):
    if 'mg' in which:
        draw('第2批EF_主遊戲.png', 'BG-mg-far', MG, 'HK', 'frame', [('camera/k01', 52, 16)])
    if 'hs' in which:
        draw('第2批EF_HoldSpin.png', 'BG-hs-far', HS, 'LS', 'HS-frame', [('siren/k02', 466, 5)], down=12)
        result()
    if 'cb' in which:
        draw('第2批EF_中央銀行.png', 'BG-cb-far', HS, 'DM', 'HS-frame', [('gear-door/k01', 450, 122)])
    if 'win' in which:
        wins()
    if 'load' in which:
        load()
    if 'port' in which:
        port()


if __name__ == '__main__':
    main(sys.argv[1:] or ('mg', 'hs', 'cb', 'win', 'load', 'port'))
