"""Contact sheet of the v2 winning circuit from dump_win_circuit_v2.mjs (the game's own draw calls on a real book).

node design/dump_win_circuit_v2.mjs && python design/render_win_circuit_v2.py
 -> design/source/volt_delivery/winning_circuit_v2_contact.png
"""
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
D = Path(__file__).resolve().parent; APP = D.parent; OUT = D / 'source/volt_delivery'
data = json.loads((D / '.win_circuit_v2.json').read_text())
SS = 2  # supersample so thin arcs survive


def paint(image, c):
    alpha = round(max(0, min(1, c.get('alpha', 1))) * 255)
    if alpha == 0: return
    color = c.get('color', 0xffffff); rgba = ((color >> 16) & 255, (color >> 8) & 255, color & 255, alpha)
    width = max(1, round(c.get('width', 1) * SS)); kind = c['kind']; pad = width / 2 + 2
    if kind == 'poly':
        pts = [(x * SS, y * SS) for x, y in zip(c['points'][::2], c['points'][1::2])]; xs, ys = zip(*pts); bounds = (min(xs), min(ys), max(xs), max(ys))
    elif kind == 'circle': bounds = tuple(v * SS for v in (c['x'] - c['r'], c['y'] - c['r'], c['x'] + c['r'], c['y'] + c['r']))
    else: bounds = tuple(v * SS for v in (c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']))
    x0 = max(0, math.floor(bounds[0] - pad)); y0 = max(0, math.floor(bounds[1] - pad)); x1 = min(image.width, math.ceil(bounds[2] + pad)); y1 = min(image.height, math.ceil(bounds[3] + pad))
    if x1 <= x0 or y1 <= y0: return
    layer = Image.new('RGBA', (x1 - x0, y1 - y0)); pen = ImageDraw.Draw(layer); box = (bounds[0] - x0, bounds[1] - y0, bounds[2] - x0, bounds[3] - y0)
    fill = rgba if c['paint'] == 'fill' else None; outline = rgba if c['paint'] == 'stroke' else None
    if kind == 'poly':
        points = [(x - x0, y - y0) for x, y in pts]
        if c['paint'] == 'fill': pen.polygon(points, fill=rgba)
        else: pen.line(points + ([points[0]] if c.get('closed') else []), fill=rgba, width=width, joint='curve')
    elif kind == 'circle': pen.ellipse(box, fill=fill, outline=outline, width=width)
    elif kind == 'roundRect': pen.rounded_rectangle(box, radius=c['r'] * SS, fill=fill, outline=outline, width=width)
    else: pen.rectangle(box, fill=fill, outline=outline, width=width)
    image.alpha_composite(layer, (x0, y0))


cell, left, top = data['cell'], data['left'], data['top']
W, H = cell * 5 + left * 2, cell * 5 + top * 2
folder = APP / 'static/assets/sprites/voltSymbols'
tiles = {}
for reel, column in enumerate(data['fixture']['board']):
    for row, raw in enumerate(column[1:6], 1):
        name = raw['name'].lower()
        tile = Image.open(folder / f'{name}_plate.webp').convert('RGBA'); tile.alpha_composite(Image.open(folder / f'{name}_subject.webp').convert('RGBA'))
        tiles[(reel, row)] = tile.resize((cell * SS, cell * SS), Image.Resampling.LANCZOS)
cells = []
for f in data['frames']:
    lit = {tuple(map(int, key.split(','))) for key in f['lit']}
    im = Image.new('RGBA', (W * SS, H * SS), '#0d1820')
    for (reel, row), tile in tiles.items():
        if (reel, row) not in lit: im.alpha_composite(ImageEnhance.Brightness(tile).enhance(.45 if lit else 1), ((left + reel * cell) * SS, (top + (row - 1) * cell) * SS))
    for c in f['under']: paint(im, c)                       # halo: over the dimmed tiles, under the winners
    for (reel, row), tile in tiles.items():
        if (reel, row) in lit: im.alpha_composite(tile, ((left + reel * cell) * SS, (top + (row - 1) * cell) * SS))
    for c in f['over']: paint(im, c)
    pen = ImageDraw.Draw(im)
    for a in f['amounts']:
        if a['alpha'] <= 0: continue
        face = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', max(8, round(a['fontSize'] * SS)))
        pen.text((a['x'] * SS, a['y'] * SS), a['text'], anchor='mm', font=face, fill='#eafff9')
    pen.text((12, 8), f"{f['t']} ms", font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 30), fill='#ffd978')
    cells.append(im.resize((W, H), Image.Resampling.LANCZOS).convert('RGB'))
cols = 4
sheet = Image.new('RGB', (W * cols, H * ((len(cells) + cols - 1) // cols)), '#0d1820')
for i, im in enumerate(cells): sheet.paste(im, ((i % cols) * W, (i // cols) * H))
sheet.save(OUT / 'winning_circuit_v2_contact.png')
(D / '.win_circuit_v2.json').unlink()
print('rendered', OUT / 'winning_circuit_v2_contact.png', sheet.size)
