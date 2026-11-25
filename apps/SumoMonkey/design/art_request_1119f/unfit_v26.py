"""v26 follow-up (2026-11-20): five drawings where fit_scale's head read (a head thrown back roaring / a raised arm
changes the SIFT match) scaled the drawing 1.5-4 % up although the cut was already the right size. Measured by the
stance (feet planted in these segments: outer edge to outer edge of the two feet), fitted vs raw cut against the two
neighbours: mg_cheer q_m_c1_c2__c2 1.040 vs 1.003, q_r__m_r_c3 1.018 vs 0.993; mg_pump r1-r2 path 549,568,561,565,556
fitted vs 549,558,551,556,556 raw. Rebuild these from _raw/ with clean_match only (no fit), then depink.
    python3 unfit_v26.py"""
import sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D / 'art_request_1119c'))
from finalize_3b import clean_match
FR = D / 'sumo_frames'
for act, q, a, b in [('mg_cheer', 'q_m_c1_c2__c2', 'm_c1_c2', 'c2'), ('mg_cheer', 'q_r__m_r_c3', 'r', 'm_r_c3'),
                     ('mg_pump', 'm_r1_r2', 'r1', 'r2')]:
    clean_match(FR / act / '_raw' / f'{q}.png', FR / act / f'{q}.png', [FR / act / f'{a}.png', FR / act / f'{b}.png'])
    print(act, q)
# the two quarters of the pump's r1-r2 segment after its mid is back to the raw size
for q, a, b in [('q_r1__m_r1_r2', 'r1', 'm_r1_r2'), ('q_m_r1_r2__r2', 'm_r1_r2', 'r2')]:
    clean_match(FR / 'mg_pump' / '_raw' / f'{q}.png', FR / 'mg_pump' / f'{q}.png', [FR / 'mg_pump' / f'{a}.png', FR / 'mg_pump' / f'{b}.png'])
    print('mg_pump', q)
