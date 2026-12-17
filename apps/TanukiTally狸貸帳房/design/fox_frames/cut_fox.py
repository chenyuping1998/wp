"""帳房狐阿稻 key sheets -> cut, keyed, ground-anchored figures (2026-12-05).

Sheets: design/art-source-20261205/fox-oine/*.png (1659x948, #ff00ff, a drawn ground line).
Each figure: crop + main mask + the ground line's y in crop coords (soles) + feet-middle x.
The ground line is the anchor, not the lowest pixel, so the jump frames keep their height.
Out: D:/stake-tmp/fox/cut/<name>.png and cut.json (raw sizes; scale is decided in export_fox.py).
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, 'E:/stake/wp/.claude/skills/frame-animation/scripts')
from frame_anim import key  # noqa: E402

SRC = 'E:/stake/wp/apps/TanukiTally狸貸帳房/design/art-source-20261205/fox-oine'
OUT = 'D:/stake-tmp/fox/cut'
SHEETS = [  # (file, prefix, count)
    ('10_idle尾巴_1to4-a.png', 'tail', 4),
    ('11_眨眼_1to2-a.png', 'blink', 2),
    ('20_fidget_1to4-a.png', 'fidget', 4), ('21_fidget_5to8-a.png', 'fidget', 4),
    ('30_react_1to4-a.png', 'react', 4), ('31_react_5to8-a.png', 'react', 4),
    ('40_gaze_1to4-a.png', 'gaze', 4), ('41_gaze_5to8-a.png', 'gaze', 4),
    ('50_dud_1to4-a.png', 'dud', 4), ('51_dud_5to8-a.png', 'dud', 4),
    ('60_winbig_1to4-a.png', 'win', 4), ('61_winbig_5to8-a.png', 'win', 4),
    ('70_loop_1to4-v2.png', 'loop', 4), ('71_loop_5to6-a.png', 'loop', 2),
    ('80_end_1to4-a.png', 'end', 4), ('81_end_5to6-v2.png', 'end', 2),
]


def ground_line(rgba):
    """rows of the drawn ground line (long dark horizontal run in the lower part), or None"""
    a = rgba[..., 3] > 20
    dark = a & (rgba[..., :3].astype(int).sum(-1) < 200)
    h, w = a.shape
    cnt = dark.sum(1)
    cnt[: int(h * 0.6)] = 0
    rows = np.where(cnt > 0.45 * w)[0]
    if not len(rows):
        return None
    c = int(rows[np.argmax(cnt[rows])])
    return max(0, c - 14), min(h - 1, c + 14), c


def cut_sheet(path, n):
    a = key(path)
    gl = ground_line(a)
    g0 = None
    if gl:
        b0, b1, _ = gl
        vis = a[..., 3] > 20
        dark = vis & (a[..., :3].astype(int).sum(-1) < 200)
        tops = []
        stand = ndi.binary_dilation(vis[b0 - 10], iterations=3)  # something stands over this column
        for x in range(a.shape[1]):
            col = np.where(dark[b0:b1 + 1, x])[0]
            if not len(col):
                continue
            top = b0 + int(col.min())
            if not stand[x]:
                tops.append(top)
                a[b0:b1 + 1, x, 3] = 0
                a[b0:b1 + 1, x, :3] = 0
            else:
                # under a foot: keep 4 px of the line as the sole outline
                a[top + 4:b1 + 1, x, 3] = 0
                a[top + 4:b1 + 1, x, :3] = 0
        g0 = int(np.median(tops)) if tops else None
    vis = a[..., 3] > 20
    lab, k = ndi.label(vis)
    sizes = ndi.sum(vis, lab, range(1, k + 1))
    big = sorted((np.argsort(sizes)[-n:] + 1).tolist(), key=lambda i: ndi.center_of_mass(lab == i)[1])
    boxes = [ndi.find_objects((lab == i).astype(int))[0] for i in big]
    owner = np.zeros(k + 1, int)
    for i in range(1, k + 1):
        if i in big:
            owner[i] = big.index(i) + 1
        elif sizes[i - 1] >= 40:
            sl = ndi.find_objects((lab == i).astype(int))[0]
            c = (sl[1].start + sl[1].stop) / 2
            owner[i] = int(np.argmin([max(b[1].start - c, c - b[1].stop, 0) for b in boxes])) + 1
    own = owner[lab]
    out = []
    for j in range(1, n + 1):
        m = own == j
        ys, xs = np.where(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = a[y0:y1, x0:x1].copy()
        crop[~m[y0:y1, x0:x1]] = 0
        main = (lab == big[j - 1])[y0:y1, x0:x1]
        soles = (g0 - y0) if g0 is not None else (y1 - y0)
        # feet middle: the lowest band of the main body
        my = np.where(main.any(1))[0]
        band = main[max(0, my.max() - 14):my.max() + 1]
        bx = np.where(band.any(0))[0]
        out.append(dict(img=crop, soles=int(soles), feetx=float((bx.min() + bx.max()) / 2),
                        h=int(soles - my.min()), w=int(x1 - x0), lift=int(soles - (my.max() + 1))))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {}
    count = {}
    for f, pre, n in SHEETS:
        for d in cut_sheet(os.path.join(SRC, f), n):
            count[pre] = count.get(pre, 0) + 1
            name = f'{pre}{count[pre]}'
            Image.fromarray(d.pop('img')).save(f'{OUT}/{name}.png')
            d['sheet'] = f
            meta[name] = d
            print(f'{name:8s} h={d["h"]:4d} w={d["w"]:4d} soles={d["soles"]:4d} lift={d["lift"]:3d} feetx={d["feetx"]:.0f}  {f}')
    # the master rest pose (single figure, no ground line)
    a = key(os.path.join(SRC, '00-rest-master.png'))
    vis = a[..., 3] > 20
    ys, xs = np.where(vis)
    crop = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(crop).save(f'{OUT}/rest.png')
    m = crop[..., 3] > 20
    band = m[-14:]
    bx = np.where(band.any(0))[0]
    meta['rest'] = dict(soles=int(crop.shape[0]), feetx=float((bx.min() + bx.max()) / 2), h=int(crop.shape[0]), w=int(crop.shape[1]), lift=0, sheet='00-rest-master.png')
    print('rest', meta['rest'])
    json.dump(meta, open(f'{OUT}/cut.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
