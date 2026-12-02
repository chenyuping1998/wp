"""Stage front v42 (2026-11-26): v41's painted free-spin ticket, finished after its own check. The pips are the
medallion discs pre-scaled to 64 px with Lanczos (fs_pip.png / fs_pip_on.png): v41 drew the 256 px art at ~33 px and
the rings aliased. The title fits inside the frame with a margin: in v41 the Russian БЕСПЛАТНЫЕ ВРАЩЕНИЯ ran up to the
posts. Checked at 1440 in ru and en (a full FG to 7 rows and the top rung) and at 390x844 (cut-in).
The root FG previews are refreshed from the v42 films (the v39-v41 ones still showed the code-drawn ticket).
Was v41: the ticket from the game's painted parts (build_fs_ticket_1126.py). Was v40: ship weight (slim_assets.py).
Frontend only: math, thumbnail, cover and the Spine rig stay as they are (asserted / reported).
    python3 design/stage_v42_20261126.py"""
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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v42-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v41'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v42.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews: the base-game one is unchanged; the FG and portrait cut-in ones come from the v42 films
import glob, os
from PIL import Image
def near(d, ms):
    fs = sorted(glob.glob(str(Q / d / 'f_*.jpg')))
    return min(fs, key=lambda f: abs(int(os.path.basename(f)[2:8]) - ms))
for d, ms, name in [('film_v42/1440x900/fg', 140496, 'preview-current-desktop-fg.jpg'),
                    ('film_v42/390x844/fg', 41070, 'preview-current-portrait-cutin.jpg')]:
    Image.open(near(d, ms)).convert('RGB').save(U / name, quality=93)
print('FG previews refreshed')
