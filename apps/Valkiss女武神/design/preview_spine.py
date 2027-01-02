"""Contact sheets for the bloomWins rigs: poses the Spine JSON (translate/rotate/scale timelines, region attachments,
slot alpha, additive blend) in Python and composites with PIL. Covers only what build_bloom_symbol_acts.py writes.
Output: D:/stake-tmp/mb/acts/<name>_<anim>.png
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path("D:/stake-tmp/mb/acts")


def sample(tl, t, key):
    if not tl:
        return None
    for a, b in zip(tl, tl[1:]):
        if t <= b["time"]:
            f = (t - a["time"]) / max(1e-6, b["time"] - a["time"])
            return [a[k] + (b[k] - a[k]) * f for k in key]
    return [tl[-1][k] for k in key]


def pose(doc, an, t):
    A = doc["animations"][an]
    world = {}
    for b in doc["bones"]:
        tl = A["bones"].get(b["name"], {})
        r = sample(tl.get("rotate"), t, ["value"]) or [0]
        tr = sample(tl.get("translate"), t, ["x", "y"]) or [0, 0]
        sc = sample(tl.get("scale"), t, ["x", "y"]) or [1, 1]
        x, y = b.get("x", 0) + tr[0], b.get("y", 0) + tr[1]
        rot = math.radians(b.get("rotation", 0) + r[0])
        c, s = math.cos(rot), math.sin(rot)
        L = np.array([[c * sc[0], -s * sc[1], x], [s * sc[0], c * sc[1], y], [0, 0, 1]])
        world[b["name"]] = world[b["parent"]] @ L if "parent" in b else L
    return world


def alpha_at(doc, an, slot, t):
    tl = doc["animations"][an]["slots"].get(slot["name"], {}).get("rgba")
    if tl:
        for a, b in zip(tl, tl[1:]):
            if t <= b["time"]:
                f = (t - a["time"]) / max(1e-6, b["time"] - a["time"])
                return (int(a["color"][6:], 16) * (1 - f) + int(b["color"][6:], 16) * f) / 255, a["color"][:6]
        return int(tl[-1]["color"][6:], 16) / 255, tl[-1]["color"][:6]
    c = slot.get("color", "ffffffff")
    return int(c[6:8] or "ff", 16) / 255, c[:6]


def render(doc, regions, an, t, size=384, scale=1.0):
    canvas = np.zeros((size * 2, size * 2, 4), np.float32)
    world = pose(doc, an, t)
    skin = doc["skins"][0]["attachments"]
    for slot in doc["slots"]:
        att = skin[slot["name"]][slot["attachment"]]
        reg = regions[slot["attachment"]]
        a, col = alpha_at(doc, an, slot, t)
        if a <= .003:
            continue
        w, h = att["width"], att["height"]
        sx, sy = att.get("scaleX", 1), att.get("scaleY", 1)
        L = np.array([[sx * w / reg.width, 0, att.get("x", 0) - w * sx / 2],
                      [0, -sy * h / reg.height, att.get("y", 0) + h * sy / 2], [0, 0, 1]])
        M = world[slot["bone"]] @ L                       # region px -> skeleton (y up)
        V = np.array([[1, 0, size], [0, -1, size], [0, 0, 1]]) @ M   # -> canvas px (y down), origin centre
        inv = np.linalg.inv(V)
        im = reg.transform((size * 2, size * 2), Image.AFFINE, tuple(inv[:2].ravel()), Image.BILINEAR)
        arr = np.asarray(im, np.float32) / 255
        tint = np.array([int(col[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        src_a = arr[..., 3:4] * a
        rgb = arr[..., :3] * tint
        if slot.get("blend") == "additive":
            canvas[..., :3] += rgb * src_a
        else:
            canvas[..., :3] = rgb * src_a + canvas[..., :3] * (1 - src_a)
            canvas[..., 3:4] = src_a + canvas[..., 3:4] * (1 - src_a)
    return canvas


def contact_sheet(name, rig_dir, anims=("win", "land"), cols=9, cell=170):
    OUT.mkdir(parents=True, exist_ok=True)
    doc = json.loads((rig_dir / f"{name}.json").read_text(encoding="utf-8"))
    page = Image.open(rig_dir / f"{name}.png").convert("RGBA")
    lines = (rig_dir / f"{name}.atlas").read_text(encoding="utf-8").split("\n")
    regions = {}
    for i, l in enumerate(lines):
        if l.startswith("bounds:"):
            x, y, w, h = map(int, l[7:].split(","))
            regions[lines[i - 1]] = page.crop((x, y, x + w, y + h))
    for an in anims:
        dur = max(k["time"] for b in doc["animations"][an]["bones"].values() for k in b["rotate"])
        n = cols * (3 if an == "win" else 1)
        tiles = []
        for i in range(n):
            t = dur * i / (n - 1)
            c = render(doc, regions, an, t)
            bg = np.zeros_like(c[..., :3]) + np.array([.16, .12, .2])
            rgb = np.clip(c[..., :3] + bg * (1 - c[..., 3:4]), 0, 1)
            im = Image.fromarray((rgb * 255).astype(np.uint8)).resize((cell, cell), Image.LANCZOS)
            tiles.append(im)
        rows = (n + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell, rows * cell))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % cols) * cell, (i // cols) * cell))
        sheet.save(OUT / f"{name}_{an}.png")
