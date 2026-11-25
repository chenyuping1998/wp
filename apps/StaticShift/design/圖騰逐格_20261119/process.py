# -*- coding: utf-8 -*-
"""Static Shift: register and compose the seven symbols' frame acts, strips + a review video (nothing goes into the game yet).

    /Applications/anaconda3/bin/python3 process.py
"""
import os, sys, json
import numpy as np
sys.path.insert(0, '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts')
from symbol_frames import Symbol, process_symbol, rects, outside_rect, preview_video
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'work')
def sheets(stem): return {c: [os.path.join(HERE, f'{stem}-2to4-{c}.png'), os.path.join(HERE, f'{stem}-5to7-{c}.png')] for c in 'ab'}
def card(code, stem): return Symbol(code, f'{HERE}/ref-{code}.png', f'{HERE}/ref-{code}.png', sheets(stem), outside_rect(0.055), per_sheet=3, key_mode='outer')
SYMS = [card('H1', 'h1-engineer-laugh'), card('H2', 'h2-selector-glance'), card('H3', 'h3-caller-shout'), card('H4', 'h4-matriarch-hmph'),
        card('W', 'w-relay-beacon'), card('P', 'p-pack-signal'),
        Symbol('S', f'{HERE}/ref-S.png', f'{HERE}/ref-S.png', sheets('s-deck-play'), outside_rect(0.07), per_sheet=3)]
PICK = {}
items, report = [], {}
for sym in SYMS:
    orig, results, rep, regs = process_symbol(sym, OUT, margin=0, card_colour=(40, 42, 60))
    best = PICK.get(sym.code) or min(rep['candidates'], key=lambda c: rep['candidates'][c]['mean_fixed_diff'] + (50 if rep['candidates'][c]['touches_canvas_edge'] and sym.key_mode != 'outer' else 0)
                                     + 20 * sum(1 for d in rep['candidates'][c]['drawings'].values() if d['note']))
    rep['picked'] = best; report[sym.code] = rep
    print(sym.code, 'picked', best, {k: (round(v['mean_fixed_diff'], 1), round(v['dynamic_share'] * 100), [d['note'] for d in v['drawings'].values() if d['note']]) for k, v in rep['candidates'].items()})
    items.append((sym.code, orig, results[best], (40, 42, 60)))
    np.savez_compressed(os.path.join(OUT, f'final_{sym.code}.npz'), orig=orig, **{f'f{n}': f for n, f in results[best].items()})
json.dump(report, open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
os.makedirs(os.path.join(HERE, 'review'), exist_ok=True)
print(preview_video(items, os.path.join(HERE, 'review', 'static_shift_symbol_acts.mp4')))
