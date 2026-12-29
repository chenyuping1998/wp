# -*- coding: utf-8 -*-
"""Export the drawn rare beats into the game (Pickle Panic 2026-12-21; Tunnel Teller's export_game.py adapted).

    /Applications/anaconda3/bin/python3 export_game.py [--app DIR]

--app: write into another app root (a scratch copy: DIR/src/game/assets.ts must exist) instead of this app - to
measure the drawings (preflight A27, check_drawn_boil.py DIR) without touching the shipping tree.

Per move (cook-bigwin, cook-trigger, pepper-bigwin, pepper-levelup) the drawings r, m_r_f2, f2 .. f7, m_f7_r
(r = the rig's own idle t=0 render, frames/rest_<who>.png): toned onto the rest's inks (tone.py, pitfall 14/28),
cropped to the ink at E texture px per rig unit, saved as static/assets/pickle/castDrawn/<who>/<name>.webp. Each one's
anchor = the rig origin (between the boots, on the ground) = frames/rest_<who>.json `ox`, `oy` (measure_origin.mjs).

Writes
  src/game/castDrawnData.ts   CAST_DRAWN_DATA[who][rig clip] = {frames: [{name, key, ax, ay, scale, left, right, top}],
                              holds: [s]} - the drawing shown for how long while that rig clip plays (castDrawn.ts),
                              the same shape as Tunnel Teller's, which qc-hub/claude-review/runtime_actions.mjs reads
  src/game/assets.ts          the castDrawn block (one sprite per drawing)
  design/castDrawnReview/<who>.json/.png   every drawing of a figure on one sheet with its anchor (review only, not shipped)

THE TIMING lives here (CLIPS). The drawings run on their own clock (Mascot.svelte: the rig settles to rest for SETTLE
= 0.12 s, freezes, the drawings play, the rig takes back over), so a move may be as long as it needs; they stay near
the rig clips they stand in for (bigwin_cheer 1.6, cheer 2.05, fs_trigger 1.2, upgrade_slam 0.9). In-betweens short,
keys longer, the peak and the landing held (frame-animation.md §6). The celebration is keyed `celebrate` (Mascot plays
it for the rig clip `cheer` only while a big win celebrates); the rig's own cheer still plays every small win.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, '/Users/stone/stake-engine/new-games/tunnel-teller/art/2026-12-02-cast-frames')
from tone import tone  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(sys.argv[sys.argv.index('--app') + 1]) if '--app' in sys.argv else os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(APP, 'static/assets/pickle/castDrawn')
REVIEW = os.path.join(APP, 'design/castDrawnReview')
E = 1.0  # texture px per rig unit (the rig's own atlas is ~1 px per unit)

SRC = os.environ.get('DRAWN_SRC', 'frames_hf_1229')
ORDER = ['r', 'm_r_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_r', 'r']
#         r     m     f2    m     f3    m     f4    m     f5    m     f6    m     f7    m     r
BIGWIN = [0.05, 0.05, 0.12, 0.05, 0.07, 0.05, 0.22, 0.06, 0.2, 0.06, 0.2, 0.07, 0.14, 0.08, 0.18]
# the Cook's trigger laugh: the laughing drawings f4 from 0.42 s and f6 from 0.80 s (+ SETTLE: Mascot TRIGGER_HA_AT)
TRIGGER = [0.04, 0.04, 0.14, 0.05, 0.1, 0.05, 0.16, 0.05, 0.12, 0.05, 0.14, 0.05, 0.09, 0.05, 0.07]
# the Pepper's fist goes up (f4) at 0.28 s (+ SETTLE 0.12 = 0.40 s): the meter's cut, 400 ms after mascotUpgradeSlam
# (Mascot DRAWN_FIST / singleHitAt)
LEVELUP = [0.03, 0.03, 0.07, 0.03, 0.09, 0.03, 0.14, 0.03, 0.08, 0.03, 0.1, 0.04, 0.1, 0.04, 0.1]
# the celebration while a big win counts: arms up, pumped f5 / f6 / f5 / f6 on the beat, then down
CELEBRATE = (['r', 'm_r_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f5_f6', 'f5',
              'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_r', 'r'],
             [0.04, 0.04, 0.1, 0.04, 0.06, 0.04, 0.18, 0.05, 0.16, 0.05, 0.2, 0.05, 0.16, 0.05, 0.2, 0.06, 0.16, 0.08, 0.33])
CLIPS = {
    'cook': {'bigwin_cheer': ('bigwin', ORDER, BIGWIN), 'celebrate': ('bigwin',) + CELEBRATE, 'fs_trigger': ('trigger', ORDER, TRIGGER)},
    'pepper': {'bigwin_cheer': ('bigwin', ORDER, BIGWIN), 'celebrate': ('bigwin',) + CELEBRATE, 'upgrade_slam': ('levelup', ORDER, LEVELUP)},
}


def save(im, who, file, R):
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 8)
    x0, y0, x1, y1 = int(xs.min()) - 3, int(ys.min()) - 3, int(xs.max()) + 4, int(ys.max()) + 4
    crop = im.crop((x0, y0, x1, y1))
    w, h = max(1, round(crop.width * E)), max(1, round(crop.height * E))
    if E != 1.0:
        crop = crop.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    os.makedirs(os.path.join(OUT, who), exist_ok=True)
    crop.save(os.path.join(OUT, who, file + '.webp'), 'WEBP', quality=90, method=6)
    ox, oy = R['ox'], R['oy']
    ink = np.where(a > 128)
    return dict(key=f'ppCastDrawn_{who}_{file}', file=f'{who}/{file}.webp', img=crop,
                ax=round((ox - x0) / (x1 - x0), 5), ay=round((oy - y0) / (y1 - y0), 5), scale=round((x1 - x0) / w, 5),
                left=round(float(ink[1].min() - ox), 1), right=round(float(ink[1].max() + 1 - ox), 1),
                top=round(float(ink[0].min() - oy), 1))


def review_sheet(who, recs):
    """every drawing of the figure on one sheet, frame + anchor (qc-hub claude-review only; not shipped)"""
    W, x, y, rowh, pos = 4096, 0, 0, 0, {}
    for k, r in sorted(recs.items(), key=lambda kv: -kv[1]['img'].height):
        im = r['img']
        if x + im.width > W:
            x, y, rowh = 0, y + rowh + 2, 0
        pos[k] = (x, y)
        x += im.width + 2
        rowh = max(rowh, im.height)
    sheet = Image.new('RGBA', (W, y + rowh), (0, 0, 0, 0))
    frames = {}
    for k, r in recs.items():
        px, py = pos[k]
        sheet.paste(r['img'], (px, py))
        frames[r['key']] = {'frame': {'x': px, 'y': py, 'w': r['img'].width, 'h': r['img'].height}, 'rotated': False,
                            'trimmed': False, 'anchor': {'x': r['ax'], 'y': r['ay']}, 'scale': r['scale']}
    os.makedirs(REVIEW, exist_ok=True)
    sheet.save(os.path.join(REVIEW, f'{who}.png'), optimize=True)
    json.dump({'frames': frames, 'meta': {'image': f'{who}.png', 'size': {'w': sheet.width, 'h': sheet.height},
                                         'note': 'review sheet for qc-hub claude-review; the game loads the single webps'}},
              open(os.path.join(REVIEW, f'{who}.json'), 'w'), indent=1)


def main():
    data, extents, all_recs = {}, {}, {}
    for who in ('cook', 'pepper'):
        R = json.load(open(os.path.join(HERE, 'frames', f'rest_{who}.json')))
        if 'ox' not in R:
            raise SystemExit(f'rest_{who}.json has no measured origin (ox, oy): run node measure_origin.mjs first')
        rest = Image.open(os.path.join(HERE, 'frames', f'rest_{who}.png')).convert('RGBA')
        recs = {'r': save(rest, who, 'rest', R)}
        data[who], extents[who] = {}, {}
        for clip, (sheet, names, holds) in CLIPS[who].items():
            assert len(names) == len(holds), (who, clip)
            assert names[0] == 'r' and names[-1] == 'r', (who, clip)
            for n in names:
                k = f'{sheet}_{n}'
                if n == 'r' or k in recs:
                    continue
                # 12-21 (Stone: redraw only the arms and the face): hf/hf_build.py frames = the rig's own body, legs and
                # apron + the new arms and head, already on the rest's inks -> used as they are, no tone. A sheet is
                # all-new or all-old (DRAWN_SRC= exports the old 12-09 drawings for comparison).
                hf = os.path.join(HERE, SRC, f'{who}-{sheet}') if SRC else ''
                if hf and os.path.isdir(hf):
                    p = os.path.join(hf, n + '.png')
                    if not os.path.exists(p):
                        raise SystemExit(f'missing rebuilt frame {SRC}/{who}-{sheet}/{n}.png (a sheet is all-new or all-old)')
                    recs[k] = save(Image.open(p).convert('RGBA'), who, f'{sheet}_{n}', R)
                    continue
                p = os.path.join(HERE, 'frames', f'{who}-{sheet}', n + '.png')
                if not os.path.exists(p):
                    raise SystemExit(f'missing drawing {who}-{sheet}/{n}')
                recs[k] = save(tone(Image.open(p).convert('RGBA'), rest), who, f'{sheet}_{n}', R)
            frames = [recs['r' if n == 'r' else f'{sheet}_{n}'] for n in names]
            data[who][clip] = {'frames': [dict(name=nm, **{f: r[f] for f in ('key', 'ax', 'ay', 'scale', 'left', 'right', 'top')})
                                          for nm, r in zip(names, frames)],
                               'holds': holds}
            # the figure stands right of the board, facing it: its reach toward the board = how far left the ink goes
            extents[who][clip] = round(max(-r['left'] for r in frames), 1)
        review_sheet(who, recs)
        all_recs.update({r['key']: r for r in recs.values()})
    ts = ('// GENERATED by design/人物逐格_20261209/export_game.py - do not edit.\n'
          '// The hand-drawn rare beats: which drawing shows for how long while each rig clip plays (castDrawn.ts).\n'
          '// Anchor (ax, ay) = the rig origin; scale = rig units per texture px; left/right/top = ink extents, rig units.\n'
          "import type { DrawnClip } from './castDrawn';\n\n"
          '// furthest reach toward the board (rig units) per clip, for the step back\n'
          "export const CAST_DRAWN_EXTENTS: Record<'cook' | 'pepper', Record<string, number>> = "
          + json.dumps(extents, indent='\t') + ';\n\n'
          '// last in the file: check_drawn_boil.py (preflight A27) reads this object up to the end of the file\n'
          "export const CAST_DRAWN_DATA: Record<'cook' | 'pepper', Record<string, DrawnClip>> = "
          + json.dumps(data, indent='\t') + ';\n')
    open(os.path.join(APP, 'src/game/castDrawnData.ts'), 'w').write(ts)
    p = os.path.join(APP, 'src/game/assets.ts')
    s = open(p).read()
    lines = ''.join(f"\t{r['key']}: {{ type: 'sprite', src: new URL('../../assets/pickle/castDrawn/{r['file']}', import.meta.url).href, preload: true }},\n"
                    for r in sorted(all_recs.values(), key=lambda r: r['key']))
    block = f'\t// castDrawn:start (design/人物逐格_20261209/export_game.py)\n{lines}\t// castDrawn:end\n'
    if '// castDrawn:start' in s:
        s = re.sub(r'\t// castDrawn:start.*?// castDrawn:end\n', lambda m: block, s, flags=re.S)
    else:
        assert s.count('} as const;') == 1, 'assets.ts: no single "} as const;" to put the block before'
        s = s.replace('} as const;', block + '} as const;', 1)
    open(p, 'w').write(s)
    tot = sum(os.path.getsize(os.path.join(OUT, r['file'])) for r in all_recs.values())
    px = sum(r['img'].width * r['img'].height for r in all_recs.values())
    print(f'{len(all_recs)} drawings, {tot / 1e6:.2f} MB on disk, decoded/GPU ~{px * 4 / 1e6:.0f} MB; reach {extents}')


if __name__ == '__main__':
    main()
