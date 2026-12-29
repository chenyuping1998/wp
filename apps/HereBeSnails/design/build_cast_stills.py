#!/usr/bin/env python3
"""The six beasts as they stand, for the pages that are not on the stage (the opening screen, the rules): drawn from their
rigs, so they are the same beasts.

    /Applications/anaconda3/bin/python3 design/build_cast_stills.py       after design/build_game_cast.py

Out: static/assets/sprites/marg/beasts/<who>_idle.webp, 480 x 480, the feet on the lower edge.
"""
import json
import subprocess

import cv2
import numpy as np
from PIL import Image

from build_game_cast import ART, BEASTS, OUT
from game_settings import APP

SIZE = 480


def ask(wanted):
    done = subprocess.run(["node", "design/cast_rig.mjs", "--pose"], cwd=APP, input=json.dumps(wanted), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


class Figure:
    """the drawings of one figure at full size, and where each of them lies in its own canvas"""

    def __init__(self, who):
        self.rig = json.loads((OUT / who / "cast.json").read_text())
        self.parts = {name: att for atts in self.rig["skins"][0]["attachments"].values() for name, att in atts.items()}
        self.images = ART / who / "spine/images"
        self.seen = {}

    def part(self, name, scale):
        if (name, scale) not in self.seen:
            im = np.asarray(Image.open(self.images / (self.parts[name].get("path", name) + ".png")).convert("RGBA")).astype(np.float32) / 255
            ys, xs = np.nonzero(im[..., 3] > 4 / 255)
            im[..., :3] *= im[..., 3:]
            k = min(1.0, scale * 1.6)
            x, y = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
            w, h = self.parts[name]["width"], self.parts[name]["height"]
            self.seen[name, scale] = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), k, (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        return self.seen[name, scale]

    def draw(self, pose, scale, size, foot):
        """premultiplied floats: `foot` is where the floor between its feet comes to stand"""
        w, h = size
        out = np.zeros((h, w, 4), np.float32)
        for one in pose["drawn"]:
            im, k, (x0, y0, x1, y1) = self.part(one["name"], scale)
            p = one["p"]
            corner = lambda i: (p[i] * scale + foot[0], p[i + 1] * scale + foot[1])
            # upper left, upper right, lower left. Pixel centres are at .5
            src = np.float32([[x0 * k - .5, y0 * k - .5], [x1 * k - .5, y0 * k - .5], [x0 * k - .5, y1 * k - .5]])
            dst = np.float32([[a - .5, b - .5] for a, b in (corner(2), corner(4), corner(0))])
            layer = cv2.warpAffine(im, cv2.getAffineTransform(src, dst), (w, h), flags=cv2.INTER_LINEAR) * one["alpha"]
            out = out * (1 - layer[..., 3:]) + layer
        return out


def picture(rgba):
    alpha = rgba[..., 3:]
    colour = np.divide(rgba[..., :3], alpha, out=np.zeros_like(rgba[..., :3]), where=alpha > 0)
    return Image.fromarray((np.clip(np.concatenate([colour, alpha], 2), 0, 1) * 255 + .5).astype(np.uint8))


if __name__ == "__main__":
    for who, (pose,) in zip(BEASTS, ask([{"who": who, "clip": "idle", "at": [0]} for who in BEASTS])):
        figure = Figure(who)
        x0, y0, x1, y1 = figure.rig["box"]
        scale = (SIZE - 8) / max(x1 - x0, y1 - y0)
        out = APP / f"static/assets/sprites/marg/beasts/{who}_idle.webp"
        # drawn twice as large and halved: the thin ink stays even
        twice = figure.draw(pose, scale * 2, (SIZE * 2, SIZE * 2), (SIZE - (x0 + x1) * scale, SIZE * 2 - 6 - y1 * scale * 2))
        picture(cv2.resize(twice, (SIZE, SIZE), interpolation=cv2.INTER_AREA)).save(out, quality=90, alpha_quality=100, method=6)
        print(out.relative_to(APP))
