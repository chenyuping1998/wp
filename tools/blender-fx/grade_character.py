"""Seat a reel-side Spine character in its painted scene (the review note "Blend the character better with the
background"). Shared by every game; each game keeps its numbers in a JSON next to its design files.

    python tools/blender-fx/grade_character.py <config.json>            # grade in place (originals kept once)
    python tools/blender-fx/grade_character.py <config.json> --restore  # put the ungraded PNGs back

config (paths relative to the config file):
  spine_dir   the skeleton folder (its .atlas and PNGs)      keep_dir   where the ungraded PNGs are kept
  atlas       the packed atlas file name (regions graded one by one); every other PNG is graded whole
  light       [x, y] toward the scene's main light, image space (y down), e.g. [-0.6, -0.8] = upper left
  rim         [r, g, b] colour of that light on the edge       rim_strength  0..1 (0.35-0.45 reads as light)
  shade       0..1 how much the far side darkens               contour       [r, g, b] the plate's line colour
  halo        true when the art carries an opaque pale glow band round its outline (Mummy did): the band is
              toned toward `halo_tone` instead of cut (cutting by colour also cut real paint)
  slots       {slot: "rrggbbaa"} setup-pose slot colours: light from above, darker toward the floor
Measure first: the edge ring should not be brighter than the body unless `halo` is set; compare the figure's
mean colour with the plate's and set the in-game grade (each game's CharacterFx) from that.
Re-run after the rig is rebuilt or reinstalled (install replaces the PNGs and the slot colours).
"""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage


def grade(img, cfg):
    a = img[..., 3].astype(float) / 255
    rgb = img[..., :3].astype(float)
    if not (a > 0.5).any(): return img
    depth = ndimage.distance_transform_edt(a > 0.5)
    if cfg.get('halo'):
        lum = rgb @ np.array([0.3, 0.55, 0.15])
        near = np.clip(1 - (depth - 1) / 9.0, 0, 1) * (depth > 0)
        t = (0.55 * near * np.clip((lum - 170) / 60, 0, 1))[..., None]
        rgb = rgb * (1 - t) + np.array(cfg.get('halo_tone', [196, 142, 88]), float) * t
    a2 = np.where(a > 0.5, a, a * np.clip((a - 0.25) / 0.25, 0, 1))
    inside = ndimage.distance_transform_edt(a2 > 0.5)
    k = (np.clip(1 - inside / 2.2, 0, 1) * (a2 > 0.02))[..., None]
    rgb = rgb * (1 - 0.5 * k) + np.array(cfg['contour'], float) * (0.5 * k)
    soft = ndimage.gaussian_filter(a2, 2.0)
    gy, gx = np.gradient(soft); n = np.hypot(gx, gy) + 1e-6
    lx, ly = cfg['light']; ln = (lx * lx + ly * ly) ** 0.5
    facing = (-gx / n) * (lx / ln) + (-gy / n) * (ly / ln)
    band = np.clip(1 - np.abs(inside - 2.5) / 3.5, 0, 1)
    lit = (np.clip(facing, 0, 1) ** 1.5 * band)[..., None]; shade = (np.clip(-facing, 0, 1) * band)[..., None]
    rgb = rgb + (np.array(cfg['rim'], float) - rgb) * (cfg.get('rim_strength', 0.4) * lit)
    rgb = rgb * (1 - cfg.get('shade', 0.18) * shade)
    out = img.copy(); out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8); out[..., 3] = np.clip(a2 * 255, 0, 255).astype(np.uint8)
    return out


def main():
    cfg_path = Path(sys.argv[1]).resolve(); cfg = json.loads(cfg_path.read_text(encoding='utf-8')); base = cfg_path.parent
    spine, keep = (base / cfg['spine_dir']).resolve(), (base / cfg['keep_dir']).resolve()
    keep.mkdir(parents=True, exist_ok=True)
    pngs = sorted(spine.glob('*.png'))
    if '--restore' in sys.argv:
        for p in pngs:
            if (keep / p.name).exists(): shutil.copy2(keep / p.name, p)
        print('restored', len(pngs)); return
    regions = []
    for line in (spine / cfg['atlas']).read_text().splitlines():
        if line.startswith('bounds:'): regions.append(tuple(map(int, line[7:].split(','))))
    page = cfg['atlas'].replace('.atlas', '.png')
    for p in pngs:
        if not (keep / p.name).exists(): shutil.copy2(p, keep / p.name)
        img = np.array(Image.open(keep / p.name).convert('RGBA'))
        if p.name == page:
            for x, y, w, h in regions: img[y:y + h, x:x + w] = grade(img[y:y + h, x:x + w], cfg)
        else: img = grade(img, cfg)
        Image.fromarray(img).save(p); print('graded', p.name)
    if cfg.get('slots'):
        sk_path = spine / cfg['atlas'].replace('.atlas', '.json'); sk = json.loads(sk_path.read_text(encoding='utf-8'))
        for slot in sk['slots']:
            if slot['name'] in cfg['slots']: slot['color'] = cfg['slots'][slot['name']]
        sk_path.write_text(json.dumps(sk, separators=(',', ':')), encoding='utf-8'); print('slot shading', len(cfg['slots']))


main()
