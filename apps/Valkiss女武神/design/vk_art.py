"""VALKISS: shared helpers of the art builders (2026-12-27). Plates live in proposals/Valkiss女武神/cels."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
CELS, SP = APP.parents[2] / "proposals/Valkiss女武神/cels", APP / "static/assets/sprites"
TMP = Path("D:/AI-work/temp/valkiss/build"); TMP.mkdir(parents=True, exist_ok=True)


def load(n):
    """a corrected -v2 plate wins over the first delivery"""
    p = CELS / f"VK-{n}-v2.png"
    return Image.open(p if p.exists() else CELS / f"VK-{n}.png").convert("RGBA")


def rs(im, w, h): return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")
def wide(im, w): return rs(im, w, w * im.height / im.width)
def save(im, rel, q=91): im.save(SP / f"{rel}.webp", quality=q, method=4); print(rel, im.size)


def solid(im, lo=110):
    """the largest solid object with its antialiased rim; the generator's haze round it goes"""
    a = np.asarray(im).copy()
    _, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > lo).astype(np.uint8))
    keep = cv2.dilate((lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((3, 3), np.uint8))
    a[..., 3] = np.where(keep > 0, np.clip((a[..., 3].astype(np.float32) - 60) / 170, 0, 1) * 255, 0).astype(np.uint8)
    a[a[..., 3] == 0] = 0
    return Image.fromarray(a)


def trim(im, lo=14):
    a = np.asarray(im).copy(); a[a[..., 3] < lo] = 0
    im = Image.fromarray(a); return im.crop(im.getbbox())


def shield(v):
    """round shield 2 / 3 / 5. The delivered 2x is gold and carries a four-armed cross, so until a -v2 arrives the bronze
    one is the winged silver shield with its metal turned to bronze."""
    if v != 2 or (CELS / "VK-F-shield-2-v2.png").exists(): return trim(solid(load(f"F-shield-{v}")))
    im = trim(solid(load("F-shield-3"))); a = np.asarray(im).astype(np.float32); rgb = a[..., :3]
    lum = rgb @ np.float32([.3, .59, .11]); sat = (rgb.max(2) - rgb.min(2)) / np.maximum(rgb.max(2), 1)
    m = cv2.GaussianBlur((np.clip((.42 - sat) / .14, 0, 1) * np.clip((lum - 52) / 30, 0, 1)).astype(np.float32), (0, 0), 1.2)[..., None]
    t = np.clip(lum / 235, 0, 1)[..., None]
    br = np.float32([44, 18, 9]) * (1 - t) ** 2 + 2 * t * (1 - t) * np.float32([150, 70, 30]) + t ** 2 * np.float32([246, 176, 116])
    a[..., :3] = rgb * (1 - m) + br * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def put_shield(im, v, cx, cy, r):
    s = rs(shield(v), 2 * r, 2 * r); im = im.copy(); im.alpha_composite(s, (round(cx - r), round(cy - r))); return im
