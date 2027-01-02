"""Pack the three daylight backgrounds and four pivot-ready props for BloomScene."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

APP = Path(__file__).resolve().parents[1]
SOURCE = APP.parents[2] / "proposals/ScarletDraw西部女槍手/cels/background_daylight"
OUT = APP / "static/assets/sprites/bloomBackground"

for name in ("main", "fg_scarlett", "fg_delilah"):
    with Image.open(SOURCE / f"{name}.png") as image:
        plate = ImageOps.fit(image.convert("RGB"), (1672, 941), Image.Resampling.LANCZOS)
    plate.save(OUT / f"day_{name}.webp", quality=91, method=6)

with Image.open(SOURCE / "props.png") as image:
    if "A" not in image.getbands():
        raise ValueError("The daylight props sheet must have an alpha channel")
    sheet = image.convert("RGBA")
half_w, half_h = sheet.width // 2, sheet.height // 2
props = {
    "lantern": (0, 0, half_w, half_h),
    "branch": (half_w, 0, sheet.width, half_h),
    "flower": (0, half_h, half_w, sheet.height),
    "flask": (half_w, half_h, sheet.width, sheet.height),
}
for name, quadrant in props.items():
    pixels = np.array(sheet.crop(quadrant))
    alpha = pixels[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha >= 30).astype(np.uint8))
    if count < 2:
        raise ValueError(f"No {name} silhouette in its quadrant")

    # Keep the real silhouette and its antialiased fringe. Remove isolated specks in the sheet padding.
    primary = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    keep = cv2.dilate((labels == primary).astype(np.uint8), np.ones((5, 5), np.uint8))
    pixels[keep == 0] = 0
    sprite = Image.fromarray(pixels)
    bbox = sprite.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError(f"{name} crop is empty")
    sprite = ImageOps.expand(sprite.crop(bbox), border=3)
    source_prop = SOURCE / f"{name}.png"
    sprite.save(source_prop)
    sprite.thumbnail((520, 520), Image.Resampling.LANCZOS)
    sprite.save(OUT / f"day_{name}.webp", quality=94, method=6, exact=True)
    print(f"{name}: {sprite.width} x {sprite.height}")
