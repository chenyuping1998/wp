"""Package Fjord Haul's approved source sheets as game textures."""

from pathlib import Path
from shutil import copyfile
from PIL import Image

APP = Path(__file__).resolve().parents[1]
SRC = APP / "design" / "source"
OUT = APP / "static" / "art"
EFFECTS = APP.parents[1] / "library" / "Effekseer" / "Release" / "Sample"


def export(name, part, size):
    if part.mode == "RGBA":
        bounds = part.getchannel("A").point(lambda v: 255 if v >= 24 else 0).getbbox()
        if bounds is None:
            raise ValueError(f"{name} has no visible artwork")
        left, top, right, bottom = bounds
        part = part.crop((max(0, left - 4), max(0, top - 4),
                          min(part.width, right + 4), min(part.height, bottom + 4)))
    part.thumbnail(size, Image.Resampling.LANCZOS)
    part.save(OUT / f"{name}.webp", quality=89, method=6)


def export_harbor():
    with Image.open(APP / "封面圖" / "FjordHaul_封面背景_木棧板_v2.png") as cover:
        export("harbor-shore", cover.crop((0, 0, cover.width, 720)), (1536, 720))
        export("harbor-boards", cover.crop((118, 816, cover.width, cover.height)), (1440, 240))
    with Image.open(APP / "封面圖" / "FjordHaul_封面人物_彎竿_v1.png") as rod:
        export("intro-rod", rod.copy(), (480, 720))


def water_palette(texture):
    light = texture.convert("L")
    palette = ((101, 159, 181), (146, 209, 219), (220, 250, 243))
    water = Image.merge("RGB", tuple(light.point([
        shades[0] if value < 100 else shades[1] if value < 178 else shades[2]
        for value in range(256)
    ]) for shades in zip(*palette)))
    water.putalpha(texture.getchannel("A").point(lambda value: min(255, max(0, (value - 18) * 1.12))))
    return water


def export_tail_water():
    with Image.open(EFFECTS / "01_Pierre01" / "Texture" / "Splash.png") as sheet:
        mid_x, mid_y = sheet.width // 2, sheet.height // 2
        plume = sheet.crop((0, 0, mid_x, mid_y)).convert("RGBA")
        crest = sheet.crop((mid_x, 0, sheet.width, mid_y)).convert("RGBA")
    export("tail-water", water_palette(plume), (180, 180))
    export("water-crest", water_palette(crest), (108, 88))


def export_water_foam():
    for take, source in (("a", "Foam002.png"), ("b", "Foam003.png")):
        with Image.open(EFFECTS / "01_NextSoft01" / "Texture" / source) as texture:
            export(f"water-foam-{take}", water_palette(texture.convert("RGBA")), (48, 36))


def export_dock_effects():
    with Image.open(EFFECTS / "01_NextSoft01" / "Texture" / "Crystal001.png") as texture:
        export("ice-fragment", water_palette(texture.convert("RGBA")), (48, 68))
    water_head = APP.parents[1] / "library" / "wins" / "lines" / "styles" / "water" / "water_head.webp"
    copyfile(water_head, OUT / "catch-water.webp")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with Image.open(SRC / "fish.png") as fish:
        w, h = fish.width // 2, fish.height // 2
        for i, name in enumerate(("whitefish", "pike", "perch", "burbot")):
            x, y = i % 2 * w, i // 2 * h
            export(name, fish.crop((x, y, x + w, y + h)), (370, 285))
    with Image.open(SRC / "awards.png") as awards:
        w = awards.width // 3
        for i, name in enumerate(("scale", "creel", "lantern")):
            export(name, awards.crop((i * w, 0, (i + 1) * w, awards.height)), (520, 510))
    with Image.open(SRC / "char.png") as char:
        export("char", char.copy(), (410, 250))
    with Image.open(SRC / "fjord.png") as fjord:
        export("fjord", fjord.copy(), (960, 1440))
    export_harbor()
    export_tail_water()
    export_water_foam()
    export_dock_effects()
