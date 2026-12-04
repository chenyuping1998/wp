"""One owned QA child at a time; logs and PID make cancellation unambiguous."""
from pathlib import Path
import json
import os
import signal
import subprocess
import sys
ROOT=Path('/Users/stone/stake-engine')
QA=ROOT/'wp/apps/HardTime/design/qa/review_1127'
child=None
def stop(*_):
    if child and child.poll() is None:
        child.terminate()
        try: child.wait(8)
        except subprocess.TimeoutExpired: child.kill()
    raise SystemExit(143)
signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
(QA/'runner.pid').write_text(str(os.getpid()))
jobs=json.loads(Path(sys.argv[1]).read_text())
results=[]
if '--resume' in sys.argv:
    results=[r for r in json.loads((QA/'runner-results.json').read_text()) if r['exit']==0]
for job in jobs:
    if any(r['name']==job['name'] for r in results):
        continue
    print('START',job['name'],flush=True)
    with (QA/(job['name']+'.log')).open('w') as f:
        cmd=job['cmd'].copy()
        if cmd[0]=='node':cmd[0]='/Users/stone/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
        child=subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,**job.get('env',{})},stdout=f,stderr=subprocess.STDOUT)
        code=child.wait()
    results.append({'name':job['name'],'exit':code})
    (QA/'runner-results.json').write_text(json.dumps(results,indent=2))
    print('DONE',job['name'],code,flush=True)
    if code: raise SystemExit(code)
