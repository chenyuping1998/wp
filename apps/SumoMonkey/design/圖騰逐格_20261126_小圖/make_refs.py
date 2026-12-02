#!/usr/bin/env python3
"""Reference images for the royals' twirl order: the shipped l*_*.png with the face's lettering (and the 10's handprint)
painted out, so the generator draws a BLANK face (the game lays the real face back on, squashed to each drawing's face)."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
SRC = '/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey/static/assets/sprites/sumoSymbols/'
ITEMS = {'a': 'l1_a', 'k': 'l2_k', 'q': 'l3_q', 'j': 'l4_j', 't': 'l5_10'}
for key, name in ITEMS.items():
    im = np.asarray(Image.open(SRC + name + '.png').convert('RGBA')).astype(float)
    r, g, b, a = [im[..., i] for i in range(4)]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    solid = a > 200
    # the plaque body = the biggest solid blob once thin rope strands are opened away
    body = ndi.binary_opening(solid, iterations=6)
    lab, n = ndi.label(body); body = lab == (1 + int(np.argmax(ndi.sum(body, lab, range(1, n + 1)))))
    body = ndi.binary_fill_holes(body)
    inner = ndi.binary_erosion(body, iterations=16)
    # the letter = the big near-black blobs that do not span the plaque (the plaque's own outline does)
    dark = (lum < 70) & solid
    lab, n = ndi.label(dark); objs = ndi.find_objects(lab)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    keep = [i + 1 for i, (s, o) in enumerate(zip(sizes, objs)) if s > 2000 and (o[1].stop - o[1].start) < 300 and o[0].start > 150]
    letter = np.isin(lab, keep)
    # its dry-brush edge (lighter ink round the core)
    letter = letter | (ndi.binary_dilation(letter, iterations=12) & (lum < 205))
    yy = np.arange(im.shape[0])[:, None] + np.zeros(im.shape[1])
    salmon = ((r - b > 45) & (r - g > 20) & inner & (yy > 120)) if key == 't' else np.zeros_like(inner)
    mask = ndi.binary_dilation(letter | salmon, iterations=5) & inner
    clean = (inner & ~ndi.binary_dilation(letter | salmon, iterations=14) & (lum > 190)).astype(float)
    out = im.copy()
    for c in range(3):
        num = ndi.gaussian_filter(im[..., c] * clean, 10); den = ndi.gaussian_filter(clean, 10)
        num2 = ndi.gaussian_filter(im[..., c] * clean, 40); den2 = ndi.gaussian_filter(clean, 40)
        fill = np.where(den > 0.1, num / np.maximum(den, 1e-6), num2 / np.maximum(den2, 1e-6))
        out[..., c] = np.where(mask, fill, im[..., c])
    Image.fromarray(out.astype(np.uint8)).save(f'ref-{key}.png')
    print(key, name, 'masked px', int(mask.sum()))
