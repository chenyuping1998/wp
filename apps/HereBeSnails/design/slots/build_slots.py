"""placeholders | small | registry | check   (default: all four)

  python3 design/slots/build_slots.py [what ...]

Delivered art is never overwritten: a file is only written while it is missing or still the placeholder this script wrote
last time (its hash is in placeholders.sha.json). `small` writes fears/ from symbols/.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import placeholders  # noqa: E402
from slots import SLOTS  # noqa: E402

APP = HERE.parents[1]
FOLDER = "assets/sprites/marg"
ROOT = APP / "static" / FOLDER
HASHES = HERE / "placeholders.sha.json"
REGISTRY = APP / "src/game/margAssets.ts"
BAR_KIT = APP / "src/game/barKit.ts"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:20]


def known():
    return json.loads(HASHES.read_text()) if HASHES.exists() else {}


def do_placeholders():
    hashes, wrote, kept = known(), 0, 0
    for slot in SLOTS:
        out = ROOT / slot.path
        if out.exists() and hashes.get(slot.path) != sha(out):
            kept += 1
            continue
        picture = getattr(placeholders, slot.draw)(slot.w, slot.h, **slot.args)
        assert picture.size == (slot.w, slot.h), slot
        out.parent.mkdir(parents=True, exist_ok=True)
        (picture.convert("RGB") if slot.opaque else picture).save(out, "WEBP", quality=88, method=4)
        hashes[slot.path] = sha(out)
        wrote += 1
    HASHES.write_text(json.dumps({slot.path: hashes[slot.path] for slot in SLOTS if slot.path in hashes}, indent=0, sort_keys=True))
    print(f"placeholders: {wrote} written, {kept} delivered files kept")
    return 0


def small(slot):
    with Image.open(ROOT / slot.path.replace("fears/", "symbols/")) as im:
        return im.convert("RGBa").resize((slot.w, slot.h), Image.LANCZOS).convert("RGBA")


def do_small():
    fears = [slot for slot in SLOTS if slot.group == "fears"]
    for slot in fears:
        out = ROOT / slot.path
        out.parent.mkdir(parents=True, exist_ok=True)
        small(slot).save(out, "WEBP", lossless=True, method=6)
    print(f"small: {len(fears)} written")
    return 0


def do_registry():
    rows, group = [], None
    for slot in SLOTS:
        if slot.key is None:
            continue
        if slot.group != group:
            group = slot.group
            rows.append(f"\t// {group}")
        rows.append(f"\t{slot.key}: {{ type: 'sprite', src: new URL('../../{FOLDER}/{slot.path}', import.meta.url).href" + (", preload: true" if slot.preload else "") + " },")
    REGISTRY.write_text("// Written by design/slots/build_slots.py from design/slots/slots.py: do not edit by hand.\nexport default {\n" + "\n".join(rows) + "\n} as const;\n")
    print(f"registry: {sum(slot.key is not None for slot in SLOTS)} keys in {REGISTRY.name}, {sum(slot.key is None for slot in SLOTS)} files in {BAR_KIT.name}")
    return 0


def on_white(im):
    page = Image.new("RGBA", im.size, "white")
    page.alpha_composite(im.convert("RGBA"))
    return page.convert("RGB")


def do_check():
    bad, hashes = [], known()
    for slot in SLOTS:
        path = ROOT / slot.path
        if not path.exists():
            bad.append(f"missing {slot.path}")
            continue
        with Image.open(path) as im:
            # the logo is cropped tight: only its width is fixed
            if im.size != (slot.w, slot.h) and not (slot.key == "maLogo" and im.width == slot.w):
                bad.append(f"{slot.path} is {im.size}, the slot is {slot.w}x{slot.h}")
            if slot.opaque and im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 250:
                bad.append(f"{slot.path} must be opaque")
        if slot.group == "fears":
            with Image.open(path) as im:
                off = max(ImageStat.Stat(ImageChops.difference(on_white(im), on_white(small(slot)))).mean)
            if off > 2:
                bad.append(f"{slot.path} is not its symbol made small any more ({off:.1f}): build_slots.py small")
    listed = {slot.path for slot in SLOTS}
    bad += [f"{path.relative_to(ROOT)} is in no slot" for path in ROOT.rglob("*") if path.is_file() and not path.name.startswith(".") and str(path.relative_to(ROOT)) not in listed]
    sources = REGISTRY.read_text() + BAR_KIT.read_text()
    bad += [f"no source line names {slot.path}" for slot in SLOTS if f"{FOLDER}/{slot.path}'" not in sources]
    left = [slot for slot in SLOTS if (ROOT / slot.path).exists() and hashes.get(slot.path) == sha(ROOT / slot.path)]
    print(f"check: {len(SLOTS)} slots, {len(SLOTS) - len(left)} delivered, {len(left)} still greybox")
    for line in bad:
        print("  FAIL", line)
    return 1 if bad else 0


if __name__ == "__main__":
    steps = {"placeholders": do_placeholders, "small": do_small, "registry": do_registry, "check": do_check}
    sys.exit(max(steps[what]() for what in (sys.argv[1:] or steps)))
