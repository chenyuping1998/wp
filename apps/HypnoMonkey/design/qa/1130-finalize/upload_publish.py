"""Publish only the reviewed, staged Hypno Monkey front; preserve math and approvals."""
from pathlib import Path
import json,sys,time
ROOT=Path('/Users/stone/stake-engine');APP=ROOT/'wp-hypno/apps/HypnoMonkey';D=Path(__file__).resolve().parent
sys.path.insert(0,str(APP/'qa/release-20261117-port'))
from stakecli_mcp import Client,text_of
sys.path.insert(0,str(ROOT/'qc-hub/claude-review'))
from pipeline import Pipeline

def call(c,name,args,save=None):
 result=c.request('tools/call',{'name':name,'arguments':args})
 if result.get('isError'):raise RuntimeError(name+': '+text_of(result)[:1200])
 data=result.get('structuredContent')
 if data is None:data=json.loads(text_of(result))
 if save:(D/save).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 return data

def latest(game,kind):return max(v['version'] for v in game['versions'] if v['type']==kind)

assert Pipeline().gate('hypno-monkey',True)['ok']
assert 'FAIL [' not in (D/'preflight-upload.log').read_text()
assert json.loads((D/'extra-built/report.json').read_text())['done']
plan=json.loads((D/'upload-plan.json').read_text());target=plan['target']
assert target=={'team':'silver-stars','game':'hypno-monkey','type':'front','path':str(ROOT/'upload/HypnoMonkey/frontend')}
assert len(plan['upload'])==4 and not plan['copy'] and len(plan['delete'])==1
assert plan['delete'][0]['path']=='/front/_app/immutable/bundle.BZALrAcY.js'
allowed={'/front/index.html','/front/_app/version.json','/front/assets/sprites/hypnoCast/mg-atlas.png'}
assert allowed<={r['path'] for r in plan['upload']}
assert all(r['path'] in allowed or r['path'].startswith('/front/_app/immutable/bundle.') for r in plan['upload'])
c=Client();c.start()
try:
 before=call(c,'get_game',{'team':'silver-stars','game':'hypno-monkey'},'platform-immediate-before.json')['game']
 assert latest(before,'front')==24 and latest(before,'math')==4
 assert not any(v.get('approved') for v in before['versions']) and not before['detail']['approval']['open']
 print('Checked platform front v24 / math v4; executing 4 uploads and 1 old bundle removal.',flush=True)
 result=call(c,'execute_upload',{**target,'plan_id':plan['plan_id']},'upload-execute.json')
 op=result.get('operation_id') or result.get('operationId')
 if op and result.get('status') not in ('completed','succeeded','done'):
  deadline=time.monotonic()+300
  while time.monotonic()<deadline:
   result=call(c,'get_upload_process',{'operation_id':op},'upload-process.json')
   if result.get('status') in ('completed','succeeded','done'):break
   if result.get('status') in ('failed','cancelled','error'):raise RuntimeError(str(result))
   time.sleep(2)
  else:raise RuntimeError('Upload process did not finish')
 after_plan=call(c,'plan_upload',target,'upload-replan.json')
 assert after_plan['total_actions']==0,after_plan
 scratch=call(c,'list_scratch_files',{k:target[k] for k in ('team','game','type')},'upload-scratch.json')
 print('Upload verified: re-plan 0 actions. Publishing reviewed front.',flush=True)
 published=call(c,'publish',{**target,'confirm':True},'publish.json')
 after=call(c,'get_game',{'team':'silver-stars','game':'hypno-monkey'},'platform-after.json')['game']
 assert latest(after,'front')==25 and latest(after,'math')==4
 assert not after['detail']['approval']['open']
 (D/'release.json').write_text(json.dumps({'front':25,'math':4,'replan_actions':0,'store_gallery_updated':False,'approval_updated':False,'published':published},ensure_ascii=False,indent=2)+'\n')
 print('Verified platform front v25 / math v4. Gallery and approval unchanged.',flush=True)
finally:c.close()
