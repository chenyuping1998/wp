"""KO Arcade 第 2 批：關鍵格＋中間格 → 遊戲用的逐格圖集（12-18）。

來源：
  - 關鍵格：design/source/batch2/<代號>/kNN.png（build_ko_inbetween_inputs.py 已切好、鎖色票）
  - 中間格：proposals/KOArcade像素擂台/cels/inbetween/<代號>-<n>-a.png（圖片編輯的結果）
  - 待機：<人>-idle-sway-a.png（3×2 格）、<人>-idle-blink-a.png（3 格）

中間格怎麼切：生圖工具交回來的圖會被改尺寸（一律變成 2172×724 之類），但每一欄仍是等寬排列。
所以把寬度等分成「關鍵＋中間＋關鍵」欄，用左右兩欄（已知的關鍵格）量出縮放和位置，
同一組比例套到中間欄，再縮回點網格、鎖 32 色。左右兩欄縮回去跟原關鍵格比對，重疊率寫進報告。

輸出：static/assets/sprites/koArcade/cast/<master|wrestler|robot>_<動作>.{json,webp}（一個動作一張圖集）
      design/source/batch2/_report.txt

    python design/cels/build_ko_cels.py          # 全部（約 15 分鐘）
    python design/cels/build_ko_cels.py idle     # 只重做三人待機
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ko_batch1 as kb  # noqa: E402
import build_ko_inbetween_inputs as bi  # noqa: E402

OUT = kb.APP / 'static/assets/sprites/koArcade/cast'
KEYS = bi.KEYS
INB = bi.INB
FIGHTER = {'MA': 'master', 'WR': 'wrestler', 'RB': 'robot'}
report = []


def load_keys(code):
    d = KEYS / code
    return [np.array(Image.open(p).convert('RGBA')) for p in sorted(d.glob('k*.png'))]


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 128)
    if len(ys) == 0:
        return None
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def calibrate(arr, slot, sw, key):
    """一欄（已知是 key）在輸出圖裡的縮放 s 與欄內位置：art px → 輸出 px：x = ox + s*X, y = oy + s*Y"""
    part = arr[:, int(round(slot * sw)):int(round((slot + 1) * sw))]
    ob = bbox(part)
    kb_ = bbox(key)
    if ob is None or kb_ is None:
        return None
    s = (ob[1] - ob[0]) / (kb_[1] - kb_[0])
    oy = ob[1] - s * kb_[1]
    ox = ob[2] - s * kb_[2]
    return s, ox, oy


def regrid(arr, slot, sw, s, ox, oy, size, mo):
    w, h = size
    x0 = slot * sw + ox
    P = int(max(w, h) * s) + 4
    padded = np.pad(arr, ((P, P), (P, P), (0, 0)))
    idx = kb.grid(padded, int(round(oy)) + P, int(round(oy + h * s)) + P, int(round(x0)) + P, int(round(x0 + w * s)) + P, w, h)
    rgba = kb.to_rgba(idx)
    return kb.master_orange(rgba) if mo else rgba


def overlap(a, b):
    ma, mb = a[..., 3] > 128, b[..., 3] > 128
    return (ma & mb).sum() / max(1, (ma | mb).sum())


def mids_from(name, n_mid, ka, kbb, size, mo):
    arr = kb.keyed(INB / f'{name}-a.png')
    slots = n_mid + 2
    sw = arr.shape[1] / slots
    cl = calibrate(arr, 0, sw, ka)
    cr = calibrate(arr, slots - 1, sw, kbb)
    cals = [c for c in (cl, cr) if c]
    s = float(np.mean([c[0] for c in cals]))
    ox = float(np.mean([c[1] for c in cals]))
    oy = float(np.mean([c[2] for c in cals]))
    # 檢查：左右兩欄用同一組比例縮回去，要跟原關鍵格重疊
    chk = [overlap(regrid(arr, 0, sw, s, ox, oy, size, mo), ka), overlap(regrid(arr, slots - 1, sw, s, ox, oy, size, mo), kbb)]
    mids = [regrid(arr, i, sw, s, ox, oy, size, mo) for i in range(1, slots - 1)]
    return mids, s, chk


def sheet(relative, frames, anchor_y):
    h, w = frames[0].shape[:2]
    per_row = max(1, 2048 // (w + 2))
    rows = -(-len(frames) // per_row)
    out = Image.new('RGBA', (min(len(frames), per_row) * (w + 2), rows * (h + 2)))
    stem = Path(relative).stem
    data = {}
    for i, f in enumerate(frames):
        x, y = i % per_row * (w + 2), i // per_row * (h + 2)
        out.alpha_composite(Image.fromarray(f), (x, y))
        data[f'{stem}_{i:02d}'] = {
            'frame': {'x': x, 'y': y, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
            'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h},
            'anchor': {'x': 0.5, 'y': round(anchor_y, 5)},
        }
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target.with_suffix('.webp'), lossless=True)
    target.write_text(json.dumps({
        'frames': data, 'animations': {stem: list(data)},
        'meta': {'image': target.with_suffix('.webp').name, 'size': {'w': out.width, 'h': out.height}, 'scale': '1'},
    }, separators=(',', ':')), encoding='utf-8')


def build_action(code):
    act = bi.act_of(code)
    total, pairs = bi.PLAN[act]
    keys = load_keys(code)
    (cw, ch), foot = bi.CANVAS.get(act, ((160, 160), 150))
    mo = code.startswith('MA-')
    after = {}
    for n, (a, b, count) in enumerate(pairs, 1):
        mids, s, chk = mids_from(f'{code}-{n}', count, keys[a - 1], keys[b - 1], (cw, ch), mo)
        after[a] = mids
        flag = '' if min(chk) >= 0.8 else '  ← 重疊偏低，看一下'
        report.append(f'{code}-{n}: 縮放 {s:.2f}、左右關鍵重疊 {chk[0]:.2f}/{chk[1]:.2f}{flag}')
    frames = []
    for i, k in enumerate(keys, 1):
        frames.append(k)
        frames += after.get(i, [])
    assert len(frames) == total, (code, len(frames), total)
    who, _ = code.split('-', 1)
    if who == 'WR' and act == 'run':
        rel = 'wrestler_run.json'
    else:
        rel = f'{FIGHTER[who]}_{act.replace("-", "_")}.json'
    sheet(rel, frames, (foot if foot is not None else ch) / ch)
    return rel, len(frames)


def lift_above(a, row, n):
    """row 以上整塊上移 n 點（n < 0 下移），接縫補 row 那一列"""
    out = a.copy()
    if n > 0:
        out[:row - n] = a[n:row]
        out[row - n:row] = a[row - 1]
    elif n < 0:
        n = -n
        out[n:row] = a[:row - n]
        out[:n] = 0
    return out


def biggest_cluster(mask, reach):
    """mask 裡相距 reach 點內連在一起的最大一團（點的清單）"""
    pts = set(zip(*np.nonzero(mask)))
    best = []
    while pts:
        seed = pts.pop()
        group, stack = [seed], [seed]
        while stack:
            y, x = stack.pop()
            for dy in range(-reach, reach + 1):
                for dx in range(-reach, reach + 1):
                    q = (y + dy, x + dx)
                    if q in pts:
                        pts.remove(q)
                        group.append(q)
                        stack.append(q)
        if len(group) > len(best):
            best = group
    return best


def build_idle(who):
    """待機：生成的呼吸格是整個人重畫（老伯只剩 0.76 重疊，循環會閃），所以呼吸用定稿站姿把腰以上抬 1–2 點；
    眨眼只取眼睛那一塊（閉眼格跟睜眼格的差異、限頭部）貼回站姿。"""
    rest = np.array(Image.open(bi.B0 / f'{bi.REST_FILE[who]}.png').convert('RGBA'))
    mo = who == 'MA'
    if mo:
        rest = kb.master_orange(rest)
    h, w = rest.shape[:2]
    arr = kb.keyed(INB / f'{who}-idle-blink-a.png')
    sw = arr.shape[1] / 3
    s, ox, oy = calibrate(arr, 0, sw, rest)
    blink = [regrid(arr, i, sw, s, ox, oy, (w, h), mo) for i in range(3)]
    top, bottom, left, right = bbox(rest)
    head_bottom = top + (bottom - top) * 0.3   # 頭部：身高上面 30%
    def eyes_from(cell):
        diff = np.any(cell != blink[0], axis=-1)
        diff[int(head_bottom):] = False
        # 零散雜點不算：相距 2 點內的差異算同一團，只取最大一團（眼睛／螢幕臉）
        best = biggest_cluster(diff, 2)
        out = rest.copy()
        if best:
            ys, xs = np.array([q[0] for q in best]), np.array([q[1] for q in best])
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            out[y0:y1, x0:x1] = cell[y0:y1, x0:x1]
            report.append(f'{who}-idle 眨眼：貼回 {x1 - x0}×{y1 - y0} 點')
        return out
    half, shut = eyes_from(blink[1]), eyes_from(blink[2])
    # 腰：身高從上往下 52%（三人的腰帶／腰線都在這附近）
    waist = int(top + (bottom - top) * 0.52)
    breath = [rest, lift_above(rest, waist, 1), lift_above(rest, waist, 2), lift_above(rest, waist, 1), rest, lift_above(rest, waist, -1)]
    frames = breath + [half, shut]
    sheet(f'{FIGHTER[who]}_idle.json', frames, 150 / 160)
    return f'{FIGHTER[who]}_idle.json', len(frames)


def main(args):
    made = []
    for who in FIGHTER:
        made.append(build_idle(who))
    if args == ['idle']:
        print(*made, *report, sep='\n')
        return
    for d in sorted(KEYS.iterdir()):
        if d.is_dir() and bi.act_of(d.name) in bi.PLAN:
            made.append(build_action(d.name))
    (KEYS / '_report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    for rel, n in made:
        print(f'{rel}: {n} 張')
    low = [r for r in report if '看一下' in r]
    print(f'{len(made)} 個圖集；重疊偏低 {len(low)} 組')
    for r in low:
        print(' ', r)


if __name__ == '__main__':
    main(sys.argv[1:])
