"""Every picture of the game, in one table.

  build_slots.py placeholders   greybox pictures (never over delivered art)
  build_slots.py registry       src/game/lakeAssets.ts (keys -> files)
  build_slots.py check          files exist, sizes match, nothing on disk that is in no slot
  build_slots.py list           the table as JSON
  cabinet_art.py                the cabinet and what it is printed on, final (art/s8)

`path` is below static/assets/sprites/lake/. Real art goes in by file name alone: same path, same size, and the code does
not change. `draw` names a recipe in placeholders.py. A slot whose key is None is registered elsewhere (src/game/barKit.ts).
The pictures on the wall over the board have their sizes from src/game/cabinet.ts, those that move behind the board from
src/game/sceneArt.ts (design/layout_table.mjs --art).
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Slot:
    key: str | None
    path: str
    w: int
    h: int
    group: str
    draw: str
    args: dict = field(default_factory=dict)
    #: fills its rectangle: no transparency
    opaque: bool = False
    #: False: fetched after the first screen
    preload: bool = True


SLOTS: list[Slot] = []
#: name -> [width, height] of a picture on the wall, px
WALL = json.loads(subprocess.check_output(["node", str(Path(__file__).resolve().parents[1] / "layout_table.mjs"), "--art"], text=True))

SYMBOLS = ["H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4", "L5", "B", "J", "S"]
#: these are not greybox any more: painted by cabinet_art.py, like everything on the wall over the board
DRAWN = ("H1", "B", "S")
MODES = ["tipoff", "twologs", "holdstill", "thisbig", "endtoend", "evenbigger"]


def add(group, key, path, w, h, draw, opaque=False, preload=True, **args):
    SLOTS.append(Slot(key, path + ".webp", w, h, group, draw, args, opaque, preload))


# ── the board ────────────────────────────────────────────────────────────────────────────────────────────────────
# the part (B) and the bag of screws (J) carry a number: the clean field it stands on is VALUE_FIELD in src/game/constants.ts
for name in SYMBOLS:
    add("symbols", f"lk{name}", f"symbols/{name.lower()}", 512, 512, "cabinet_art" if name in DRAWN else "symbol", name=name)
# the drawn acts (house rule C1b): drawings 2 to 7 of 8. The resting picture is the first and the last one and lies at 80 % in the middle of
# an act's canvas, so that the act may reach a quarter past it. The bag's last one is the torn bag, jam/burst
for name in ("H1", "H2", "H3", "H4", "H5", "B", "J", "S"):
    for f in range(2, 8):
        add("symbol acts", f"lkAct_{name.lower()}_f{f}", f"acts/{name.lower()}_f{f}", 384, 384, "act", name=name, f=f)
for name, tone in [("high", "#c9d0d3"), ("low", "#d9dee0"), ("part", "#e8ebec"), ("bag", "#b9c2c6"), ("scatter", "#a9b4b9"), ("empty", "#cfd5d8")]:
    add("cells", f"lkCell_{name}", f"cells/cell_{name}", 320, 320, "cell", tone=tone)
add("board", "lkBoardFrame", "board/frame", 1200, 900, "frame")

# ── the wall over the board: six places, one over every reel, all of it from the frame's edge upwards ───────────────
# all of it is painted by cabinet_art.py; how the parts are put together is in src/game/cabinet.ts
def part(name, slot=None): add("wall", f"lkLake_{name}", f"lake/{name}", *WALL[slot or name], "cabinet_art")


# the pencil lines of an empty place: white, the code gives them the colour of the pencil on this wall
part("outline")
part("outline_lit", "outline")
# the frame of one section and the dark inside of it: the three join, an end is thicker by its side
part("cab_left", "frame_end")
part("cab_mid", "frame")
part("cab_right", "frame_end")
# one board, over the frame and under it; TALLER THAN THE DOOR makes it lower. One leg, upright; its top is behind the board
part("base")
part("leg")
# TALLER THAN THE DOOR, between frame and base board: the plain body, and the slices that lie on it. Both are stretched in height
part("stack")
part("slice")
# one door for all six, without anything on it; its shape in white, for its light, its thickness and what presses it back; its knob
part("door")
part("door_lit", "door")
part("handle")
# a hinge that holds: one leaf of it (its pin is a plain bar, drawn by the code). The leaf that has come off, its holes empty. A screw hole
part("hinge")
part("leaf")
part("holes")
# a book of instructions: under the end that has no leg lie two of them
part("wedge")
part("dowel")
part("stool")
# two slips of paper that are stretched to what is written on them: corners of 40 and 56 px stay whole
part("tag")
part("label")
# the bag of screws: the three cells by three it reaches, the bag once it has burst, what flies out of it
add("bag", "lkJam_area", "jam/area", 600, 600, "area")
add("bag", "lkJam_burst", "jam/burst", 512, 512, "burst_bag")
for n in (1, 2, 3):
    add("bag", f"lkJam_screw{n}", f"jam/screw{n}", 128, 128, "loose", name="screw", n=n)

# ── light and paint ──────────────────────────────────────────────────────────────────────────────────────────────
add("effects", "lkWinFrame", "fx/win_frame", 256, 256, "win_frame")
add("effects", "lkWinBurst", "fx/win_burst", 512, 512, "burst", n=16, tone="#f4f6f7")
add("effects", "lkDust", "fx/dust", 480, 200, "splash", seed=2, f=2)
add("effects", "lkHalo", "fx/halo", 1200, 900, "halo")
# the reel that is waited for: a painted frame and its light, over the whole reel (components/TeaseLight.svelte)
add("effects", "lkTease", "fx/tease", 288, 1152, "halo")
add("effects", "lkVignette", "fx/vignette", 960, 540, "vignette")

# ── the bet bar: keys and measurements are in src/game/barKit.ts ─────────────────────────────────────────────────────
G = "bar"
add(G, None, "bar/console", 1077, 156, "bar", kind="console")
for lit in (False, True):
    s = "_lit" if lit else ""
    add(G, None, f"bar/plate{s}", 839, 240, "bar", kind="plate", lit=lit)
    add(G, None, f"bar/round{s}", 256, 256, "bar", kind="round", lit=lit)
    add(G, None, f"bar/round_on{s}", 256, 256, "bar", kind="round_on", lit=lit)
    add(G, None, f"bar/spin{s}", 512, 512, "bar", kind="spin", lit=lit)
    add(G, None, f"bar/buy{s}", 640, 640, "bar", kind="buy", lit=lit)
    add(G, None, f"bar/cta{s}", 320, 76, "bar", kind="cta", lit=lit)
for name in "menu close minus plus auto turbo turbo2 info paytable settings sound music spin play replay infinity".split():
    add(G, None, f"bar/icon_{name}", 256, 256, "icon", name=name)
for name in ("tile", "tile_hover", "tile_sel"):
    add(G, None, f"bar/{name}", 240, 103, "bar", kind=name)
add(G, None, "bar/slider_track", 761, 40, "pill", tone="#465056")
add(G, None, "bar/slider_fill", 761, 40, "pill", tone="#a9b4b9")
add(G, None, "bar/slider_knob", 72, 72, "disc", tone="#e8ebec")
add(G, None, "bar/divider", 421, 15, "pill", tone="#465056")

# ── plates and cards ─────────────────────────────────────────────────────────────────────────────────────────────
G = "plates"
add(G, "lkPanel", "hud/panel", 1060, 662, "panel")
add(G, "lkBoost", "bar/boost", 420, 160, "plate", tone="#e2e6e8", rim="#46535a")
add(G, "lkBoostOn", "bar/boost_on", 420, 160, "plate", tone="#ffffff", rim="#1e272b")
add(G, "lkFsPlate", "hud/fs_plate", 724, 243, "plate", tone="#eef1f2", rim="#46535a")
add(G, "lkIntroHold", "hud/intro_hold", 1060, 662, "panel", rim="#5d6a70", room=(127, 99, 127, 99))
add(G, "lkIntroBig", "hud/intro_big", 1060, 662, "panel", rim="#46535a", room=(127, 99, 127, 99))
add(G, "lkOutro", "hud/outro", 1060, 662, "panel", rim="#7d8a90", room=(127, 99, 127, 99))
add(G, "lkLogo", "hud/logo", 1200, 450, "logo")
# the same lettering in the colours that are read on the wall of the night and of the dawn (components/Logo.svelte): fetched with the features
for name in ("hold", "big"):
    add(G, f"lkLogo_{name}", f"hud/logo_{name}", 1200, 450, "logo", preload=False)
# the rules in three pictures each: on the opening card, and on the card before a feature
for card in ("intro", "hold", "big"):
    for n in (1, 2, 3):
        add("rules", f"lkRule_{card}_{n}", f"rules/{card}_{n}", 680, 400, "rule", card=card, n=n)

# ── the backdrops: one for the main game and one for each feature, wide and upright ───────────────────────────────────
for name in ("mg", "hold", "big"):
    add("backdrops", f"lkBg_{name}_wide", f"scenes/{name}_wide", 1920, 1080, "page", opaque=True, preload=name == "mg", scene=name)
    add("backdrops", f"lkBg_{name}_tall", f"scenes/{name}_tall", 1080, 1920, "page", opaque=True, preload=name == "mg", scene=name)
# TALLER THAN THE DOOR scrolls down behind the cabinet (src/game/tallWall.ts): over its wall stands the ceiling with the loft and the
# roof, over that the sky, whose upper edge goes on where its lower edge stops. The floor stays in front of them; `crack` lies on `roof`
FLOOR = 0.22
for way, w, h in (("wide", 1920, 1080), ("tall", 1080, 1920)):
    for part in ("roof", "sky", "crack"):
        add("backdrops", f"lkBg_big_{part}_{way}", f"scenes/big_{part}_{way}", w, h, "wall_part", opaque=part != "crack", preload=False, part=part)
    add("backdrops", f"lkBg_big_floor_{way}", f"scenes/big_floor_{way}", w, round(h * FLOOR), "wall_part", opaque=True, preload=False, part="floor")
# what moves by itself behind the board, a picture a thing, cut to it: where it is and how it moves is in src/game/sceneLayout.ts
for name, (w, h) in WALL["scenes"].items():
    add("scene things", f"lkScene_{name}", f"scenes/{name}", w, h, "thing", preload=name.startswith("day_"), name=name)
# an upright page of a tall phone: the low wall the cabinet stands against, in front of the lead (src/game/pageLayout.ts `behind`)
for name in ("mg", "hold", "big"):
    add("backdrops", f"lkLow_{name}", f"scenes/low_{name}", 1080, 1840, "low_wall", opaque=True, preload=name == "mg", scene=name)
# the cast as it stands, for a lead without a rig (src/game/castRigs.ts; both have one): half as wide as high, feet on the lower edge, looking to the right
for name in ("host", "neighbour"):
    add("cast", f"lkCast_{name}", f"cast/{name}", 600, 1200, "person", name=name)
# ── the instruction sheet ────────────────────────────────────────────────────────────────────────────────────────────────
# between two pages: folded paper, every other face in the shade. Loaded first: the loading screen already leaves under it
for name in ("light", "shade"):
    add("fold", f"lkFold_{name}", f"fold/{name}", 480, 1080, "fold", opaque=True, lit=name == "light")
# what is printed on its pages, no paper: four steps side by side, one to a page (cabinet_art.py `steps`)
add("fold", "lkFold_steps", "fold/steps", 1920, 200, "cabinet_art")
# a big win: the halves over and under the crease (stretched, corners of 48 px stay whole), and the folds that open beside them. The green band at
# the sheet's foot is painted on `lower`, and there is none on `more`: win_sheet.py measures them
G = "big win"
add(G, "lkWin_room", "win/room", 1920, 1080, "page", opaque=True, preload=False, scene="win")
# the table again in the colour of MEGA WIN (win_table.py): half as large is enough, there is only the grain of the paint on it
add(G, "lkWin_room_mega", "win/room_mega", 960, 540, "page", opaque=True, preload=False, scene="win")
add(G, "lkWin_upper", "win/upper", 1200, 480, "half", preload=False, upper=True)
add(G, "lkWin_lower", "win/lower", 1200, 480, "half", preload=False, upper=False)
add(G, "lkWin_more", "win/more", 600, 960, "fold", opaque=True, preload=False, lit=True, plain=True)
# the front edge of a fold as it goes: the paper lies to its left, up to SHEET_ART.edge; to its right the shadow it throws
add(G, "lkWin_edge", "win/edge", 96, 960, "halo", preload=False)
# what is printed on it, no paper: the whole cabinet (BIG WIN shows it upside down), one section missing, and a piece of a
# cabinet without an end, whose left edge goes on where its right edge stops
for name in ("full", "gap", "endless"):
    add(G, f"lkWin_print_{name}", f"win/print_{name}", 1200, 480, "cabinet_art", preload=False)
for name in ("screw", "dowel"):
    for n in (1, 2, 3):
        add(G, f"lkFly_{name}{n}", f"win/{name}{n}", 160, 160, "loose", name=name, n=n)
# the buy menu's pictures are page backgrounds: the stage never draws them (game/stateApp.ts)
for name in MODES:
    add("cards", f"lkCard_{name}", f"cards/{name}", 720, 360, "card", opaque=True, name=name)
