# Hypno Monkey 11-20: the art numbers for the report, from design/圖騰逐格_20261120/work/report.json (process.py) and
# work/export/export_report.json (export_game_frames.py).   /Applications/anaconda3/bin/python3 art_tables.py
import json, os
D = '/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/design/圖騰逐格_20261120/work'
r = json.load(open(f'{D}/report.json')); e = json.load(open(f'{D}/export/export_report.json'))
print('SIZE (sheet fit of the rest drawing onto the shipped art, applied to the whole sheet; within = per-drawing fixed-part check)')
for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'S']:
    f = r[c]['size_fix']
    for k in ('sheet1', 'sheet8'):
        v = f[k]; print(f"  {c} {k}: sx {v['sx']} sy {v['sy']} rot {v['rot_deg']} deg shift {v['shift_art_px']} art px  IoU {v['iou_before']} -> {v['iou_after']} applied {v['applied']}")
    w = r[c]['size_after']['within']
    print(f"  {c} within (sil_x, sil_y, ecc_sx, ecc_sy):", {n: (x.get('sil_x'), x.get('sil_y'), x['ecc_sx'], x['ecc_sy']) for n, x in w.items()},
          'corrections:', {k: v for k, v in f.items() if not k.startswith('sheet') and v != 'kept'})
print('SOFTNESS (drawing 1 vs shipped at reel size 132 px (1920x1080): grad ratio = crispness, dark ratio = outline weight; 1.0 = same)')
for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'S']:
    t = r[c]['soften_trials']; raw = t[0]; s = r[c]['soften']
    print(f"  {c} raw grad {raw['grad_ratio']} dark {raw['dark_ratio']} diff {raw['reel_diff']}  ->  softened (x{s['factor']}) grad {s['grad_ratio']} dark {s['dark_ratio']} diff {s['reel_diff']}")
print('SWAP JUMP (fixed-part outline distance, art px [median, p95]; reel-size mean level change over the moving region, raw vs softened)')
for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'S']:
    sw = r[c]['swap']; m = sw['reel_diff_moving_region']
    print(f"  {c} outline rest->2 {sw['outline_px_fixed']['rest_to_f2']} 7->rest {sw['outline_px_fixed']['f7_to_rest']} | d1 vs shipped raw {m['raw_d1_vs_shipped']} soft {m['soft_d1_vs_shipped']} | rest->2 raw {m['rest_to_f2_raw']} soft {m['rest_to_f2_soft']} | 7->rest raw {m['f7_to_rest_raw']} soft {m['f7_to_rest_soft']}")
print('KEYING (sheet-level: enclosed pockets cleared, tinted px de-tinted; exported: tinted px before / after the last de-tint)')
for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'S']:
    print(f"  {c} ({e[c]['ground']}) sheets {r[c]['keying']}  export before {e[c]['magenta_px_before_detint']} detinted {e[c]['detinted_px']} after {e[c]['magenta_px']} border alpha {max(e[c]['edge_alpha_max'].values())} rest residue {e[c]['rest_residue_px']}")
print('FILES')
for c in ['H1', 'H2', 'H3', 'H4', 'H5', 'S']:
    b = sum(w['bytes'] for w in e[c]['webp']); sh = max(v[1] for v in e[c]['lossy_static_shift_at_reel_size'].values()) if e[c].get('lossy_static_shift_at_reel_size') else None
    print(f"  {c} rect {e[c]['rect_art_px']} size {e[c]['size']} {e[c]['format']} {b} B, lossy static shift p99 {sh}, GPU {e[c]['size'][0]*e[c]['size'][1]*4*6} B")
print('  totals', e['_totals'])
