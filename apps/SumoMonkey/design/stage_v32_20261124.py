"""Stage front v32 (2026-11-24): v31 + the board backing and painted panels (review 5.7 "Low quality assets" on v28;
Stone 11-24 「照你的繼續做」). Board: stained planks + a paper well under every cell (was one flat cream square), the
Prize Medallion value and the Rikishi's collected-value tag on painted paper slips (were code-drawn pills / boxes)
(design/build_board_wells_1124.py). Panels: pay table, rules, settings, bet menu, auto spin, buy menu and confirm hang
in the reel housing frame on the board's paper, buttons / rows / chips are the slips (design/build_menu_skin_1124.py).
The DOSUKOI cut-in's row / spin words and the dohyo-rise caption are now in all 16 languages. Frontend only: math,
thumbnail, cover and the Spine rig stay as they are (asserted / reported).
    python3 design/stage_v32_20261124.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1124'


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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v32-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v31'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v32.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews from the 11-24 checks (design/qa/review_1124/shots): desktop board, desktop buy menu, portrait FG
from PIL import Image
for src, name in [(Q / 'shots/final_1440/00_idle.png', 'preview-current-desktop.jpg'),
                  (Q / 'shots/menus_1440/51_buy.png', 'preview-current-desktop-fg.jpg'),
                  (Q / 'shots/390_fg/f008.png', 'preview-current-portrait-cutin.jpg')]:
    Image.open(src).convert('RGB').save(U / name, quality=93)
print('previews refreshed')
