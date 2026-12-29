#!/usr/bin/env python3
"""The rigs of the two leads -> game files (Spine 4.3, regions only).

    python3 design/build_game_cast.py [host|neighbour] [--force] [--no-review]
    python3 design/build_game_cast.py --check      the registry matches the files that are there (part of check:design);
                                                   --release: and both of them are there

A rig comes with one full-canvas PNG per attachment. This keeps the clips the game plays (CLIPS) and the drawings they show,
crops every drawing to its alpha box, packs the crops of one figure into one atlas and moves each region's centre by the
crop offset: the rig draws the same pixels in the same place, in its own units. SCALE is atlas px per rig unit: as large as
it is ever drawn. The atlas is drawn far smaller than that on a phone, so it has mipmaps (src/game/assets.ts) and PAD empty
px round every drawing that keep the neighbours out of them.

In:   new-games/lake-thing/art/cast/<who>/{canvas.json, spine/<who>.json, spine/images/}
      canvas.json: "root" [x, y] = the floor between its feet, "rest" [left, top, right, bottom] = the figure as it stands,
      "height" = the man of the house as he stands, the same number for both of them
Out:  static/assets/castSpine43/<who>/{cast.json, cast_atlas.json, cast_atlas.webp}
      src/game/castRigs.ts        the figures and their measures

Whatever moves a figure as a whole (a leap, a step, a knock on the floor) is on its bone `hop`: the page takes that back where there is no room
(src/game/pageLayout.ts `travel`). cast.json gets the outline of every drawing as well, for design/check_cast_room.mjs.

One of a figure's drawings is called `torso`: components/RigView.svelte waits for it. Ends with the motion review of house
rule B18b; --no-review is for a look at an unfinished rig. It refuses to overwrite a cast.json that has been edited since
the last export (guard).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

from game_settings import APP, SOURCES, WORKSPACE

ART = SOURCES / "art/cast"
OUT = APP / "static/assets/castSpine43"
REGISTRY = APP / "src/game/castRigs.ts"
HASHES = APP / "design/cast_export_hashes.json"
#: figure -> the prefix of its parts among the loaded pictures. `host`: the main game, `neighbour`: both features
FIGURES = {who: f"cast{who.capitalize()}_" for who in ("host", "neighbour")}
#: the clips the player asks for (src/game/castActs.ts CLIPS; the game goes on without one that is missing, a release does not)
CLIPS = {who: ["idle", "idle_fidget", "ready_in", "ready", "ready_up", "lean", "lean_hold", "gasp", "miss", "nod", "cheer_s", "jam", "win_big", "win_big_loop", "win_big_end", "feature_start", "dud"] for who in FIGURES}
CLIPS["host"] += ["step_back", "lean_see", "arm_drop"]
CLIPS["neighbour"] += ["measure", "doze"]
#: atlas px per rig unit
SCALE = {"host": 0.7, "neighbour": 0.7}
#: atlas px, on every side of a drawing
PAD = 4
WIDTHS = (512, 768, 1024, 1536, 2048)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def pack_into(sizes, width):
    """every drawing in the free corner where it leaves the least over (maximal rectangles)"""
    free, pos, bottom = [(0, 0, width, 1 << 20)], {}, 0
    for n in sorted(sizes, key=lambda n: (-max(sizes[n]), -min(sizes[n]), n)):
        w, h = sizes[n]
        fits = [(y + h, min(fw - w, fh - h), x, y) for x, y, fw, fh in free if fw >= w and fh >= h]
        if not fits:
            return None
        _, _, x, y = min(fits)
        pos[n] = (x, y)
        bottom = max(bottom, y + h)
        cut = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                cut.append((fx, fy, fw, fh))
                continue
            if x > fx: cut.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: cut.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: cut.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: cut.append((fx, y + h, fw, fy + fh - y - h))
        cut = sorted(set(cut))
        free = [a for a in cut if not any(b != a and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] for b in cut)]
    return pos, (width, (bottom + 3) // 4 * 4)


def pack(sizes):
    found = [p for p in (pack_into(sizes, w) for w in WIDTHS) if p]
    return min(found, key=lambda p: (p[1][0] * p[1][1] * (1 if max(p[1]) <= 2048 else 9), p[1][1]))


def check_rig(who, rig):
    bad = []
    if not rig["skeleton"]["spine"].startswith("4.3."):
        bad.append(f"Spine {rig['skeleton']['spine']}, the player reads 4.3")
    have = rig["animations"]
    bad += [f"no clip {c}" for c in CLIPS[who] if c not in have]
    skin = rig["skins"][0]["attachments"]
    for slot, atts in skin.items():
        for name, att in atts.items():
            if att.get("type", "region") != "region":
                bad.append(f"{slot}/{name} is a {att['type']}, the player draws regions only")
    parents = {b["name"]: b.get("parent") for b in rig["bones"]}
    if "hop" not in parents:
        bad.append("no bone `hop`, the one that moves the figure as a whole")
    else:
        root = next(name for name, parent in parents.items() if parent is None)
        whole = {name for name, parent in parents.items() if name == root or (parent == "hop" and name in ("body", "torso"))}
        bad += [f"{clip} moves the whole figure with `{name}`: that is for `hop`" for clip in CLIPS[who] if clip in have for name, lines in have[clip].get("bones", {}).items()
                if name in whole and any(k in lines for k in ("translate", "translatex", "translatey"))]
    if "drawOrder" in {k for a in have.values() for k in a}:
        bad.append("a clip changes the draw order, the player keeps it fixed")
    return bad


def shown(who, rig):
    """the drawings a player can see: a slot's own, and what a clip swaps in"""
    used = {(s["name"], s["attachment"]) for s in rig["slots"] if s.get("attachment")}
    for clip in CLIPS[who]:
        for slot, lines in rig["animations"][clip].get("slots", {}).items():
            used |= {(slot, key["name"]) for key in lines.get("attachment", []) if key.get("name")}
    return used


def outline(alpha):
    """the hull of what is painted, in shares of the picture from its top left corner: where it reaches furthest, in 48 directions"""
    import numpy as np

    ys, xs = np.nonzero(alpha > 40)
    rows = np.unique(ys)
    left = np.minimum.reduceat(xs, np.searchsorted(ys, rows))
    right = np.maximum.reduceat(xs, np.searchsorted(ys, rows)) + 1
    points = np.concatenate([np.c_[side, rows + down] for side in (left, right) for down in (0, 1)]).astype(float)
    turns = np.arange(48) * math.pi / 24
    best = np.argmax(points @ np.stack([np.cos(turns), np.sin(turns)]), axis=0)
    h, w = alpha.shape
    return [[round(x / w, 4), round(y / h, 4)] for x, y in dict.fromkeys(map(tuple, points[best].tolist()))]


def build(who, force):
    import numpy as np
    from PIL import Image

    src = ART / who / "spine" / f"{who}.json"
    out = OUT / who
    known = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    if (out / "cast.json").exists() and not force and digest(out / "cast.json") != known.get(who):
        raise SystemExit(f"{who}: cast.json was changed after the last export (by the motion corrector?). Port the edits into "
                         "the source first, or run again with --force.")
    rig = json.loads(src.read_text())
    bad = check_rig(who, rig)
    if bad:
        raise SystemExit(f"{who}: " + "; ".join(bad))
    images = src.parent / rig["skeleton"].get("images", "./images/")
    scale = SCALE[who]
    used = shown(who, rig)
    rig["animations"] = {name: rig["animations"][name] for name in CLIPS[who]}
    skin = rig["skins"][0]["attachments"] = {slot: {n: a for n, a in atts.items() if (slot, n) in used} for slot, atts in rig["skins"][0]["attachments"].items()}
    boxes, crops, sizes = {}, {}, {}
    for atts in skin.values():
        for name, att in atts.items():
            if name in boxes:
                continue
            im = Image.open(images / (att.get("path", name) + ".png")).convert("RGBA")
            if im.size != (att["width"], att["height"]):
                raise SystemExit(f"{who}: {name} is {im.size}, the rig says {att['width']}x{att['height']}")
            alpha = np.asarray(im.getchannel("A"))
            ys, xs = np.nonzero(alpha > 4)
            x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            # whole atlas px round the middle of what is painted, so that nothing is stretched
            w, h = math.ceil((x1 - x0) * scale) + 2 * PAD, math.ceil((y1 - y0) * scale) + 2 * PAD
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            box = (cx - w / scale / 2, cy - h / scale / 2, cx + w / scale / 2, cy + h / scale / 2)
            boxes[name] = (box, im.size)
            rim = math.ceil(max(0, -box[0], -box[1], box[2] - im.width, box[3] - im.height)) + 1
            wide = Image.new("RGBA", (im.width + 2 * rim, im.height + 2 * rim), (0, 0, 0, 0))
            wide.paste(im, (rim, rim))
            # scaled on premultiplied colour: no dark or white fringe comes in from the empty pixels
            crops[name] = wide.convert("RGBa").resize((w, h), Image.LANCZOS, box=tuple(v + rim for v in box)).convert("RGBA")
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
            att["width"], att["height"] = round(bx1 - bx, 4), round(by1 - by, 4)
            corner1 = turn(-(bx1 - bx) / 2, (by1 - by) / 2)
            worst = max(worst, math.hypot(att["x"] + corner1[0] - before[0], att["y"] + corner1[1] - before[1]))
    if worst > 0.01:
        raise SystemExit(f"{who}: a part moved {worst:.3f} units while it was cropped")
    out.mkdir(parents=True, exist_ok=True)
    atlas.save(out / "cast_atlas.webp", quality=92, alpha_quality=100, method=6)
    (out / "cast_atlas.json").write_text(json.dumps({"frames": frames, "meta": {
        "app": "build_game_cast.py", "image": "cast_atlas.webp", "format": "RGBA8888", "size": {"w": aw, "h": ah}, "scale": "1"}}, indent=1))
    rig["skeleton"]["images"] = ""
    canvas = json.loads((ART / who / "canvas.json").read_text())
    (rx, ry), (x0, y0, x1, y1) = canvas["root"], canvas["rest"]
    rig["box"] = [x0 - rx, y0 - ry, x1 - rx, y1 - ry]
    rig["height"] = canvas["height"]
    rig["hulls"] = {name: outline(np.asarray(crop.getchannel("A"))) for name, crop in crops.items()}
    rig["atlasScale"] = scale
    rig["source"] = {"file": str(src.relative_to(ART)), "sha256_16": digest(src)}
    (out / "cast.json").write_text(json.dumps(rig, separators=(",", ":")))
    known[who] = digest(out / "cast.json")
    HASHES.write_text(json.dumps(known, indent=1, sort_keys=True))
    print(f"{who}: {len(crops)} parts at {scale}, atlas {aw}x{ah} ({aw * ah * 4 / 1e6:.1f} MB on the card, {aw * ah * 16 / 3e6:.1f} with its mipmaps), rig {known[who]}")


def registry_text():
    """a figure's measures are kept beside its rig (cast.json)"""
    lines = []
    for who, prefix in FIGURES.items():
        path = OUT / who / "cast.json"
        if path.exists():
            files = "".join(f"\t\t{key}: new URL('../../assets/castSpine43/{who}/{name}', import.meta.url).href,\n" for key, name in (("rig", "cast.json"), ("atlas", "cast_atlas.json")))
            rig = json.loads(path.read_text())
            lines.append(f"\t{who}: {{\n{files}\t\tprefix: '{prefix}',\n\t\tbox: {json.dumps(rig['box'])},\n\t\theight: {json.dumps(rig['height'])},\n\t}},\n")
    return ("/**\n * The figures that move: which rig file, which pictures, how it stands. Written by design/build_game_cast.py from the\n"
            " * delivered rigs; one that is not there yet is a plain stand-in (components/Figure.svelte).\n *\n"
            " * `box`: in units of its rig, [left, top, right, bottom] round the middle between its feet. `height`: the man of the house in those units,\n"
            " * for both of them: a page says how high he is on it.\n */\n"
            f"export type CastId = {' | '.join(repr(who) for who in FIGURES)};\n"
            "export type CastRigFiles = { rig: string; atlas: string; prefix: string; box: readonly [number, number, number, number]; height: number };\n"
            "export const CAST_RIGS: Partial<Record<CastId, CastRigFiles>> = {" + ("\n" + "".join(lines) if lines else "") + "};\n")


def check():
    bad = []
    if not REGISTRY.exists() or REGISTRY.read_text() != registry_text():
        bad.append("src/game/castRigs.ts does not list the rigs that are in static/assets/castSpine43: run design/build_game_cast.py --registry")
    if OUT.exists():
        for path in OUT.rglob("*"):
            if path.is_file() and not path.name.startswith(".") and (path.parent.name not in FIGURES or path.name not in ("cast.json", "cast_atlas.json", "cast_atlas.webp")):
                bad.append(f"{path.relative_to(APP)} is read by nobody (design/build_game_cast.py writes cast.json, cast_atlas.json and cast_atlas.webp)")
    ready, card = [], 0
    for who in FIGURES:
        path = OUT / who / "cast.json"
        if not path.exists():
            if "--release" in sys.argv:
                bad.append(f"{who} has no rig")
            continue
        rig = json.loads(path.read_text())
        bad += [f"{who}: {b}" for b in check_rig(who, rig)]
        sheet = json.loads((OUT / who / "cast_atlas.json").read_text())
        bad += [f"{who}: {n} is not in the atlas" for atts in rig["skins"][0]["attachments"].values() for n in atts if FIGURES[who] + n not in sheet["frames"]]
        card += sheet["meta"]["size"]["w"] * sheet["meta"]["size"]["h"] * 16 / 3e6
        ready.append(who)
    if bad:
        print("FAIL: cast\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    print(f"OK: cast rigs in the game: {', '.join(ready) or 'none yet (plain stand-ins)'}; their atlases take {card:.1f} MB on the card with their mipmaps")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--check" in args:
        sys.exit(check())
    if "--registry" not in args:
        for who in [a for a in args if not a.startswith("--")] or list(FIGURES):
            if who not in FIGURES:
                raise SystemExit(f"unknown figure {who} (known: {', '.join(FIGURES)})")
            build(who, "--force" in args)
    REGISTRY.write_text(registry_text())
    print(f"registry: {REGISTRY.relative_to(APP)}")
    if "--registry" not in args and "--no-review" not in args:
        # the review of the motions that every build of a rig ends with; without it the build is not finished
        import runpy

        hooks = sorted(WORKSPACE.glob("qc-hub/*/render_hook.py"))
        if len(hooks) != 1:
            raise SystemExit(f"the motion review was not started: {len(hooks)} render_hook.py found")
        runpy.run_path(str(hooks[0]))["after_render"](__file__)
