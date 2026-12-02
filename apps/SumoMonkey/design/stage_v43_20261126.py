"""Stage front v43 (2026-11-26): the win ring and the teasing reel in the game's painted rope (Stone 「做 做到上傳發佈」).
Both were code-drawn outlines, which the Engine docs (read 2026-11-25) call "border effects". The win ring was three
stroked rounded rects, corner ticks and two drawn beads; the teasing reel was a drawn wash, three nested strokes,
cell ticks and chevrons. design/build_rope_frames_1126.py lays sumoV9/card_rope.png round a square (rope_ring.png) or a
4..7-row column (rope_col_<rows>.png), with a copper medallion disc at each corner, at 1.25x game units (at 2x the
twists shimmered when halved). WinCellFrame keeps its snap and breath, and copper discs now chase round the rope.
Anticipation gets a copper-washed paper that pulses, three shide papers swaying from the top rope, and copper discs
bobbing above and below the reel where the chevrons were. check_review_tags no longer flags either component. Checked
at 1440 (small win, anticipation, FG) and 390x844 (small win, anticipation).
Was v42: the painted FS ticket. Frontend only: math, thumbnail, cover and the Spine rig stay as they are.
    python3 design/stage_v43_20261126.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1126'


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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v43-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v42'), 'gztar', U, 'frontend')
for n in ['math', 'thumbnail', 'cover', 'spine43']:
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

for n in ['math', 'thumbnail', 'cover']:
    assert tree(U / n) == json.loads((B / f'{n}-before.json').read_text()), n
rig_same = all(tree(APP / f'design/sumo_cast/{c}/{c}_spine') == {k: v for k, v in tree(U / f'spine43/{c}').items() if not k.endswith('weights.json')} for c in ['mg', 'fg'])
r = {'backup': str(B), 'frontend_files': len(new), 'changed': len(changed), 'removed': len(removed),
     'changed_files': changed, 'removed_files': removed, 'matches_build': True, 'math_thumbnail_cover': 'unchanged',
     'spine43_matches_game_rig': rig_same}
(Q / 'stage-result-v43.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews unchanged from v42 (they show no win ring or anticipation)
