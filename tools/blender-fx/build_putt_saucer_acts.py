"""Putt Monkey + Saucer Monkey + Jade Teahouse symbol acts, end to end (2026-11-22/23; Jade's royals added 11-23). System Python (Pillow, numpy, scipy):

    python tools/blender-fx/build_putt_saucer_acts.py [work dir] [--only putt|saucer|jade]

1. stages each game's symbol art (static/assets/sprites/sushiSymbols) in <work>/<game>/src
2. cuts Putt's lemon wheel off the jar (colour-aware: the glass rim stays on the jar) into <work>/putt/parts
3. renders the acts in Blender (acts_putt_saucer.py via render_acts.py): wins 36 frames at ACT_VIEW 1.5,
   idles 24 frames at ACT_VIEW 1.25, 320 px
4. packs them (pack_symbols.py) and copies <name>_win.webp / <name>_idle.webp into each app's
   static/assets/sprites/symbolActs/ (the game's SymbolFlipWin.svelte plays them)

The work dir holds only regenerable frames; nothing in it is shipped.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
WP = HERE.parents[1]
BLENDER = os.environ.get('BLENDER', 'E:/Blender/blender.exe')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
WORK = Path(args[0]) if args else Path(tempfile.gettempdir()) / 'putt_saucer_acts'
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
NAMES = ['h1', 'h2', 'h3', 'h4', 'w', 's']
GAMES = {
    'putt': dict(app='PuttMonkey迷你高爾夫', game='PuttMonkey', ink='1b2a22', extra=['h1_house', 'h1_sails', 'flag_ball']),
    'saucer': dict(app='SaucerMonkey飛碟農場', game='SaucerMonkey', ink='141a33', extra=[]),
    # acts_jade.py (2026-11-23); the royals (l1-l5) are blank plates whose letter the game typesets — the letter
    # comes in as its own card from static/assets/sprites/jadeMesh/l*_subject.png (the same glyph the mesh act uses)
    'jade': dict(app='JadeTeahouse', game='JadeTeahouse', ink='1a1206', extra=[], lows=['l1', 'l2', 'l3', 'l4', 'l5'], idle_view='1.5'),
}


def cut_lemon(src: Path, parts: Path):
    im = np.asarray(Image.open(src / 'h4.png').convert('RGBA')).astype(np.float32)
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    disc = ((xx - 180) ** 2 + (yy - 118) ** 2) <= 70 ** 2          # the wheel, on the 512 canvas
    r, b, a = im[..., 0], im[..., 2], im[..., 3]
    glass = (b > r + 12) & (b > 110)                                # the jar's blue rim stays with the jar
    mask = (disc & ~glass & (a > 8)).astype(np.uint8) * 255
    m = Image.fromarray(mask).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    m = np.asarray(m).astype(np.float32) / 255
    part, base = im.copy(), im.copy()
    part[..., 3] = a * m; base[..., 3] = a * (1 - m)
    Image.fromarray(part.astype(np.uint8)).save(parts / 'h4_part_lemon.png')
    Image.fromarray(base.astype(np.uint8)).save(parts / 'h4_base.png')


def names_of(g): return NAMES + g.get('lows', [])


def blender(game, kind, g, src, parts, out):
    env = dict(os.environ, ACT_SIZE='320', ACT_VIEW='1.5' if kind == 'win' else g.get('idle_view', '1.25'), ACT_INK=g['ink'],
               ACT_BALL=str(WORK / 'putt' / 'src' / 'flag_ball.png'), ACT_BALL_FRAC='0.75')
    cmd = [BLENDER, '-b', '--factory-startup', '--python', str(HERE / 'render_acts.py'), '--',
           g['game'] + ('' if kind == 'win' else 'Idle'), str(src), str(parts), str(out)]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    done = [l for l in r.stdout.splitlines() if l.startswith('ACT_DONE')]
    if len(done) != len(names_of(g)): raise SystemExit(f'{game} {kind}: blender failed\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}')
    print(game, kind, 'rendered', len(done))


for key, g in GAMES.items():
    if ONLY and key != ONLY: continue
    app = WP / 'apps' / g['app']
    sprites = app / 'static/assets/sprites/sushiSymbols'
    src, parts = WORK / key / 'src', WORK / key / 'parts'
    for d in (src, parts): d.mkdir(parents=True, exist_ok=True)
    for n in NAMES + g['extra'] + g.get('lows', []): shutil.copy(sprites / f'{n}.png', src / f'{n}.png')
    for n in g.get('lows', []): shutil.copy(app / 'static/assets/sprites/jadeMesh' / f'{n}_subject.png', src / f'{n}_letter.png')
    if key == 'putt': cut_lemon(src, parts)
    for kind in ('win', 'idle'):
        out = WORK / key / kind
        shutil.rmtree(out, ignore_errors=True)
        blender(key, kind, g, src, parts, out)
        subprocess.run([sys.executable, str(HERE / 'pack_symbols.py')] + (['--idle'] if kind == 'idle' else []) + [str(out), str(WORK / key / 'packed')] + names_of(g), check=True)
    dest = app / 'static/assets/sprites/symbolActs'
    dest.mkdir(parents=True, exist_ok=True)
    for n in names_of(g):
        for kind in ('win', 'idle'):
            shutil.copy(WORK / key / 'packed' / f'{n}_{kind}.webp', dest / f'{n}_{kind}.webp')
    print(key, '->', dest)
