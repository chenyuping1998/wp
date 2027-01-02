"""Register the batch-2 motion layers back onto the approved batch-1 illustrations.

Codex returned every part on a 1024x1536 canvas but NOT in place: each part sits at
its own position and scale (2026-12-20). This script, per layer:
  1. cleans stray low-alpha specks (keeps the large connected components),
  2. finds the scale + offset where the part best matches the approved illustration
     (masked mean squared difference, coarse-to-fine; painted-in hidden areas just add
     a constant error and do not move the optimum),
  3. writes the part onto a fresh 1024x1536 canvas at that placement.
Output: cels/batch2_aligned/<who>/<part>.png + report.json (scale, offset, match error).

Usage: python design/align_mb_layers.py [who ...]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(r"E:/stake/proposals/ScarletDraw西部女槍手/cels")
SRC = ROOT / "batch2"
REF = {"scarlett": ROOT / "batch1/M1-scarlett-main.png", "delilah": ROOT / "batch1/M1-delilah-main.png"}
OUT = ROOT / "batch2_aligned"
W, H = 1024, 1536
GREY = 128.0
# face patches (closed eyes, smile) have nothing to match in the open-eyed reference: keep their placement
PATCHES = {"eyes_closed", "mouth_smile"}


def load(path):
    return np.array(Image.open(path).convert("RGBA")).astype(np.float32)


def clean(rgba):
    a = rgba[..., 3]
    m = (a > 16).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return rgba
    areas = stats[1:, cv2.CC_STAT_AREA]
    big = areas.max()
    keep = np.zeros(n, bool)
    keep[1:] = (areas >= max(150, big * 0.02))
    rgba = rgba.copy()
    rgba[~keep[lab]] = 0
    return rgba


def flat(rgba):
    a = rgba[..., 3:4] / 255.0
    return rgba[..., :3] * a + GREY * (1 - a)


def match(ref_flat, part, s, region=None):
    """Best (err, x, y) for part scaled by s, searched over ref (or a sub-region)."""
    ph, pw = part.shape[:2]
    tw, th = max(4, int(round(pw * s))), max(4, int(round(ph * s)))
    t = cv2.resize(part, (tw, th), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    mask = (t[..., 3] > 200).astype(np.float32)
    mask = cv2.erode(mask, np.ones((3, 3), np.uint8))
    cnt = mask.sum()
    if cnt < 50:
        return None
    tf = t[..., :3]
    x0, y0, x1, y1 = region if region else (0, 0, ref_flat.shape[1], ref_flat.shape[0])
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(ref_flat.shape[1], x1 + tw), min(ref_flat.shape[0], y1 + th)
    sub = ref_flat[y0:y1, x0:x1]
    if sub.shape[0] < th or sub.shape[1] < tw:
        return None
    m3 = np.repeat(mask[..., None], 3, 2)
    r = cv2.matchTemplate(sub, tf, cv2.TM_SQDIFF, mask=m3)
    r[~np.isfinite(r)] = np.inf
    _, _, loc, _ = cv2.minMaxLoc(r)
    err = r[loc[1], loc[0]] / (cnt * 3)
    return err, x0 + loc[0], y0 + loc[1]


def align(ref, part, patch=False):
    """Codex keeps each part roughly in place (2026-12-20: offsets up to ~30 px, scale
    0.97-1.03), so search only near the delivered placement: scale 0.85-1.15 and
    +-110 px. A global search lets hair texture lock onto the wrong spot."""
    ys, xs = np.where(part[..., 3] > 16)
    bx, by = xs.min(), ys.min()
    part = part[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ref_flat = flat(ref).astype(np.float32)
    ident = match(ref_flat, part, 1.0, (bx, by, bx, by))
    best = None
    for s in np.linspace(0.85, 1.15, 31):
        cx, cy = part.shape[1] * (1 - s) / 2, part.shape[0] * (1 - s) / 2  # scale about the part centre
        r = match(ref_flat, part, s, (int(bx + cx - 110), int(by + cy - 110), int(bx + cx + 110), int(by + cy + 110)))
        if r and (best is None or r[0] < best[0]):
            best = (r[0], s, r[1], r[2])
    err, s, x, y = best
    if patch or s <= 0.865 or s >= 1.135 or abs(x - bx) > 100 or abs(y - by) > 100:
        # the optimum ran into the search box: no real match (the part was redrawn,
        # or it is texture like hair) -> keep Codex's own placement
        return part, 1.0, int(bx), int(by), float(ident[0]) if ident else float("nan"), (float(ident[0]) if ident else None), 0, 0
    for s2 in np.linspace(s - 0.012, s + 0.012, 13):
        r = match(ref_flat, part, s2, (x - 6, y - 6, x + 6, y + 6))
        if r and r[0] < err:
            err, s, x, y = r[0], s2, r[1], r[2]
    return part, s, int(x), int(y), float(err), (float(ident[0]) if ident else None), int(x - bx), int(y - by)


def place(part, s, x, y):
    ph, pw = part.shape[:2]
    tw, th = int(round(pw * s)), int(round(ph * s))
    t = cv2.resize(part, (tw, th), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    canvas = np.zeros((H, W, 4), np.float32)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + tw), min(H, y + th)
    canvas[y0:y1, x0:x1] = t[y0 - y:y1 - y, x0 - x:x1 - x]
    return np.clip(canvas, 0, 255).astype(np.uint8)


def main(whos):
    for who in whos:
        ref = load(REF[who])
        out = OUT / who
        out.mkdir(parents=True, exist_ok=True)
        report = {}
        for f in sorted(SRC.glob(f"M2-{who}-*.png")):
            name = f.stem.split(f"M2-{who}-")[1]
            part = clean(load(f))
            p, s, x, y, err, ierr, dx, dy = align(ref, part, patch=name in PATCHES)
            Image.fromarray(place(p, s, x, y)).save(out / f"{name}.png")
            report[name] = {"scale": round(float(s), 4), "dx": dx, "dy": dy, "rmse": round(err ** 0.5, 1),
                            "rmse_as_delivered": round(ierr ** 0.5, 1) if ierr else None}
            print(who, name, report[name], flush=True)
        (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["scarlett", "delilah"])
