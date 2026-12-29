#!/usr/bin/env python3
"""把 limb_pose_dump.mjs 的逐格資料算成圖（2026-12-15，角色驗收一條龍 cast_gate.py 用；也可單獨叫）。

    cast_frames.py <dump.json> (--atlas <atlas.json> --texture <atlas.png> [--prefix P] | --images <dir>)
                   --out <dir> [--every 0|0.12] [--scale 1] [--box-from a.dump.json,b.dump.json] [--skip a,b]
                   [--bg 236,226,204] [--pad 24]

兩種用法：
  --every 0     每一格（dump 的 fps，預設 60）→ f_<clip>_<i:04d>.png，給 silhouette_diff.py 比上一發布版。
                新舊兩版要用同一個 --box-from（兩個 dump 都列）和同一個 --scale，才是同一張畫布。
  --every 0.12  每 0.12 秒一張 → <clip>_<k:02d>_<t>s.png，B8「每 0.12 秒渲染全部動作排成表逐張看」；
                用 contact_sheet.py 拼原尺寸總覽。

畫法和 check_limb_pose.py 的 render() 一樣（區域貼圖、四角仿射、預乘 alpha 疊、槽的 alpha），只是每個貼圖只算
自己的外框範圍（快很多）。只有 region 貼圖：mesh 在 dump 裡就沒有，圖上也不會有——dump 的 skipped 有東西時
印出來，呼叫端要把那隻當「沒涵蓋」，不能當過。

頂端多留 48 px 空白：silhouette_diff.py 會把左上 40×300 當標籤遮掉不比，人不能畫在那裡。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LABEL_BAND = 48  # silhouette_diff.py masks a[:40, :300] as the frame label


class Tex:
    def __init__(self, atlas: str | None, texture: str | None, prefix: str, images: str | None):
        self.frames = None
        self.images = Path(images) if images else None
        self.prefix = prefix or ''
        self.cache: dict[str, np.ndarray] = {}
        if atlas:
            at = json.loads(Path(atlas).read_text())
            self.frames = at.get('frames', at)
            self.page = np.array(Image.open(texture).convert('RGBA'))

    def get(self, name: str) -> np.ndarray:
        if name in self.cache:
            return self.cache[name]
        img = None
        if self.frames is not None:
            f = self.frames.get(self.prefix + name)
            if f:
                if f.get('rotated') or f.get('trimmed'):
                    raise SystemExit(f'{name}: rotated/trimmed atlas frames are not supported')
                r = f['frame']
                img = self.page[r['y']:r['y'] + r['h'], r['x']:r['x'] + r['w']]
        if img is None and self.images:
            p = self.images / f'{name}.png'
            if p.exists():
                img = np.array(Image.open(p).convert('RGBA'))
        if img is None:
            raise SystemExit(f'no texture for attachment {name}')
        pm = img.astype(np.float32) / 255
        pm[..., :3] *= pm[..., 3:4]
        self.cache[name] = pm
        return pm


def box_of(dumps: list[dict], skip: set[str]) -> tuple[int, int, int, int]:
    """union of every drawn corner over every clip of every dump; y flipped (down = +)."""
    xs, ys = [], []
    for d in dumps:
        for clip, frames in d['clips'].items():
            if clip in skip:
                continue
            for fr in frames:
                for s in fr['slots']:
                    xs += s[3][0::2]
                    ys += [-y for y in s[3][1::2]]
    return math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys))


def render(frame: dict, tex: Tex, box, scale: float, pad: int, bg) -> Image.Image:
    import cv2
    x0, y0, x1, y1 = box
    W = int((x1 - x0) * scale) + 2 * pad
    H = int((y1 - y0) * scale) + 2 * pad + LABEL_BAND
    top = pad + LABEL_BAND
    canvas = np.zeros((H, W, 4), np.float32)
    for _slot, _name, path, c, a in frame['slots']:
        pm = tex.get(path)
        h, w = pm.shape[:2]
        P = [((c[2 * i] - x0) * scale + pad, (-c[2 * i + 1] - y0) * scale + top) for i in range(4)]  # BL, UL, UR, BR
        px = [p[0] for p in P]
        py = [p[1] for p in P]
        bx0, by0 = max(0, math.floor(min(px)) - 2), max(0, math.floor(min(py)) - 2)
        bx1, by1 = min(W, math.ceil(max(px)) + 2), min(H, math.ceil(max(py)) + 2)
        if bx1 <= bx0 or by1 <= by0:
            continue
        dst = np.float32([[P[1][0] - bx0, P[1][1] - by0], [P[2][0] - bx0, P[2][1] - by0], [P[0][0] - bx0, P[0][1] - by0]])
        M = cv2.getAffineTransform(np.float32([[0, 0], [w, 0], [0, h]]), dst)
        wa = cv2.warpAffine(pm, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR, borderValue=0) * a
        sub = canvas[by0:by1, bx0:bx1]
        canvas[by0:by1, bx0:bx1] = wa + sub * (1 - wa[..., 3:4])
    out = np.empty((H, W, 3), np.float32)
    out[:] = np.array(bg, np.float32) / 255
    out = canvas[..., :3] + out * (1 - canvas[..., 3:4])
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dump')
    ap.add_argument('--atlas')
    ap.add_argument('--texture')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--images')
    ap.add_argument('--out', required=True)
    ap.add_argument('--every', type=float, default=0.0, help='0 = every dump frame (f_<clip>_<i>.png); 0.12 = the B8 sheet')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--box-from', default='', help='comma list of dumps whose union is the canvas (old and new: the same list)')
    ap.add_argument('--skip', default='', help='clips the game never plays (comma list)')
    ap.add_argument('--bg', default='236,226,204', help='silhouette_diff.py compares against 236,226,204')
    ap.add_argument('--pad', type=int, default=24)
    a = ap.parse_args()
    if not a.atlas and not a.images:
        sys.exit('pass --atlas/--texture or --images')
    dump = json.loads(Path(a.dump).read_text())
    skip = {c for c in a.skip.split(',') if c}
    boxes = [json.loads(Path(p).read_text()) for p in a.box_from.split(',') if p] if a.box_from else [dump]
    box = box_of(boxes, skip)
    bg = tuple(int(v) for v in a.bg.split(','))
    tex = Tex(a.atlas, a.texture, a.prefix, a.images)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fps = dump['fps']
    n = 0
    for clip, frames in dump['clips'].items():
        if clip in skip:
            continue
        if a.every <= 0:
            picks = [(i, f'f_{clip}_{i:04d}.png') for i in range(len(frames))]
        else:
            picks, k = [], 0
            while True:
                i = round(k * a.every * fps)
                if i >= len(frames):
                    break
                picks.append((i, f'{clip}_{k:02d}_{k * a.every:.2f}s.png'))
                k += 1
            if picks[-1][0] != len(frames) - 1:  # the clip's last frame (its hold / hand-off pose) too
                picks.append((len(frames) - 1, f'{clip}_{k:02d}_{frames[-1]["t"]:.2f}s.png'))
        for i, name in picks:
            render(frames[i], tex, box, a.scale, a.pad, bg).save(out / name, compress_level=1)
            n += 1
    skipped = dump.get('skipped') or []
    print(f'{Path(a.dump).name}: {n} frames -> {out} (box {box}, scale {a.scale}, every {a.every or "frame"})'
          + (f'; NOT DRAWN (not region): {len(skipped)} {skipped[:4]}' if skipped else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
