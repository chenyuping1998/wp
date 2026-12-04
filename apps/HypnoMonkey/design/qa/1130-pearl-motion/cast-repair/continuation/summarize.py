#!/usr/bin/env python3
import json
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent;root=HERE/'verified'
lines=['# Painted-hand 結果（正式 mix=0.12，60 fps）','','before = 本次讀到的正式來源，已含上一輪修圖；after = 防重複套用鏡像。兩者應相同，歷史修前對照請看上層既有圖與 limbs-after。','','loop/end 以下採 idle → win_big → loop → end 的接續 dump；不把 idle 直接切 loop/end 的診斷當實際遊戲。','']
for who in ['mg','fg']:
 rows=json.loads((root/f'checks/{who}/after/{who}_limb.json').read_text())['rows'];rows=[r for r in rows if r['clip'] not in ('win_big_loop','win_big_end')]
 for clip in ['win_big_loop','win_big_end']:rows+=json.loads((root/f'checks/{who}/sequence-{clip}/after/{who}_limb.json').read_text())['rows']
 groups=defaultdict(list)
 for r in rows:groups[(r['clip'],r['hand'],r['drawing'])].append(r)
 lines += [f'## {who.upper()}', '',f'原始 checker 旗標：{sum(bool(r["flags"]) for r in rows)} / {len(rows)} 手×格（未手動消旗標）。','','|動作|手圖|旗標/格|finger °|wrist 比|bare 最大|','|---|---|---|---|---|---|']
 for (clip,hand,draw),rs in groups.items():
  vals=lambda k:[r[k] for r in rs if k in r]
  rng=lambda k:'—' if not vals(k) else f'{min(vals(k)):.3f}…{max(vals(k)):.3f}'
  if any(r['flags'] for r in rs) or clip in ['gaze','react_small','win_big']:
   lines.append(f'|{clip}|{draw}|{sum(bool(r["flags"]) for r in rs)}/{len(rs)}|{rng("finger")}|{rng("wrist")}|{max(vals("bare"),default=0):.3f}|')
 lines.append('')
(HERE/'PAINTED_HAND.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
