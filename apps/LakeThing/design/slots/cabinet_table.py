#!/usr/bin/env python3
"""src/game/cabinet.ts against the drawings the cabinet's pictures are made from (new-games/lake-thing/art/s8/cabinet.py).

  python3 design/slots/cabinet_table.py            every number of the one against the other; FAILs on the first that differs
  python3 design/slots/cabinet_table.py --take     writes what the drawings say to cabinet_s8.json, which is what this is held to where the art
                                                   folder is not there (it says so)
  python3 design/slots/cabinet_table.py --prove    wrong tables have to be caught

Plain python: it reads the table out of cabinet.py without running the painting."""
import ast
import copy
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1]
S8 = APP.parents[2] / "new-games/lake-thing/art/s8/cabinet.py"
TAKEN = HERE / "cabinet_s8.json"
#: the first name of cabinet.py that is no size any more: from there on it paints
ENDS = "LOOK"


def drawings():
    """the tables of cabinet.py as they stand: every assignment and every small function above the colours"""
    names = {"math": math, "px": round}
    for node in ast.parse(S8.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id == ENDS for t in node.targets for x in ast.walk(t)): break
        if not isinstance(node, (ast.Assign, ast.FunctionDef)): continue
        try: exec(compile(ast.Module([node], []), str(S8), "exec"), names)
        except NameError: continue                                        # colours and paths
    return json.loads(json.dumps({key: value for key, value in names.items() if key.isupper() and not key.startswith("_") and isinstance(value, (int, float, str, list, tuple, dict))}))


def code():
    say = f"import({json.dumps((APP / 'src/game/cabinet.ts').as_uri())}).then((t) => console.log(JSON.stringify(t)))"
    return json.loads(subprocess.check_output(["node", "-e", say], text=True, stderr=subprocess.DEVNULL))


def compare(K, T):
    """what the two say differently"""
    bad = []

    def same(what, here, there):
        near = lambda a, b: abs(a - b) < 1e-6 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        if isinstance(here, (list, tuple)): ok = len(here) == len(there) and all(near(a, b) for a, b in zip(here, there))
        else: ok = near(here, there)
        if not ok: bad.append(f"{what}: the game has {here}, the drawings {there}")

    C, B, D, H, L = T["CABINET"], T["TALL"], T["DOOR"], T["HINGE"], T["LEAF"]
    same("cabinet: legs, base, frame, top, sum", [C["legs"], C["base"], C["frame"], C["top"], C["height"]], [K["LEG"], K["BASE"], K["FRAME"], K["TOP"], K["LEG"] + K["BASE"] + K["FRAME"] + K["TOP"]])
    same("cabinet: side, over, wall", [C["side"], C["over"], C["wall"]], [K["SIDE_OUT"], K["OVER"], K["WALL"]])
    same("taller: legs, base, top, slice, full, shown, sum", [B["legs"], B["base"], B["top"], B["slice"], B["full"], B["shown"], B["height"]], [K["GROW_LEG"], K["GROW_BASE"], K["GROW_TOP"], K["GROW_STEP"], K["GROW_MAX"], K["GROW_SHOW"], K["GROW_LEG"] + K["GROW_BASE"] + K["FRAME"] + K["GROW_TOP"]])
    same("the highest there is", T["HIGHEST"], K["WALL_MAX"])
    same("outline", [T["OUTLINE"][k] for k in ("width", "lip", "foot")] + [C["outline"]], [K["OUT_W"], K["OUT_LIP"], K["OUT_FOOT"], K["OUT_H"]])
    same("leg: width, foot, lean, where", [T["LEG"]["width"], T["LEG"]["foot"], T["LEG"]["lean"], T["LEG"]["end"]], [K["LEG_W"], K["LEG_FOOT"], K["LEG_LEAN"], .105 - K["SIDE_OUT"] - .01])
    same("the legs between", T["MIDDLE_LEGS"], K["MIDLEGS"])
    same("books", [T["BOOK"][k] for k in ("high", "width", "x", "step")], [K["BOOK_H"], K["BOOK_W"], K["BOOK_X"], K["BOOK_OFF"][1]])
    same("door: width, height, thick", [D["width"], D["height"], D["thick"]], [K["DOOR_W"], K["DOOR_H"], K["THICK"]])
    same("hinge: x, y", [H["x"], H["y"]], [K["HX"], K["HINGE_Y"]])
    same("leaf, pin, loose leaf", [*H["leaf"].values(), *H["pin"].values(), *H["loose"].values()], [K["LEAF_W"], K["LEAF_H"], K["PIN_W"], K["PIN_H"], K["FREE_W"], K["LEAF_H"]])
    same("where the leaves are", [L["body"], L["door"], L["loose"]], [K["FRAME_LEAF"], K["DOOR_LEAF"], K["HX"] + K["PIN_W"] / 2 + K["FREE_W"] / 2 - .006])
    same("knob", [T["KNOB"]["radius"], T["KNOB"]["x"], T["KNOB"]["y"]], [K["KNOB_R"], K["DOOR_W"] / 2 - K["KNOB_X"], K["KNOB_Y"]])
    same("a screw hole", T["HOLE"]["radius"], K["HOLE_R"])
    same("number: high, wide, wide on a door that hangs", [T["NUMBER"][k] for k in ("high", "wide", "narrow")], [K["NUM_H"], K["NUM_W"], K["NUM_W_BAD"]])
    same("label", [T["LABEL"][k] for k in ("height", "over", "figure", "paid")], [K["LABEL_H"], K["LABEL_OVER"], K["LABEL_NUM"], K["LABEL_PAID"]])
    same("dowel: size, mark, up", list(T["DOWEL"].values()), [K["DISC"], K["DISC"] * K["CROSS"], K["DISC"] * .03])
    same("stool", list(T["STOOL"].values()), [K["STOOL_W"], K["STOOL_H"], K["TAG_TILT"]])
    same("a stool's tag", [T["TAG"][k] for k in ("foot", "figure", "rim", "least")], [K["TAG_FOOT"], K["TAG_NUM"], K["TAG_PAD"], K["TAG_MIN"]])
    # what is wrong over which reel, and how each of them hangs
    same("what is wrong", T["WRONG"], [kind for kind, _ in K["WRONG"]])
    same("where the hinges are", T["HINGED"], [1 if side == "L" else -1 for _, side in K["WRONG"]])
    same("the ways a door hangs", sorted(T["HUNG"]), sorted(K["BAD"]))
    for kind, b in K["BAD"].items():
        h = T["HUNG"].get(kind)
        if h is None: continue
        same(f"{kind}: at, angle", [h["rests"]["x"], h["rests"]["y"], h["rests"]["angle"]], [*b["at"], b["deg"]])
        same(f"{kind}, low: at, angle", [h["low"]["x"], h["low"]["y"], h["low"]["angle"]], [*b["low"]["at"], b["low"].get("deg", b["deg"])])
        same(f"{kind}: knob", [h["knob"]["x"], h["knob"]["y"]], b["knob"])
        # the irons as the game puts them there (src/components/LakeDoor.svelte), against the list of the drawings: what, x, y, angle
        door = [("hole", T["HOLE"]["x"], y, 0) for y in h["holes"]] + ([("leaf", L["door"], h["leaf"], 0)] if h["leaf"] is not None else [])
        back = [("leaf", L["body"], y, 0) for y in h["held"]] + [q for o in h["loose"] for q in (("leaf", L["body"], o["y"], 0), ("free", L["loose"], o["y"] - o["down"], o["angle"]))]
        front = [("pin", H["x"], y, 0) for y in [*h["held"], *(o["y"] for o in h["loose"])]]
        for layer, mine in (("door", door), ("back", back), ("front", front)):
            tidy = lambda rows: sorted((what, *(round(v, 6) + 0.0 for v in rest)) for what, *rest in rows)
            if tidy(mine) != tidy(b[layer]): bad.append(f"{kind}, {layer}: the game has {tidy(mine)}, the drawings {tidy(b[layer])}")
    return bad


def main():
    if S8.exists():
        K, where = drawings(), "art/s8/cabinet.py"
        if "--take" in sys.argv: TAKEN.write_text(json.dumps(K, indent=1, sort_keys=True) + "\n")
        if not TAKEN.exists() or json.loads(TAKEN.read_text()) != K: sys.exit("cabinet table: FAIL cabinet_s8.json is not what art/s8/cabinet.py says now: look at what has changed, then --take")
    else: K, where = json.loads(TAKEN.read_text()), "cabinet_s8.json (the art folder is not here)"
    T = code()
    bad = compare(K, T)
    if "--prove" in sys.argv:
        def broken(change): t = copy.deepcopy(T); change(t); return compare(K, t)
        for what, change in {
            "the label goes down over the edge as far as it used to": lambda t: t["LABEL"].update(over=.04),
            "the corner's low place is its usual one": lambda t: t["HUNG"]["corner"].update(low=t["HUNG"]["corner"]["rests"]),
            "a screw hole is missing": lambda t: t["HUNG"]["fell"]["holes"].pop(),
            "a door opens to the other side": lambda t: t["HINGED"].__setitem__(4, 1),
            "the fell's hinges are at a shut door's height": lambda t: [o.update(y=math.copysign(.195, o["y"])) for o in t["HUNG"]["fell"]["loose"]],
        }.items():
            got = broken(change)
            print(f"  {'caught' if got else 'MISSED'}: {what}{' - ' + got[0][:110] if got else ''}")
            if not got: bad.append(f"not caught: {what}")
    for line in bad: print("  FAIL", line)
    print(f"cabinet table: the game against {where}, {'OK' if not bad else 'FAIL'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__": main()
