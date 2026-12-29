# -*- coding: utf-8 -*-
"""review/moves.mp4: each drawn move twice, DJ | host side by side at game size on the wall colour, timed by
src/game/castBigWin.ts MOVE_STEPS (parsed, so the film always matches the game), with 0.5 s of rest between.
Also review/moves_strip_<move>.jpg.

    /Applications/anaconda3/bin/python3 build_review.py [pump trigger collect]
"""
import os, re, sys
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(os.path.dirname(HERE))
WALL = (0x56, 0x54, 0x8c)
ORDER = ['rest', 'm_rest_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_rest']
src = open(os.path.join(APP, 'src', 'game', 'castBigWin.ts'), encoding='utf-8').read()
consts = {m.group(1): int(m.group(2)) for m in re.finditer(r'(REST|M_R2|F2|M_23|F3|M_34|F4|M_45|F5|M_56|F6|M_67|F7|M_7R) = (\d+)', src)}
def steps(move):
    body = re.search(move + r': \[(.*?)\],\n', src, re.S).group(1)
    return [(consts[a], int(b)) for a, b in re.findall(r'\[([A-Z0-9_]+), (\d+)\]', body)]
moves = sys.argv[1:] or ['pump', 'trigger', 'collect']
H = 540
vw = cv2.VideoWriter(os.path.join(HERE, 'review', 'moves.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 60, (H * 2, H))
def tile(who, move, i):
    im = Image.open(os.path.join(HERE, 'frames', f'{who}_{move}', ORDER[i] + '.png'))
    bg = Image.new('RGB', im.size, WALL); bg.paste(im, (0, 0), im)
    return bg.resize((H, H), Image.LANCZOS)
for move in moves:
    seq = [(0, 30)] + steps(move)
    tiles = {w: {i: tile(w, move, i) for i in set(d for d, _ in seq)} for w in ('dj', 'host')}
    for _ in range(2):
        for d, n in seq:
            fr = Image.new('RGB', (H * 2, H), WALL)
            fr.paste(tiles['dj'][d], (0, 0)); fr.paste(tiles['host'][d], (H, 0))
            arr = cv2.cvtColor(np.asarray(fr), cv2.COLOR_RGB2BGR)
            for _ in range(n):
                vw.write(arr)
    print(move, f'{sum(n for _, n in steps(move)) / 60:.2f} s')
vw.release()
print('ok')
