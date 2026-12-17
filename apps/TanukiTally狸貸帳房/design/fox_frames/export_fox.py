"""帳房狐阿稻 -> the game's hand-drawn cast (castDrawn.ts), 2026-12-05.

Reads D:/stake-tmp/fox/cut (cut_fox.py). Every drawing is scaled so its sheet's rest pose stands REST_PX
tall (sheets were drawn at different sizes), pinned at the ground line under the feet middle, and the
rig's clips get the hold tables of TANUKI_動畫需求單.md, rescaled to the rig clip lengths.
The first / last drawing of every clip is the master rest pose (00-rest-master.png), so clip -> clip and
clip -> idle hand over on the same picture (frame-animation pitfalls 11 / 24).

Writes:
  static/assets/castDrawn/fox/*.webp
  src/game/castDrawnData.ts            (teller = the fox; the old Tunnel drawings are gone)
  src/game/assets.ts                   (castDrawn:start .. castDrawn:end block)
  design/castDrawnExtents.json         (full = every clip drawn: measure_cast.mjs reads the drawings only)
  D:/stake-tmp/fox/review_*.png        (strips on light and dark ground)
"""
import json, os, re
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

APP = 'E:/stake/wp/apps/TanukiTally狸貸帳房'
CUT = 'D:/stake-tmp/fox/cut'
TMP = 'D:/stake-tmp/fox'
OUT = f'{APP}/static/assets/castDrawn/fox'
REST_PX = 600          # rest pose height in texture px
RIG_H = 1414.0         # the rig's rest height (castMeasure basegame.height): rest crown = this many rig units
SOLE = 4               # cut_fox keeps 4 px of the ground line under the feet: the soles' bottom = line top + 4

# each sheet's rest-pose height in its own px (a cheer pose stands ~1.5 % taller than rest)
SHEET_REST = {
    '10_': 532, '11_': 815, '20_': 598, '21_': 594, '30_': 547, '31_': 551, '40_': 524, '41_': 513,
    '50_': 556, '51_': 547, '60_': 542, '61_': 532 / 1.015, '70_': 544 / 1.015, '71_': 726 / 1.015,
    '80_': 537, '81_': 740,
}

F = 1 / 60
# clip: (drawings, holds in 60 fps frames, loop). Sums = rig clip lengths (castMeasure clips.*.duration).
CLIPS = {
    'idle':         (['rest', 'blink1', 'blink2', 'blink1', 'rest'], [150, 4, 6, 4, 76], True),
    'idle_fidget':  (['rest'] + [f'fidget{i}' for i in range(2, 8)] + ['rest'], [18, 14, 14, 10, 10, 24, 14, 16], False),
    'react_small':  (['rest'] + [f'react{i}' for i in range(2, 8)] + ['rest'], [8, 6, 6, 12, 8, 8, 8, 10], False),
    # gaze 4 (the point) starts at 36/60 = 0.60 s, the rig's throw is at 0.62 s
    'gaze':         (['rest'] + [f'gaze{i}' for i in range(2, 8)] + ['rest'], [12, 10, 14, 6, 24, 12, 10, 8], False),
    'gaze_dud':     (['rest'] + [f'dud{i}' for i in range(2, 8)] + ['rest'], [8, 8, 10, 18, 10, 8, 6, 4], False),
    # brief [8,14,6,10,6,8,8,36] for 1.6 s; the rig clip is 1.4 s -> x 84/96. The peak (4) starts at 0.40 s.
    'win_big':      (['rest'] + [f'win{i}' for i in range(2, 9)], [7, 12, 5, 9, 5, 7, 7, 32], False),
    'win_big_loop': ([f'loop{i}' for i in range(1, 7)], [14, 10, 14, 10, 12, 12], True),
    'win_big_end':  ([f'end{i}' for i in range(1, 6)] + ['rest'], [8, 10, 12, 10, 8, 12], False),
}
# 15 drawings (key, in-between, key ...; gaze 14): used per move once all 7 in-betweens are cut (cut_inbetween.py).
# Same totals and the same key starts as the 8-drawing tables: the in-between takes ~1/3 of its key's hold.
def _mix(pre, keys):
    out = []
    for i, k in enumerate(keys):
        out.append(k)
        if i < len(keys) - 1:
            out.append(f'{pre}m{i + 1}')
    return out


CLIPS15 = {
    'idle_fidget': (_mix('fidget', CLIPS['idle_fidget'][0]), [12, 6, 9, 5, 9, 5, 6, 4, 6, 4, 16, 8, 9, 5, 16]),
    # the point (key 4) still starts at 36/60 = 0.60 s
    # gazem3 dropped (2026-12-05): drawn as both fists by the chest, not the arm half out -> its 4 go to key 3
    'gaze': ([n for n in _mix('gaze', CLIPS['gaze'][0]) if n != 'gazem3'], [8, 4, 6, 4, 14, 4, 2, 18, 6, 8, 4, 6, 4, 8]),
    # the peak (key 4) still starts at 0.40 s
    'win_big': (_mix('win', CLIPS['win_big'][0]), [5, 2, 8, 4, 3, 2, 6, 3, 3, 2, 5, 2, 5, 2, 32]),
    # 2026-12-06 (review "Poor animations": these four still jumped key to key). Same totals and key starts;
    # each in-between takes ~1/3 of the key hold before it.
    'react_small': (_mix('react', CLIPS['react_small'][0]), [5, 3, 4, 2, 4, 2, 8, 4, 5, 3, 5, 3, 5, 3, 10]),
    'gaze_dud': (_mix('dud', CLIPS['gaze_dud'][0]), [5, 3, 5, 3, 7, 3, 12, 6, 7, 3, 5, 3, 4, 2, 4]),
    # the loop closes: loop6 -> loopm6 -> (loop1), so it has six in-betweens, one after every key
    'win_big_loop': (_mix('loop', CLIPS['win_big_loop'][0]) + ['loopm6'], [9, 5, 7, 3, 9, 5, 7, 3, 8, 4, 8, 4]),
    'win_big_end': (_mix('end', CLIPS['win_big_end'][0]), [5, 3, 7, 3, 8, 4, 7, 3, 5, 3, 12]),
}
DUR = {'idle': 4, 'idle_fidget': 2, 'gaze': 1.6, 'react_small': 1.1, 'gaze_dud': 1.2, 'win_big': 1.4, 'win_big_loop': 1.2, 'win_big_end': 1}


def drop_ground_dashes(img, name):
    """Pieces of the drawn ground line left under squatting feet (win6, the generator redrew it in winm6):
    loose, flat, dark bits at the very bottom. Toe claws are white, so they never match."""
    a = np.asarray(img).copy()
    vis = a[..., 3] > 20
    lab, k = ndi.label(vis)
    H = a.shape[0]
    gone = 0
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if h > 10 or w < 2 * h or sl[0].stop < H - 30:
            continue
        m = lab[sl] == i
        if a[sl][..., :3][m].astype(int).sum(-1).mean() > 260:
            continue
        a[sl][m] = 0
        gone += 1
    if gone:
        print(f'{name}: dropped {gone} ground-line dash(es)')
    return Image.fromarray(a)


def load():
    meta = json.load(open(f'{CUT}/cut.json'))
    figs = {}
    for name, m in meta.items():
        img = Image.open(f'{CUT}/{name}.png').convert('RGBA')
        if m.get('sheet') == 'inb':   # cut_inbetween.py: already at the game scale
            k = 1.0
            soles = m['soles']
        elif name == 'rest':
            k = REST_PX / m['h']
            soles = m['soles']
        else:
            k = REST_PX / SHEET_REST[m['sheet'][:3]]
            soles = m['soles'] + SOLE if m['sheet'][:3] != '81_' else m['soles']
        size = (max(1, round(img.width * k)), max(1, round(img.height * k)))
        img = img.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
        img = drop_ground_dashes(img, name)
        figs[name] = dict(img=img, ax=m['feetx'] * k, ay=soles * k)
    return figs


def pad(fig, p=2):
    img = fig['img']
    c = Image.new('RGBA', (img.width + 2 * p, img.height + 2 * p), (0, 0, 0, 0))
    c.paste(img, (p, p))
    return dict(img=c, ax=fig['ax'] + p, ay=fig['ay'] + p)


def ink(fig, s):
    a = np.asarray(fig['img'])[..., 3] > 20
    ys, xs = np.where(a)
    return dict(left=round((xs.min() - fig['ax']) * s, 1), right=round((xs.max() + 1 - fig['ax']) * s, 1),
                top=round((ys.min() - fig['ay']) * s, 1), bottom=round((ys.max() + 1 - fig['ay']) * s, 1))


def blink_faces(figs):
    """The blink sheet is a whole redraw (the body would jitter for 0.2 s): align it to the rest pose on the head
    (ECC affine) and paste only the two eyes back onto the rest drawing, colour-shifted in Lab to the rest's skin."""
    rest = np.asarray(figs['rest']['img']).astype(np.float32)
    H, W = rest.shape[:2]
    yy, xx = np.mgrid[:H, :W]
    ell = lambda cx, cy, rx, ry: ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    e1, e2 = ell(186, 116, 36, 27), ell(139, 106, 14, 17)   # far eye, near eye (rest drawing px, REST_PX 600)
    m = np.maximum(np.clip((1.25 - e1) / 0.5, 0, 1), np.clip((1.25 - e2) / 0.5, 0, 1))[..., None]
    ring = (e1 > 1.2) & (e1 < 2.2)
    gray = lambda x: cv2.cvtColor(x[..., :3] * (x[..., 3:] / 255), cv2.COLOR_RGB2GRAY)
    head = np.zeros((H, W), np.uint8)
    head[:int(H * 0.42), :int(W * 0.75)] = 1
    for n in ('blink1', 'blink2'):
        b = np.asarray(figs[n]['img']).astype(np.float32)
        canvas = np.zeros_like(rest)
        h, w = b.shape[:2]
        oy = H - h
        hh, ww = min(h, H), min(w, W)
        canvas[max(oy, 0):max(oy, 0) + hh, :ww] = b[max(-oy, 0):max(-oy, 0) + hh, :ww]
        g1, g2 = gray(rest), gray(canvas)
        warp = np.eye(2, 3, dtype=np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(g2 * head, g1 * head)
        warp[0, 2], warp[1, 2] = dx, dy
        cc, warp = cv2.findTransformECC(g1, g2, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), head, 5)
        assert cc > 0.9, (n, cc)
        al = cv2.warpAffine(canvas, warp, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
        lab_r = cv2.cvtColor(rest[..., :3].astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
        lab_a = cv2.cvtColor(al[..., :3].clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
        sel = ring & (rest[..., 3] > 200) & (al[..., 3] > 200)
        lab_a += lab_r[sel].mean(0) - lab_a[sel].mean(0)
        rgb = cv2.cvtColor(lab_a.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
        out = rest.copy()
        out[..., :3] = rest[..., :3] * (1 - m) + rgb * m
        figs[n] = dict(img=Image.fromarray(out.round().astype(np.uint8)), ax=figs['rest']['ax'], ay=figs['rest']['ay'])
        print(f'{n}: eyes pasted on rest (ECC {cc:.3f})')


def review(figs, used):
    for bg, tag in (((236, 230, 214, 255), 'light'), ((40, 36, 44, 255), 'dark')):
        rows = []
        for clip, (names, holds, _) in CLIPS.items():
            cells = [figs[n] for n in names]
            W = 330
            row = Image.new('RGBA', (W * len(cells), 360), bg)
            for i, f in enumerate(cells):
                t = f['img'].copy()
                k = 0.5
                t = t.resize((round(t.width * k), round(t.height * k)), Image.LANCZOS)
                row.alpha_composite(t, (round(i * W + 110 - f['ax'] * k), round(340 - f['ay'] * k)))
            rows.append(row)
        H = sum(r.height for r in rows)
        sheet = Image.new('RGBA', (max(r.width for r in rows), H), bg)
        y = 0
        for r in rows:
            sheet.alpha_composite(r, (0, y))
            y += r.height
        sheet.convert('RGB').save(f'{TMP}/review_{tag}.jpg', quality=82)


def main():
    figs = {k: pad(v) for k, v in load().items()}
    blink_faces(figs)
    for clip, (names, holds) in CLIPS15.items():
        if all(n in figs for n in names):
            CLIPS[clip] = (names, holds, CLIPS[clip][2])
            print(f'{clip}: {len(names)} drawings')
    s = RIG_H / REST_PX
    used = sorted({n for names, _, _ in CLIPS.values() for n in names})
    review(figs, used)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    frames = {}
    for n in used:
        f = figs[n]
        f['img'].save(f'{OUT}/fox-{n}.webp', 'WEBP', quality=90, method=6)
        e = ink(f, s)
        frames[n] = dict(key=f'tt43d_fox_{n}', ax=round(f['ax'] / f['img'].width, 5), ay=round(f['ay'] / f['img'].height, 5),
                         scale=round(s, 5), left=e['left'], right=e['right'], top=e['top'], _bottom=e['bottom'])
    data = {}
    ext = {'full': True}
    for clip, (names, holds, loop) in CLIPS.items():
        assert len(names) == len(holds), clip
        assert abs(sum(holds) * F - DUR[clip]) < 1e-6, (clip, sum(holds) * F, DUR[clip])
        data[clip] = dict(frames=[{k: v for k, v in frames[n].items() if not k.startswith('_')} for n in names],
                          holds=[round(h * F, 5) for h in holds], loop=loop)
        fr = [frames[n] for n in names]
        ext[clip] = dict(minX=min(f['left'] for f in fr), maxX=max(f['right'] for f in fr),
                         maxY=round(-min(f['top'] for f in fr), 1), minY=round(-max(f['_bottom'] for f in fr), 1),
                         raiseLeft=None, raiseRight=None)
    # the head's column at rest (the logo test): the rest drawing's ink above 72 % of its height
    r = figs['rest']
    a = np.asarray(r['img'])[..., 3] > 20
    ys = np.where(a.any(1))[0]
    top_rows = a[ys.min():ys.min() + int((ys.max() - ys.min()) * 0.28)]
    hx = np.where(top_rows.any(0))[0]
    ext['head'] = dict(left=round(-(hx.min() - r['ax']) * s, 1), right=round((hx.max() + 1 - r['ax']) * s, 1))
    # the big win's raised hands: the columns of everything above the rest crown in win_big*
    rl, rr = -1e9, -1e9
    crown = -RIG_H
    for clip in ('win_big', 'win_big_loop', 'win_big_end'):
        for n in CLIPS[clip][0]:
            f = figs[n]
            a = np.asarray(f['img'])[..., 3] > 20
            yline = int(round(f['ay'] + crown / s * 0.85))  # above 85 % of the rest height
            if yline <= 0:
                continue
            xs = np.where(a[:yline].any(0))[0]
            if len(xs):
                rl = max(rl, -(xs.min() - f['ax']) * s)
                rr = max(rr, (xs.max() + 1 - f['ax']) * s)
    for clip in ('win_big', 'win_big_loop', 'win_big_end'):
        ext[clip]['raiseLeft'] = round(rl, 1)
        ext[clip]['raiseRight'] = round(rr, 1)
    json.dump({'teller': ext}, open(f'{APP}/design/castDrawnExtents.json', 'w'), indent=1)

    ts = ('// GENERATED by design/fox_frames/export_fox.py - do not edit.\n'
          '// 帳房狐阿稻 (2026-12-05): every rig clip is hand-drawn, so the rig never shows (castDrawn.ts).\n'
          "import type { DrawnSet } from './castDrawn';\n\n"
          "export const CAST_DRAWN_DATA: Record<'teller', DrawnSet> = " + json.dumps({'teller': data}, indent='\t') + ';\n')
    open(f'{APP}/src/game/castDrawnData.ts', 'w', encoding='utf8', newline='\n').write(ts)

    p = f'{APP}/src/game/assets.ts'
    src = open(p, encoding='utf8').read()
    lines = ''.join(f"\ttt43d_fox_{n}: {{ type: 'sprite', src: new URL('../../assets/castDrawn/fox/fox-{n}.webp', import.meta.url).href, preload: true }},\n" for n in used)
    src, k = re.subn(r'(\t// castDrawn:start[^\n]*\n).*?(\t// castDrawn:end)', lambda m: m.group(1) + lines + m.group(2), src, flags=re.S)
    assert k == 1
    open(p, 'w', encoding='utf8', newline='\n').write(src)
    tot = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(f'{len(used)} drawings, {tot / 1e6:.2f} MB webp; head {ext["head"]}; raise {rl:.0f}/{rr:.0f}')
    for clip in CLIPS:
        print(clip, ext[clip])


if __name__ == '__main__':
    main()
