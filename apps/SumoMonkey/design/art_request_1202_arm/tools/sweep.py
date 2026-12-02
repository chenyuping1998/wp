"""Render the punch (game-like mixing) frame by frame with the installed rig; sheet per cast.
usage: python3 tools/sweep.py <cast> <json> <out.jpg> [from to]"""
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from fast import load_layers, render
from PIL import Image, ImageDraw
APP = '/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey'
cast, js, out = sys.argv[1:4]
D = json.load(open(js)); fr = D['frames']
a = int(sys.argv[4]) if len(sys.argv) > 4 else 0; b = int(sys.argv[5]) if len(sys.argv) > 5 else len(fr)
L = load_layers(f'{APP}/design/sumo_cast/{cast}/layers')
for n in ('arm_front_upper_ext', 'arm_front_lower_ext'):
    L.update(load_layers(f'{APP}/design/sumo_cast/{cast}/layers_ext', (n,)))
win = (-300, -1380, 1000, -560) if cast == 'mg' else (-300, -1380, 1000, -540)
tiles = []
for i in range(a, b):
    f = fr[i]; names = [p['name'] for p in f['parts']]
    bend = abs(f['bones']['foreArmF'][2] - f['bones']['upperArmF'][2]); bend = min(bend, 360 - bend)
    im = render(f, L, win, S=0.42).transpose(Image.FLIP_LEFT_RIGHT)
    d = ImageDraw.Draw(im); d.text((4, 4), f"{i} {f['label']} t{f['t']:.3f} bend {bend:.0f} {'EXT' if 'arm_front_upper_ext' in names else ''}", fill=(200, 0, 0))
    tiles.append(im)
cols = 6; w, h = tiles[0].size; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (w + 3), rows * (h + 3)), 'white')
for k, t in enumerate(tiles): sheet.paste(t, ((k % cols) * (w + 3), (k // cols) * (h + 3)))
sheet.save(out, quality=88); print(out, sheet.size, len(tiles))
