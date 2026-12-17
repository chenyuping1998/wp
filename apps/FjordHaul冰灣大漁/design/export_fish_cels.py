"""Register the six drawn fish poses to the existing artwork and pack the eight cels."""
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
ART = APP / "static" / "art"
SOURCE = APP / "design" / "source" / "cels"
os.environ["FRAME_ANIM_KEY"] = "costume"
sys.path.insert(0, str(APP.parents[1] / ".claude" / "skills" / "frame-animation" / "scripts"))
from frame_anim import key

CELL = (480, 336)
FISH = {
    "pike": ((63, 53), (129, 853, 1576), (149, 512), .55),
    "char": ((57, 102), (89, 602, 1114), (251, 762), .89),
}


def export(name, eye, columns, rows, scale):
    original = Image.open(ART / f"{name}.webp").convert("RGBA")
    source = Image.fromarray(key(SOURCE / f"{name}-keys.png"))
    origin = tuple((cell - raw) // 2 for cell, raw in zip(CELL, original.size))
    rest = Image.new("RGBA", CELL)
    rest.paste(original, origin)
    x = np.arange(CELL[0])
    blend = np.clip((origin[0] + original.width * .38 - x) / (original.width * .11), 0, 1)
    head_mask = Image.fromarray(np.uint8(np.repeat(blend[None, :] * 255, CELL[1], axis=0)))
    frames = [rest]
    for row, ey in enumerate(rows):
        for col, ex in enumerate(columns):
            left, top = source.width * col // 3, source.height * row // 2
            piece = source.crop((left, top, source.width * (col + 1) // 3, source.height * (row + 1) // 2))
            piece = piece.resize(tuple(round(size * scale) for size in piece.size), Image.Resampling.LANCZOS)
            image = Image.new("RGBA", CELL)
            image.paste(piece, (round(origin[0] + eye[0] - (ex - left) * scale),
                                round(origin[1] + eye[1] - (ey - top) * scale)))
            frames.append(Image.composite(rest, image, head_mask))
    frames.append(rest)

    atlas = Image.new("RGBA", (CELL[0] * 4, CELL[1] * 2))
    tails = []
    for i, frame in enumerate(frames):
        bounds = frame.getbbox()
        assert bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < CELL[0] and bounds[3] < CELL[1], (name, i, bounds)
        y, x = np.where(np.asarray(frame)[..., 3] > 180)
        tail = x >= np.quantile(x, .97)
        tails.append([int(np.median(x[tail])), int(np.median(y[tail]))])
        atlas.paste(frame, (i % 4 * CELL[0], i // 4 * CELL[1]))
    atlas.save(ART / f"{name}-cels.webp", lossless=True, method=6)
    return {"cell": CELL, "source": original.size, "origin": origin, "tails": tails}


if __name__ == "__main__":
    result = {name.upper(): export(name, *registration) for name, registration in FISH.items()}
    (APP / "src" / "game" / "fish-cels.generated.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
