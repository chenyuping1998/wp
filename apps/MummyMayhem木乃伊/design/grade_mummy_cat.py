"""Seats the mummy cat in the torch-lit tomb (review: "Blend the character better with the background").

    python design/grade_mummy_cat.py            # grades static/assets/spines/mummyCat/*.png in place
    python design/grade_mummy_cat.py --restore  # puts the ungraded originals back (kept in design/source/mummyCat_ungraded/)

Measured before: the cat's edge pixels averaged (160,166,123), greener than its body (190,175,139): a pale halo
from the cut-out, which read as a sticker outline against the dark warm plate (mean 97,72,45). Per image:
  1. the pale halo band is toned down to a warm mid tone (the silhouette itself is not changed)
  2. a soft warm-dark contour runs round the inside of the silhouette (the plate's own line colour)
  3. the side facing the torch (upper right of the screen) gets a warm rim of light, the far side a little shade
  4. light falls from above: slot colours darken the figure toward the floor (head full, legs ~80 %), written
     into the skeleton's setup pose (no animation keys slot colour)
Every region is graded on its own (regions are read from the .atlas), so rims follow each part's own outline.
Run again after the rig is rebuilt/reinstalled (install replaces these PNGs).
"""
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

APP = Path(__file__).resolve().parents[1]
SPINE = APP / 'static/assets/spines/mummyCat'
KEEP = APP / 'design/source/mummyCat_ungraded'
CONTOUR = np.array([74, 46, 28], float)       # the plate's dark line colour
RIM = np.array([255, 178, 96], float)         # torchlight
LIGHT = np.array([0.62, -0.78])               # toward the light, image space (x right, y down): up and right


def grade(img: np.ndarray) -> np.ndarray:
    a = img[..., 3].astype(float) / 255
    rgb = img[..., :3].astype(float)
    solid = a > 0.5
    if not solid.any(): return img
    # 1. calm the halo. The art has a band of pale glow ~8 px wide, fully opaque, round its outline. Cutting it off
    #    by colour also cut real bandage (its seams look like outline), so the silhouette is left exactly as drawn
    #    and the glow is toned instead: in the outer 9 px, pale pixels are pulled down toward a warm mid tone, so the
    #    band reads as torchlight on the edge rather than a white sticker border. The thin fringe below half alpha
    #    is dropped.
    lum = rgb @ np.array([0.3, 0.55, 0.15])
    depth = ndimage.distance_transform_edt(a > 0.5)
    near = np.clip(1 - (depth - 1) / 9.0, 0, 1) * (depth > 0)
    pale = np.clip((lum - 170) / 60, 0, 1)
    t = (0.55 * near * pale)[..., None]
    rgb = rgb * (1 - t) + np.array([196, 142, 88], float) * t
    a2 = np.where(a > 0.5, a, a * np.clip((a - 0.25) / 0.25, 0, 1))
    # distance (px) inside the silhouette
    inside = ndimage.distance_transform_edt(a2 > 0.5)
    # 2. contour: strongest at the edge, gone 3 px in
    k = np.clip(1 - inside / 2.2, 0, 1) * (a2 > 0.02)
    rgb = rgb * (1 - 0.5 * k[..., None]) + CONTOUR * (0.5 * k[..., None])
    # 3. rim: the outward normal of the edge, from the gradient of a blurred alpha
    soft = ndimage.gaussian_filter(a2, 2.0)
    gy, gx = np.gradient(soft)
    n = np.hypot(gx, gy) + 1e-6
    facing = (-gx / n) * LIGHT[0] + (-gy / n) * LIGHT[1]          # outward normal is -gradient
    band = np.clip(1 - np.abs(inside - 2.5) / 3.5, 0, 1)            # a band 1-6 px inside the edge
    lit = np.clip(facing, 0, 1) ** 1.5 * band
    shade = np.clip(-facing, 0, 1) * band
    rgb = rgb + (RIM - rgb) * (0.42 * lit[..., None])
    rgb = rgb * (1 - 0.18 * shade[..., None])
    out = img.copy()
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(a2 * 255, 0, 255).astype(np.uint8)
    return out


def regions(atlas: Path):
    lines = atlas.read_text().splitlines(); out = []
    for i, line in enumerate(lines):
        if line.startswith('bounds:'):
            x, y, w, h = map(int, line[7:].split(',')); out.append((x, y, w, h))
    return out


SLOT_SHADE = {'head': 'ffffffff', 'neck': 'f4efe8ff', 'torso': 'eee5d9ff', 'arm_l': 'ebe1d3ff', 'arm_r': 'ebe1d3ff',
              'flow_chest': 'ebe1d3ff', 'pelvis': 'dfd0bdff', 'flow_waist': 'dfd0bdff', 'tail': 'd5c3acff',
              'flow_tail': 'd5c3acff', 'flow_hip_r': 'd5c3acff', 'leg_l': 'd0bda5ff', 'leg_r': 'd0bda5ff'}


def shade_slots():
    import json
    path = SPINE / 'mummyCat.json'; sk = json.loads(path.read_text(encoding='utf-8'))
    for slot in sk['slots']:
        if slot['name'] in SLOT_SHADE: slot['color'] = SLOT_SHADE[slot['name']]
    path.write_text(json.dumps(sk, separators=(',', ':')), encoding='utf-8')
    print('slot shading', len(SLOT_SHADE))


def main():
    KEEP.mkdir(parents=True, exist_ok=True)
    pngs = sorted(SPINE.glob('*.png'))
    if '--restore' in sys.argv:
        for p in pngs: shutil.copy2(KEEP / p.name, p)
        print('restored', len(pngs)); return  # (slot colours stay; delete them from the json by hand if needed)
    for p in pngs:
        if not (KEEP / p.name).exists(): shutil.copy2(p, KEEP / p.name)
        img = np.array(Image.open(KEEP / p.name).convert('RGBA'))
        if p.name == 'mummyCat.png':
            for x, y, w, h in regions(SPINE / 'mummyCat.atlas'):
                img[y:y + h, x:x + w] = grade(img[y:y + h, x:x + w])
        else:
            img = grade(img)
        Image.fromarray(img).save(p)
        print('graded', p.name)
    shade_slots()


main()
