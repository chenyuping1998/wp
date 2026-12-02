"""Stage front v47 (2026-11-26): the crouch holds while the reels run. v46's 'ready' was a fixed 1.3 s one-shot, so
he was upright before the first reel landed (reels run ~2 s). design/sumo_add_ready.py now writes 'ready' (0.8 s loop,
one cosine pulse, keys every 1/60 s; kit check 100) and 'ready_up' (0.4 s stand-up with a 5-unit overshoot);
bookEventHandlerMap broadcasts mascotReadyEnd after the board spin resolves; sumoMotionScene mixes idle->ready .18 (the
crouch-in), ready->punch .18; Mascot stands him up after 6 s at most. Build chain gains sumo_add_ready.py --check and
sumo_crotch_specks_1126.py --check. Rig + images synced into upload/SumoMonkey/spine43.
    python3 design/stage_v47_20261126.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1126b'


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
assert not any(s in index for s in [b'__SUMO_QA__', b'stub-data.js', b'stub.local']), 'build has stub/QA hooks'

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v47-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v46'), 'gztar', U, 'frontend')
for n in ['math', 'thumbnail', 'cover', 'spine43']:
    (B / f'{n}-before.json').write_text(json.dumps(tree(U / n), indent=1))
shutil.make_archive(str(B / 'spine43-v46'), 'gztar', U, 'spine43')
# the game rig gained 'ready' and two thigh images lost their crotch specks: sync the archived Spine project
for c in ['mg', 'fg']:
    src = APP / f'design/sumo_cast/{c}/{c}_spine'
    for k, v in tree(src).items():
        dst = U / f'spine43/{c}' / k
        if not dst.exists() or h(dst) != v:
            put(src / k, dst)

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

for n in ['math', 'thumbnail', 'cover']:
    assert tree(U / n) == json.loads((B / f'{n}-before.json').read_text()), n
rig_same = all(tree(APP / f'design/sumo_cast/{c}/{c}_spine') == {k: v for k, v in tree(U / f'spine43/{c}').items() if not k.endswith('weights.json')} for c in ['mg', 'fg'])
r = {'backup': str(B), 'frontend_files': len(new), 'changed': len(changed), 'removed': len(removed),
     'changed_files': changed, 'removed_files': removed, 'matches_build': True, 'math_thumbnail_cover': 'unchanged',
     'spine43_matches_game_rig': rig_same}
(Q / 'stage-result-v47.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews unchanged
