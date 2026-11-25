"""Stage front v27 (2026-11-20): v26 + five MG cheer/pump drawings back to their cut size (the head-read fit had scaled them 1.5-4 % up: a size pop before the roar and at the pump top). v26 was: the drawn cheer / win pump with every in-between (rounds 5 + 6: mids and quarters,
9 lopsided shiko/salt doubling in-betweens redrawn; Stone 11-19 「有點卡」 +「慶祝還是原本的動作」) and the seven
symbol frame acts (house-rules C1b, verified on dev 11-20). Frontend only: math, thumbnail, cover and the Spine rig
stay as they are (asserted / reported).
    python3 stage_v26_20261120.py"""
from pathlib import Path
import json, hashlib, shutil, time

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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v27-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v26'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v27.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews from the v27 film (film_v27): desktop board, desktop FG big win (drawn cheer), portrait big win
from PIL import Image
F = APP / 'design/qa/review_1119/film_v27'
for src, name in [(F / '1440x900/idle/f_009912.jpg', 'preview-current-desktop.jpg'),
                  (F / 'fgmoves/1440x900/cast_frames_fg_cheer_041417.jpg', 'preview-current-desktop-fg.jpg'),
                  (F / '390x844/big/f_005385.jpg', 'preview-current-portrait-cutin.jpg')]:
    Image.open(src).convert('RGB').save(U / name, quality=93)
print('previews refreshed')
