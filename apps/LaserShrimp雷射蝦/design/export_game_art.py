"""Export game-ready WebP textures from the approved source illustrations."""

from pathlib import Path
import sys

from PIL import Image


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source" / "game-art"
OUTPUT = HERE.parent / "static" / "assets" / "game-art"
SYMBOLS = ("crystal", "coil", "shell", "capsule", "coral", "energy", "beacon", "wild")


def visible_bounds(image, cutoff=14):
    return image.getchannel("A").point(lambda alpha: 255 if alpha >= cutoff else 0).getbbox()


def trim(image, bounds, margin=5):
    x0, y0, x1, y1 = bounds
    return image.crop((
        max(0, x0 - margin),
        max(0, y0 - margin),
        min(image.width, x1 + margin),
        min(image.height, y1 + margin),
    ))


def save_alpha(image, name):
    image.save(OUTPUT / f"{name}.webp", lossless=True, method=5)


def export_panels():
    boxes = {
        "panel-console": (0, 236, 566, 464),
        "panel-scan": (570, 135, 1080, 505),
        "panel-utility": (1120, 155, 1536, 502),
        "panel-score": (0, 608, 544, 902),
        "panel-free": (548, 595, 1054, 907),
        "panel-status": (1057, 628, 1536, 874),
    }
    with Image.open(SOURCE / "instrument-panels.png") as source:
        atlas = source.convert("RGBA")
    for name, box in boxes.items():
        tile = atlas.crop(box)
        art = trim(tile, visible_bounds(tile, cutoff=190), margin=2)
        art.thumbnail((550, 250), Image.Resampling.LANCZOS)
        save_alpha(art, name)


def export_interface():
    for name, maximum in (("laser-shrimp-wordmark", (720, 292)), ("pistol-assembly", (400, 300))):
        with Image.open(SOURCE / f"{name}.png") as source:
            art = source.convert("RGBA")
        art = trim(art, visible_bounds(art), margin=3)
        art.thumbnail(maximum, Image.Resampling.LANCZOS)
        save_alpha(art, name)
    export_panels()
    slice_atlas("reward-emblems.png", 3, 1, ["emblem-score", "emblem-bonus", "emblem-haul"], 256)
    slice_atlas("rig-limbs.png", 2, 1, ["arm-upper", "arm-fore"])
    for name, cols in (("pressure-burst", 4), ("wild-overload", 6)):
        with Image.open(HERE / "source" / "motion" / f"{name}-atlas.png") as source:
            if source.size != (208 * cols, 208 * 3):
                raise ValueError(f"Expected {cols}×3 frames of 208 px in {name}")
            save_alpha(source.convert("RGBA"), f"fx-{name}")


def slice_atlas(filename, columns, rows, names, symbol_size=None, editor_images=None):
    with Image.open(SOURCE / filename) as source:
        atlas = source.convert("RGBA")
    if atlas.getpixel((0, 0))[3] > 8:
        raise ValueError(f"{filename} needs a transparent background")
    for index, name in enumerate(names):
        row, column = divmod(index, columns)
        x0, x1 = (round(atlas.width * x / columns) for x in (column, column + 1))
        y0, y1 = (round(atlas.height * y / rows) for y in (row, row + 1))
        crop = atlas.crop((x0, y0, x1, y1))
        bounds = visible_bounds(crop)
        if not bounds or bounds[2] - bounds[0] < crop.width * .23:
            raise ValueError(f"{name} has no usable sprite in its atlas cell")
        art = trim(crop, bounds)
        if symbol_size:
            art.thumbnail((symbol_size - 22, symbol_size - 22), Image.Resampling.LANCZOS)
            size = symbol_size, symbol_size
        else:
            art.thumbnail((352, 352), Image.Resampling.LANCZOS)
            size = art.width + 12, art.height + 12
        tile = Image.new("RGBA", size)
        tile.alpha_composite(art, ((tile.width - art.width) // 2, (tile.height - art.height) // 2))
        save_alpha(tile, name)
        if editor_images:
            tile.save(editor_images / f"{name}.png")


def export():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    editor_images = HERE / "source" / "motion" / "spine" / "images"
    editor_images.mkdir(parents=True, exist_ok=True)
    slice_atlas("symbols-atlas.png", 4, 2, [f"symbol-{name}" for name in SYMBOLS], 232, editor_images)
    export_symbols_v2()
    slice_atlas("laser-fx-atlas.png", 2, 2, ["fx-muzzle", "fx-impact", "fx-ring", "fx-wild"])
    with Image.open(SOURCE / "salvage-bezel.png") as source:
        bezel = source.convert("RGBA")
    if bezel.getpixel((bezel.width // 2, bezel.height // 2))[3] > 8:
        raise ValueError("The center of the bezel needs to be transparent")
    save_alpha(trim(bezel, visible_bounds(bezel), margin=1), "salvage-bezel")
    for name in ("salvage-yard", "deep-chamber"):
        with Image.open(SOURCE / f"{name}.png") as source:
            source.convert("RGB").save(OUTPUT / f"{name}.webp", quality=91, method=5)
    export_interface()
    print(f"Exported {len(list(OUTPUT.glob('*.webp')))} game art textures.")


def export_symbols_v2():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    slice_atlas("symbols-atlas-v2.png", 4, 2, [f"symbol-{name}-v2" for name in SYMBOLS], 232)


if __name__ == "__main__":
    if "--symbols-v2" in sys.argv:
        export_symbols_v2()
    else:
        export()
