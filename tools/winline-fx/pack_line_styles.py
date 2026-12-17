"""Atlases for render_line_styles.py.

    python tools/winline-fx/pack_line_styles.py <raw dir> <out dir> [style ...]

Per style:
  <style>_beam.webp   4 x 4 atlas of 512 x 128 frames (tiles along x; loop)
  <style>_node.webp   6 x 3 atlas of 192 x 192 frames (once)
  glowing styles also get <style>_beam_glow.webp / <style>_node_glow.webp: the frames' own colour blurred, drawn
  additively under them (fire, ice); neon's frames are white light and its glow is white too, to be TINTED
  (core drawn untinted on top, like the energy beam).
Writes styles.json and preview.png (beam + a node frame per style, over a dark board colour).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

V2 = '--v2' in sys.argv
argv = [x for x in sys.argv[1:] if x != '--v2']
RAW, OUT = Path(argv[0]), Path(argv[1]); ONLY = set(argv[2:]); OUT.mkdir(parents=True, exist_ok=True)
STYLES = ['fire', 'water', 'ice', 'chain', 'coins', 'rope', 'vine', 'petals', 'sand', 'neon', 'ink', 'chalk']
GLOW = {'fire': 'colour', 'ice': 'colour', 'neon': 'tint'}
NAMES = {'fire': '火焰拖尾', 'water': '水流', 'ice': '冰晶', 'chain': '鎖鏈', 'coins': '金幣串', 'rope': '麻繩', 'vine': '藤蔓長葉',
         'petals': '花瓣飄流', 'sand': '沙流', 'neon': '霓虹燈管', 'ink': '水墨筆觸', 'chalk': '粉筆手繪'}
KIND = {'beam': dict(n=16, cols=4, w=512, h=128, fps=24, loop=True, wrap=True), 'node': dict(n=18, cols=6, w=192, h=192, fps=30, loop=False, wrap=False)}
if V2: KIND = {'beam': dict(n=16, cols=4, w=512, h=128, fps=24, loop=True, wrap=True), 'head': dict(n=12, cols=4, w=128, h=128, fps=24, loop=True, wrap=False),
              'node': dict(n=24, cols=6, w=192, h=192, fps=30, loop=False, wrap=False)}
meta = json.loads((OUT / 'styles.json').read_text(encoding='utf-8')) if (OUT / 'styles.json').exists() else {}
for style in STYLES:
    if ONLY and style not in ONLY: continue
    if not (RAW / f'{style}_beam_00.png').exists(): continue
    meta[style] = {'name': NAMES[style], 'glow': GLOW.get(style)}
    for kind, k in KIND.items():
        frames = [np.asarray(Image.open(RAW / f'{style}_{kind}_{i:02d}.png').convert('RGBA'), np.float32) / 255 for i in range(k['n'])]
        rows = -(-k['n'] // k['cols'])
        sheet = np.zeros((rows * k['h'], k['cols'] * k['w'], 4), np.float32); gsheet = sheet.copy()
        for i, fr in enumerate(frames):
            r, c = divmod(i, k['cols']); sl = (slice(r * k['h'], (r + 1) * k['h']), slice(c * k['w'], (c + 1) * k['w']))
            if style == 'neon':                              # white light: alpha is the light
                light = np.clip(fr[..., :3].max(2) * fr[..., 3], 0, 1); light = gaussian_filter(light, 0.8, mode='wrap' if k['wrap'] else 'constant')
                sheet[sl] = np.dstack([np.ones_like(light)] * 3 + [light])
            else: sheet[sl] = fr
            if style in GLOW:
                mode = 'wrap' if k['wrap'] else 'constant'
                a = sheet[sl][..., 3]; prem = sheet[sl][..., :3] * a[..., None]
                ga = np.clip(0.8 * gaussian_filter(a, 4, mode=mode) + 1.2 * gaussian_filter(a, 11, mode=mode), 0, 1)
                gc = np.dstack([gaussian_filter(prem[..., j], 6, mode=mode) for j in range(3)]) / np.maximum(gaussian_filter(a, 6, mode=mode), 1e-3)[..., None]
                gsheet[sl] = np.dstack([np.clip(gc, 0, 1), ga])
        Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).save(OUT / f'{style}_{kind}.webp', quality=82, method=4)
        if style in GLOW: Image.fromarray((np.clip(gsheet, 0, 1) * 255).astype(np.uint8)).save(OUT / f'{style}_{kind}_glow.webp', quality=78, method=4)
        meta[style][kind] = {x: k[x] for x in ('n', 'cols', 'w', 'h', 'fps', 'loop')}
    print(style, 'ok')
(OUT / 'styles.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')

if V2:
    done = [s for s in STYLES if s in meta and 'head' in meta[s]]
    W, H = 512 + 20 + 128 + 20 + 6 * 132, 150
    prev = Image.new('RGB', (W, H * len(done)), (26, 28, 36))
    for r, style in enumerate(done):
        row = Image.new('RGBA', (W, H), (26, 28, 36, 255))
        def put(kind, i, x, y, size=None):
            k = KIND[kind]; sh = Image.open(OUT / f'{style}_{kind}.webp').convert('RGBA'); c, rr = i % k['cols'], i // k['cols']
            fr = sh.crop((c * k['w'], rr * k['h'], (c + 1) * k['w'], (rr + 1) * k['h']))
            if style in GLOW:
                g = Image.open(OUT / f'{style}_{kind}_glow.webp').convert('RGBA').crop((c * k['w'], rr * k['h'], (c + 1) * k['w'], (rr + 1) * k['h']))
                if style == 'neon': g = Image.merge('RGBA', (*Image.new('RGB', g.size, (255, 70, 200)).split(), g.split()[3]))
                fr = Image.alpha_composite(g, fr)
            if size: fr = fr.resize(size)
            row.alpha_composite(fr, (x, y))
        put('beam', 0, 0, 11); put('head', 0, 532, 11)
        for j, i in enumerate((2, 6, 9, 13, 17, 21)): put('node', i, 680 + j * 132, 9, (128, 128))
        prev.paste(row.convert('RGB'), (0, r * H))
    prev.save(OUT / 'preview.png'); raise SystemExit
# preview: per style, two beam tiles side by side and a node frame, on a dark board
done = [s for s in STYLES if s in meta]
W, H = 1024 + 192 + 40, 200
prev = Image.new('RGB', (W, H * len(done)), (26, 28, 36))
for r, style in enumerate(done):
    beam = Image.open(OUT / f'{style}_beam.webp').convert('RGBA').crop((0, 0, 512, 128))
    node = Image.open(OUT / f'{style}_node.webp').convert('RGBA'); node = node.crop((192 * 3, 0, 192 * 4, 192))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if style in GLOW:
        gb = Image.open(OUT / f'{style}_beam_glow.webp').convert('RGBA').crop((0, 0, 512, 128))
        if style == 'neon': gb = Image.merge('RGBA', (*Image.new('RGB', gb.size, (255, 70, 200)).split(), gb.split()[3]))
        for x in (10, 522): layer.alpha_composite(gb, (x, 36))
    for x in (10, 522): layer.alpha_composite(beam, (x, 36))
    layer.alpha_composite(node, (1054, 4))
    row = Image.new('RGBA', (W, H), (26, 28, 36, 255)); row.alpha_composite(layer); prev.paste(row.convert('RGB'), (0, r * H))
prev.save(OUT / 'preview.png')
