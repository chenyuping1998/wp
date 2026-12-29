#!/usr/bin/env python3
"""The big-win shower's "coin": a painted volleyball spinning (Tan Lines 12-20).

    /Applications/anaconda3/bin/python3 -I design/build_ball_coin_sheet.py

The sheet the app inherited from Aurum Tower (design/build_wild_alchemy_fx.py) was a flat gold disc with alchemy
signs (a circled dot, a triangle) and a green rim: the wrong game. This writes the same twelve-frame layout
WinCoins.svelte already reads (static/assets/sprites/coin/coin.{png,json}: frames 1.png..12.png, 128 px cells,
4 x 3, untrimmed, animations.coin) from the hand-painted gouache ball of the C batch
(new-games/tan-lines/art/2026-12-17-batch1/keyed_C/hud-ball-a.png, the yellow / navy match ball, 1063 px).

A ball does not flip edge-on like a coin: it turns. Frame k is the ball rotated k x 30 deg about the view axis, with
the painted light kept where it is (top left) by rotating only the ball and laying a fixed soft highlight and a
fixed shade back over it, so the shower reads as balls spinning in one light, not as a picture turning.
Resampling is done premultiplied (RGBa) so the edge carries no dark fringe.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

APP = Path(__file__).resolve().parents[1]
SRC = Path('/Users/stone/stake-engine/new-games/tan-lines/art/2026-12-17-batch1/keyed_C/hud-ball-a.png')
OUT = APP / 'static/assets/sprites/coin'
CELL = 128
BALL = 118          # ball diameter in the cell
N = 12
COLS = 4


def disc_mask(size: int, d: float, soft: float = 1.2) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) + 0.5
    r = np.hypot(xx - size / 2, yy - size / 2)
    return np.clip((d / 2 - r) / soft + 0.5, 0, 1)


def main() -> None:
    src = Image.open(SRC).convert('RGBA')
    src = src.crop(src.getbbox())
    side = max(src.size)
    sq = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    sq.paste(src, ((side - src.width) // 2, (side - src.height) // 2))
    big = 512
    base = sq.convert('RGBa').resize((big, big), Image.LANCZOS).convert('RGBA')
    # the painted specular patch (up-left) would turn with the ball: paint it out from the ball's own colour around
    # it (cv2 Telea inpaint on the bright, unsaturated pixels grown a little), before turning it
    import cv2
    arr = np.asarray(base)
    f = arr.astype(np.float32) / 255
    mx, mn = f[..., :3].max(-1), f[..., :3].min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    luma = 0.3 * f[..., 0] + 0.59 * f[..., 1] + 0.11 * f[..., 2]
    spec = (((mx > 0.80) & (sat < 0.45)) | (luma > 0.80)) & (f[..., 3] > 0.9)
    spec = cv2.dilate(spec.astype(np.uint8) * 255, np.ones((9, 9), np.uint8))
    # the transparent surround carries black RGB: give it the edge colour first so nothing dark bleeds in
    outside = (arr[..., 3] < 250).astype(np.uint8) * 255
    rgb = cv2.inpaint(np.ascontiguousarray(arr[..., :3]), outside, 6, cv2.INPAINT_TELEA)
    rgb[outside == 0] = arr[..., :3][outside == 0]
    rgb = cv2.inpaint(rgb, spec & ~outside, 18, cv2.INPAINT_TELEA)
    base = Image.fromarray(np.dstack([rgb, arr[..., 3]])).convert('RGBa')

    # the fixed light: a soft warm highlight up-left and a shade down-right, over the turning ball
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32) / big
    hi = np.exp(-(((xx - 0.33) ** 2 + (yy - 0.30) ** 2) / 0.018))[..., None]
    lo = np.clip((xx + yy - 1.05) / 0.8, 0, 1)[..., None]
    inside = disc_mask(big, big * 0.985, 2.0)[..., None]

    sheet = Image.new('RGBA', (CELL * COLS, CELL * ((N + COLS - 1) // COLS)), (0, 0, 0, 0))
    frames = {}
    for k in range(N):
        turned = base.rotate(-30 * k, resample=Image.BICUBIC).convert('RGBA')
        a = np.asarray(turned).astype(np.float32) / 255
        rgb, alpha = a[..., :3], a[..., 3:]
        rgb = rgb * (1 - 0.32 * lo * inside) + 0.30 * hi * inside * np.array([1.0, 0.97, 0.88])
        # the rotation corners carry nothing; keep the ball round and its edge clean
        alpha = np.minimum(alpha, disc_mask(big, big * 0.995, 2.0)[..., None])
        out = Image.fromarray((np.clip(np.concatenate([rgb, alpha], -1), 0, 1) * 255 + 0.5).astype(np.uint8))
        small = out.convert('RGBa').resize((BALL, BALL), Image.LANCZOS).convert('RGBA')
        cx, cy = (k % COLS) * CELL, (k // COLS) * CELL
        sheet.paste(small, (cx + (CELL - BALL) // 2, cy + (CELL - BALL) // 2))
        name = f'{k + 1}.png'
        frames[name] = {'frame': {'x': cx, 'y': cy, 'w': CELL, 'h': CELL}, 'rotated': False, 'trimmed': False,
                        'spriteSourceSize': {'x': 0, 'y': 0, 'w': CELL, 'h': CELL}, 'sourceSize': {'w': CELL, 'h': CELL}}
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / 'coin.png', optimize=True)
    meta = {'app': 'design/build_ball_coin_sheet.py', 'version': '2.0', 'image': 'coin.png', 'format': 'RGBA8888',
            'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}
    json.dump({'frames': frames, 'animations': {'coin': list(frames)}, 'meta': meta}, open(OUT / 'coin.json', 'w'), indent=1)
    print('coin sheet', sheet.size, (OUT / 'coin.png').stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
