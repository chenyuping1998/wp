from pathlib import Path
import os,json,subprocess,sys
ROOT=Path('/Users/stone/stake-engine');S=ROOT/'qc-hub/claude-review';sys.path.insert(0,str(S))
from credentials import api_key
from claude_api import Budget
D=Path(__file__).resolve().parent;cfg=json.loads((S/'config.json').read_text());cap=.50
budget=Budget('hypno-monkey-wrist-source-20261130',cap,cfg['monthly_budget_usd']);token=budget.reserve(cap,cfg['model'])
prompt='''Ownership remains ONLY design/qa/1130-pearl-motion/cast-repair/. You are not alone in this codebase; accommodate others and never overwrite their changes. Do not modify official layers/src/static/tool repos. Keep your point -30 candidate. Now complete the near wrist repair rather than stopping at NEEDS_ART. You own source processing: author a smooth organic local inverse warp or repaint to widen only the last 30px of each hand's wrist at the cuff (pinch/grip/open/hatheld), preserving fingers, palm, original placement/joint and ink weight. Target 54-58px wrist against 75px rigid white cuff (>0.72). Do not distort the cuff, use straight-line/polygon patches, leave notches, or make a swollen ball wrist. Inspect each layer and assembly on dark/light. If the original wide cuff with narrow wrist is visually anatomically natural, explain evidence rather than damaging it just for a metric. Correct Python is /Applications/anaconda3/bin/python3. check_limb_pose does NOT require an atlas rebuild: copy the full source layers into a candidate folder, replace your staged PNGs, then use ../mg-after-poses.json --images candidate/layers --board left --no-images. Bones are unchanged, so the existing dump works. No APIs or build_runtime; budget 0.50; prioritize concrete candidate layers, repeatable script and evidence.'''
env=dict(os.environ,ANTHROPIC_API_KEY=api_key(),ANTHROPIC_MODEL=cfg['model'],PATH='/Applications/anaconda3/bin:'+os.environ.get('PATH',''))
with (D/'claude-wrist-source.jsonl').open('w') as out,(D/'claude-wrist-source-stderr.log').open('w') as err:
 result=subprocess.run(['claude','--bare','-p','--resume','96482fed-89c4-47e0-abc4-80cd875c349d','--permission-mode','dontAsk','--allowedTools','Read Edit Write Bash','--max-budget-usd',str(cap),'--output-format','stream-json','--verbose'],input=prompt,text=True,stdout=out,stderr=err,env=env,cwd=ROOT/'wp-hypno/apps/HypnoMonkey',timeout=900)
rows=[]
for line in (D/'claude-wrist-source.jsonl').read_text().splitlines():
 try:rows.append(json.loads(line))
 except ValueError:pass
last=next((r for r in reversed(rows) if r.get('type')=='result'),None)
if last is None:budget.uncertain(token);raise SystemExit('Claude interrupted without final usage; reservation retained')
cost=float(last.get('total_cost_usd',0));budget.settle(token,cost,last.get('usage',{}),'billed' if cost else 'rejected')
(D/'source-wrist-spend.json').write_text(json.dumps({'cap_usd':cap,'actual_usd':cost,'is_error':last.get('is_error'),'exit_code':result.returncode},indent=2)+'\n')
print(json.dumps({'cost_usd':cost,'is_error':last.get('is_error'),'result':last.get('result')},ensure_ascii=False),flush=True)
