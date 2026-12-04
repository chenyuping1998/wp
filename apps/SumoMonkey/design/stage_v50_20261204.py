"""Stage the 2026-12-04 Engine Support issues (approval thread on front v49 / math v2):
  219  every currency shown with the docs' display symbol/abbreviation (old table: EGP as Arabic "ج.م", DKK "KR",
       PEN after the amount, AUD … XCD / crypto / XRC / WRW missing) → packages/utils-shared/amount.ts replaced whole
       with the Wild Alchemy / Delft table, re-compared 2026-12-04 against studio.engine.io/docs/rgs (85 rows, 0 diffs).
  172  replay Total Win rounded to 2 places (0.005 SC read 0.01 SC) → ReplayIntro.svelte shows the win to up to 4.
Frontend only; math, thumbnail, cover, spine43, art-source untouched.
    python3 design/stage_v50_20261204.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1204'


def h(p):
    d = hashlib.sha256()
    with Path(p).open('rb') as f:
        for a in iter(lambda: f.read(1 << 20), b''):
            d.update(a)
    return d.hexdigest()


def tree(p):
    return {str(f.relative_to(p)): h(f) for f in sorted(Path(p).rglob('*')) if f.is_file()}


def put(a, b):
    b = Path(b)
    b.parent.mkdir(parents=True, exist_ok=True)
    if b.exists():
        b.chmod(0o644)
    shutil.copyfile(a, b)


index = (APP / 'build/index.html').read_bytes()
assert not any(s in index for s in [b'__SUMO_QA__', b'__qaScene', b'stub-data.js', b'stub.local']), 'build has stub/QA hooks'
assert 'ج.م'.encode() not in index, 'old EGP symbol still in build'

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v50-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v49'), 'gztar', U, 'frontend')
others = [n for n in ['math', 'thumbnail', 'cover', 'spine43', 'art-source'] if (U / n).exists()]
for n in others:
    (B / f'{n}-before.json').write_text(json.dumps(tree(U / n), indent=1))

new, old = tree(APP / 'build'), tree(U / 'frontend')
changed = sorted(k for k in new if new[k] != old.get(k))
removed = sorted(set(old) - set(new))
for k in changed:
    put(APP / 'build' / k, U / 'frontend' / k)
for k in removed:
    (U / 'frontend' / k).unlink()
for d in sorted((U / 'frontend').rglob('*'), reverse=True):
    if d.is_dir() and not any(d.iterdir()):
        d.rmdir()
assert tree(U / 'frontend') == new

for n in others:
    assert tree(U / n) == json.loads((B / f'{n}-before.json').read_text()), n
r = {'backup': str(B), 'frontend_files': len(new), 'changed': len(changed), 'removed': len(removed),
     'changed_files': changed, 'removed_files': removed, 'matches_build': True, 'untouched': others}
Q.mkdir(parents=True, exist_ok=True)
(Q / 'stage-result-v50.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps(r, indent=2, ensure_ascii=False))
