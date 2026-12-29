#!/usr/bin/env python3
"""Render rig frames (from tools/frames.mjs) with the real layer art: bilinear sampling of PREMULTIPLIED colour
(like the game's WebGL runtime), composited in draw order. Tunnel Teller cast 2026-11-28.
Library: render_frame(images_dir, slots, scale, box=None, bg=None) -> PIL RGBA/RGB.
CLI sheet: python3 render.py sheet <images_dir> <frames.json> <out_dir> [--scale 0.4] [--step 3]
   one row per clip: frames every --step samples (25 fps x 3 = 0.12 s), cream-paper row over dark row.
"""
import sys, json, argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PAPER = (242, 230, 200)
DARK = (24, 22, 30)
try:
    FONT = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 20)
except OSError:
    FONT = ImageFont.load_default()
_cache = {}


def _img(images, name):
    k = (str(images), name)
    if k not in _cache:
        im = Image.open(Path(images) / f'{name}.png').convert('RGBA')
        _cache[k] = im.convert('RGBa')          # premultiplied
    return _cache[k]


def render_frame(images, slots, scale=1.0, box=(0, 0, 1024, 1536), bg=None):
    x0, y0, x1, y1 = box
    Wo, Ho = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    acc = np.zeros((Ho, Wo, 4), np.float32)
    for name, c in slots:
        im = _img(images, name)
        w, h = im.size
        UL = np.array(c[0:2]); UR = np.array(c[2:4]); BL = np.array(c[4:6])
        M = np.stack([(UR - UL) / w, (BL - UL) / h], 1) * scale
        t = (UL - np.array([x0, y0])) * scale
        Mi = np.linalg.inv(M)
        off = -Mi @ t
        L = im.transform((Wo, Ho), Image.AFFINE, (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), resample=Image.BILINEAR)
        L = np.asarray(L, np.float32) / 255
        a = L[..., 3:4]
        acc = L + acc * (1 - a)              # premultiplied over
    if bg is not None:
        b = np.array(bg, np.float32) / 255
        rgb = acc[..., :3] + b * (1 - acc[..., 3:4])
        return Image.fromarray((np.clip(rgb, 0, 1) * 255).round().astype(np.uint8), 'RGB')
    a = acc[..., 3:4]
    rgb = np.where(a > 1e-6, acc[..., :3] / np.maximum(a, 1e-6), 0)
    out = np.concatenate([rgb, a], -1)
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8), 'RGBA')


def sheet(images, frames, out_dir, scale=0.4, step=3, box=(80, 0, 960, 1500), label=''):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    fr = json.loads(Path(frames).read_text())
    rows = []
    for clip, lst in fr['clips'].items():
        ks = list(range(0, len(lst), step))
        if ks[-1] != len(lst) - 1:
            ks.append(len(lst) - 1)
        tiles = []
        for k in ks:
            col = [render_frame(images, lst[k]['slots'], scale, box, bg) for bg in (PAPER, DARK)]
            t = Image.new('RGB', (col[0].width, col[0].height * 2))
            t.paste(col[0], (0, 0)); t.paste(col[1], (0, col[0].height))
            names = [n for n, _ in lst[k]['slots']]
            tag = ' '.join(n.replace('hand_', 'h').replace('arm_', 'a').replace('head_', '') for n in names
                           if n in ('hand_l_point', 'hand_l_open', 'hand_r_pinch', 'hand_r_open', 'hand_r_hatheld', 'arm_r_lower_up', 'arm_l_lower_open', 'head_blink', 'head_grin', 'head_annoyed'))
            d = ImageDraw.Draw(t)
            d.text((6, 4), f'{clip} {lst[k]["t"]:.2f}s', fill=(200, 60, 0), font=FONT)
            if tag:
                d.text((6, 28), tag, fill=(0, 90, 200), font=FONT)
            tiles.append(t)
        sh = Image.new('RGB', (sum(t.width for t in tiles), tiles[0].height), (70, 70, 70))
        x = 0
        for t in tiles:
            sh.paste(t, (x, 0)); x += t.width
        sh.save(out_dir / f'{clip}.jpg', quality=88)
        print(out_dir / f'{clip}.jpg', len(ks))
        rows.append(sh)
    return rows


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd'); ap.add_argument('images'); ap.add_argument('frames'); ap.add_argument('out')
    ap.add_argument('--scale', type=float, default=0.4); ap.add_argument('--step', type=int, default=3)
    ap.add_argument('--box', default='-260,-330,1100,1500')
    a = ap.parse_args()
    if a.cmd == 'sheet':
        sheet(a.images, a.frames, a.out, a.scale, a.step, tuple(int(v) for v in a.box.split(',')))
