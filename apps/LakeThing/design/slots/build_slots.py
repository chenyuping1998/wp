"""placeholders | registry | check [--release] | list | memory   (default: the first three; --release: no greybox picture may be left)

  python3 design/slots/build_slots.py [what ...]

Delivered art is never overwritten: a file is only written while it is missing or still the placeholder this script wrote
last time (its hash is in placeholders.sha.json).
"""
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import placeholders  # noqa: E402
from slots import SLOTS  # noqa: E402

APP = HERE.parents[1]
FOLDER = "assets/sprites/lake"
ROOT = APP / "static" / FOLDER
HASHES = HERE / "placeholders.sha.json"
REGISTRY = APP / "src/game/lakeAssets.ts"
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


def do_check():
    bad, hashes = [], known()
    for slot in SLOTS:
        path = ROOT / slot.path
        if not path.exists():
            bad.append(f"missing {slot.path}")
            continue
        with Image.open(path) as im:
            # the logo is cropped tight: only its width is fixed
            if im.size != (slot.w, slot.h) and not (slot.key == "lkLogo" and im.width == slot.w):
                bad.append(f"{slot.path} is {im.size}, the slot is {slot.w}x{slot.h}")
            if slot.opaque and im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 250:
                bad.append(f"{slot.path} must be opaque")
    listed = {slot.path for slot in SLOTS}
    bad += [f"{path.relative_to(ROOT)} is in no slot" for path in ROOT.rglob("*") if path.is_file() and not path.name.startswith(".") and str(path.relative_to(ROOT)) not in listed]
    sources = REGISTRY.read_text() + BAR_KIT.read_text()
    bad += [f"no source line names {slot.path}" for slot in SLOTS if f"{FOLDER}/{slot.path}'" not in sources]
    left = [slot for slot in SLOTS if (ROOT / slot.path).exists() and hashes.get(slot.path) == sha(ROOT / slot.path)]
    print(f"check: {len(SLOTS)} slots, {len(SLOTS) - len(left)} delivered, {len(left)} still greybox")
    if "--release" in sys.argv and left:
        bad.append(f"{len(left)} slots still hold a greybox picture: {', '.join(slot.path for slot in left[:6])} ...")
    for line in bad:
        print("  FAIL", line)
    return 1 if bad else 0


def do_list():
    print(json.dumps([{key: value for key, value in asdict(slot).items() if key in ("key", "path", "w", "h", "group", "opaque", "preload")} for slot in SLOTS]))
    return 0


#: house rule G10: what an iPhone 12 sized page may use of memory altogether, MB (phone_memory_probe.py BUDGET), measured on a package
G10 = {"idle": 1150, "a panel open": 1250, "after three spins": 1350}


def do_memory():
    """what the pictures take on the graphics card: 4 bytes a px, a third more with mipmaps: the cabinet's have them (src/game/assets.ts), like the cast's atlases"""
    mb = lambda some: sum(slot.w * slot.h * 4 * (4 / 3 if (slot.key or "").startswith("lkLake_") else 1) for slot in some) / 2**20
    # the panels of the page draw these, not the stage (src/game/stateApp.ts PAGES_ONLY)
    stage = [slot for slot in SLOTS if not (slot.key or "").startswith(("lkCard_", "lkBoost"))]
    groups = {}
    for slot in SLOTS:
        groups.setdefault(slot.group, []).append(slot)
    for name, some in groups.items():
        print(f"{name:>16}: {len(some):3} slots {mb(some):7.1f} MB, {mb([slot for slot in some if slot.preload]):6.1f} of it at the start")
    first = [slot for slot in stage if slot.preload]
    print(f"every slot       {len(SLOTS):3} slots {mb(SLOTS):7.1f} MB")
    print(f"the stage        {len(stage):3} slots {mb(stage):7.1f} MB, {mb(first):.1f} of it at the start, the rest with the features and the big wins")
    for shape, other in (("an upright page", "_wide"), ("a wide page", "_tall")):
        shown = [slot for slot in stage if f"{other}." not in slot.path and not (other == "_tall" and slot.path.startswith("scenes/low_"))]
        print(f"{shape:16} never draws the other one's rooms: {mb(shown):.1f} MB, {mb([slot for slot in shown if slot.preload]):.1f} at the start")
    print("house rule G10 has no limit for the pictures alone; the whole page may use " + ", ".join(f"{value} MB {name}" for name, value in G10.items()) + ": to be measured on the package")
    return 0


if __name__ == "__main__":
    steps = {"placeholders": do_placeholders, "registry": do_registry, "check": do_check}
    wanted = [arg for arg in sys.argv[1:] if not arg.startswith("--")] or list(steps)
    sys.exit(max({**steps, "list": do_list, "memory": do_memory}[what]() for what in wanted))
