"""F1 source authoring in an isolated staging directory, with the shared spend ledger."""
from pathlib import Path
import json,os,subprocess,sys
ROOT=Path('/Users/stone/stake-engine')
SERVICE=ROOT/'qc-hub/claude-review'
sys.path.insert(0,str(SERVICE))
from credentials import api_key
from claude_api import Budget
HERE=Path(__file__).resolve().parent
config=json.loads((SERVICE/'config.json').read_text())
key=api_key()
if not key:raise SystemExit('Claude API credential is not configured')
cap=0.75
budget=Budget('hypno-monkey-finalize-source-20261130',cap,config['monthly_budget_usd'])
reservation=budget.reserve(cap,config['model'])
prompt=(ROOT/'wp-hypno/apps/HypnoMonkey/design/qa/1130-pearl-motion/cast-repair/TASK.txt').read_text()
prompt+='''\n本次更新：Stone 已看過原速示意影片，回覆「好 做」。原稿與影片 SHA256 相同，沒有其他人改這款 source。只在上述 ownership 目錄寫檔，先完成 source 修補方案與 READY.md。OAuth 過期，此次採現有 API 並受 US$0.75 硬上限／共用月額度約束，避免無限探索。可直接用既有 Static Shift slim_far_wrist.py 的方法適配，讀必要段落即可，不要耗額度讀整本長技能。不要再呼叫 Claude API 或 spine-motion 的 after-render（協調者最後統一查），也不要讓 build_runtime.py 自動觸發複查。\n\n請優先以純來源畫稿的 warp / organic wrist reconstruction 修 MG far pointing hand 的 drawn axis、配合 new arm_l_lower_open 同步換圖；MG near pinch/grip 手腕也要查，若需 taper 則只改 cuff/wrist 區，保持自然輪廓、衣褶、連通與原筆重。前臂/手的 base attachment 仍是1024x1536，同畫布同 joints，不改動作振幅。MG joints wristL(279,772), elbowL(165,688), wristR(573,656), elbowR(679,740)。舊圖備份放 ownership 工作區，不覆寫正式。FG 同一部位若目視正常就記證據，不能盲目旋轉張開手的食指。\n\n交付可重跑 Python 腳本、修改 layers（或新的 variants）、附件 cue integration plan、少量原生前後局部圖與亮暗底檢查、READY.md（包含是否 NEEDS_ART）。需要出骨架時用來源腳本/既有 rig clone 加同骨附件，不從零寫 Spine JSON。測試先用 check_limb_pose.py --no-images（避免幾分鐘的大 contact sheet）；只 render 有問題的前後格。回覆結果簡短，不改正式檔。'''
env=dict(os.environ,ANTHROPIC_API_KEY=key,ANTHROPIC_MODEL=config['model'])
try:
    with (HERE/'claude-source-result.json').open('w') as out,(HERE/'claude-source-stderr.log').open('w') as err:
        result=subprocess.run(['claude','--bare','-p','--permission-mode','dontAsk','--allowedTools','Read Edit Write Bash','--max-budget-usd',str(cap),'--output-format','json'],input=prompt,text=True,stdout=out,stderr=err,env=env,cwd=ROOT/'wp-hypno/apps/HypnoMonkey',timeout=900)
    response=json.loads((HERE/'claude-source-result.json').read_text())
    actual=float(response.get('total_cost_usd',0))
    budget.settle(reservation,actual,response.get('usage',{}),'billed' if actual else 'rejected')
    (HERE/'source-spend.json').write_text(json.dumps({'cap_usd':cap,'actual_usd':actual,'model':config['model'],'exit_code':result.returncode,'is_error':response.get('is_error')},indent=2)+'\n')
    print(json.dumps({'exit_code':result.returncode,'is_error':response.get('is_error'),'cost_usd':actual,'result':str(response.get('result',''))[:3000]},ensure_ascii=False),flush=True)
except Exception:
    budget.uncertain(reservation)
    raise
