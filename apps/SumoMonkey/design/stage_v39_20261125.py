"""Stage front v39 (2026-11-25): the bar's round controls read at their real size (Stone 「UI Bar這樣讓按鈕都看不到了」) —
small controls on the medallion's rings without the floral band (face 0.69, was 0.45), Spin on the whole medallion
filling its box with the arrows inside the copper face, every icon sized inside the face, the filled turbo bolt,
disabled controls dimmed but readable (shared opt-in buttonPlateDisabledTint / buttonIconDisabledAlpha), the beam's iron
brackets cut to corner pieces so no control sits on them (D7); gate design/check_bar_buttons.py. Was v38: v37 after its review — the warp table keeps a pair only where its swap beats what
v36 showed there (hard swap + lean-in), 8 pairs measured worse fall back to the lean (warp_table.drop_worse, gate
accepts the `dropped` list); a cheer release caught mid-push lets the push go over 3 frames instead of snapping;
anchor read every frame. Was v37: v36 + warp in-betweening of the drawn moves (Stone 「一格一格想辦法用程式修到沒破綻」 →
「做進遊戲」 after design/qa/review_1124c/相撲猴_程式補格對照.mp4): the drawing on screen is a mesh pushed along a
precomputed displacement grid toward the next drawing for its last frames and pulled back from the previous for its
first (design/sumo_frames/warp_table.py → src/game/sumoFrameWarp.json, CastFrames + sumoFrameTimeline.warpAt): one
drawing at a time, never blended; folds clamped (cell squash >= 0.4); stomp landing and salt throw stay a snap. Was v36:
v35 + one more drawing in the MG win pump (round 8, design/art_request_1124h, Stone
「好了」): e_r__q between the rest pose and the first in-between, which had come out a double step (silhouette change
r -> q 0.207 at 1/4 scale; now r -> e 0.125, e -> q 0.131, the later steps 0.086-0.134). Was v35: v34 + smoother
everyday cast hand-overs (Stone 「右邊角色平常動作銜接再順一點」;
design/qa/review_1124b): the small-win sway mixes in over 0.32 s and out over 0.4 s (was 0.12 / 0.24; the cued punch
keeps 0.12) and lasts 1.0 s; a second sway asked for within 1.2 s of one ending is let go (a mid win swayed twice
before its pump); the win pump eases onto its rest pose over 0.3 s (was 0.15; shiko and salt keep 0.15) and its first
in-between holds its full 3 frames. Was v34: v33 + the bet bar from the game's own painted parts (Stone 「照示意換」 on
選項_下注列_1124.jpg; design/build_bar_beam_1124.py): two-plank beam with the frame's iron corners, every readout and
the message on the Prize Medallion slip (shared opt-in uiTheme.barCellPlates, default off — the section rules go),
round controls on the medallion plate (copper centre when ON), Spin on the plate with a copper centre, readout
figures in the heading face; the bar tip shortened to two lines; intro cards, free-game bar messages and the
collect tip in all 16 languages. Was v33: v32 + panel-skin robustness after the QA review: skin URLs absolute (resolved
against the page) and preloaded, a paper-colour layer under the panel paper, a 3px rim + 2px chip slips on short
screens (pop-out S: v32's 30px frame clipped the bet / auto-spin chips), pay-table rows on phones; and the bet bar's
receipt font resolved against the page (the absolute /fonts path 404s under the platform's sub-path, so the bar
fell back to another face). Was v32: v31 + the board backing and painted panels (review 5.7 "Low quality assets" on v28;
Stone 11-24 「照你的繼續做」). Board: stained planks + a paper well under every cell (was one flat cream square), the
Prize Medallion value and the Rikishi's collected-value tag on painted paper slips (were code-drawn pills / boxes)
(design/build_board_wells_1124.py). Panels: pay table, rules, settings, bet menu, auto spin, buy menu and confirm hang
in the reel housing frame on the board's paper, buttons / rows / chips are the slips (design/build_menu_skin_1124.py).
The DOSUKOI cut-in's row / spin words and the dohyo-rise caption are now in all 16 languages. Frontend only: math,
thumbnail, cover and the Spine rig stay as they are (asserted / reported).
    python3 design/stage_v39_20261125.py"""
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

B = ROOT / '_upload_backups' / f"SumoMonkey-before-v39-{time.strftime('%Y%m%d-%H%M%S')}"
B.mkdir(parents=True)
shutil.make_archive(str(B / 'frontend-v38'), 'gztar', U, 'frontend')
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
(Q / 'stage-result-v39.json').write_text(json.dumps(r, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in r.items() if k not in ('changed_files', 'removed_files')}, indent=2, ensure_ascii=False))
print('changed:', len(changed), [c for c in changed if not c.startswith('_app/immutable')][:60])
print('removed:', len(removed), removed[:40])
# root previews (design/qa/review_1124/shots): desktop board, desktop free games at 7 rows, portrait free games
from PIL import Image
for src, name in [(Q / 'shots/bar2_1440/f001.png', 'preview-current-desktop.jpg'),
                  (Q / 'shots/rows7_1440/f046.png', 'preview-current-desktop-fg.jpg'),
                  (Q / 'shots/rows7_390/f012.png', 'preview-current-portrait-cutin.jpg')]:
    Image.open(src).convert('RGB').save(U / name, quality=93)
print('previews refreshed')
