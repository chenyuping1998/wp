"""Every picture of Here Be Snails, in one table.

  build_slots.py placeholders   greybox pictures (never over delivered art)
  build_slots.py registry       src/game/margAssets.ts (keys -> files)
  build_slots.py check          files exist, sizes match, nothing on disk that is in no slot

`path` is below static/assets/sprites/marg/. Real art goes in by file name alone: same path, same size, and the code does
not change. `draw` names a recipe in placeholders.py. A slot whose key is None is registered elsewhere (src/game/barKit.ts).
"""
from __future__ import annotations

from dataclasses import dataclass, field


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

SYMBOLS = ["h1", "h2", "m1", "m2", "l1", "l2"]
BEASTS = ["dragon", "hare", "cat", "snail", "lion", "owl"]
MODES = ["salted", "wounded", "headcount", "gilt", "royalheadcount", "royalgilt"]


def add(group, key, path, w, h, draw, opaque=False, preload=True, **args):
    SLOTS.append(Slot(key, path + ".webp", w, h, group, draw, args, opaque, preload))


# ── the board ────────────────────────────────────────────────────────────────────────────────────────────────────
for name in SYMBOLS:
    add("symbols", f"ma{name.upper()}", f"symbols/{name}", 512, 512, "symbol", name=name)
add("symbols", "maW", "symbols/wild", 512, 512, "wild")
add("symbols", "maWBig", "symbols/wild_big", 768, 768, "wild", big=True)
# the resting picture at 80 % in the middle, so an act may reach past its cell; drawings 1 and 8 are the resting picture.
# Only what game/flowWarpSymbols.ts lists in `frames`: l1 has no use for its sixth, h1 is the still itself, swung, with four drawings of
# its stroke (2 to 5), the WILDs are a plate (8) and a sheet of vines (9)
for name in SYMBOLS:
    for f in range(2, 8):
        if (name, f) not in (("l1", 6), ("h1", 6), ("h1", 7)):
            add("symbol acts", f"maAct_{name}_f{f}", f"symbols/acts/{name}_f{f}", 512, 512, "act", name=name, f=f)
for f in (8, 9):
    add("symbol acts", f"maAct_wild_f{f}", f"symbols/acts/wild_f{f}", 512, 512, "act", name="wild", f=f)
add("symbol acts", "maAct_wild_big_f8", "symbols/acts/wild_big_f8", 768, 768, "act", name="wild", f=8)
add("symbol acts", "maAct_wild_big_f9", "symbols/acts/wild_big_f9", 512, 512, "act", name="wild", f=9)
for name, rgb in [("h1", "#eccdbd"), ("h2", "#a98d62"), ("m1", "#8f9c95"), ("m2", "#c6dcd6"), ("l1", "#efdcc3"), ("l2", "#c6d0da"), ("wild", "#e8b93e"), ("empty", "#e2d3b1")]:
    add("cells", f"maCell_{name}", f"cells/cell_{name}", 320, 320, "cell", rgb=rgb)
add("board", "maBoardFrame", "board/frame", 1200, 900, "frame")
# what the seven reels stand on: seen whenever cells are away
add("board", "maFloor", "board/floor", 1120, 800, "page", opaque=True, scene="mg")

# ── the beasts as pictures, for the pages that are not on the stage: drawn from the rigs (design/build_cast_stills.py) ──
for name in BEASTS:
    add("beasts", f"maBeast_{name}_idle", f"beasts/{name}_idle", 480, 480, "beast", name=name)

# ── health, rewards, the quill ───────────────────────────────────────────────────────────────────────────────────
add("health", "maHpFrame", "hp/frame", 360, 72, "hp_frame")
add("health", "maHpFrameBoss", "hp/frame_boss", 360, 88, "hp_frame", boss=True)
add("health", "maHpSeg", "hp/seg", 64, 40, "box", rgb="#faf3e3")
add("health", "maHpSegOff", "hp/seg_off", 64, 40, "box", rgb="#6b5a4a")
add("health", "maHpSegBoss", "hp/seg_boss", 176, 40, "box", rgb="#faf3e3")
add("health", "maHpBadge", "hp/badge", 128, 128, "disc", rgb="#f0e2c0")
add("health", "maHpPip", "hp/pip", 48, 48, "disc", rgb="#e8b93e")
add("health", "maHpPipOff", "hp/pip_off", 48, 48, "disc", rgb="#6b5a4a")
add("health", "maHpLow", "hp/low", 80, 80, "burst", n=8, rgb="#c8402a")
# what a beast is afraid of, at the size of its badge: its symbol made small beforehand (build_slots.py small)
for name in SYMBOLS:
    add("fears", f"maFear_{name}", f"fears/{name}", 128, 128, "symbol", name=name)
add("rewards", "maRewardRing", "reward/ring", 256, 256, "ring", rgb="#e8b93e")
add("rewards", "maRewardPrize", "reward/prize", 400, 190, "plate", rgb="#f0e2c0", rim="#e8b93e")
add("rewards", "maRewardSpins", "reward/spins", 256, 160, "plate", rgb="#f0e2c0", rim="#2f5a9e")
# cut out of win/bg_max by derive.py
add("rewards", "maRewardShell", "reward/shell", 484, 440, "disc", rgb="#3f8f7a")
add("rewards", "maRewardArrow", "reward/arrow", 160, 90, "arrow", rgb="#3f8f7a")
add("rewards", "maRewardBubble", "reward/bubble", 200, 180, "plate", rgb="#faf3e3", rim="#2a1d16")
add("rewards", "maRewardGoldCard", "reward/goldcard", 160, 160, "plate", rgb="#e8b93e", rim="#2f5a9e")
add("rewards", "maBadgeHeadcount", "reward/badge_headcount", 420, 420, "badge", rgb="#c8402a", label="HEAD COUNT")
add("rewards", "maBadgeGilt", "reward/badge_gilt", 420, 420, "badge", rgb="#e8b93e", label="GILT TRIP")
for name in SYMBOLS:
    add("throws", f"maThrow_{name}", f"throw/{name}", 320, 320, "symbol", name=name)
for name in SYMBOLS:
    for f in range(1, 5):
        add("hits", f"maHit_{name}_f{f}", f"hit/{name}_f{f}", 384, 384, "splash", name=name, f=f)
# 640 wide and a sleeve as long again: it goes with game/quillPlan.ts
add("quill", "maQuill", "strike/quill_long", 1280, 960, "quill")
add("quill", "maStroke", "strike/stroke", 640, 130, "pill", rgb="#2a1d16")
add("quill", "maTally", "strike/tally", 48, 160, "pill", rgb="#2a1d16")
add("quill", "maTallyHot", "strike/tally_hot", 48, 160, "pill", rgb="#c8402a")
for n in range(1, 5):
    add("quill", f"maDrop{n}", f"strike/drop{n}", 96, 96, "disc", rgb="#2a1d16")
add("quill", "maStruckOut", "strike/word", 960, 360, "word", label="STRUCK OUT")

# ── light and paint ──────────────────────────────────────────────────────────────────────────────────────────────
add("effects", "maWinFrame", "fx/win_frame", 256, 256, "win_frame")
add("effects", "maWinPlate", "fx/win_plate", 320, 320, "pill", rgb="#ffffff")
# only behind the feature's badge (components/RewardSigns.svelte): over the board it was black strokes across everybody's pictures
add("effects", "maWinBurst", "fx/win_burst", 512, 512, "burst", n=16, rgb="#e8b93e")
add("effects", "maDust", "fx/dust", 480, 200, "splash", name="empty", f=2)
add("effects", "maSplat", "fx/splat", 320, 320, "splash", name="ink", f=3)
add("effects", "maTrail", "fx/trail", 512, 128, "pill", rgb="#faf3e3")
add("effects", "maGlow", "fx/glow", 512, 512, "glow")
add("effects", "maHalo", "fx/halo", 1200, 900, "halo")
add("effects", "maVignette", "fx/vignette", 960, 540, "vignette")
for f in range(1, 5):
    add("effects", f"maPoof_f{f}", f"fx/poof_f{f}", 384, 384, "splash", name="empty", f=f)

# ── the bet bar: keys and measurements are in src/game/barKit.ts ─────────────────────────────────────────────────────
G = "bar"
add(G, None, "bar/console", 1077, 156, "bar", kind="console")
for lit in (False, True):
    s = "_lit" if lit else ""
    add(G, None, f"bar/plate{s}", 839, 240, "bar", kind="plate", lit=lit)
    add(G, None, f"bar/round{s}", 256, 256, "bar", kind="round", lit=lit)
    add(G, None, f"bar/round_on{s}", 256, 256, "bar", kind="round_on", lit=lit)
    add(G, None, f"bar/round_on2{s}", 256, 256, "bar", kind="round_on", lit=lit)
    add(G, None, f"bar/spin{s}", 512, 512, "bar", kind="spin", lit=lit)
    add(G, None, f"bar/buy{s}", 640, 640, "bar", kind="buy", lit=lit)
    add(G, None, f"bar/cta{s}", 320, 76, "bar", kind="cta", lit=lit)
for name in "menu close minus plus auto turbo turbo2 info paytable settings sound music spin play replay infinity".split():
    add(G, None, f"bar/icon_{name}", 256, 256, "icon", name=name)
for name in ("tile", "tile_hover", "tile_sel"):
    add(G, None, f"bar/{name}", 240, 103, "bar", kind=name)
add(G, None, "bar/slider_track", 761, 40, "pill", rgb="#4a3526")
add(G, None, "bar/slider_fill", 761, 40, "pill", rgb="#c8402a")
add(G, None, "bar/slider_knob", 72, 72, "disc", rgb="#c8402a")
add(G, None, "bar/divider", 421, 15, "pill", rgb="#2a1d16")

# ── plates and cards ─────────────────────────────────────────────────────────────────────────────────────────────
G = "plates"
add(G, "maPanel", "hud/panel", 1060, 662, "panel")
add(G, "maBoost", "bar/boost", 420, 160, "plate", rgb="#f0e2c0", rim="#3b2a1e")
add(G, "maBoostOn", "bar/boost_on", 420, 160, "plate", rgb="#e8b93e", rim="#3b2a1e")
add(G, "maFsPlate", "hud/fs_plate", 724, 243, "plate", rgb="#f0e2c0", rim="#3b2a1e")
add(G, "maTitlePlate", "hud/title_plate", 1078, 364, "plate", rgb="#f0e2c0", rim="#c8402a")
add(G, "maIntroHeadcount", "hud/intro_headcount", 1060, 662, "panel", rim="#3f8f7a", field=(177, 188, 178, 72))
add(G, "maIntroGilt", "hud/intro_gilt", 1060, 662, "panel", rim="#2f5a9e", field=(147, 78, 148, 111))
add(G, "maBossPrize", "hud/boss_prize", 760, 300, "plate", rgb="#f0e2c0", rim="#e8b93e")
add(G, "maChest", "hud/chest", 420, 310, "plate", rgb="#8a5a34", rim="#2a1d16")
add(G, "maOutro", "hud/outro", 1060, 662, "panel", rim="#8a5a34", field=(193, 130, 192, 79))
add(G, "maLogo", "hud/logo", 1200, 450, "logo")
for lit in (False, True):
    s, k = ("_lit", "Lit") if lit else ("", "")
    add(G, f"maHeadcountPlate{k}", f"headcount/plate{s}", 720, 222, "plate", rgb="#fff3d0" if lit else "#f0e2c0", rim="#8a5a34")
    add(G, f"maGiltPlate{k}", f"gilt/plate{s}", 720, 222, "plate", rgb="#fff3d0" if lit else "#f0e2c0", rim="#2f5a9e")
# an ink print with an empty middle ("+1" is written into it), five tally strokes, one alone
add(G, "maHeadcountPrint", "headcount/print", 320, 320, "ink_print")
add(G, "maHeadcountTally", "headcount/tally", 400, 250, "tally", n=5)
add(G, "maHeadcountTick", "headcount/tick", 80, 260, "tally", n=1)
add(G, "maGiltLadder", "gilt/ladder", 320, 887, "ladder")
add(G, "maGiltStrip", "gilt/strip", 260, 56, "pill", rgb="#e8b93e")
add(G, "maGiltSheet", "gilt/sheet", 200, 200, "plate", rgb="#e8b93e", rim="#b8862a")
for f in range(1, 5):
    add(G, f"maGiltPop_f{f}", f"gilt/pop_f{f}", 384, 384, "splash", name="wild", f=f)

# ── the pages behind it all ──────────────────────────────────────────────────────────────────────────────────────
G = "scenes"
for name in ("mg", "headcount", "gilt"):
    add(G, f"maScene_{name}", f"scenes/{name}", 1920, 1080, "page", opaque=True, preload=name == "mg", scene=name)
    add(G, f"maScene_{name}_tall", f"scenes/{name}_tall", 1080, 1920, "page", opaque=True, preload=name == "mg", scene=name)
for name, w, h, rgb in [
    ("cloud1", 420, 170, "#faf3e3"), ("cloud2", 340, 140, "#faf3e3"), ("sun", 260, 260, "#e8b93e"), ("bee_up", 110, 90, "#e8b93e"), ("bee_down", 110, 90, "#e8b93e"),
    ("candle", 180, 200, "#faf3e3"), ("flame1", 70, 110, "#dd7a2b"), ("flame2", 70, 110, "#dd7a2b"), ("flame3", 70, 110, "#dd7a2b"), ("paint", 200, 180, "#2f5a9e"),
    ("vine1", 160, 420, "#3f8f7a"), ("vine2", 160, 420, "#3f8f7a"), ("vine_row", 1043, 107, "#3f8f7a"),
    ("barrel", 240, 320, "#8a5a34"), ("drip1", 60, 90, "#2f5a9e"), ("drip2", 60, 90, "#2f5a9e"), ("drip3", 60, 90, "#2f5a9e"),
    ("beans1", 210, 380, "#3f8f7a"), ("moth_up", 150, 150, "#dd7a2b"), ("moth_down", 150, 150, "#dd7a2b"),
    ("moon", 220, 220, "#faf3e3"), ("star1", 96, 96, "#e8b93e"), ("star2", 96, 96, "#e8b93e"),
    ("blossom", 64, 64, "#faf3e3"), ("petal", 44, 44, "#faf3e3"),
]:
    add("scene pieces", f"maPiece_{name}", f"scenes/{name}", w, h, "piece", rgb=rgb, preload=False, name=name)
# the branches the beasts stand on: 960 px of wood, its top at the top of the picture, what hangs from it below
for name in ("oak", "ivy", "berry"):
    add("scene pieces", f"maLedge_{name}", f"scenes/ledge_{name}", 960, 200, "piece", rgb="#8a5a34", name=name)
for name in ("big", "super", "mega", "epic", "max"):
    add("big win", f"maWinBg_{name}", f"win/bg_{name}", 1920, 1080, "page", opaque=True, preload=False, scene="win")
for name, count, rgb in [("flake", 6, "#e8b93e"), ("leaf", 4, "#3f8f7a"), ("slice", 4, "#dd7a2b"), ("strip", 4, "#faf3e3"), ("salt", 4, "#c6dcd6")]:
    for n in range(1, count + 1):
        add("big win", f"maFly_{name}{n}", f"win/{name}{n}", 160, 160, "piece", rgb=rgb, name=name, n=n)
add("transition", "maLeaf", "transition/leaf", 1920, 1200, "page", opaque=True, scene="leaf")
add("transition", "maLeafGilt", "transition/leaf_gilt", 1920, 1200, "page", opaque=True, scene="leaf_gilt")
# the buy menu's pictures are page backgrounds: the stage never draws them (game/stateApp.ts)
for name in MODES:
    add("cards", f"maCard_{name}", f"cards/{name}", 720, 360, "card", opaque=True, name=name)
