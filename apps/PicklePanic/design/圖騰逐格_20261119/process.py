# -*- coding: utf-8 -*-
"""Pickle Panic: register and compose the seven symbols' frame acts, strips + a review video (nothing goes into the game yet).

    /Applications/anaconda3/bin/python3 process.py
"""
import os, sys, json
import numpy as np
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from symbol_frames import Symbol, process_symbol, rects, outside_circle, preview_video
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'work')
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'static/assets/pickle')
def sheets(stem): return {c: [os.path.join(HERE, f'{stem}-1to4-{c}.png'), os.path.join(HERE, f'{stem}-5to8-{c}.png')] for c in 'ab'}
def sym(code, stem, fixed): return Symbol(code.upper(), f'{G}/{code}.png', f'{HERE}/ref-{code}.png', sheets(stem), fixed)
SYMS = [sym('h1', 'h1-burger-pop', rects((0, 0.78, 1, 1))),
        sym('h2', 'h2-hotdog-squeeze', rects((0, 0.66, 1, 1))),
        sym('h3', 'h3-rings-toss', rects((0.05, 0.84, 0.95, 1))),   # only the bottom of the basket: at rest the rings fill the rest of it, in the air they do not
        sym('h4', 'h4-spears-fan', rects((0, 0.68, 1, 1))),
        sym('w', 'w-wild-chomp', outside_circle(0.38)),
        sym('s', 's-bell-ding', rects((0, 0.72, 1, 1))),
        sym('p', 'p-jar-pop', rects((0.08, 0.40, 0.92, 0.80)))]
PICK = {}
items, report = [], {}
only = [a.upper() for a in sys.argv[1:]]
for s in SYMS:
    if only and s.code not in only: continue
    orig, results, rep, regs = process_symbol(s, OUT, card_colour=(216, 210, 237))
    c = rep['candidates']
    best = PICK.get(s.code) or min(c, key=lambda k: c[k]['mean_fixed_diff'] + (40 if c[k]['touches_canvas_edge'] else 0) + 20 * sum(1 for d in c[k]['drawings'].values() if d['note']))
    rep['picked'] = best; report[s.code] = rep
    print(s.code, 'picked', best, {k: (round(v['mean_fixed_diff'], 1), round(v['dynamic_share'] * 100), v['touches_canvas_edge'], [d['note'] for d in v['drawings'].values() if d['note']]) for k, v in c.items()})
    items.append((s.code, orig, results[best], (216, 210, 237)))
    np.savez_compressed(os.path.join(OUT, f'final_{s.code}.npz'), orig=orig, **{f'f{n}': f for n, f in results[best].items()})
if only: sys.exit(0)
json.dump(report, open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
os.makedirs(os.path.join(HERE, 'review'), exist_ok=True)
print(preview_video(items, os.path.join(HERE, 'review', 'pickle_panic_symbol_acts.mp4')))
