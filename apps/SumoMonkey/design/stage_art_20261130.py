"""Stage only the verified art build after the current character/preflight gates."""
from pathlib import Path
import hashlib,json,shutil,subprocess,time

APP=Path(__file__).resolve().parents[1]
ROOT=APP.parents[2]
Q=APP/'design/qa/release_1130'
ART=APP/'design/qa/art_integrate_1130'
U=ROOT/'upload/SumoMonkey'
PY='/Applications/anaconda3/bin/python3'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tree(p):return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def put(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if b.exists():b.chmod(0o644)
    shutil.copyfile(a,b)

baseline=json.loads((ART/'integration-result.json').read_text())
assert sha(APP/'build/index.html')==baseline['build_index_sha256'],'Verified build changed'
for p,h in json.loads((ART/'final-source-hashes.json').read_text()).items():assert sha(APP/p)==h,p
assert not any(s in (APP/'build/index.html').read_bytes() for s in [b'__SUMO_QA__',b'__qaScene',b'stub-data.js',b'stub.local'])
subprocess.run([PY,str(ROOT/'qc-hub/claude-review/check_pipeline.py'),str(APP)],check=True)
cmd=[PY,str(ROOT/'wp/.claude/skills/game-reskin/scripts/preflight.py'),str(APP),'--upload',str(U),'--source-names','SushiMonkey,Sushi']
with (Q/'preflight-before-stage.log').open('w') as out:subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT,check=True)

B=ROOT/'_upload_backups'/('SumoMonkey-before-art-1130-'+time.strftime('%Y%m%d-%H%M%S'))
B.mkdir(parents=True)
shutil.make_archive(str(B/'frontend-v47'),'gztar',U,'frontend')
for f in U.iterdir():
    if f.is_file() and (f.suffix.lower() in ['.png','.jpg','.md','.gif']):shutil.copy2(f,B/f.name)
unchanged={n:tree(U/n) for n in ['math','thumbnail','cover','spine43']}
(B/'unchanged-before.json').write_text(json.dumps(unchanged,indent=2))
new,old=tree(APP/'build'),tree(U/'frontend')
changed=sorted(k for k in new if new[k]!=old.get(k));removed=sorted(set(old)-set(new))
assert len(changed)<20 and len(removed)<=5,(changed,removed)
for k in changed:put(APP/'build'/k,U/'frontend'/k)
for k in removed:(U/'frontend'/k).unlink()
assert tree(U/'frontend')==new
for n,h in unchanged.items():assert tree(U/n)==h,n

for name in ['raw','prompts','references']:
    shutil.copytree(ART/name,U/'art-source/art_20261130'/name,dirs_exist_ok=True)
for name in ['generation-manifest.json','art-plan.json','art-acceptance.json','final-source-hashes.json']:
    put(ART/name,U/'art-source/art_20261130'/name)
for name in ['desktop-art-styleframe.png','portrait-art-styleframe-final.png']:
    put(APP/'design/qa/review_1130/art_v1/raw'/name,U/'art-source/art_20261130/references'/name)
for name,src in {
    'preview-current-desktop.jpg':ART/'final-evidence/desktop-resize.jpg',
    'preview-current-portrait.jpg':ART/'final-evidence/portrait-mg.jpg',
    'preview-art-desktop-fg.jpg':ART/'fade-current-desktop/live.jpg',
    'preview-art-portrait-fg.jpg':ART/'final-evidence/portrait-feature-stable.jpg',
}.items():put(src,U/name)

header='''**STAGED 2026-11-30 — art integration; platform still front v47 / math v1, upload/publish pending.**

Four quieter MG/FG landscape/portrait plates; consistent cached ivory/ink palette for symbol rest/animation textures,
frame, wells and moving scenery. Fixed portrait mask lifecycle when returning to landscape. Character artwork,
poses, timing and math are unchanged. Source images/prompts/provenance: art-source/art_20261130/.
Current motion acceptance and warning dispositions: app design/qa/release_1130/.
Thumbnail/cover remain included and unchanged; platform store art is not updated. Approval version is not moved;
this release does not resubmit the game. Older entries below are history.

'''
for p in [U/'README.md',APP/'design/UPLOAD_README.md']:
    text=p.read_text();p.write_text(header+text)
r={'backup':str(B),'changed_files':changed,'removed_files':removed,'frontend_files':len(new),'matches_build':True,
   'math_thumbnail_cover_spine43':'unchanged','new_thumbnail_cover_requested':False,'platform_updated':False}
(Q/'stage-result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False,indent=2))
