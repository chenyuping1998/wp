"""Stage the 2026-11-19 review rework (5.3/9: static background, weak symbol wins, weak character animation):
new arena plates + moving objects, win frames/plaques/FG cards, frame-by-frame shiko and salt, sumo audio.
Frontend only: math, thumbnail and cover stay as they are (asserted), the Spine rig is unchanged (reported).
    python3 stage_review_20261119.py [desktop.jpg desktop-fg.jpg portrait.jpg]   (optional new root previews)"""
from pathlib import Path
import json, hashlib, shutil, sys, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1119'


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

# backup of the staged release this replaces
B = ROOT / '_upload_backups' / f"SumoMonkey-before-review1119-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v24'), 'gztar', U, 'frontend')
for d in ['ART_BRIEF.md', 'PROMPTS.md']:
    shutil.copy(U / 'art-source' / d, B / d)
for n in ['math', 'thumbnail', 'cover', 'spine43']:
    (B / f'{n}-before.json').write_text(json.dumps(tree(U / n), indent=1))
(Q / 'release-backup.txt').write_text(str(B))

# frontend = build, exactly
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

# art-source copies: the FG cast described as an adult (preflight A8)
put(APP / 'ART_BRIEF.md', U / 'art-source/ART_BRIEF.md')
put(APP / 'design/sumo_source/PROMPTS.md', U / 'art-source/PROMPTS.md')

# root previews (optional)
if len(sys.argv) == 4:
    from PIL import Image
    for src, name in zip(sys.argv[1:], ['preview-current-desktop.jpg', 'preview-current-desktop-fg.jpg', 'preview-current-portrait-cutin.jpg']):
        Image.open(src).convert('RGB').save(U / name, quality=93)

for n in ['math', 'thumbnail', 'cover']:
    assert tree(U / n) == json.loads((B / f'{n}-before.json').read_text()), n
rig_same = all(tree(APP / f'design/sumo_cast/{c}/{c}_spine') == {k: v for k, v in tree(U / f'spine43/{c}').items() if not k.endswith('weights.json')} for c in ['mg', 'fg'])
r = {'backup': str(B), 'frontend_files': len(new), 'changed': len(changed), 'removed': len(removed),
     'removed_files': removed[:40], 'matches_build': True, 'math_thumbnail_cover': 'unchanged', 'spine43_matches_game_rig': rig_same}
(Q / 'stage-result.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps(r, indent=2, ensure_ascii=False))
