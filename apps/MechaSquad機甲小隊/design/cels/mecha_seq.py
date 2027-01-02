"""關鍵格＋中間格 → 完整播放順序（compose()），中間格切在 cut/mid/。還沒交的中間格用前一張關鍵格頂著，交了重跑就換掉。

    python design/cels/mecha_seq.py            # 有交的全部；build_mecha_game.py 也會先呼叫這裡

中間格的成品是 inbetween/<名稱>-a.png，切法記在同名 .json（build_mecha_inputs.py 寫的）。整張圖先用鎖住的關鍵格對位，
再縮到點網格、鎖色票。成品比切好的格新才重切。
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import build_mecha_inputs as bi  # noqa: E402
import mecha_common as mc  # noqa: E402

MID = bi.CUT / 'mid'


def cells(name, known):
    """成品的每一格 → 點圖（box 大小）。known: {第幾格: 點圖}，拿來對位"""
    meta = json.loads((bi.INB / f'{name}.json').read_text())
    a = mc.keyed(bi.INB / f'{name}-a.png')
    y0, y1, x0, x1 = meta['box']
    h, w, cols, rows = y1 - y0, x1 - x0, meta['cols'], meta['rows']
    ky, kx = a.shape[0] / (rows * h), a.shape[1] / (cols * w)
    assert abs(ky / kx - 1) < .04, (name, a.shape, '成品的長寬比和輸入圖不同')
    near, solid, no = mc.nearest(a[..., :3]), a[..., 3] > 128, bi.ban(meta['code'])

    def cut(i, oy=0., ox=0.):
        r, c = divmod(i, cols)
        return mc.to_rgba(grid2(near, solid, (r * h + oy) * ky, (c * w + ox) * kx, ky, kx, w, h, no))
    best, at = None, (0, 0)
    steps = [0, -.25, .25, -.5, .5, -.75, .75, -1, 1]
    for oy in steps:
        for ox in steps:
            miss = sum(float((np.abs(cut(i, oy, ox).astype(int) - k.astype(int)).sum(2) > 60).mean()) for i, k in known.items()) + .0002 * (abs(oy) + abs(ox))
            if best is None or miss < best:
                best, at = miss, (oy, ox)
            if best < .002:
                break
        if best < .002:
            break
    return [cut(i, *at) for i in range(cols * rows)], meta, best / max(1, len(known)), at


def grid2(near, solid, y0, x0, ky, kx, w, h, no):
    ye, xe = (np.round(o + np.arange(n + 1) * k).astype(int) for o, n, k in ((y0, h, ky), (x0, w, kx)))
    P = max(0, -ye[0], -xe[0], ye[-1] - near.shape[0], xe[-1] - near.shape[1]) + 1
    n = np.pad(np.where(solid, near, -1), P, constant_values=-1)[ye[0] + P:ye[-1] + P, xe[0] + P:xe[-1] + P]
    total = lambda m: np.add.reduceat(np.add.reduceat(m.astype(int), ye[:-1] - ye[0], 0), xe[:-1] - xe[0], 1)  # noqa: E731
    skip = [mc.NAMES.index(b) for b in no]
    ids = [i for i in np.unique(n) if i >= 0 and i not in skip] or [0]
    cnt = np.stack([total(n == i) for i in ids])
    col = np.where(cnt.max(0) > 0, np.array(ids)[cnt.argmax(0)], mc.NAMES.index('ink0'))
    return np.where(total(n >= 0) * 2 >= np.diff(ye)[:, None] * np.diff(xe)[None], col, -1)


def job(name):
    done = MID / f'{name}.json'
    src = bi.INB / f'{name}-a.png'
    if done.exists() and done.stat().st_mtime > src.stat().st_mtime:
        return None
    meta = json.loads((bi.INB / f'{name}.json').read_text())
    code = meta['code']
    y0, y1, x0, x1 = meta['box']
    if meta['mode'] == 'idle':
        still = np.pad(bi.load(bi.CUT / f'{bi.who(code)}.png'), ((8, 8), (8, 8), (0, 0)))
        known, use = {0: still}, list(range(3 if code.endswith('blink') else 12))
    else:
        key = lambda k: bi.load(bi.KEYS / code / f'k{k:02d}.png')[y0:y1, x0:x1]  # noqa: E731
        if meta['mode'] == 'all':
            known = {i: key(k) for i, k in enumerate(meta['seq']) if k}
            use = [i for i, k in enumerate(meta['seq']) if not k]
        else:
            last = 2 if meta['count'] == 1 else 3
            known, use = {0: key(meta['a']), last: key(meta['b'])}, list(range(1, meta['count'] + 1))
    got, meta, miss, at = cells(name, known)
    for i in use:
        mc.save(got[i], MID / name / f'c{i:02d}.png')
    done.write_text(json.dumps(dict(meta, use=use)))
    empty = [i for i in use if not got[i][..., 3].any()]
    return f'{name}: 對位 {at}，鎖住的格差 {miss:.1%}' + (f'　注意：第 {empty} 格是空的' if empty else '') + ('　注意：關鍵格被改動' if miss > .12 else '')


def compose(code):
    """完整播放順序 [(圖, 是不是正式的)]；連關鍵格都還沒有就回傳 None"""
    s = bi.SPEC[code]
    if not (bi.KEYS / code / f'k{s["n"]:02d}.png').exists():
        return None
    keys = [bi.load(p) for p in sorted((bi.KEYS / code).glob('k*.png'))]
    out, last, runs, gap = [], None, iter(bi.names(code)), 0
    small = code in bi.SMALL
    for i, k in enumerate(s['seq']):
        if k:
            last = keys[k - 1]
            out.append((last, True))
            gap = 0
            continue
        gap += 1
        if gap == 1 and not small:
            name = next(runs)
        if small:
            name, cell = bi.names(code)[0], i
        else:
            cell = gap
        p = MID / name / f'c{cell:02d}.png'
        if not p.exists():
            out.append((last, False))
            continue
        meta = json.loads((MID / f'{name}.json').read_text())
        y0, y1, x0, x1 = meta['box']
        f = np.zeros_like(last)
        f[y0:y1, x0:x1] = bi.load(p)
        out.append((f, True))
    return out


def idle(s):
    """待機 12 格或眨眼 3 格，畫布＝靜止圖四邊各加 8"""
    name = f'{s}-blink' if s in bi.mp.PILOTS else f'{s}-idle'
    d = MID / name
    return [bi.load(p) for p in sorted(d.glob('c*.png'))] if (MID / f'{name}.json').exists() else None


def main():
    todo = [p.name[:-6] for p in sorted(bi.INB.glob('*-a.png'))]
    with Pool(3) as p:
        for line in p.imap(job, todo, 2):
            if line:
                print(line)
    print('中間格', len(todo), '張已收')


if __name__ == '__main__':
    main()
