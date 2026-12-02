"""render every frame of a dump (clip mode) on the silhouette_diff paper (236,226,204), whole figure, S=0.5.
usage: python3 tools/silrender.py <cast> <dump.json> <outdir> <prefix> [every]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from fast import load_layers, render
cast, js, out, prefix = sys.argv[1:5]; every = int(sys.argv[5]) if len(sys.argv) > 5 else 1
APP = '/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey'
L = load_layers(f'{APP}/design/sumo_cast/{cast}/layers'); L.update(load_layers(f'{APP}/design/sumo_cast/{cast}/layers_ext'))
os.makedirs(out, exist_ok=True)
D = json.load(open(js))
for i, f in enumerate(D['frames']):
    if i % every: continue
    render(f, L, (-560, -1500, 1000, 120), S=0.5, bg=(236, 226, 204)).save(f'{out}/f{prefix}_{i:03d}.png')
print(out, prefix, len(D['frames']))
