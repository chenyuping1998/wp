#!/usr/bin/env python3
"""The rigs of the two leads and the six beasts -> game files (Spine 4.3, regions only).

    /Applications/anaconda3/bin/python3 design/build_game_cast.py [knight|scribe|dragon|...] [--force] [--no-review]
    python3 design/build_game_cast.py --check      the registry matches the files that are there (part of check:design)

A rig comes with one full-canvas PNG per attachment. This keeps the clips the game plays (CLIPS) and the drawings they show,
crops every drawing to its alpha box, packs the crops of one figure into one atlas and moves each region's centre by the
crop offset: the rig draws the same pixels in the same place, in its own units. SCALE is atlas px per rig unit, one for
every figure: as large as it is ever drawn. The atlas is drawn far smaller than that on a phone, so it has mipmaps
(src/game/assets.ts) and PAD empty px round every drawing that keep the neighbours out of them.

In:   new-games/marginalia/art/cast/<who>/{canvas.json, looks.json, spine/<who>.json, spine/images/}
Out:  static/assets/castSpine43/<who>/{cast.json, cast_atlas.json, cast_atlas.webp}
      design/cast_hulls.json      the outline of every drawing, for whoever measures how far a figure reaches
      design/cast_reach.json      how far that is (design/cast_rig.mjs), written into
      src/game/castRigs.ts        the figures, their measures and their looks

Ends with the motion review of house rule B18b; --no-review is for a look at an unfinished rig. It refuses to overwrite a
cast.json that has been edited since the last export (guard).
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

from game_settings import APP, SOURCES, WORKSPACE

ART = SOURCES / "art/cast"
OUT = APP / "static/assets/castSpine43"
REGISTRY = APP / "src/game/castRigs.ts"
HASHES = APP / "design/cast_export_hashes.json"
HULLS = APP / "design/cast_hulls.json"
REACH = APP / "design/cast_reach.json"
LEADS = ("knight", "scribe")
BEASTS = ("dragon", "hare", "cat", "snail", "lion", "owl")
#: figure -> the prefix of its parts among the loaded pictures
FIGURES = {who: f"cast{who.capitalize()}_" for who in LEADS + BEASTS}
#: the clips the players ask for (src/game/castActs.ts, src/game/beastActs.ts), and the events they listen to
CLIPS = {who: ["idle", "idle_fidget", "ready_in", "ready", "ready_up", "win_big", "win_big_loop", "win_big_end", "feature_start", "dud"] for who in LEADS}
CLIPS["knight"] += ["throw", "toss", "cheer_ko", "scared"]
CLIPS["scribe"] += ["flick", "slash", "stamp", "gild"]
CLIPS |= {who: ["enter", "idle", "shake_off", "idle_worn", "brace", "hit", "taunt", "ko"] for who in BEASTS}
CLIPS["snail"] += ["shell_in", "shell_shake", "shell_crack"]
for who in ("lion", "owl"):
    CLIPS[who] += ["stage_up", "stage_up3", "yield", "yield_loop", "yield_end", "ko_skip", "ko_idle", "ko_yield"]
TIMED = {"knight": {"throw": "throw_off", "toss": "throw_off"}, "scribe": {"flick": "ink_off", "slash": "slash_hit", "stamp": "stamp_hit", "gild": "leaf_off"}}
TIMED |= {who: {"shake_off": "look_swap"} for who in BEASTS}
TIMED["snail"] = TIMED["snail"] | {"shell_crack": "badge_out"}
for who in ("lion", "owl"):
    TIMED[who] = TIMED[who] | {"stage_up": "look_swap", "stage_up3": "look_swap", "ko_skip": "look_swap", "yield": "prize_out", "ko_yield": "prize_out"}
#: atlas px per rig unit (check_cast.mjs compares it with the largest each figure is drawn)
SCALE = {"knight": 0.7, "scribe": 0.7, "dragon": 0.35, "hare": 0.35, "cat": 0.35, "snail": 0.35, "lion": 0.35, "owl": 0.35}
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
    for clip, event in TIMED.get(who, {}).items():
        if clip in have and event not in [e["name"] for e in have[clip].get("events", [])]:
            bad.append(f"{clip} has no {event} event: it could not meet the show's beat")
    skin = rig["skins"][0]["attachments"]
    for slot, atts in skin.items():
        for name, att in atts.items():
            if att.get("type", "region") != "region":
                bad.append(f"{slot}/{name} is a {att['type']}, the player draws regions only")
    if "drawOrder" in {k for a in have.values() for k in a}:
        bad.append("a clip changes the draw order, the player keeps it fixed")
    return bad


def check_looks(who, rig, looks):
    """what a look puts on has to be a drawing of the slot it is put on"""
    bad = []
    skin = rig["skins"][0]["attachments"]
    for look, worn in looks.items():
        for name, other in worn.items():
            slots = [slot for slot, atts in skin.items() if name in atts]
            if not slots:
                bad.append(f"{look}: no drawing {name}")
            elif other is not None and not all(other in skin[slot] for slot in slots):
                bad.append(f"{look}: {other} is not a drawing of {', '.join(slots)}")
    return bad


def shown(who, rig, looks):
    """the drawings a player can see: a slot's own, what a clip swaps in, what a look puts in their place"""
    used = {(s["name"], s["attachment"]) for s in rig["slots"] if s.get("attachment")}
    for clip in CLIPS[who]:
        for slot, lines in rig["animations"][clip].get("slots", {}).items():
            used |= {(slot, key["name"]) for key in lines.get("attachment", []) if key.get("name")}
    return used | {(slot, worn[name]) for slot, name in used for worn in looks.values() if worn.get(name)}


def build(who, force):
    import cv2
    import numpy as np
    from PIL import Image

    src = ART / who / "spine" / f"{who}.json"
    out = OUT / who
    known = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    if (out / "cast.json").exists() and not force and digest(out / "cast.json") != known.get(who):
        raise SystemExit(f"{who}: cast.json was changed after the last export (by the motion corrector?). Port the edits into "
                         "the source first, or run again with --force.")
    rig = json.loads(src.read_text())
    looks = json.loads((ART / who / "looks.json").read_text()) if who in BEASTS else {}
    bad = check_rig(who, rig) + check_looks(who, rig, looks)
    if bad:
        raise SystemExit(f"{who}: " + "; ".join(bad))
    images = src.parent / rig["skeleton"].get("images", "./images/")
    scale = SCALE[who]
    used = shown(who, rig, looks)
    rig["animations"] = {name: rig["animations"][name] for name in CLIPS[who]}
    skin = rig["skins"][0]["attachments"] = {slot: {n: a for n, a in atts.items() if (slot, n) in used} for slot, atts in rig["skins"][0]["attachments"].items()}
    looks = {look: {n: o for n, o in worn.items() if any(n in atts for atts in skin.values())} for look, worn in looks.items()}
    boxes, crops, sizes, hulls = {}, {}, {}, {}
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
            ys, xs = np.nonzero(alpha > 60)
            hull = cv2.convexHull(np.concatenate([np.stack([xs + dx, ys + dy], 1) for dx in (0, 1) for dy in (0, 1)]).astype(np.int32))[:, 0]
            hulls[name] = [[round((x - box[0]) / (box[2] - box[0]), 4), round((y - box[1]) / (box[3] - box[1]), 4)] for x, y in hull.tolist()]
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
    if looks:
        rig["looks"] = looks
    rig["atlasScale"] = scale
    rig["source"] = {"file": str(src.relative_to(ART)), "sha256_16": digest(src)}
    (out / "cast.json").write_text(json.dumps(rig, separators=(",", ":")))
    known[who] = digest(out / "cast.json")
    HASHES.write_text(json.dumps(known, indent=1, sort_keys=True))
    outlines = json.loads(HULLS.read_text()) if HULLS.exists() else {}
    outlines[who] = hulls
    HULLS.write_text("{\n" + ",\n".join(f'"{k}": {json.dumps(outlines[k], separators=(",", ":"))}' for k in FIGURES if k in outlines) + "\n}\n")
    print(f"{who}: {len(crops)} parts at {scale}, atlas {aw}x{ah} ({aw * ah * 4 / 1e6:.1f} MB on the card, {aw * ah * 16 / 3e6:.1f} with its mipmaps), rig {known[who]}")


def measures_text(who):
    """a figure's measures and wardrobe, kept beside its rig (cast.json) and measured from it (cast_reach.json)"""
    rig = json.loads((OUT / who / "cast.json").read_text())
    reach = json.loads(REACH.read_text()).get(who) if REACH.exists() else None
    if reach is None:
        raise SystemExit(f"{who} has not been measured: run node design/cast_rig.mjs")
    values = {"box": rig["box"], "reach": reach["reach"]} | {key: reach[key] for key in ("still", "often", "rare", "idle", "down") if key in reach} | ({"looks": rig["looks"]} if "looks" in rig else {})
    return "".join(f"\t\t{key}: {json.dumps(value)},\n" for key, value in values.items())


def registry_text():
    lines = []
    for who, prefix in FIGURES.items():
        lines.append(f"\t{who}: {{\n\t\tprefix: '{prefix}',\n\t\trig: new URL('../../assets/castSpine43/{who}/cast.json', import.meta.url).href,\n"
                     f"\t\tatlas: new URL('../../assets/castSpine43/{who}/cast_atlas.json', import.meta.url).href,\n{measures_text(who)}\t}},")
    ids = " | ".join(f"'{who}'" for who in FIGURES)
    return ("// Written by design/build_game_cast.py: the figures whose rigs are in static/assets/castSpine43. All measures are in the\n"
            "// rig's own units round the floor between its feet: [left, top, right, bottom], y down.\n"
            "type Box = readonly [number, number, number, number];\n"
            "export type CastFiles = {\n\tprefix: string;\n\trig: string;\n\tatlas: string;\n"
            "\t/** the figure as it stands */\n\tbox: Box;\n"
            "\t/** all it ever touches, in any clip but the one it comes in with, in any look, in any change from one clip to another;\n\t *  a crown that is thrown off is not in it */\n\treach: Box;\n"
            "\t/** a lead: the same by sort of clip, each with its own limit in the margin (marginLayout.ts leadIn, design/cast_rig.mjs SORTS) */\n\tstill?: Box;\n\toften?: Box;\n\trare?: Box;\n"
            "\t/** a beast: while it only breathes, in any look */\n\tidle?: Box;\n"
            "\t/** as it lies there, beaten */\n\tdown?: Box;\n"
            "\t/** what a wounded beast wears: drawing -> another one of the same slot, or none (game/beastActs.ts) */\n\tlooks?: Partial<Record<string, Record<string, string | null>>>;\n};\n"
            f"export type CastId = {ids};\n\n"
            "export const CAST_RIGS: Record<CastId, CastFiles> = {\n" + "\n".join(lines) + "\n};\n"
            "/** the beasts by slot, and from the middle of each to the middle of the next one so that they never touch, whatever both do */\n"
            f"export const CAST_BEASTS = [{', '.join(repr(who) for who in BEASTS)}] as const;\n"
            f"export const CAST_APART = {json.dumps(json.loads(REACH.read_text())['apart'])};\n")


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
            bad.append(f"{who} has no rig")
            continue
        rig = json.loads(path.read_text())
        bad += [f"{who}: {b}" for b in check_rig(who, rig) + check_looks(who, rig, rig.get("looks", {}))]
        sheet = json.loads((OUT / who / "cast_atlas.json").read_text())
        bad += [f"{who}: {n} is not in the atlas" for atts in rig["skins"][0]["attachments"].values() for n in atts if FIGURES[who] + n not in sheet["frames"]]
        card += sheet["meta"]["size"]["w"] * sheet["meta"]["size"]["h"] * 16 / 3e6
        ready.append(who)
    if bad:
        print("FAIL: cast\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    print(f"OK: cast rigs in the game: {', '.join(ready)}; their atlases take {card:.1f} MB on the card with their mipmaps")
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
        subprocess.run(["node", "design/cast_rig.mjs"], cwd=APP, check=True)
    REGISTRY.write_text(registry_text())
    print(f"registry: {REGISTRY.relative_to(APP)}")
    if "--registry" not in args and "--no-review" not in args:
        # claude-review:after-render
        import runpy

        runpy.run_path(str(WORKSPACE / "qc-hub/claude-review/render_hook.py"))["after_render"](__file__)
