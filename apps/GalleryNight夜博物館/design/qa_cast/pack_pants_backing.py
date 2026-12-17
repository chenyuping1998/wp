"""Pack a pants layer beneath the separate thigh and coat pieces of each v9 rig."""

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

CAST_DIR = Path(__file__).resolve().parents[2] / "static/assets/castSpine43"
# Setup bounds in skeleton space and the shaded near/far colors of the finished pants.
COVERAGE = {
    "alchemist": ((-147, 571, 104, 804), (49, 52, 62), (32, 35, 45), (62, 67, 79)),
    "homunculus": ((-133, 503, 126, 814), (210, 204, 190), (163, 157, 149), (234, 224, 208)),
}
PART = "pants_backing"


def paint_pants(width, height, color, shade, light):
    image = Image.new("RGBA", (width * 2, height * 2))
    draw = ImageDraw.Draw(image)

    def points(shape):
        return [(round(x * image.width), round(y * image.height)) for x, y in shape]

    # Follow the waist and taper inward at the crotch. Both ends overlap the thigh art.
    draw.polygon(points([(0.12, .02), (.86, .02), (.95, .30), (.92, .68), (.77, .96),
                         (.59, .92), (.49, .79), (.36, .93), (.13, .96), (.07, .70), (.04, .31)]), fill=color)
    draw.polygon(points([(.07, .32), (.22, .23), (.36, .48), (.40, .70), (.36, .93),
                         (.13, .96), (.07, .70)]), fill=shade)
    draw.polygon(points([(.59, .03), (.77, .03), (.80, .34), (.70, .55), (.67, .72),
                         (.60, .88), (.62, .61)]), fill=light)
    draw.polygon(points([(.51, .25), (.57, .47), (.55, .62), (.59, .92), (.49, .79),
                         (.36, .93), (.47, .64)]), fill=shade)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def install(who, bounds, color, shade, light):
    folder = CAST_DIR / who
    rig_path = folder / "cast-motion-v9.json"
    atlas_path = folder / "cast_atlas.json"
    sheet_path = folder / "cast_atlas.png"
    rig = json.loads(rig_path.read_text(encoding="utf-8"))
    atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
    sheet = Image.open(sheet_path).convert("RGBA")
    frame_key = rig["wildAlchemy"]["prefix"] + PART
    x0, y0, x1, y1 = bounds
    width, height = x1 - x0, y1 - y0
    frames = atlas["frames"]
    # Append in the existing atlas padding so the surrounding texture UVs stay valid.
    atlas_y = max(f["frame"]["y"] + f["frame"]["h"] for key, f in frames.items() if key != frame_key) + 4
    if atlas_y + height > sheet.height:
        raise ValueError(f"{who} has insufficient free space in the atlas")
    image = paint_pants(width, height, color, shade, light)
    sheet.paste(image, (4, atlas_y))
    frames[frame_key] = {
        "frame": {"x": 4, "y": atlas_y, "w": width, "h": height},
        "rotated": False, "trimmed": False,
        "spriteSourceSize": {"x": 0, "y": 0, "w": width, "h": height},
        "sourceSize": {"w": width, "h": height},
    }
    hip = next(b for b in rig["bones"] if b["name"] == "hip")
    angle = math.radians(hip["rotation"])
    dx, dy = (x0 + x1) / 2 - hip["x"], (y0 + y1) / 2 - hip["y"]
    local_x = dx * math.cos(angle) + dy * math.sin(angle)
    local_y = -dx * math.sin(angle) + dy * math.cos(angle)
    rig["slots"] = [{"name": PART, "bone": "hip", "attachment": PART}] + [
        slot for slot in rig["slots"] if slot["name"] != PART
    ]
    rig["skins"][0]["attachments"][PART] = {
        PART: {"path": PART, "x": round(local_x, 3), "y": round(local_y, 3),
               "rotation": -hip["rotation"], "width": width, "height": height}
    }
    sheet.save(sheet_path, optimize=True)
    write_json(atlas_path, atlas)
    write_json(rig_path, rig)


if __name__ == "__main__":
    for name, settings in COVERAGE.items():
        install(name, *settings)
