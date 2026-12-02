"""Stage the 2026-12-02 punch-arm fix (Stone 「相撲猴手臂形狀好像怪怪的」 → picked 「A 伸直時換圖」).
The punch opens the front elbow to 50 deg (MG) / 64 deg (FG) for ~0.43 s; the bent arm drawing's elbow mass hung under
the forearm. Both casts now swap to a hand-drawn punching arm (Codex, cut / fitted / split by Claude) while the elbow
is open: design/sumo_add_punch_arm.py (rig slots + punch keys), src/game/sumoMotionScene.ts + SumoFigure.svelte
(slot visibility), assets.ts (2 sprites per cast). Every other clip and part is byte-identical in pose (bake delta 0);
cast placement unchanged. Math, thumbnail, cover untouched.
    python3 design/stage_v49_20261202.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/arm_1202'
ORDER = APP / 'design/art_request_1202_arm'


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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v49-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v48'), 'gztar', U, 'frontend')
shutil.make_archive(str(B / 'spine43-v48'), 'gztar', U, 'spine43')
for n in ['math', 'thumbnail', 'cover']:
    (B / f'{n}-before.json').write_text(json.dumps(tree(U / n), indent=1))

# the archived Spine projects follow the game rigs (2 new slots + images, punch keys)
for c in ['mg', 'fg']:
    src = APP / f'design/sumo_cast/{c}/{c}_spine'
    for k, v in tree(src).items():
        dst = U / f'spine43/{c}' / k
        if not dst.exists() or h(dst) != v:
            put(src / k, dst)

# art source for this change: the order (inputs, prompts, raw Codex deliveries + manifest), the installed layers
A = U / 'art-source/punch-arm-20261202'
for sub in ['inputs', 'prompts', 'delivery']:
    for f in sorted((ORDER / sub).glob('*')):
        if f.is_file() and not f.name.endswith('.npy'):
            put(f, A / sub / f.name)
for f in ['items.md', '給Codex.md']:
    put(ORDER / f, A / f)
for c in ['mg', 'fg']:
    for f in sorted((APP / f'design/sumo_cast/{c}/layers_ext').glob('*.png')):
        put(f, A / f'layers_ext/{c}' / f.name)
for f in ['README.md', '手臂_現況與修法_1202.jpg']:
    if (Q / f).exists():
        put(Q / f, A / f)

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
rig_same = all(tree(APP / f'design/sumo_cast/{c}/{c}_spine') == {k: v for k, v in tree(U / f'spine43/{c}').items() if k in tree(APP / f'design/sumo_cast/{c}/{c}_spine')} for c in ['mg', 'fg'])
r = {'backup': str(B), 'frontend_files': len(new), 'changed': len(changed), 'removed': len(removed),
     'changed_files': changed, 'removed_files': removed, 'matches_build': True, 'math_thumbnail_cover': 'unchanged',
     'spine43_matches_game_rig': rig_same, 'art_source': str(A)}
(Q / 'stage-result-v49.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
