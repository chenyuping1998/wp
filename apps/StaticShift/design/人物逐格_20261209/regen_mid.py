# -*- coding: utf-8 -*-
"""Regenerate one in-between whose pose did not land halfway (12-15: the host's legs in m_f4_f5 of collect and trigger
stayed on f4's side, so the hips jumped 10-12 px into f5; the API review suggested smoothing collect f007->f008).

    /Applications/anaconda3/bin/python3 regen_mid.py host_collect f4 f5      (one Codex call, then re-cut the move)

The new sheet goes to inb/<move>_regen_<a>_<b>/; it replaces inb/<move>/<pair>-a.png (old kept as <pair>-old-a.png)
and the pair's neighbours in pairs.json are set back to a/b, then build_mids.py re-cuts the move.
"""
import os, sys, json, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = '/Applications/anaconda3/bin/python3'
T = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/frame_anim.py'
G = '/Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/codex_imagegen.py'
move, a, b = sys.argv[1:4]
inb = os.path.join(HERE, 'inb', move)
meta = json.load(open(os.path.join(inb, 'pairs.json')))
pair = next(k for k, p in meta['pairs'].items() if p['mid'] == f'm_{a}_{b}')
prefix = pair.rsplit(f'_{a}_{b}', 1)[0]
out = os.path.join(HERE, 'inb', f'{move}_regen_{a}_{b}')
subprocess.run([PY, T, 'pairs', os.path.join(HERE, 'frames', move), '--order', f'{a},{b}', '--out', out,
                '--template', os.path.join(HERE, 'inb_template.txt'), '--name', prefix], check=True)
open(os.path.join(out, 'items.md'), 'w', encoding='utf-8').write(
    f'| 提示詞 | 候選 | 輸入圖 | 畫布 |\n|---|---|---|---|\n| {pair}.txt | 1 | {pair}-input.png | 1792x1024 |\n')
subprocess.run([PY, G, 'batch', os.path.join(out, 'items.md'), '--out-dir', out], check=True,
               env=dict(os.environ, CODEX_IMAGEGEN_NO_NOTIFY='1'))
if not os.path.exists(os.path.join(out, f'{pair}-a.png')):
    raise SystemExit(f'{pair}: not delivered')
for suf in ('-a.png', '-input.png', '.txt'):
    o = os.path.join(inb, pair + suf)
    old = os.path.join(inb, pair + '-old' + suf)
    if os.path.exists(o) and not os.path.exists(old):
        shutil.move(o, old)
    shutil.copy(os.path.join(out, pair + suf), o)
meta['pairs'][pair]['a'], meta['pairs'][pair]['b'] = a, b
json.dump(meta, open(os.path.join(inb, 'pairs.json'), 'w'), indent=1)
r = subprocess.run([PY, os.path.join(HERE, 'build_mids.py'), move], capture_output=True, text=True)
print(r.stdout.strip())
