# -*- coding: utf-8 -*-
"""Host trigger: lower the ON AIR fist (12-15, README「主持人觸發的 ON AIR 拳超出畫面」).

    /Applications/anaconda3/bin/python3 redo_peak.py peak     cut inb/host_trigger_peak (mid of f4 and m_f4_f5), check its
                                                              top, install it as f4 (old f4 -> _f4_straight.png) and write
                                                              inb/host_trigger_redo (f3 | ? | new f4) for Codex
    /Applications/anaconda3/bin/python3 redo_peak.py redo     put the regenerated ht_f3_f4 into inb/host_trigger (old one
                                                              kept as *-old.png) and re-cut the move with build_mids.py
The m_f4_f5 sheet was drawn with the straight f4, so inb/host_trigger/pairs.json points its left neighbour at
_f4_straight (cut takes the scale from the neighbours as drawn).
"""
import os, sys, json, shutil, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_keys import load, classes, colour, REST, HERE, PY, T
from depink import depink

F = os.path.join(HERE, 'frames', 'host_trigger')
INB = os.path.join(HERE, 'inb')
# highest the fist may reach: the rigs' own highest point (cast.jump, 1500.7 units) is 928 px above the ground line
# (960) of a 1000-px drawing; the straight f4 reached 938 (top row 22)
MIN_TOP = 960 - 928


def top(p):
    a = np.asarray(Image.open(p))[..., 3] > 40
    return int(np.nonzero(a.any(1))[0][0])


def run(args, **kw):
    r = subprocess.run([PY, T] + args, capture_output=True, text=True, **kw)
    print(r.stdout.strip(), r.stderr.strip())


if sys.argv[1] == 'peak':
    run(['cut', os.path.join(INB, 'host_trigger_peak')], env=dict(os.environ, FRAME_ANIM_KEY='costume'))
    new = os.path.join(F, 'm_f4_m_f4_f5.png')
    ra, rm, rb = load(os.path.join(REST, 'host', 'rest.png'))
    colour(new, classes(ra[..., :3], rm, rb))
    depink(new, 'host')
    t = top(new)
    print(f'new peak top row {t} (needs >= {MIN_TOP}; straight f4 {top(os.path.join(F, "f4.png"))}, m_f4_f5 {top(os.path.join(F, "m_f4_f5.png"))})')
    if t < MIN_TOP:
        raise SystemExit('still too high: not installed')
    if not os.path.exists(os.path.join(F, '_f4_straight.png')):
        shutil.move(os.path.join(F, 'f4.png'), os.path.join(F, '_f4_straight.png'))
    shutil.move(new, os.path.join(F, 'f4.png'))
    pj = os.path.join(INB, 'host_trigger', 'pairs.json')
    meta = json.load(open(pj))
    meta['pairs']['ht_f4_f5']['a'] = '_f4_straight'
    json.dump(meta, open(pj, 'w'), indent=1)
    run(['pairs', F, '--order', 'f3,f4', '--out', os.path.join(INB, 'host_trigger_redo'),
         '--template', os.path.join(HERE, 'inb_template.txt'), '--name', 'ht'])
    open(os.path.join(INB, 'host_trigger_redo', 'items.md'), 'w', encoding='utf-8').write(
        '| 提示詞 | 候選 | 輸入圖 | 畫布 |\n|---|---|---|---|\n| ht_f3_f4.txt | 1 | ht_f3_f4-input.png | 1792x1024 |\n')
    print('installed; next: codex_imagegen.py batch inb/host_trigger_redo/items.md --out-dir inb/host_trigger_redo')
elif sys.argv[1] == 'redo':
    src, dst = os.path.join(INB, 'host_trigger_redo'), os.path.join(INB, 'host_trigger')
    for suf in ('-a.png', '-input.png', '.txt'):
        o = os.path.join(dst, 'ht_f3_f4' + suf)
        if os.path.exists(o) and not os.path.exists(o.replace('ht_f3_f4', 'ht_f3_f4-old')):
            shutil.move(o, o.replace('ht_f3_f4', 'ht_f3_f4-old'))
        shutil.copy(os.path.join(src, 'ht_f3_f4' + suf), o)
    r = subprocess.run([PY, os.path.join(HERE, 'build_mids.py'), 'host_trigger'], capture_output=True, text=True)
    print(r.stdout.strip())
