"""帳房狐阿稻 in-betweens back from the generator -> D:/stake-tmp/fox/cut/<pre>m<i>.png (2026-12-05).

Input: design/art-source-20261205/fox-oine/inbetween/<pre>_m<i>-a.png (image edit of <pre>_m<i>-input.png).
The generator redraws the WHOLE sheet, so (frame-animation step 5) the middle fox's scale comes from the
two neighbours as redrawn against the game drawings (D:/stake-tmp/fox/aligned), never from the input layout.
The ground in the sheet is solved from the neighbours' known lift (so a jump in-between keeps its height),
the anchor x is the feet middle like every other drawing. Written already at the game scale (k = 1).
Then: python design/fox_frames/export_fox.py  (it switches the three moves to 15 drawings by itself).
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, 'E:/stake/wp/.claude/skills/frame-animation/scripts')
from frame_anim import key  # noqa: E402

INB = 'E:/stake/wp/apps/TanukiTally狸貸帳房/design/art-source-20261205/fox-oine/inbetween'
ALN = 'D:/stake-tmp/fox/aligned'
CUT = 'D:/stake-tmp/fox/cut'


def figures(rgba):
    vis = rgba[..., 3] > 20
    lab, k = ndi.label(vis)
    sizes = ndi.sum(vis, lab, range(1, k + 1))
    big = sorted((np.argsort(sizes)[-3:] + 1).tolist(), key=lambda i: ndi.center_of_mass(lab == i)[1])
    out = []
    for j, i in enumerate(big):
        # loose bits (whiskers, scarf ends) go to the nearest of the three
        m = lab == i
        out.append(m)
    cols = [np.where(m.any(0))[0] for m in out]
    own = np.zeros_like(lab)
    for idx in range(1, k + 1):
        if sizes[idx - 1] < 30:
            continue
        cx = ndi.center_of_mass(lab == idx)[1]
        d = [0 if c.min() <= cx <= c.max() else min(abs(cx - c.min()), abs(cx - c.max())) for c in cols]
        own[lab == idx] = int(np.argmin(d)) + 1
    return [own == j + 1 for j in range(3)], out


def stats(main):
    ys, xs = np.where(main)
    band = main[ys.max() - 14:ys.max() + 1]
    bx = np.where(band.any(0))[0]
    return dict(top=ys.min(), bottom=ys.max() + 1, feetx=(bx.min() + bx.max()) / 2, h=ys.max() + 1 - ys.min())


def ref(name):
    a = np.asarray(Image.open(f'{ALN}/{name}.png'))[..., 3] > 20
    geo = json.load(open(f'{ALN}/frames.json'))
    s = stats(a)
    return dict(h=s['h'], lift=geo['ground'] - s['bottom'])


def main():
    pairs = json.load(open(f'{INB}/pairs.json', encoding='utf8'))
    meta = json.load(open(f'{CUT}/cut.json'))
    for short, p in pairs.items():
        src = f'{INB}/{short}-a.png'
        if not os.path.exists(src):
            print(f'{short}: not delivered yet')
            continue
        a = key(src)
        owns, mains = figures(a)
        S = [stats(m) for m in mains]
        ra, rb = ref(p['a']), ref(p['b'].replace('rest_end', 'rest'))
        sa, sb = S[0]['h'] / ra['h'], S[2]['h'] / rb['h']     # sheet px per game px, from each neighbour
        s = (sa + sb) / 2
        flag = '' if abs(sa - sb) / s < 0.04 else '   <-- neighbours disagree: check the sheet'
        ground = (S[0]['bottom'] + ra['lift'] * sa + S[2]['bottom'] + rb['lift'] * sb) / 2
        m = owns[1]
        ys, xs = np.where(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = a[y0:y1, x0:x1].copy()
        crop[~m[y0:y1, x0:x1]] = 0
        img = Image.fromarray(crop)
        size = (max(1, round(img.width / s)), max(1, round(img.height / s)))
        img = img.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
        pre, i = short.split('_m')
        name = f'{pre}m{i}'
        img.save(f'{CUT}/{name}.png')
        lift = (ground - S[1]['bottom']) / s
        meta[name] = dict(soles=round((S[1]['bottom'] - y0) / s + lift, 2), feetx=round((S[1]['feetx'] - x0) / s, 2),
                          h=int(S[1]['h'] / s), w=size[0], lift=round(lift, 1), sheet='inb', k=1)
        print(f'{short} -> {name}: scale {1 / s:.3f} ({sa:.3f}/{sb:.3f}), lift {lift:.0f}px{flag}')
    json.dump(meta, open(f'{CUT}/cut.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
