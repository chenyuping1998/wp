#!/usr/bin/env python3
"""Shows the drawn acts without the game: the pieces as flowWarp.ts lays them (lay.mjs), filled from the drawings. For cutting; what counts is the game.

    look.py <symbol> <out.png> [--at 1,1.5,2 | --step .125 [--from 1 --to 8]] [--zoom 1] [--cols 8] [--wire] [--size 160] [--flat]
"""
import argparse
import json
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cutlib import APP, SIZE, drawing

BACK = (241, 229, 205)


def picture(symbol, tex):
    """premultiplied, on the canvas its uv are told in"""
    if tex:
        im = np.asarray(Image.open(APP / f"static/assets/sprites/lake/acts/{symbol}_f{tex}.webp").convert("RGBA")).astype(np.float32) / 255
    else:
        im = np.asarray(Image.open(APP / f"static/assets/sprites/lake/symbols/{symbol}.webp").convert("RGBA")).astype(np.float32) / 255
    im = im.copy()
    im[..., :3] *= im[..., 3:]
    return im


def render(symbol, lay, look, side, ss=3, wire=False):
    n = side * ss
    out = np.zeros((n, n, 4), np.float32)
    k = n / SIZE
    lines = []
    for part, now in zip(lay["parts"], look):
        if now["skin"] < 0:
            continue
        skin = part["skins"][now["skin"]]
        im = picture(symbol, skin["tex"])
        xy = np.array(now["xy"]).reshape(-1, 2) * k
        uv = np.array(skin["uv"]).reshape(-1, 2) * np.array([im.shape[1], im.shape[0]])
        tri = np.array(part["index"]).reshape(-1, 3)
        mx, my = np.full((n, n), -10, np.float32), np.full((n, n), -10, np.float32)
        for t in tri:
            a, b = xy[t].astype(np.float32), uv[t].astype(np.float32)
            x0, y0 = np.floor(a.min(0)).astype(int).clip(0, n - 1)
            x1, y1 = np.ceil(a.max(0)).astype(int).clip(0, n - 1) + 1
            d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[1, 1] - a[0, 1]) * (a[2, 0] - a[0, 0])
            if abs(d) < 1e-6 or x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            u = ((gx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (gy - a[0, 1]) * (a[2, 0] - a[0, 0])) / d
            v = ((gy - a[0, 1]) * (a[1, 0] - a[0, 0]) - (gx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d
            hit = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4)
            sx = b[0, 0] + u * (b[1, 0] - b[0, 0]) + v * (b[2, 0] - b[0, 0])
            sy = b[0, 1] + u * (b[1, 1] - b[0, 1]) + v * (b[2, 1] - b[0, 1])
            mx[y0:y1, x0:x1][hit], my[y0:y1, x0:x1][hit] = sx[hit] - 0.5, sy[hit] - 0.5
            if wire:
                lines.append(a / ss)
        got = cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        out = got + out * (1 - got[..., 3:])
    out = cv2.resize(out, (side, side), interpolation=cv2.INTER_AREA)
    rgb = out[..., :3] + np.array(BACK, np.float32) / 255 * (1 - out[..., 3:])
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    if wire:
        d = ImageDraw.Draw(im)
        for a in lines:
            d.polygon([tuple(p) for p in a], outline=(0, 90, 255))
    return im


def main():
    a = argparse.ArgumentParser()
    a.add_argument("symbol"), a.add_argument("out")
    a.add_argument("--at"), a.add_argument("--step", type=float), a.add_argument("--from", type=float, default=1, dest="a"), a.add_argument("--to", type=float, default=8, dest="b")
    a.add_argument("--size", type=int, default=160), a.add_argument("--cols", type=int, default=8), a.add_argument("--wire", action="store_true")
    o = a.parse_args()
    at = o.at.split(",") if o.at else [f"{v:.4f}" for v in np.arange(o.a, o.b + 1e-6, o.step or 0.25)]
    lay = json.loads(subprocess.check_output(["node", str(APP / "design/acts/lay.mjs"), o.symbol, *at], stderr=subprocess.DEVNULL))
    # what is on show, and the shape of every piece
    rows = -(-len(at) // o.cols)
    sheet = Image.new("RGB", (o.cols * o.size, rows * (o.size + 12)), (60, 60, 60))
    for i, (p, look) in enumerate(zip(at, lay["looks"])):
        x, y = i % o.cols * o.size, i // o.cols * (o.size + 12)
        looks = [dict(skin=k["skin"], xy=k["xy"]) for k in look]
        sheet.paste(render(o.symbol, lay, looks, o.size, ss=3 if o.size < 400 else 2, wire=o.wire), (x, y + 12))
        ImageDraw.Draw(sheet).text((x + 2, y), p, fill=(255, 255, 255))
    sheet.save(o.out)


if __name__ == "__main__":
    main()
