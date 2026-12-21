"""KO Arcade 第 3 批：關鍵格＋中間格 → 遊戲用圖集與圖（12-18）。

來源
  - 關鍵格：design/source/batch3/<代號>/kNN.png（build_ko_batch3_inputs.py 已切好、鎖色票）
  - 中間格：proposals/KOArcade像素擂台/cels/inbetween3/<代號>-<n>-a.png（交回來會被改尺寸，欄位仍等寬：
    等分欄、用左右關鍵格校準縮放位置，同 build_ko_cels.py）
  - 獎圖待機：<碼>-idle-motion-a.png（2 列 × 6 格，第 1 格＝遊戲靜止圖，用它校準）
  - 不補中間格的：W 地磚落地、KO 計數、名牌、倍率牌、背景、背景物件（cels/batch3/*.png 直接切）

輸出 static/assets/sprites/koArcade/
  opponents/<thug|sumo|ninja|champ|boss>_<enter|idle|hit_small|hit_big|ko>.{json,webp}
  symbols/<碼>.png（42×42 靜止）、<碼>_act（15 張，56 畫布）、<碼>_idle（12 張，58 畫布）
  fx/<master|wrestler|robot>_fist(_heavy)（8 張，40×28）
  mech/w_<人>_land（8 張）、ko_counter（8 張）、plate_<對手>.png、mult_<級>.png
  scene/<mg|fg|sfg>_far.png、_port.png、物件圖集
  報告：design/source/batch3/_report.txt

    python design/cels/build_ko_batch3_cels.py            # 全部（逐格約 20 分鐘）
    python design/cels/build_ko_batch3_cels.py static     # 只做不補中間格的
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import ko_batch1 as kb  # noqa: E402
import build_ko_cels as bc  # noqa: E402  calibrate / regrid / overlap / sheet
import build_ko_batch3_inputs as b3  # noqa: E402

ART = kb.APP / 'static/assets/sprites/koArcade'
KEYS = b3.OUTD
INB = b3.INB
SRC = b3.SRC
OPP_NAME = {'TH': 'thug', 'SU': 'sumo', 'NJ': 'ninja', 'CH': 'champ', 'BS': 'boss'}
FIGHTER = {'MA': 'master', 'WR': 'wrestler', 'RB': 'robot'}
report = []


def save_sheet(sub, rel, frames, anchor_y):
    bc.OUT = ART / sub
    bc.sheet(rel, frames, anchor_y)


def load_keys(code):
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted((KEYS / code).glob('k*.png'))]


def mids_from(name, n_mid, ka, kbb, size):
    arr = kb.keyed(INB / f'{name}-a.png')
    slots = n_mid + 2
    sw = arr.shape[1] / slots
    cals = [c for c in (bc.calibrate(arr, 0, sw, ka), bc.calibrate(arr, slots - 1, sw, kbb)) if c]
    s, ox, oy = (float(np.mean([c[i] for c in cals])) for i in range(3))
    chk = [bc.overlap(bc.regrid(arr, 0, sw, s, ox, oy, size, False), ka),
           bc.overlap(bc.regrid(arr, slots - 1, sw, s, ox, oy, size, False), kbb)]
    return [bc.regrid(arr, i, sw, s, ox, oy, size, False) for i in range(1, slots - 1)], s, chk


def assemble(code, keys, pairs, first_n=1):
    h, w = keys[0].shape[:2]
    after = {}
    for n, (a, b, count) in enumerate(pairs, first_n):
        mids, s, chk = mids_from(f'{code}-{n}', count, keys[a - 1], keys[b - 1], (w, h))
        after[a] = mids
        flag = '' if min(chk) >= 0.8 else '  ← 重疊偏低，看一下'
        report.append(f'{code}-{n}: 縮放 {s:.2f}、左右關鍵重疊 {chk[0]:.2f}/{chk[1]:.2f}{flag}')
    frames = []
    for i, k in enumerate(keys, 1):
        frames.append(k)
        frames += after.get(i, [])
    return frames


def build_action(code):
    act = b3.act_of(code)
    total, pairs, n, _ = b3.PLAN[act]
    keys = load_keys(code)
    head = code.split('-')[0]
    if act == 'fist':
        out = []
        for row, tag in ((0, ''), (1, '_heavy')):
            frames = assemble(code, keys[row * 4:row * 4 + 4], pairs, first_n=1 + row * len(pairs))
            assert len(frames) == total, (code, len(frames))
            save_sheet('fx', f'{FIGHTER[head]}_fist{tag}.json', frames, 0.5)
            out.append((f'fx/{FIGHTER[head]}_fist{tag}', len(frames)))
        return out
    frames = assemble(code, keys, pairs)
    if act == 'act':
        frames.append(keys[0])   # 第 15 張＝靜止圖
    assert len(frames) == total, (code, len(frames), total)
    if head in OPP_NAME:
        foot, hgt = (230, 240) if head == 'BS' else (150, 160)
        save_sheet('opponents', f'{OPP_NAME[head]}_{act.replace("-", "_")}.json', frames, foot / hgt)
        return [(f'opponents/{OPP_NAME[head]}_{act}', len(frames))]
    if act == 'act':
        save_sheet('symbols', f'{head}_act.json', frames, 0.5)
        return [(f'symbols/{head}_act', len(frames))]
    name = code.split('_')[-1]
    save_sheet('scene', f'crowd_{name}.json', frames, 1.0)
    return [(f'scene/crowd_{name}', len(frames))]


def build_idle_motion(sym):
    st = b3.still_of(sym)
    pad = 8
    rest = np.zeros((42 + pad * 2, 42 + pad * 2, 4), np.uint8)
    rest[pad:pad + 42, pad:pad + 42] = st
    h, w = rest.shape[:2]
    arr = kb.keyed(INB / f'{sym}-idle-motion-a.png')
    H, W = arr.shape[:2]
    cw, ch = W / 6, H / 2
    frames = []
    cal = None
    for i in range(12):
        r, c = divmod(i, 6)
        cell = arr[int(round(r * ch)):int(round((r + 1) * ch)), int(round(c * cw)):int(round((c + 1) * cw))]
        if cal is None:
            cal = bc.calibrate(cell, 0, cell.shape[1], rest)
        frames.append(bc.regrid(cell, 0, cell.shape[1], *cal, (w, h), False))
    chk = bc.overlap(frames[0], rest)
    report.append(f'{sym}-idle-motion: 縮放 {cal[0]:.2f}、第 1 格跟靜止圖重疊 {chk:.2f}' + ('' if chk >= 0.8 else '  ← 看一下'))
    frames[0] = rest
    frames[-1] = rest
    save_sheet('symbols', f'{sym}_idle.json', frames, 0.5)
    return [(f'symbols/{sym}_idle', 12)]


# ── 不補中間格的 ─────────────────────────────────────────────────────────────────────────
def cells8(path, n=8):
    a = kb.keyed(path)
    H, W = a.shape[:2]
    return [a[int(round(r * H / 2)):int(round((r + 1) * H / 2)), int(round(c * W / 4)):int(round((c + 1) * W / 4))]
            for r, c in (divmod(i, 4) for i in range(n))]


def fit(cell, ref_cell_bbox, art_w, art_h, w, h, anchor='bottom'):
    """ref_cell_bbox（格內像素）對到 art_w×art_h 點；回傳 regrid 用的 s, y0, x0（畫布 w×h，物件置中或貼底）"""
    t, b, l, r = ref_cell_bbox
    s = max((b - t) / art_h, (r - l) / art_w)
    x0 = (l + r) / 2 - w / 2 * s
    y0 = (b - h * s) if anchor == 'bottom' else ((t + b) / 2 - h / 2 * s)
    return s, y0, x0


def cut_series(path, n, ref_i, art_w, art_h, w, h, anchor='bottom', ref_still=None):
    cs = cells8(path, n)
    bb = b3.bbox(cs[ref_i])
    s, y0, x0 = fit(cs[ref_i], bb, art_w, art_h, w, h, anchor)
    frames = [b3.regrid(c, s, y0, x0, w, h) for c in cs]
    if ref_still is not None:
        frames[ref_i] = ref_still
    return frames


# FG 遠景裡畫好的兩盞吊燈燈身（點；鍊條留著）：清掉後由會擺的 scene/lamp 疊回同一個位置
# 燈身和上面的鍊條都清：會擺的吊燈自己帶鍊條，留著遠景的鍊會變兩條
FG_LAMP_BODY = [(68, 40, 114, 80), (398, 40, 446, 80), (85, 0, 98, 40), (415, 0, 429, 40)]   # x0, y0, x1, y1


def erase_rows(img, boxes):
    """每一列用框外左右各 3 點最常見的顏色填平（背景是暗色看台，橫向結構多，用列填比較不會花）"""
    out = img.copy()
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1):
            edge = [tuple(img[y, x]) for x in list(range(x0 - 3, x0)) + list(range(x1, x1 + 3))]
            out[y, x0:x1] = max(set(edge), key=edge.count)
    return out


def neon_off(img, box):
    """招牌牆的霓虹點（粉、青的亮兩階）換成同色最暗階，其餘透明：遊戲裡短暫疊上去＝霓虹熄滅一下"""
    def c(n):
        v = kb.PAL[n]
        return np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)])
    swap = [(c('pink1'), c('pink0')), (c('pink2'), c('pink0')), (c('cyan1'), c('cyan0')), (c('cyan2'), c('cyan0'))]
    out = np.zeros_like(img)
    x0, y0, x1, y1 = box
    for src, dst in swap:
        m = np.all(img[y0:y1, x0:x1, :3] == src, axis=-1)
        sub = out[y0:y1, x0:x1]
        sub[m, :3] = dst
        sub[m, 3] = 255
    return out


def drop_key_green(f):
    """去背殘留：物件裡沒有綠色，對到色票 green0/green1 的點都是綠底邊，清成透明"""
    out = f.copy()
    for n in ('green0', 'green1'):
        v = kb.PAL[n]
        m = np.all(out[..., :3] == [int(v[i:i + 2], 16) for i in (1, 3, 5)], axis=-1)
        out[m] = 0
    return out


def build_static():
    made = []
    # WILD 地磚落地：跟英雄小隊同版面（72×56、地磚 64×42 置中，HeroStage TILE_CANVAS），第 8 格＝第 1 批的地磚
    for name in ('master', 'wrestler', 'robot'):
        still = np.array(Image.open(kb.APP / f'design/source/batch1/W-{name}.png').convert('RGBA'))
        canvas = np.zeros((56, 72, 4), np.uint8)
        canvas[7:49, 4:68] = still
        # 比例取第 6 格（「平放」，生圖裡最穩的一格；第 8 格常畫得比較小）
        frames = cut_series(SRC / f'W-{name}-land.png', 8, 5, 64, 42, 72, 56, anchor='center')
        frames[7] = canvas
        if name == 'master':
            frames = [kb.master_orange(f) for f in frames]   # 12-18 老伯的地磚維持橘色
        save_sheet('mech', f'w_{name}_land.json', frames, 0.5)
        made.append((f'mech/w_{name}_land', 8))
        Image.fromarray(still).save(ART / 'mech' / f'w_{name}.png')
    frames = cut_series(SRC / 'ko-counter.png', 8, 7, 16, 16, 18, 18, anchor='center')
    save_sheet('mech', 'ko_counter.json', frames, 0.5)
    made.append(('mech/ko_counter', 8))
    # 名牌（5 列）、倍率牌（4 欄）：找每一塊的外框
    for path, axis, n, (aw, ah), names in (
            (SRC / 'plates.png', 0, 5, (120, 20), list(OPP_NAME.values())),
            (SRC / 'mult.png', 1, 4, (44, 36), ['bronze', 'silver', 'gold', 'rainbow'])):
        a = kb.keyed(path)
        prof = (a[..., 3] > 128).sum(axis=1 - axis)
        on = prof > prof.max() * 0.05
        spans, start = [], None
        for i, v in enumerate(list(on) + [False]):
            if v and start is None:
                start = i
            if not v and start is not None:
                if i - start > len(on) * 0.02:
                    spans.append((start, i))
                start = None
        assert len(spans) == n, (path.name, len(spans))
        for (s0, s1), nm in zip(spans, names):
            part = a[s0:s1] if axis == 0 else a[:, s0:s1]
            t, b, l, r = b3.bbox(part)
            s = ((r - l) / aw + (b - t) / ah) / 2
            img = b3.regrid(part, s, t, l, aw, ah)
            dst = ART / 'mech' / f'{"plate" if axis == 0 else "mult"}_{nm}.png'
            dst.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(img).save(dst)
            made.append((f'mech/{dst.stem}', 1))
    # 背景：整張縮點網格（不去背）
    for scene in ('mg', 'fg', 'sfg'):
        for kind, (w, h) in (('far', (512, 300)), ('port', (292, 512))):
            a = np.array(Image.open(SRC / f'BG-{scene}-{kind}.png').convert('RGBA'))
            H, W = a.shape[:2]
            img = kb.to_rgba(kb.grid(a, 0, H, 0, W, w, h, opaque=True))
            if scene == 'fg' and kind == 'far':
                img = erase_rows(img, FG_LAMP_BODY)
            if scene == 'mg':   # 招牌牆：橫式左上、直式左上
                box = (0, 0, 175, 175) if kind == 'far' else (0, 0, 115, 115)
                Image.fromarray(neon_off(img, box)).save(ART / 'scene' / f'mg_neon_off_{kind}.png')
            dst = ART / 'scene' / f'{scene}_{kind}.png'
            dst.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(img).save(dst)
            made.append((f'scene/{dst.stem}', 1))
    # 背景物件（不補中間格）：大小對遠景估的點數
    for code, n, (aw, ah), (w, h) in (
            ('BG-mg-obj-lanterns', 4, (100, 60), (108, 60)),   # 寬 100 點：從遮雨棚左緣掛到右緣
            ('BG-mg-obj-cat', 8, (22, 16), (30, 22)),
            ('BG-fg-obj-lamp', 4, (60, 96), (84, 100)),   # 燈身約 44 點寬、頂端掛點在 y≈2：跟遠景裡的燈一樣大
            ('BG-sfg-obj-beacon', 4, (14, 14), (16, 16))):
        frames = cut_series(SRC / f'{code}.png', n, 0, aw, ah, w, h, anchor='bottom' if 'cat' in code else 'center')
        frames = [drop_key_green(f) for f in frames]
        nm = code.split('-')[-1]
        save_sheet('scene', f'{nm}.json', frames, 1.0 if 'cat' in code else 0.0 if 'lamp' in code else 0.5)
        made.append((f'scene/{nm}', n))
    # 靜止獎圖進遊戲
    for sym in b3.SYMS:
        dst = ART / 'symbols' / f'{sym}.png'
        dst.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(b3.still_of(sym)).save(dst)
    made.append(('symbols/*.png', len(b3.SYMS)))
    return made


def rename_symbol_frames():
    """symbols/<碼>_act → koXf1..15、<碼>_idle → koIdleXf1..12（'sprites' 資產每格一個鍵，symbolFrameAct.ts 用）"""
    import json
    for path in sorted((ART / 'symbols').glob('*.json')):
        sym, kind = path.stem.split('_')
        prefix = f'ko{sym}f' if kind == 'act' else f'koIdle{sym}f'
        data = json.loads(path.read_text(encoding='utf-8'))
        names = list(data['frames'])
        data['frames'] = {f'{prefix}{i + 1}': data['frames'][n] for i, n in enumerate(names)}
        data['animations'] = {path.stem: list(data['frames'])}
        path.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')


def main(args):
    made = build_static()
    if args != ['static']:
        for d in sorted(KEYS.iterdir()):
            if d.is_dir() and d.name in b3.codes():
                made += build_action(d.name)
        for sym in b3.SYMS:
            made += build_idle_motion(sym)
    rename_symbol_frames()
    (KEYS / '_report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    for rel, n in made:
        print(f'{rel}: {n} 張')
    low = [r for r in report if '看一下' in r]
    print(f'{len(made)} 項；重疊偏低 {len(low)} 組')
    for r in low:
        print(' ', r)


if __name__ == '__main__':
    main(sys.argv[1:])
