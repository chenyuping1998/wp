"""Stage the 2026-12-06 Engine Support issue (live test on front v50 / math v4): "the game doesn't perform well on
older mobile devices ... iPhone 12, iOS 18.6.2 ... crashes once the player opens the game rules".
Measured in an iPhone 12-sized WebKit (design/qa/memory_1206/README.md): images held twice (CPU + GPU), the rules
panel rendered twice, a CSS filter over the 3,400 px rules scroller and 22 animated cards. Frontend only; math,
thumbnail, cover, spine43, art-source untouched.
    python3 design/stage_v51_20261206.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/memory_1206'


def h(p):
    d = hashlib.sha256()
    with Path(p).open('rb') as f:
        for a in iter(lambda: f.read(1 << 20), b''):
            d.update(a)
    return d.hexdigest()


def tree(p):
    return {str(f.relative_to(p)): h(f) for f in sorted(Path(p).rglob('*'))
            if f.is_file() and not any(part.startswith('.') for part in f.relative_to(p).parts)}


def put(a, b):
    b = Path(b)
    b.parent.mkdir(parents=True, exist_ok=True)
    if b.exists():
        b.chmod(0o644)
    shutil.copyfile(a, b)


index = (APP / 'build/index.html').read_bytes()
assert not any(s in index for s in [b'__SUMO_QA__', b'__qaScene', b'stub-data.js', b'stub.local']), 'build has stub/QA hooks'
bundle = b''.join(p.read_bytes() for p in (APP / 'build/_app').rglob('*.js'))
assert b'releaseUploadedImages' in bundle, 'build does not carry the texture memory release'

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v51-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v50'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v51.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
