"""Bake the Blender fracture scene and game sprite sheets from the current symbol art."""
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image


PROJECT = Path(__file__).resolve().parents[1]
ART = PROJECT / "static/assets/pulse"
SHEETS = ART / "fracture"
SCENE = PROJECT / "design/rigging/MagneticPulse-symbol-fracture.blend"
AA = 2


def art_layout(node):
    script = """
        import {FRACTURE_SYMBOLS, FRACTURE_FRAME_SIZE, FRACTURE_FRAMES, TILE_PIECES} from './src/game/clearMotion.ts';
        import {SYMBOL_SIZE, SYMBOL_INFO_MAP} from './src/game/constants.ts';
        const sizes = Object.fromEntries(FRACTURE_SYMBOLS.map(name =>
         [name, SYMBOL_SIZE * SYMBOL_INFO_MAP[name].static.sizeRatios.width]));
        console.log(JSON.stringify({sizes, frame: FRACTURE_FRAME_SIZE, frames: FRACTURE_FRAMES, pieces: TILE_PIECES}));
    """
    return json.loads(subprocess.check_output(
        [node, "--disable-warning=ExperimentalWarning", "--experimental-strip-types",
         "--input-type=module", "-e", script], cwd=PROJECT, text=True, encoding="utf-8"))


def symbol_texture(name, size, side):
    texture = Image.new("RGBA", (side, side))
    layers = {
        "H3": [("gyro-inner", .81, 0, 0), ("gyro-ball", .28, 0, 0), ("gyro-outer", 1, .02, -.09)],
        "P": [("coil-warm", 1, 0, 0), ("coil-cold", 1, 0, 0), ("coil-lock", .46, 0, 0)],
    }
    for key, scale, offset_y, angle in layers.get(name, [(name.lower(), 1, 0, 0)]):
        dim = round(size * AA * scale)
        image = Image.open(ART / "symbols-v2" / (key + ".webp")).convert("RGBA").resize(
            (dim, dim), resample=Image.Resampling.LANCZOS)
        if angle:
            image = image.rotate(-np.degrees(angle), resample=Image.Resampling.BICUBIC, expand=True)
        texture.alpha_composite(image, ((side - image.width) // 2,
                                       round((side - image.height) / 2 + offset_y * size * AA)))
    return texture


def cut_meshes(texture, pieces, extent):
    half = extent * .5
    solid = np.asarray(texture.getchannel("A")) > 46
    meshes = []
    for piece in pieces:
        polygon = np.asarray(piece["mask"]).reshape(-1, 2)
        stencil = np.zeros(solid.shape, dtype=np.uint8)
        cv2.fillPoly(stencil, [np.rint((polygon + half) * AA).astype(np.int32)], 1)
        mask = (solid * stencil).astype(np.uint8)
        loops, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        contours = []
        for loop in loops:
            if abs(cv2.contourArea(loop)) < 12:
                continue
            contour = cv2.approxPolyDP(loop, .95, True).reshape(-1, 2) / AA - half
            if len(contour) < 3:
                continue
            contours.append(contour.round(3).tolist())
        assert contours, "A fracture piece has no geometry"
        meshes.append(contours)
    return meshes


def pack_sheets(names, frame_size, frame_count, folder):
    staging = folder / "atlases"
    staging.mkdir()
    atlas_width = 4
    rows = (frame_count + atlas_width - 1) // atlas_width
    for i, name in enumerate(names):
        stem = name.lower()
        atlas = Image.new("RGBA", (atlas_width * frame_size, rows * frame_size))
        frames = {}
        col, row = i % 3, i // 3
        for j in range(frame_count):
            draw = Image.open(folder / f"frame-{j + 1}.png").convert("RGBA")
            rect = (col * frame_size, row * frame_size, (col + 1) * frame_size, (row + 1) * frame_size)
            tile = draw.crop(rect)
            alpha = tile.getchannel("A")
            box = alpha.getbbox()
            assert box and box[0] > 1 and box[1] > 1 and box[2] < frame_size - 1 and box[3] < frame_size - 1, (
                name, j, box)
            x, y = j % atlas_width * frame_size, j // atlas_width * frame_size
            atlas.paste(tile, (x, y))
            frames[f"{stem}_{j:02}"] = {
                "frame": {"x": x, "y": y, "w": frame_size, "h": frame_size},
                "sourceSize": {"w": frame_size, "h": frame_size},
            }
        image_name = stem + ".webp"
        atlas.save(staging / image_name, "WEBP", lossless=True, method=6)
        (staging / (stem + ".json")).write_text(json.dumps({
            "frames": frames, "meta": {"image": image_name, "size": {"w": atlas.width, "h": atlas.height}, "scale": "1"},
        }, separators=(",", ":")), encoding="utf-8")
        print(f"{name} · {frame_count} transparent Blender frames · {(staging / image_name).stat().st_size:,} bytes")
    SHEETS.mkdir(parents=True, exist_ok=True)
    for asset in staging.iterdir():
        copyfile(asset, SHEETS / asset.name)


if __name__ == "__main__":
    blender, node = sys.argv[1:]
    settings = art_layout(node)
    size = settings["frame"]
    with tempfile.TemporaryDirectory(prefix="magnetic-pulse-fracture-") as temp:
        folder = Path(temp)
        settings["symbols"] = []
        for name, width in settings["sizes"].items():
            texture = symbol_texture(name, width, size * AA)
            art = folder / (name + ".png")
            texture.save(art)
            settings["symbols"].append({"name": name, "texture": str(art),
                                        "contours": cut_meshes(texture, settings["pieces"], size)})
        manifest = folder / "fracture.json"
        manifest.write_text(json.dumps(settings), encoding="utf-8")
        SCENE.parent.mkdir(parents=True, exist_ok=True)
        scene = folder / SCENE.name
        subprocess.run([blender, "-b", "-t", "6", "--python-exit-code", "31",
                        "--python", str(PROJECT / "design/build_fracture_blender.py"),
                        "--", str(manifest), str(scene)], check=True)
        pack_sheets(settings["sizes"], size, settings["frames"], folder)
        copyfile(scene, SCENE)
