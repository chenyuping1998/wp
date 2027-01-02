"""Make the static symbol art the rest pose of its win rig (2026-12-12, user: a winning symbol must not look like it
turns into another picture).

    node design/dump_rig_rest.mjs && python design/bake_static_from_rigs.py

The win rigs (static/assets/spines/fangWins, design/build_fang_spine_wins.mjs) are built from separately painted
parts; the reel art in fangPolished/<sym>.png was a different painting of the same symbol (the garlic's face, the
coffin's light and shadow, a 5 px offset), so the win started by swapping one picture for another. This renders each
rig's setup pose (rig_rest.json from dump_rig_rest.mjs) at 2x and writes it, downsampled, over the static PNG, so the
card on the reels IS the first frame of its win. The originals are kept in design/source/static_before_rig_bake/.
Low symbols already match (letters on plates, < 3/255 mean difference) and are left alone.
"""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DUMP = Path('D:/stake-tmp/rig_rest.json')
STATIC = ROOT / 'static/assets/sprites/fangPolished'
BACKUP = ROOT / 'design/source/static_before_rig_bake'
SYMS = ['h1', 'h2', 'h3', 'h4', 'w', 's']
K = 2  # supersample


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def render(r, pages):
    W, H = int(r['w'] * K), int(r['h'] * K)
    canvas = np.zeros((H, W, 4), np.float32)
    for t in r['tris']:
        key = (r['dir'], t['page'])
        if key not in pages:
            pages[key] = np.asarray(Image.open(ROOT / r['dir'] / t['page']).convert('RGBA')).astype(np.float32) / 255
        tex = pages[key]
        th, tw = tex.shape[:2]
        v = np.array(t['v']).reshape(-1, 2)
        uv = np.array(t['uv']).reshape(-1, 2)
        px = np.stack([(v[:, 0] - r['x']) * K, ((r['y'] + r['h']) - v[:, 1]) * K], 1)
        tp = np.stack([uv[:, 0] * tw, uv[:, 1] * th], 1)
        layer = np.zeros((H, W, 4), np.float32)
        cover = np.zeros((H, W), np.uint8)
        idx = t['idx']
        for i in range(0, len(idx), 3):
            a, b, c = idx[i:i + 3]
            src = np.float32([tp[a], tp[b], tp[c]])
            dst = np.float32([px[a], px[b], px[c]])
            if abs(cross(dst[1] - dst[0], dst[2] - dst[0])) < 1e-3:
                continue
            M = cv2.getAffineTransform(src, dst)
            warped = cv2.warpAffine(tex, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            mask = np.zeros((H, W), np.uint8)
            pts = np.int32(np.round(dst * 16))
            cv2.fillConvexPoly(mask, pts, 1, shift=4)
            # close the hairline cracks between neighbouring triangles of one mesh
            cv2.polylines(mask, [pts], True, 1, thickness=1, shift=4)
            new = (mask > 0) & (cover == 0)
            layer[new] = warped[new]
            cover |= mask
        a_ = layer[..., 3:4] * t['alpha']
        col = layer[..., :3] * np.array(t['color'], np.float32)
        if t['blend'] == 1:
            canvas[..., :3] += col * a_
        else:
            canvas[..., :3] = col * a_ + canvas[..., :3] * (1 - a_)
            canvas[..., 3:4] = a_ + canvas[..., 3:4] * (1 - a_)
    # straight alpha back out of the premultiplied sum
    a = np.clip(canvas[..., 3:4], 0, 1)
    rgb = np.where(a > 1e-4, canvas[..., :3] / np.maximum(a, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 1), a], 2)


def main():
    rigs = json.loads(DUMP.read_text(encoding='utf-8'))
    BACKUP.mkdir(parents=True, exist_ok=True)
    pages = {}
    for sym in SYMS:
        out = STATIC / f'{sym}.png'
        keep = BACKUP / f'{sym}.png'
        if not keep.exists():
            shutil.copyfile(out, keep)
        size = Image.open(keep).size
        img = render(rigs[sym], pages)
        pil = Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA')
        # downsample premultiplied so the edges do not darken
        pm = np.asarray(pil).astype(np.float32) / 255
        pm[..., :3] *= pm[..., 3:4]
        small = cv2.resize(pm, size, interpolation=cv2.INTER_AREA)
        a = small[..., 3:4]
        small[..., :3] = np.where(a > 1e-4, small[..., :3] / np.maximum(a, 1e-4), 0)
        Image.fromarray((np.clip(small, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(out)
        print(sym, '->', out.name, size)


if __name__ == '__main__':
    main()
