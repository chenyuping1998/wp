"""Crop the backdrop's object layers to their content and remap their UVs (2026-12-19).

Engine review 2026-12-18: the game "repeatedly crashed during Free Spins" on an
iPhone 12 (iOS kills a tab that outgrows its memory). The Blender exports in
static/assets/artBriefMotion/<scene>/images are 1024x1024 / 1024x1280 canvases
whose content is often a fraction of that (the oil lamp flame is 72x71), and a
texture costs w x h x 4 bytes however much of it is empty.

Each layer is cut to its alpha bounding box (+PAD) and scene.json's UVs are
rewritten into the new frame, so the meshes
draw exactly as before. Idempotent: a layer already tight is left alone.
Re-run after any Blender re-export (it brings back the full canvases):

    python design/crop_scene_layers.py
"""
import json

import os
import sys

from PIL import Image

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(APP, 'static', 'assets', 'artBriefMotion')
PAD = 4
# used at their full size elsewhere (fjShield sprites, the intro card)
SKIP = {'images/wall_shield_1.png', 'images/wall_shield_2.png', 'images/wall_shield_3.png'}

saved = 0
for scene in ('mg', 'fg'):
    sp = os.path.join(ROOT, scene, 'scene.json')
    meta = json.load(open(sp, encoding='utf-8'))
    users = {}
    for m in meta['meshes']:
        users.setdefault(m['image'], []).append(m)
    changed = False
    for image, meshes in users.items():
        if image in SKIP or not image.endswith('.png') or any(m.get('repeat') or m.get('mask') for m in meshes):
            continue
        path = os.path.join(ROOT, scene, image)
        im = Image.open(path).convert('RGBA')
        W, H = im.size
        box = im.getchannel('A').getbbox()
        if box is None:
            continue
        x0, y0, x1, y1 = box
        # The meshes are full-canvas quads (UV 0..1), and stay so: the remap below is affine, so every
        # point inside the crop samples the same pixel as before, and every point outside it lands past
        # the new edge, where clamp-to-edge returns the PAD ring -- fully transparent, like the canvas
        # it replaced (alpha getbbox leaves only alpha-0 pixels outside the box).
        x0, y0 = max(0, x0 - PAD), max(0, y0 - PAD)
        x1, y1 = min(W, x1 + PAD), min(H, y1 + PAD)
        w, h = x1 - x0, y1 - y0
        if w * h > 0.9 * W * H:
            continue
        im.crop((x0, y0, x1, y1)).save(path, optimize=True)
        for m in meshes:
            m['uv'] = [((u * W - x0) / w) if i % 2 == 0 else ((u * H - y0) / h) for i, u in enumerate(m['uv'])]
        saved += (W * H - w * h) * 4
        changed = True
        print(f'{scene}/{image}: {W}x{H} -> {w}x{h}')
    if changed:
        with open(sp, 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
print(f'decoded memory saved: {saved / 2**20:.1f} MB')
sys.exit(0)
