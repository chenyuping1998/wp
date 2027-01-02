"""Zombie Siege：cut/ 的定稿 → 遊戲用圖集（1 倍點，一個素材點 = 一個圖集像素）＋ src/game/assetsZombie.ts。

    python design/cels/build_zombie_game.py

讀  design/source/zombie-siege/cut/（zombie_batch1 / zombie_parts / zombie_seq 的結果）
寫  static/assets/sprites/zombieSiege/
      symbols/  靜止獎圖、acts.json（倖存者開槍 a、殭屍中彈 h／擋線 b、釘牌 p）、motion.json（落地、待機、中獎）
      cards/    底牌（程式畫）
      fx/       彈道、直升機、坦克 parts.json（'sprites'）
      cast/     <sh|ch|cr>_<動作>.json（'spriteSheet'，裁到該動作用到的範圍，錨點 = 腳底中心）
      scene/    底圖、讀取頁、大獎底圖、兩側物件
      ui/       盤框、LOGO、大獎字、金額牌、結算卡、購買圖示、天亮計
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import zombie_batch1 as b1
import zombie_common as zc

CUT = zc.CUT
APP = Path(__file__).resolve().parents[2]
OUT = APP / 'static/assets/sprites/zombieSiege'
OBJECTS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'S']
SV, Z = ['SVSH', 'SVCH', 'SVCR'], ['ZO', 'ZC', 'ZJ']
CARDS = {'high': ('night1', 'night2'), 'low': ('ink1', 'steel0'), 'scatter': ('night0', 'dusk2'), 'zombie': ('stone0', 'green2'), 'survivor': ('wood1', 'gold1')}
FOOT = (92, 186)  # 人物畫布 184×196 的腳底中心
PEOPLE = {'SH': 'sh', 'CH': 'ch', 'CR': 'cr'}
CLIPS = ['idle-blink', 'watch', 'shoot', 'reshoot', 'dawn', 'win-small', 'win-big', 'win-big-low', 'sigh', 'flourish']
KEYS = []  # (鍵, 型別, 檔, 是否先載)


def load(rel):
    return np.array(Image.open(CUT / f'{rel}.png').convert('RGBA'))


def seq(code):
    d = CUT / 'seq' / f'{code}-v2'
    d = d if d.exists() else CUT / 'seq' / code
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted(d.glob('f*.png'))]


def parts(code):
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted((CUT / 'parts' / code).glob('k*.png'))]


def save(rel, a, key=None, preload=False):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(a)
    if p.suffix == '.webp':
        im.save(p, lossless=True, exact=True, method=6)
    else:
        n = im.getcolors(256)
        if n and a[..., 3].min() == 255:  # 不透明且色數少：索引色
            im.convert('RGB').quantize(len(n), dither=0).save(p, optimize=True)
            assert (np.array(Image.open(p).convert('RGB')) == a[..., :3]).all(), rel
        else:
            im.save(p, optimize=True)
    if key:
        KEYS.append((key, 'sprite', rel, preload))


def atlas(rel, frames, key, stem=None, width=1024):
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
    KEYS.append((key, 'spriteSheet' if stem else 'sprites', rel + '.json', False))
    return W, H


ACT_TAGS = {**{s: 'a' for s in SV}, **{s: 'hb' for s in Z}, 'W': 'p'}


def act_frames(s):
    """一張獎圖的全部手繪畫格：{'a1': 圖, …}"""
    out = {}
    for tag, act in (('a', 'act'), ('i', 'idle'), ('l', 'land'), ('h', 'hit'), ('b', 'block'), ('p', 'stick')):
        if (CUT / 'seq' / f'{s}-{act}').exists() or (CUT / 'seq' / f'{s}-{act}-v2').exists():
            out |= {f'{tag}{n}': f for n, f in enumerate(seq(f'{s}-{act}'), 1)}
    return out


def symbols():
    for s in OBJECTS + SV + Z + ['W']:
        save(f'symbols/{s}.png', load(s), f'zs{s}')
    save('symbols/W_held.png', seq('W-stick')[-1], 'zsWHeld')  # 釘好、四角貼膠帶的黏性 W（84×68）
    for name, c in CARDS.items():
        save(f'cards/{name}.png', b1.card(*c), f'zsCard{name.capitalize()}')
    import zombie_symbol_motion as zm
    fr = []
    for s, tags in ACT_TAGS.items():  # ZombieStage 直接播的手繪動作；獎圖自己的落地、待機、中獎在 zombie_symbol_motion
        every = act_frames(s)
        fr += [(f'zs{s}{k}', f, None) for k, f in every.items() if k[0] in tags]
    print('acts', len(fr), atlas('symbols/acts', fr, 'zsActs', width=2040))
    moves, table = zm.build(act_frames)
    print('motion', len(moves), atlas('symbols/motion', moves, 'zsMotion', width=2040))
    rows = ['\t%s: [%s],' % (k, ', '.join("['%s', %s]" % (r[0][2:], ', '.join(f'{v:g}' for v in r[1:])) for r in v)) for k, v in table.items()]
    (APP / 'src/game/symbolMotion.ts').write_text(
        '/** Written by design/cels/build_zombie_game.py (moves: zombie_symbol_motion.py): do not edit.\n'
        ' *  <symbol>_<w win | d reel stop | j idle>: one row per 30 fps drawing: key without "zs", width, height, anchor x, anchor y, offset x, offset y (art px)[, dots off the card when the travel is in the drawing]. */\n'
        'export type MotionRow = readonly [string, number, number, number, number, number, number, number?];\n'
        'export const SYMBOL_MOTION: Record<string, readonly MotionRow[]> = {\n' + '\n'.join(rows) + '\n};\n', encoding='utf-8')


def ko():
    import zombie_ko
    at = zombie_ko.build(act_frames)
    print('ko', len(at), atlas('symbols/ko', at, 'zsKo', width=1024))


def fx():
    fr = [(f'zsPizza{n}', f, None) for n, f in enumerate(parts('proj-pizza'), 1)]
    fr += [(f'zsConfetti{n}', f, None) for n, f in enumerate(parts('proj-confetti'), 1)]
    fr += [(f'zsHeli{n}', f, None) for n, f in enumerate(parts('veh-heli'), 1)]
    fr += [(f'zsTank{n}', f, None) for n, f in enumerate(parts('veh-tank'), 1)]
    for k in ('on', 'off', 'dawn'):
        fr.append((f'zsNight{k.capitalize()}', load(f'dawn-{k}'), None))
    print('fx', len(fr), atlas('fx/parts', fr, 'zsFxParts', width=512))


def cast():
    px = 0
    for who, k in PEOPLE.items():
        K = k.capitalize()
        for clip in CLIPS:
            fs = seq(f'{who}-{clip}')
            foot = FOOT
            if clip == 'idle-blink':  # 眨眼從 160×150 的靜止圖編輯；用備戰第 1 格對齊腳底
                def corner(a):
                    ys, xs = np.nonzero(a[..., 3])
                    return xs.min(), ys.max()
                (ix, iy), (wx, wy) = corner(fs[0]), corner(seq(f'{who}-watch')[0])
                foot = (FOOT[0] - int(wx) + int(ix), FOOT[1] - int(wy) + int(iy))
            stack = np.stack(fs)[..., 3].max(0)
            ys, xs = np.nonzero(stack)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            stem = f'{k}_{clip.replace("-", "_")}'
            pascal = ''.join(p.capitalize() for p in clip.split('-'))
            w, h = atlas(f'cast/{stem}', [(f'{stem}_{i:02d}', f[y0:y1, x0:x1], (foot[0] - x0, foot[1] - y0)) for i, f in enumerate(fs)], f'zs{K}{pascal}', stem=stem, width=1024)
            px += w * h
            print(who, clip, len(fs), '範圍 x', x0 - foot[0], x1 - foot[0], 'y', y0 - foot[1], y1 - foot[1])
        a = load(who)
        xs = np.nonzero(a[..., 3].max(0))[0]
        save(f'cast/{k}_still.png', a[:, xs[0]:xs[-1] + 1], f'zs{K}Still')
    print('cast 解碼後', round(px * 4 / 1e6), 'MB')


def stunts():
    """側邊角色的絕活（zombie_stunts.py）：每人一張圖集，開槍與抬倍率兩段接在一起"""
    import zombie_stunts as zs
    acts = zs.build(seq)
    lines = []
    for k in PEOPLE.values():
        K, mine, fr = k.capitalize(), [a for a in acts if a.who == k], []
        stem = f'{k}_stunt'
        for a in mine:
            base = len(fr)
            for art in a.art:
                ys, xs = np.nonzero(art[..., 3])
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                fr.append((f'{stem}_{len(fr):02d}', art[y0:y1, x0:x1], (zs.AT[0] - x0, zs.AT[1] - y0)))
            rows = ', '.join(f'[{n + base}, {dx}, {dy}, {hold}]' for n, dx, dy, hold in a.rows)
            lines.append(f"\t{k}_{a.tag}: {{ wait: {getattr(a, 'wait', -1)}, rows: [{rows}] }},")
        print('stunt', k, len(fr), atlas(f'cast/{stem}', fr, f'zs{K}Stunt', stem=stem, width=1024))
    (APP / 'src/game/crewStunts.ts').write_text(
        '/** Written by design/cels/build_zombie_game.py (moves: zombie_stunts.py): do not edit.\n'
        ' *  <who>_<shoot | reshoot>: what the figure beside the board does after its last shot. rows: drawing in cast/<who>_stunt, travel x and y (art px), 60 fps frames.\n'
        ' *  wait: the row that stretches so the catch falls on the music (-1: none) */\n'
        'export type StuntRow = readonly [number, number, number, number];\n'
        'export const CREW_STUNTS: Record<string, { wait: number; rows: readonly StuntRow[] }> = {\n' + '\n'.join(lines) + '\n};\n'
        f'/** 60 fps frames from the last shot to the courier\'s catch in those rows */\nexport const CATCH_FRAMES = {zs.CATCH};\n', encoding='utf-8')


def framed():
    """96×96 的左上角零件 → 整個盤框（中間 320×192 透明），拼法同 zombie_batch1.stage()"""
    f = load('frame')
    ys, xs = np.nonzero(f[:, 50, 3])[0], np.nonzero(f[60, :, 3])[0]
    ct, cb, cl, cr = zc.bbox(np.where((np.indices(f.shape[:2]).max(0) < 26)[..., None], f, 0).astype(np.uint8))
    corner, top, left = f[ct:cb, cl:cr], f[ys[0]:ys[-1] + 1, 32:48], f[32:48, xs[0]:xs[-1] + 1]
    ty, lx, o = top.shape[0], left.shape[1], 3
    W, H = 320 + 2 * (lx + o), 192 + 2 * (ty + o)
    cv = Image.new('RGBA', (W, H))
    put = lambda a, x, y: cv.alpha_composite(Image.fromarray(a.copy()), (int(x), int(y)))
    ix, iy = lx + o, ty + o
    for x in range(0, 320, 16):
        put(top, ix + x, o)
        put(top[::-1], ix + x, iy + 192)
    for y in range(0, 192, 16):
        put(left, o, iy + y)
        put(left[:, ::-1], ix + 320, iy + y)
    ch, cw = corner.shape[:2]
    for fx in (0, 1):
        for fy in (0, 1):
            put(corner[::-1 if fy else 1, ::-1 if fx else 1], W - cw if fx else 0, H - ch if fy else 0)
    a = np.array(cv)
    print('frame', (W, H), '框內緣', (ix, iy), '角壓進盤面的點', int((a[iy:-iy, ix:-ix, 3] > 0).sum()))
    return a


def scene():
    for n in ('mg', 'fg', 'sfg', 'dawn'):
        for tag, suffix in (('far', ''), ('port', '_port')):
            save(f'scene/{n}{suffix}.png', load(f'scene/BG-{n}-{tag}'), f'zsScene{n.capitalize()}{"Port" if suffix else ""}')
    save('scene/load.png', load('scene/load-bg'), 'zsSceneLoad', True)
    save('scene/load_port.png', load('scene/load-port'), 'zsSceneLoadPort', True)
    for i in (1, 2, 3):
        save(f'scene/win{i}.png', load(f'scene/bigwin-bg-{i}'), f'zsSceneWin{i}')
    for code, stem, key in (('BG-mg-obj-neon', 'neon', 'Neon'), ('BG-mg-obj-sheet', 'sheet', 'Sheet'), ('BG-mg-obj-walkers', 'walkers', 'Walkers'),
                            ('BG-fg-obj-flare', 'flare', 'Flare'), ('BG-fg-obj-climb', 'climb', 'Climb')):
        atlas(f'scene/{stem}', [(f'{stem}_{i:02d}', f, (0, 0)) for i, f in enumerate(parts(code))], f'zsObj{key}', stem=stem)
    # scene/sheet 隨後由 design/build_scene_cloth.py 重寫（60 張飄動的布），重跑本檔後要再跑它和 build_scene_lights.py
    KEYS.append(('zsSiegeFx', 'sprites', 'scene/fx.json', False))  # design/build_siege_fx.mjs 產生
    for n in ('Mg', 'Fg', 'Sfg', 'Dawn'):  # design/build_scene_lights.py 產生（要在 save 底圖之後重跑）
        KEYS.extend([(f'zsFront{n}', 'sprite', f'scene/front_{n.lower()}.png', False), (f'zsAlbedo{n}', 'sprite', f'scene/albedo_{n.lower()}.png', False)])
    KEYS.append(('zsLights', 'sprites', 'scene/lights.json', False))


def ui():
    save('ui/frame.png', framed(), 'zsFrame')
    save('ui/logo.png', load('ui/logo'), 'zsLogo', True)
    for src, dst, key in (('ui-result', 'result', 'Result'), ('ui-win-plate', 'win_plate', 'WinPlate'), ('ui-spins', 'spins', 'Spins')):
        save(f'ui/{dst}.png', load(f'ui/{src}'), f'zs{key}')
    for w in ('big-win', 'super-win', 'mega-win', 'max-win', 'hold-till-dawn', 'backup-arrives', 'all-out-assault'):
        save(f'ui/word_{w.replace("-", "_")}.png', load(f'ui/word-{w}'), 'zsWord' + ''.join(p.capitalize() for p in w.split('-')))
    for b in ('alarm', 'rescue', 'bonus', 'super', 'mega'):
        save(f'ui/buy_{b}.png', load(f'ui/buy-{b}'), f'zsBuy{b.capitalize()}')


if __name__ == '__main__':
    symbols()
    ko()
    fx()
    cast()
    stunts()
    scene()
    ui()
    lines = [f"\t{k}: {{ type: '{t}', src: new URL('../../assets/sprites/zombieSiege/{r}', import.meta.url).href, preload: {str(p).lower()} }}," for k, t, r, p in KEYS]
    (APP / 'src/game/assetsZombie.ts').write_text('/** Written by design/cels/build_zombie_game.py: do not edit. 1 art px = 1 texel, drawn at whole multiples. */\nexport default {\n' + '\n'.join(lines) + '\n} as const;\n', encoding='utf-8')
    print(len(KEYS), '鍵；檔案合計', round(sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) / 1e6, 2), 'MB')
