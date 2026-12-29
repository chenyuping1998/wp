# -*- coding: utf-8 -*-
"""Round 2: cut the 7 in-betweens of each move (inb/<who>_<move>, frame_anim.py cut), pull their colours onto the rig's
rest drawing (same classes as build_keys.py), take the magenta out of the hair (depink.py) and write review/seq14_<who>_<move>.jpg (the 14 drawings in atlas order).

    /Applications/anaconda3/bin/python3 build_mids.py dj_pump [host_pump ...]
"""
import os, sys, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_keys import load, classes, colour, REST, WALL, HERE, PY, T
from depink import depink

ORDER = ['rest', 'm_rest_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_rest']
for k in sys.argv[1:]:
    who = k.split('_')[0]
    r = subprocess.run([PY, T, 'cut', os.path.join(HERE, 'inb', k)], capture_output=True, text=True,
                       env=dict(os.environ, FRAME_ANIM_KEY='costume'))
    print(r.stdout.strip(), r.stderr.strip())
    ra, rm, rb = load(os.path.join(REST, who, 'rest.png'))
    target = classes(ra[..., :3], rm, rb)
    d = os.path.join(HERE, 'frames', k)
    for n in ORDER:
        if n.startswith('m_') and os.path.exists(os.path.join(d, n + '.png')):
            colour(os.path.join(d, n + '.png'), target)
    # magenta trapped in hair (12-15, depink.py): keys and mids alike, never the rig's own rest drawing
    for n in ORDER[1:]:
        if os.path.exists(os.path.join(d, n + '.png')):
            depink(os.path.join(d, n + '.png'), who)
    H = 300
    s = Image.new('RGB', (H * 7, H * 2), WALL)
    for i, n in enumerate(ORDER):
        p = os.path.join(d, n + '.png')
        if not os.path.exists(p):
            continue
        im = Image.open(p); bg = Image.new('RGB', im.size, WALL); bg.paste(im, (0, 0), im)
        s.paste(bg.resize((H, H), Image.LANCZOS), ((i % 7) * H, (i // 7) * H))
    s.save(os.path.join(HERE, 'review', f'seq14_{k}.jpg'), quality=88)
    print(k, 'ok')
