"""Stage front v31 (2026-11-23): v30 + the FG transition door and noren rebuilt from the game's own painted parts (design/build_door_1123.py; Stone 「好」 to replacing the flat doors). Was v30: v29 + Stone picked the three look options (選項_外觀_1123.jpg): A DOSUKOI cut-in on the painted board (board-only dim, the side rikishi punches), B Scatter star plate + SCATTER ribbon layers (house-rules C6), C paper fibre + inset shadow in the plaque / card wells. Was v29: review 5.7 "Low quality assets" code-only round (Stone: code fixes + smoother drawn cast, bar untouched): lean-in tween + retime + fading hand-over for the drawn moves, first-frame flash fixed, prompt on a painted tag under the plaque/card, board-only scrim on the FG cards, paytable H2-H4 names, Sushi leftovers (sprites, spines, fonts/sushi) out of the package. Was v28: v27 + round 7 (Stone 「補第 7 輪」): a half-crouch drawing between m_r_c1 and c1 in the MG and FG cheer, so the stand -> crouch no longer drops in one step. v26 was: the drawn cheer / win pump with every in-between (rounds 5 + 6: mids and quarters,
9 lopsided shiko/salt doubling in-betweens redrawn; Stone 11-19 「有點卡」 +「慶祝還是原本的動作」) and the seven
symbol frame acts (house-rules C1b, verified on dev 11-20). Frontend only: math, thumbnail, cover and the Spine rig
stay as they are (asserted / reported).
    python3 stage_v26_20261120.py"""
from pathlib import Path
import json, hashlib, shutil, time

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
U = ROOT / 'upload/SumoMonkey'
Q = APP / 'design/qa/review_1123'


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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v31-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v30'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v31.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews from the v29 checks (design/qa/review_1123): desktop board, desktop FG total card, portrait big win
from PIL import Image
for src, name in [(Q / 'sweep30/1440x900_en/03_fg_03.png', 'preview-current-desktop.jpg'),
                  (Q / 'doors_1440/door_01.png', 'preview-current-desktop-fg.jpg'),
                  (Q / 'sweep30/390x844_ja/02_bigwin.png', 'preview-current-portrait-cutin.jpg')]:
    Image.open(src).convert('RGB').save(U / name, quality=93)
print('previews refreshed')
