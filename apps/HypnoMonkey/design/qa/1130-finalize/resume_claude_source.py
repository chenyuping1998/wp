from pathlib import Path
import os,json,subprocess,sys
ROOT=Path('/Users/stone/stake-engine');S=ROOT/'qc-hub/claude-review';sys.path.insert(0,str(S))
from credentials import api_key
from claude_api import Budget
D=Path(__file__).resolve().parent;cfg=json.loads((S/'config.json').read_text());cap=.50
budget=Budget('hypno-monkey-source-resume-20261130',cap,cfg['monthly_budget_usd']);token=budget.reserve(cap,cfg['model'])
prompt='''繼續原 TASK 的 ownership 與修補，不改正式檔。環境已確定：唯一正確 Python 是 /Applications/anaconda3/bin/python3（已具 Pillow/numpy/cv2/scipy），Node 在 /usr/local/bin/node。不要再找 Python、find /、pip install、下載套件或 sleep 等待。剛才環境探索的工作已停止。直接用 Anaconda Python 執行與看圖。請在 cast-repair 目錄內寫出可重跑修補腳本和 READY.md，預設只寫 staged 不動 src/static，保留原稿。優先 MG far point 手圖軸對齊和 sleeve/wrist 新 variant，同時查 near pinch/grip。採既有 Static Shift 方法，圖層同1024x1536和原位。只跑 check_limb_pose --no-images 與必要前後格，避免全圖集重建或API。此次最多 US$0.50，在額度內先落地腳本與具體輸出，不要只探索。'''
env=dict(os.environ,ANTHROPIC_API_KEY=api_key(),ANTHROPIC_MODEL=cfg['model'],PATH='/Applications/anaconda3/bin:'+os.environ.get('PATH',''))
with (D/'claude-source-resume.jsonl').open('w') as out,(D/'claude-source-resume-stderr.log').open('w') as err:
 result=subprocess.run(['claude','--bare','-p','--resume','96482fed-89c4-47e0-abc4-80cd875c349d','--permission-mode','dontAsk','--allowedTools','Read Edit Write Bash','--max-budget-usd',str(cap),'--output-format','stream-json','--verbose'],input=prompt,text=True,stdout=out,stderr=err,env=env,cwd=ROOT/'wp-hypno/apps/HypnoMonkey',timeout=900)
rows=[]
for line in (D/'claude-source-resume.jsonl').read_text().splitlines():
 try:rows.append(json.loads(line))
 except ValueError:pass
last=next((r for r in reversed(rows) if r.get('type')=='result'),None)
if last is None:budget.uncertain(token);raise SystemExit('Claude interrupted without final usage; reservation retained')
cost=float(last.get('total_cost_usd',0));budget.settle(token,cost,last.get('usage',{}),'billed' if cost else 'rejected')
(D/'source-resume-spend.json').write_text(json.dumps({'cap_usd':cap,'actual_usd':cost,'is_error':last.get('is_error'),'exit_code':result.returncode},indent=2)+'\n')
print(json.dumps({'cost_usd':cost,'is_error':last.get('is_error'),'result':last.get('result')},ensure_ascii=False),flush=True)
