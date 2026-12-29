#!/usr/bin/env python3
"""The two cast rigs -> game files (Spine 4.3, spine-motion-kit output).

    /Applications/anaconda3/bin/python3 design/build_game_cast.py [auctioneer|swan] [--force] [--no-review]
    python3 design/build_game_cast.py --check      the registry matches the files that are there (part of check:design)

The kit writes one full-canvas PNG per attachment. This crops every attachment to its alpha box, packs the crops of one
figure into one atlas at ATLAS_SCALE and moves each region's centre by the crop offset: the rig draws the same pixels in the
same place, in its own units. src/game/castRigs.ts (generated) lists the figures that are there; a figure that is not in it
is drawn as its placeholder picture (components/Cast.svelte).

In:   new-games/early-bid/art/cast/<who>/spine/<who>.json + images/
Out:  static/assets/castSpine43/<who>/{cast.json, cast_atlas.json, cast_atlas.webp}, src/game/castRigs.ts

Ends with the motion review of house rule B18b (qc-hub/claude-review); --no-review is for a look at an unfinished rig. It
refuses to overwrite a cast.json that the motion-correction hub has edited since the last export (guard).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
ART = APP.parents[2] / "new-games/early-bid/art/cast"
OUT = APP / "static/assets/castSpine43"
REGISTRY = APP / "src/game/castRigs.ts"
HASHES = APP / "design/cast_export_hashes.json"
FIGURES = {"auctioneer": "castMg_", "swan": "castFg_"}
#: the clips the player asks for (src/game/castActs.ts); `sold` is the swan's word for gavel_slam
CLIPS = ["idle", "idle_fidget", "ready_in", "ready", "ready_up", "react_small", "gaze", "gaze_dud", "win_big", "win_big_loop",
         "win_big_end", "feature_start", "settle"]
STRIKE = {"auctioneer": "gavel_slam", "swan": "sold"}
#: GOING... GOING...: only she has a paddle to hold up
OWN = {"auctioneer": [], "swan": ["bid_up", "bid_hold"]}
#: atlas px per rig unit. The figure is ~1500 units tall and at most ~840 px on a 1920x1080 screen
ATLAS_SCALE = 0.6
PAD, GAP, ATLAS_W = 3, 2, 1024


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def pack(sizes):
    """shelves, tallest first"""
    pos, x, y, shelf = {}, 0, 0, 0
    for n in sorted(sizes, key=lambda n: (-sizes[n][1], -sizes[n][0], n)):
        w, h = sizes[n]
        if x + w > ATLAS_W:
            x, y, shelf = 0, y + shelf + GAP, 0
        pos[n] = (x, y)
        x, shelf = x + w + GAP, max(shelf, h)
    return pos, (ATLAS_W, (y + shelf + 3) // 4 * 4)


def check_rig(who, rig):
    bad = []
    if not rig["skeleton"]["spine"].startswith("4.3."):
        bad.append(f"Spine {rig['skeleton']['spine']}, the player reads 4.3")
    have = rig["animations"]
    bad += [f"no clip {c}" for c in [*CLIPS, STRIKE[who], *OWN[who]] if c not in have]
    if STRIKE[who] in have and "gavel_hit" not in [e["name"] for e in have[STRIKE[who]].get("events", [])]:
        bad.append(f"{STRIKE[who]} has no gavel_hit event: the strike could not meet the board's")
    for slot, atts in rig["skins"][0]["attachments"].items():
        for name, att in atts.items():
            if att.get("type", "region") != "region":
                bad.append(f"{slot}/{name} is a {att['type']}, the player draws regions only")
    if "drawOrder" in {k for a in have.values() for k in a}:
        bad.append("a clip changes the draw order, the player keeps it fixed")
    return bad


def build(who, force):
    from PIL import Image

    src = ART / who / "spine" / f"{who}.json"
    out = OUT / who
    known = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    if (out / "cast.json").exists() and not force and digest(out / "cast.json") != known.get(who):
        raise SystemExit(f"{who}: cast.json was changed after the last export (motion-correction hub?). Port the edits into "
                         "the source first, or run again with --force.")
    rig = json.loads(src.read_text())
    bad = check_rig(who, rig)
    if bad:
        raise SystemExit(f"{who}: " + "; ".join(bad))
    images = src.parent / rig["skeleton"].get("images", "./images/")
    skin = rig["skins"][0]["attachments"]
    boxes, crops, sizes = {}, {}, {}
    for atts in skin.values():
        for name, att in atts.items():
            if name in boxes:
                continue
            im = Image.open(images / (att.get("path", name) + ".png")).convert("RGBA")
            if im.size != (att["width"], att["height"]):
                raise SystemExit(f"{who}: {name} is {im.size}, the rig says {att['width']}x{att['height']}")
            x0, y0, x1, y1 = im.getchannel("A").point(lambda a: 255 if a > 4 else 0).getbbox()
            box = (max(0, x0 - PAD), max(0, y0 - PAD), min(im.width, x1 + PAD), min(im.height, y1 + PAD))
            boxes[name] = (box, im.size)
            w, h = (max(1, round((box[2] - box[0]) * ATLAS_SCALE)), max(1, round((box[3] - box[1]) * ATLAS_SCALE)))
            # scaled on premultiplied colour: no dark or white fringe comes in from the empty pixels
            crops[name] = im.crop(box).convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
            sizes[name] = (w, h)
    pos, (aw, ah) = pack(sizes)
    atlas = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
    frames = {}
    for name, crop in crops.items():
        atlas.paste(crop, pos[name])
        (x, y), (w, h) = pos[name], sizes[name]
        frames[FIGURES[who] + name] = {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": False,
                                       "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}, "sourceSize": {"w": w, "h": h}}
    worst = 0.0
    for atts in skin.values():
        for name, att in atts.items():
            (bx, by, bx1, by1), (iw, ih) = boxes[name]
            t = math.radians(att.get("rotation", 0))
            turn = lambda x, y: (x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t))
            corner0 = turn(bx - iw / 2, ih / 2 - by)
            before = (att.get("x", 0) + corner0[0], att.get("y", 0) + corner0[1])
            dx, dy = turn((bx + bx1) / 2 - iw / 2, ih / 2 - (by + by1) / 2)
            att["x"], att["y"] = round(att.get("x", 0) + dx, 4), round(att.get("y", 0) + dy, 4)
            att["width"], att["height"] = bx1 - bx, by1 - by
            corner1 = turn(-(bx1 - bx) / 2, (by1 - by) / 2)
            worst = max(worst, math.hypot(att["x"] + corner1[0] - before[0], att["y"] + corner1[1] - before[1]))
    if worst > 0.01:
        raise SystemExit(f"{who}: a part moved {worst:.3f} units while it was cropped")
    out.mkdir(parents=True, exist_ok=True)
    atlas.save(out / "cast_atlas.webp", quality=92, alpha_quality=100, method=6)
    (out / "cast_atlas.json").write_text(json.dumps({"frames": frames, "meta": {
        "app": "build_game_cast.py", "image": "cast_atlas.webp", "format": "RGBA8888", "size": {"w": aw, "h": ah}, "scale": "1"}}, indent=1))
    rig["skeleton"]["images"] = ""
    rig["source"] = {"file": str(src.relative_to(ART)), "sha256_16": digest(src)}
    (out / "cast.json").write_text(json.dumps(rig, separators=(",", ":")))
    known[who] = digest(out / "cast.json")
    HASHES.write_text(json.dumps(known, indent=1, sort_keys=True))
    print(f"{who}: {len(crops)} parts, atlas {aw}x{ah} ({aw * ah * 4 / 1e6:.1f} MB on the card), rig {known[who]}")


def registry_text():
    lines = []
    for who, prefix in FIGURES.items():
        there = all((OUT / who / f).exists() for f in ("cast.json", "cast_atlas.json", "cast_atlas.webp"))
        lines.append(f"\t{who}: " + (
            f"{{\n\t\tprefix: '{prefix}',\n\t\trig: new URL('../../assets/castSpine43/{who}/cast.json', import.meta.url).href,\n"
            f"\t\tatlas: new URL('../../assets/castSpine43/{who}/cast_atlas.json', import.meta.url).href,\n\t}}" if there else "null") + ",")
    return ("// Written by design/build_game_cast.py: the figures whose rig is in static/assets/castSpine43. null = not delivered, the\n"
            "// placeholder picture stands there (components/Cast.svelte).\n"
            "export type CastFiles = { prefix: string; rig: string; atlas: string };\n\n"
            "export const CAST_RIGS: Record<'auctioneer' | 'swan', CastFiles | null> = {\n" + "\n".join(lines) + "\n};\n")


def check():
    bad = []
    if not REGISTRY.exists() or REGISTRY.read_text() != registry_text():
        bad.append("src/game/castRigs.ts does not list the rigs that are in static/assets/castSpine43: run design/build_game_cast.py --registry")
    if OUT.exists():
        for path in OUT.rglob("*"):
            if path.is_file() and not path.name.startswith(".") and (path.parent.name not in FIGURES or path.name not in ("cast.json", "cast_atlas.json", "cast_atlas.webp")):
                bad.append(f"{path.relative_to(APP)} is read by nobody (design/build_game_cast.py writes cast.json, cast_atlas.json and cast_atlas.webp)")
    ready = []
    for who in FIGURES:
        path = OUT / who / "cast.json"
        if path.exists():
            rig = json.loads(path.read_text())
            bad += [f"{who}: {b}" for b in check_rig(who, rig)]
            atlas = json.loads((OUT / who / "cast_atlas.json").read_text())["frames"]
            bad += [f"{who}: {n} is not in the atlas" for atts in rig["skins"][0]["attachments"].values() for n in atts if FIGURES[who] + n not in atlas]
            ready.append(who)
    if bad:
        print("FAIL: cast\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    print(f"OK: cast rigs in the game: {', '.join(ready) or 'none yet, both figures are placeholder pictures'}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--check" in args:
        sys.exit(check())
    if "--registry" not in args:
        for who in [a for a in args if not a.startswith("--")] or [w for w in FIGURES if (ART / w / "spine" / f"{w}.json").exists()]:
            if who not in FIGURES:
                raise SystemExit(f"unknown figure {who} (known: {', '.join(FIGURES)})")
            build(who, "--force" in args)
    REGISTRY.write_text(registry_text())
    print(f"registry: {REGISTRY.relative_to(APP)}")
    if "--registry" not in args and "--no-review" not in args:
        # claude-review:after-render
        import runpy

        runpy.run_path(str(APP.parents[2] / "qc-hub/claude-review/render_hook.py"))["after_render"](__file__)
