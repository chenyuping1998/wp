"""Pixel Heist 12-26：cut/ 的定稿 → 遊戲用圖集（1 倍點，一個素材點 = 一個圖集像素）。

    python design/cels/build_heist_game.py

讀  design/source/pixel-heist/cut/（build_heist_inputs / heist_parts / heist_scenes / heist_seq_fix 的結果）
寫  static/assets/sprites/pixelHeist/
      symbols/  靜止獎圖與牌、acts.json（'sprites'：每張有自己的鍵 ph<代號><a|i|k|l|o|s><n>）
      cards/    高低獎圖的底牌（程式畫）
      hold/     Hold & Spin 的機關圖集 parts.json（'sprites'）
      cast/     <hk|ls|dm>_<動作>.json（'spriteSheet'，裁到該動作用到的範圍，錨點 = 腳底中心）
      scene/    底圖、讀取頁、大獎底圖、鏡頭／警示燈／齒輪門
      ui/       盤框、LOGO、大獎字、金額牌、結算卡、購買圖示、選角海報
"""
import base64
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

import heist_common as hc

CUT = hc.CUT
OUT = Path(__file__).resolve().parents[2] / 'static/assets/sprites/pixelHeist'
SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4']
TILES = ['W', 'V1', 'V2', 'V3', 'K', 'D', 'A']
FOOT = (88, 186)  # 人物畫布 176×196 的腳底中心
PEOPLE = {'HK': 'hk', 'LS': 'ls', 'DM': 'dm'}
CLIPS = ['idle-blink', 'watch', 'collect', 'dynamite', 'key', 'alarm', 'win-small', 'win-big', 'win-big-low', 'sigh', 'grand', 'flourish']


def load(rel):
    return np.array(Image.open(CUT / f'{rel}.png').convert('RGBA'))


def seq(code):
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted((CUT / 'seq' / code).glob('f*.png'))]


def parts(code):
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted((CUT / code).glob('k*.png'))]


def save(rel, a):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a).save(p, lossless=True, exact=True, method=6) if p.suffix == '.webp' else Image.fromarray(a).save(p, optimize=True)


def atlas(rel, frames, stem=None, width=1024):
    """frames: [(名字, 圖, 錨點 (x, y) 或 None)]，照高度由大到小排架"""
    order = sorted(range(len(frames)), key=lambda i: -frames[i][1].shape[0])
    place, x, y, row = {}, 0, 0, 0
    for i in order:
        h, w = frames[i][1].shape[:2]
        if x and x + w > width:
            x, y, row = 0, y + row + 2, 0
        place[i] = (x, y)
        x += w + 2
        row = max(row, h)
    W = max(place[i][0] + frames[i][1].shape[1] for i in place)
    H = max(place[i][1] + frames[i][1].shape[0] for i in place)
    assert W <= 2048 and H <= 2048, (rel, W, H)
    img, data = np.zeros((H, W, 4), np.uint8), {}
    for i, (name, a, anchor) in enumerate(frames):
        (px, py), (h, w) = place[i], a.shape[:2]
        img[py:py + h, px:px + w] = a
        ax, ay = anchor or (w / 2, h / 2)
        data[name] = {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                      'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
                      'anchor': {'x': ax / w, 'y': ay / h}}
    save(rel + '.webp', img)
    doc = {'frames': data, 'meta': {'image': Path(rel).name + '.webp', 'size': {'w': W, 'h': H}, 'scale': '1'}}
    if stem:
        doc['animations'] = {stem: list(data)}
    (OUT / f'{rel}.json').write_text(json.dumps(doc, separators=(',', ':')), encoding='utf-8')
    return W, H


def vault_cels():
    return {f'{v}{tag}{n}': f for v in ('V1', 'V2', 'V3') for tag, act in (('i', 'idle-motion'), ('k', 'lock'), ('o', 'open')) for n, f in enumerate(seq(f'{v}-{act}'), 1)}


def symbols():
    packed = json.loads(subprocess.check_output(['node', str(Path(__file__).with_name('treasures.mjs'))]))
    art = {k: np.frombuffer(base64.b64decode(blob), np.uint8).reshape(h, w, 4) for k, (w, h, blob) in packed.items()}
    for s in SYMBOLS + TILES + ['D-spent']:
        save(f'symbols/{s.replace("-", "_")}.png', art[s] if s in art else load(s))
    for n, card in enumerate(['low', 'high', 'diamond', 'watch', 'case']):
        save(f'cards/{card}.png', art[f'card{n}'])
    fr = []
    for s in SYMBOLS + TILES:
        if s in art:
            continue
        for tag, act in (('a', 'act'), ('i', 'idle-motion'), ('k', 'lock'), ('l', 'land'), ('o', 'open'), ('s', 'spin'), ('c', 'collect')):
            fr += [(f'ph{s}{tag}{n}', f, None) for n, f in enumerate(seq(f'{s}-{act}'), 1)]
    print('acts', len(fr), atlas('symbols/acts', fr, width=1400))
    motion(art)


def motion(art=None):
    """停輪、中獎、待機的大動作（heist_capers.py）→ symbols/motion.* ＋ src/game/symbolMotion.ts"""
    import heist_capers as c
    fr, table = c.build(art or c.treasures(), vault_cels())
    print('motion', len(fr), atlas('symbols/motion', fr, width=2040))
    rows = ''.join(f"\t{k}: [{','.join('[' + ','.join([repr(r[0])] + [str(v) for v in r[1:]]) + ']' for r in v)}],\n" for k, v in table.items())
    (Path(__file__).resolve().parents[2] / 'src/game/symbolMotion.ts').write_text(
        '/** Written by design/cels/build_heist_game.py motion(): 30 fps drawings of each act, [texture, width, height, centre x, centre y, dots off the card] in art px */\n'
        "export type MotionRow = readonly [string, number, number, number, number, number];\n"
        'export const SYMBOL_MOTION: Record<string, readonly MotionRow[]> = {\n' + rows + '};\n', encoding='utf-8', newline='\n')


def hold():
    fr = [(f'phBlast{n}', f, None) for n, f in enumerate(seq('D-blast'), 1)]
    fr += [(f'phWave{n}', f, None) for n, f in enumerate(seq('D-wave'), 1)]
    fr += [(f'phBag{n}', f, (32, 53)) for n, f in enumerate(parts('HS-bag'), 1)]
    fr += [(f'phDust{n}', f, (32, 31)) for n, f in enumerate(parts('fx-dust'), 1)]
    fr += [(f'phCash{n}', f, None) for n, f in enumerate(parts('fx-cash'), 1)]
    fr += [(f'phWheel{n}', f, None) for n, f in enumerate(parts('GR-wheel'), 1)]
    fr += [(k, load(c), None) for k, c in (('phSlot', 'HS-slot-empty'), ('phLock', 'HS-slot-lock'), ('phLampOff', 'lamp-off'), ('phLampOn', 'lamp-on'),
                                           ('phLampAlarm', 'lamp-alarm'), ('phLaserOff', 'HS-laser-off'), ('phLaserOn', 'HS-laser-on'),
                                           ('phDoorL', 'GR-door-l'), ('phDoorR', 'GR-door-r'))]
    print('hold', len(fr), atlas('hold/parts', fr, width=1024))


def cast():
    px = 0
    for who, k in PEOPLE.items():
        for clip in CLIPS:
            fs = seq(f'{who}-{clip}')
            foot = FOOT
            if clip == 'idle-blink':  # 眨眼是從靜止圖（104×150 一類的小畫布）編輯的，用備戰第 1 格對齊腳底
                def corner(a):
                    ys, xs = np.nonzero(a[..., 3])
                    return xs.min(), ys.max()
                (ix, iy), (wx, wy) = corner(fs[0]), corner(seq(f'{who}-watch')[0])
                foot = (FOOT[0] - int(wx) + int(ix), FOOT[1] - int(wy) + int(iy))
            stack = np.stack(fs)[..., 3].max(0)
            ys, xs = np.nonzero(stack)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            stem = f'{k}_{clip.replace("-", "_")}'
            w, h = atlas(f'cast/{stem}', [(f'{stem}_{i:02d}', f[y0:y1, x0:x1], (foot[0] - x0, foot[1] - y0)) for i, f in enumerate(fs)], stem=stem, width=1024)
            px += w * h
        save(f'cast/{k}_still.png', load(who)[:, 28:132])  # 104×150，讀取頁和說明頁
    print('cast 解碼後', round(px * 4 / 1e6), 'MB')


def framed(name):
    """93×93 的左上角零件 → 整個盤框（中間 320×192 透明），拼法同 heist_batch1.stage()"""
    fr = load(name)
    corner, top, left = b1.frame_parts(fr)
    iy = np.nonzero(top[..., 3].max(1))[0].max() + 1
    ix = np.nonzero(left[..., 3].max(0))[0].max() + 1
    W, H = 320 + 2 * ix, 192 + 2 * iy
    cv = Image.new('RGBA', (W, H))
    put = lambda a, x, y: cv.alpha_composite(Image.fromarray(a.copy()), (int(x), int(y)))
    for x in range(0, 320, 19):
        n = min(19, 320 - x)
        put(top[:iy, :n], ix + x, 0)
        put(top[:iy, :n][::-1], ix + x, H - iy)
    for y in range(0, 192, 19):
        n = min(19, 192 - y)
        put(left[:n, :ix], 0, iy + y)
        put(left[:n, :ix][:, ::-1], W - ix, iy + y)
    for fx in (0, 1):
        for fy in (0, 1):
            p = corner[::-1 if fy else 1, ::-1 if fx else 1]
            put(p, W - 26 if fx else 0, H - 26 if fy else 0)
    a = np.array(cv)
    over = a[iy:-iy, ix:-ix, 3] > 0
    print(name, (W, H), '框內緣', (int(ix), int(iy)), '角壓進盤面的點', int(over.sum()))
    return a


def scene():
    for src, dst in (('BG-mg-far', 'mg'), ('BG-hs-far', 'hs'), ('BG-cb-far', 'cb'), ('BG-mg-port', 'mg_port'), ('BG-hs-port', 'hs_port'), ('BG-cb-port', 'cb_port'),
                     ('load-bg', 'load'), ('load-port', 'load_port'), ('bigwin-bg-1', 'win1'), ('bigwin-bg-2', 'win2'), ('bigwin-bg-3', 'win3')):
        save(f'scene/{dst}.png', load(f'scene/{src}'))
    for code, stem in (('camera', 'camera'), ('siren', 'siren'), ('gear-door', 'gear_door')):
        fs = parts(f'scene/{code}')
        atlas(f'scene/{stem}', [(f'{stem}_{i:02d}', f, (0, 0)) for i, f in enumerate(fs)], stem=stem)


def ui():
    save('ui/frame.png', framed('frame'))
    save('ui/frame_hold.png', framed('HS-frame'))
    for src, dst in (('logo-252', 'logo'), ('logo-128', 'logo_small'), ('ui-result', 'result'), ('ui-win-plate', 'win_plate')):
        save(f'ui/{dst}.png', load(f'ui/{src}'))
    for w in ('big-win', 'super-win', 'mega-win', 'max-win', 'grand', 'hold-spin'):
        save(f'ui/word_{w.replace("-", "_")}.png', load(f'ui/word-{w}'))
    for b in ('heat', 'inside', 'bonus', 'super', 'mega'):
        save(f'ui/buy_{b}.png', load(f'ui/buy-{b}'))


if __name__ == '__main__':
    symbols()
    hold()
    cast()
    scene()
    ui()
    print('檔案合計', round(sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) / 1e6, 2), 'MB')
