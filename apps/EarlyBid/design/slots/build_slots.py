"""placeholders | registry | doc | check  (default: all four)

  /Applications/anaconda3/envs/math-sdk/bin/python design/slots/build_slots.py [what ...]

Delivered art is never overwritten: a file is only (re)written while it is still the placeholder this script wrote
last time (its hash is in placeholders.sha.json) or does not exist.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import placeholders  # noqa: E402
from slots import SLOTS  # noqa: E402

APP = HERE.parents[1]
ROOT = APP / "static/assets/sprites/swan"
HASHES = HERE / "placeholders.sha.json"
REGISTRY = APP / "src/game/swanAssets.ts"
DOC = Path("/Users/stone/stake-engine/new-games/early-bid/ASSET_SLOTS.md")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:20]


def do_placeholders():
    known = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    wrote = kept = 0
    for slot in SLOTS:
        out = ROOT / slot.path
        if out.exists() and known.get(slot.path) != sha(out):
            kept += 1
            continue
        im = getattr(placeholders, slot.draw)(slot.w, slot.h, **slot.args)
        assert im.size == (slot.w, slot.h), slot
        out.parent.mkdir(parents=True, exist_ok=True)
        (im.convert("RGB") if slot.opaque else im).save(out, "WEBP", quality=90, method=4)
        known[slot.path] = sha(out)
        wrote += 1
    HASHES.write_text(json.dumps(known, indent=0, sort_keys=True))
    print(f"placeholders: {wrote} written, {kept} delivered files kept")


def still_placeholder():
    known = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    return [s for s in SLOTS if (ROOT / s.path).exists() and known.get(s.path) == sha(ROOT / s.path)]


def do_registry():
    rows, group = [], None
    for slot in SLOTS:
        if slot.key.startswith("tl"):
            continue  # the bet bar's own table: src/game/barKit.ts
        if slot.group != group:
            group = slot.group
            rows.append(f"\t// {group}")
        rows.append(f"\t{slot.key}: {{ type: 'sprite', src: new URL('../../assets/sprites/swan/{slot.path}', import.meta.url).href" + (", preload: true" if slot.preload else "") + " },")
    REGISTRY.write_text("// Written by design/slots/build_slots.py from design/slots/slots.py: do not edit by hand.\nexport default {\n" + "\n".join(rows) + "\n} as const;\n")
    print(f"registry: {REGISTRY.name}, {sum(1 for s in SLOTS if not s.key.startswith('tl'))} keys (+ {sum(1 for s in SLOTS if s.key.startswith('tl'))} in barKit.ts)")


def do_doc():
    text = DOC.read_text() if DOC.exists() else "<!-- slots:start --><!-- slots:end -->"
    out, group = [], None
    for slot in SLOTS:
        if slot.group != group:
            group = slot.group
            out.append(f"\n### {group}\n\n| file | px | what, anchor, nine-slice | used by | key |\n|---|---|---|---|---|")
        out.append(f"| `{slot.path}` | {slot.w}×{slot.h}{' opaque' if slot.opaque else ''} | {slot.note} | {slot.used} | `{slot.key}` |")
    a, b = text.index("<!-- slots:start -->") + len("<!-- slots:start -->"), text.index("<!-- slots:end -->")
    DOC.write_text(text[:a] + "\n" + "\n".join(out) + "\n\n" + text[b:])
    print(f"doc: {DOC}")


def do_check():
    bad = []
    for slot in SLOTS:
        p = ROOT / slot.path
        if not p.exists():
            bad.append(f"missing {slot.path}")
            continue
        with Image.open(p) as im:
            if im.size != (slot.w, slot.h) and slot.key != "swLogo":
                bad.append(f"{slot.path} is {im.size}, the slot is {slot.w}x{slot.h}")
            if slot.opaque and im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 250:
                bad.append(f"{slot.path} must be opaque")
            if not slot.opaque and im.mode != "RGBA" and not slot.path.startswith(("cells/", "seats/box", "board/rail")):  # these may fill their square
                bad.append(f"{slot.path} has no transparency")
    listed = {s.path for s in SLOTS}
    extra = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and not p.name.startswith(".") and str(p.relative_to(ROOT)) not in listed]
    bad += [f"{e} is in no slot" for e in extra]
    text = "".join((APP / "src/game" / f).read_text() for f in ("swanAssets.ts", "barKit.ts"))
    bad += [f"{s.key}: no source line names swan/{s.path}" for s in SLOTS if f"assets/sprites/swan/{s.path}'" not in text]
    left = still_placeholder()
    print(f"check: {len(SLOTS)} slots, {len(SLOTS) - len(left)} delivered, {len(left)} still placeholder")
    for b in bad:
        print("  FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    what = sys.argv[1:] or ["placeholders", "registry", "doc", "check"]
    code = 0
    for w in what:
        code |= {"placeholders": do_placeholders, "registry": do_registry, "doc": do_doc, "check": do_check}[w]() or 0
    sys.exit(code)
