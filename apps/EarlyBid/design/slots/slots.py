"""Every image slot of Sold to the Swan, in one table.

One table drives four things, so they cannot disagree:
  build_slots.py placeholders   neutral placeholder art (never over delivered art)
  build_slots.py registry       src/game/swanAssets.ts (keys -> files)
  build_slots.py doc            the picture tables in new-games/early-bid/ASSET_SLOTS.md
  build_slots.py check          files exist, sizes match, registry and table agree

path is below static/assets/sprites/swan/. `draw` names a placeholder recipe in placeholders.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field

BIRDS = ["owl", "toucan", "magpie", "peacock"]
BIRD_POSES = ["idle", "blink", "look", "raise", "cheer1", "cheer2", "droop", "gasp"]
SWAN_POSES = ["sleep1", "sleep2", "stir1", "stir2", "awake", "blink", "raise", "cheer"]
ACTS = ["h1", "h2", "h3", "h4", "h5", "wild", "paddle", "scatter"]


@dataclass
class Slot:
    key: str
    path: str
    w: int
    h: int
    group: str
    note: str
    used: str
    draw: str
    args: dict = field(default_factory=dict)
    opaque: bool = False
    preload: bool = True


S: list[Slot] = []


def add(group, key, path, w, h, note, used, draw, opaque=False, preload=True, **args):
    S.append(Slot(key, path, w, h, group, note, used, draw, args, opaque, preload))


# ── 1. symbols ───────────────────────────────────────────────────────────────────────────────────────────────────
G = "symbols"
SYM = [
    ("H1", "h1", "Golden Egg", "ink fills 88-92 % of the canvas height"),
    ("H2", "h2", "Cuckoo Clock", "same"),
    ("H3", "h3", "Gramophone", "same"),
    ("H4", "h4", "Porcelain Vase", "same"),
    ("H5", "h5", "Rooster Portrait", "same"),
    ("W", "wild", "gold paddle, WILD drawn on its band", "ink up to 96 % (may overflow the cell by 4 %)"),
    ("P", "paddle", "red paddle back with the swan crest", "ink up to 94 %"),
    ("S", "scatter", "catalogue on a sunburst, red SCATTER ribbon", "ink up to 98 %; the ribbon inside the lowest 26 %"),
    ("L1", "l1", "letter A", "bare letter, ink 66-70 % of the canvas height, no plate"),
    ("L2", "l2", "letter K", "same as A"),
    ("L3", "l3", "letter Q", "same as A"),
    ("L4", "l4", "letter J", "same as A"),
]
for name, file, what, note in SYM:
    add(G, f"sw{name}", f"symbols/{file}.webp", 512, 512, f"{what}; {note}; centred, transparent, no cell behind it", "SymbolSprite, pay table, intro",
        "symbol", name=name)
for file in ACTS:
    for f in range(2, 8):
        add("symbol acts", f"swAct_{file}_f{f}", f"symbols/acts/{file}_f{f}.webp", 512, 512,
            f"drawing {f} of 8 of the {file} act. The resting picture sits at 80 % (410 px) in the middle of the canvas so the act may reach 25 % past it; drawings 1 and 8 are the resting picture itself and are not delivered",
            "SymbolSprite (symbolFrameAct.ts)", "act", name=file, f=f)
for key, file, rgb, what in [
    ("swCellLow", "cell_low", (45, 71, 64), "slate green #2d4740, behind A K Q J: they step back into the board (C7)"),
    ("swCellH1", "cell_h1", (118, 163, 158), "sea green #76a39e, behind the Golden Egg"),
    ("swCellH2", "cell_h2", (146, 174, 184), "slate blue #92aeb8, behind the Cuckoo Clock"),
    ("swCellH3", "cell_h3", (196, 176, 132), "sand #c4b084, behind the Gramophone"),
    ("swCellH4", "cell_h4", (178, 142, 152), "dusty mauve #b28e98, behind the Porcelain Vase"),
    ("swCellH5", "cell_h5", (146, 168, 124), "sage #92a87c, behind the Rooster Portrait"),
    ("swCellWild", "cell_wild", (236, 194, 95), "mustard #ecc25f, behind WILD"),
    ("swCellPaddle", "cell_paddle", (229, 128, 95), "soft vermilion #e5805f, behind the paddle"),
    ("swCellScatter", "cell_scatter", (36, 86, 74), "deep green #24564a, behind the scatter"),
]:
    add("cells", key, f"cells/{file}.webp", 320, 320, f"{what}; flat colour, edge to edge (0 px margin), a thin ink line 3 % in; no rim, no bevel (colours: art/tools/cells.py)", "SymbolSprite (under every symbol)", "cell", rgb=rgb)

# ── 2. paddles and digits ────────────────────────────────────────────────────────────────────────────────────────
G = "paddles"
PADDLE = "board 356x356 centred on (192, 190), square face at least 270x270 inside it, handle down to y 472; the turning axis is x = 192"
for key, file, what in [("swPaddleBack", "back", "the back: vermilion with the swan crest"), ("swPaddleFront", "front", "the front, resting: paper white, mustard border, EMPTY face"),
                        ("swPaddleLit", "front_lit", "the front, counting: bright yellow gold, vermilion border, EMPTY face"),
                        ("swPaddleVoid", "front_void", "the front, not counting: dull grey-brown paper, EMPTY face")]:
    add(G, key, f"paddles/{file}.webp", 384, 480, f"{what}; {PADDLE}; all four are the same outline to the pixel (they are swapped at the edge-on moment of the turn)", "SeatPaddle, SwanCall, intro", "paddle", kind=file)
for n in range(1, 10):
    add("digits", f"swDigit{n}", f"digits/{n}.webp", 256, 256, f"the digit {n}: dark face #2b211c, 230 px tall, centred, no plate, no shadow (tinted for the void state)", "SeatPaddle", "digit", n=n)

# ── 3. seats and bidders ─────────────────────────────────────────────────────────────────────────────────────────
G = "seats"
for kind, what in [("rest", "bottle-green niche, mustard rail"), ("lit", "the seat's digit counts: warm yellow back wall, brighter rail"), ("void", "the seat's digit does not count: dull grey-brown")]:
    s = "" if kind == "rest" else kind.capitalize()
    add(G, f"swSeatBox{s}", f"seats/box_{kind}.webp", 460, 460, f"one seat, {what}; fills the canvas edge to edge; niche opening x 40-420, y 36-390", "Seats", "seatbox", kind=kind)
    add(G, f"swSeatRail{s}", f"seats/rail_{kind}.webp", 460, 460, "the SAME drawing with everything but the padded front rail (y 386-460) erased: it is drawn again over the bird, so the bird sits behind it", "Seats", "seatrail", kind=kind)
add(G, "swSeatStand", "seats/swan_stand.webp", 384, 384, "free games, seat 1: the swan has left for the stage, her empty brass paddle stand with a folded shawl; stands on the canvas floor (y 384)", "Seats", "stand")
G = "bidders"
POSE_NOTE = {
    "idle": "resting, looks at the viewer", "blink": "the same with both eyes closed", "look": "eyes and head to the viewer's LEFT (towards seat 1)",
    "raise": "one wing up in front of the chest as if holding a paddle", "cheer1": "cheering, wings up", "cheer2": "cheering, wings lower, head tilted",
    "droop": "disappointed (its digit does not count)", "gasp": "astonished (big wins, last lots)",
    "sleep1": "asleep, breathing out", "sleep2": "asleep, breathing in", "stir1": "stirring, one eye half open", "stir2": "stirring, neck half way up",
    "awake": "awake, neck up", "cheer": "delighted",
}
for bird, poses in [("swan", SWAN_POSES)] + [(b, BIRD_POSES) for b in BIRDS]:
    for pose in poses:
        add(G, f"swBird_{bird}_{pose}", f"bidders/{bird}_{pose}.webp", 300, 400,
            f"{bird}, {POSE_NOTE[pose]}; bust standing on the canvas floor (y 384), body axis x 192, body in the same place in every pose; NO paddle in the picture", "Seats", "bird", bird=bird, pose=pose)
for pose in ("sleep1", "sleep2", "stir1", "stir2", "awake", "raise"):
    add(G, f"swBird_swan_{pose}_big", f"bidders/swan_{pose}_big.webp", 576, 768,
        f"the same drawing as swan_{pose} at 1.92x, for the close-up in which she wakes; made with it by art/2026-12-24-swan-closeup/poses.py", "SwanCloseUp", "bird", bird="swan", pose=pose)

# ── 4. board ─────────────────────────────────────────────────────────────────────────────────────────────────────
G = "board"
add(G, "swBoardFrame", "board/frame.webp", 1024, 1024, "square frame, ink 4 px from the edge, band 61 px on all four sides, transparent window; nine-sliced at 128 px (corner blocks inside the slice)", "BoardFrame", "frame")
add(G, "swBoardBacking", "board/backing.webp", 256, 256, "what shows between the cells and behind the seats: one flat dark tone with faint paper grain, tiles stretched", "BoardFrame", "flat", rgb=(31, 58, 50), opaque=True)
add(G, "swBoardRail", "board/rail.webp", 1150, 56, "the moulding between the seat row and the reels, full board width; 3-sliced at 60 px", "BoardFrame", "rail")
add(G, "swBoardHalo", "board/halo.webp", 320, 320, "soft white light round a square: ink box 96-224, fading out to the canvas edge; tinted and added; nine-sliced at 156 px", "BoardFrame (free games)", "halo")

# ── 5. effects ───────────────────────────────────────────────────────────────────────────────────────────────────
G = "effects"
add(G, "fxGlow", "fx/glow.webp", 128, 128, "white radial falloff, tinted", "many", "glow")
add(G, "fxStar", "fx/star.webp", 128, 128, "one white four-pointed star, tinted", "FxBurst, BigWinFx", "star")
add(G, "fxStreak", "fx/streak.webp", 256, 64, "white tapered streak, tinted", "ReelTease, WinLines", "streak")
add(G, "fxVignette", "fx/vignette.webp", 256, 256, "white-to-transparent corner darkening mask, black, stretched over the screen", "Game", "vignette")
add(G, "fxDust", "fx/dust.webp", 482, 207, "one puff of dust sitting on its floor, white, tinted", "ReelDust, SaleGavel, RowPush", "dust")
add(G, "swWinFrame", "fx/win_frame.webp", 256, 256, "a square painted light frame, ink box 10-246, band about 14 px, empty middle: rings a paying cell", "SymbolWinAnim", "winframe")
add(G, "swWinBurst", "fx/win_burst.webp", 512, 512, "round sunburst behind a paying symbol, flat rays, empty middle allowed", "WinBursts", "burst", n=16)
add(G, "swImpact", "fx/impact.webp", 700, 700, "the gavel's impact ring: sixteen short thick rays, empty middle", "SaleGavel", "impact")
add(G, "fxRays", "fx/rays.webp", 640, 640, "eighteen flat rays behind a card, white, faded out towards the rim (tinted)", "FeaturePanel", "burst", n=0)
add(G, "fxCalm", "fx/calm.webp", 128, 128, "a flat tone that thickens from the left to the side the cast stands on, white (tinted per hall)", "Background", "glow", n=0)
add(G, "fxCalmTall", "fx/calm_tall.webp", 128, 128, "the same for the upright layout: only over the board, gone behind it", "Background", "glow", n=0)
add(G, "swReelTease", "fx/reel_tease.webp", 256, 1024, "a tall frame of light for the reel that may bring the last catalogue: ink box 12-244 x 12-1012, empty middle; nine-sliced at 60 px", "ReelTease", "tease")

# ── 5b. the pay lines (art/tools/line_win.py) ──
G = "pay lines"
for i in range(1, 7):
    add(G, f"swSwallow{i}", f"lines/swallow{i}.webp", 288, 288, f"drawing {i} of 6 of the swallow's wing beat, flying right; the brass ring in her feet is at (55 %, 70 %) of the canvas in all six: the ribbon starts there", "WinLines", "flock", up=True)
for i, what in enumerate(["vermilion", "peacock", "plum", "emerald", "rose", "royal blue"]):
    add(G, f"swRibbon{i}", f"lines/ribbon{i}.webp", 512, 128, f"{what} silk between two brass braids, seamless left to right, ink edge at the top and bottom of the canvas", "WinRibbon", "pill", opaque=False, rgb=(217, 72, 43))
    add(G, f"swRibbonTail{i}", f"lines/ribbon{i}_tail.webp", 122, 128, "its free end: folded back (one tone darker), cut to a V on the left; the right edge is the fold", "WinRibbon", "pill", rgb=(150, 50, 30))
add(G, "swPriceTag", "lines/tag.webp", 352, 288, "a lot ticket on its cord; body x 8-344, y 95-282, eyelet down to y 146, everything below it empty", "WinLines", "plate", fw=.9, fh=.6)
add(G, "swPriceTagLit", "lines/tag_lit.webp", 352, 288, "the same ticket, lit yellow (same place on the canvas)", "WinLines", "plate", fw=.9, fh=.6, lit=True)
add(G, "swPrizePlaque", "lines/plaque.webp", 640, 669, "the sum of many lines: gold plaque under a feather fan; plate centre at y 390, empty paper field x 63-577, y 272-504", "WinLines", "plate", fw=.9, fh=.5)

# ── 6. HUD ───────────────────────────────────────────────────────────────────────────────────────────────────────
G = "hud"
add(G, "swNumberPlate", "hud/number_plate.webp", 1040, 320, "the multiplier display, resting; the paper field is centred, 75 % x 55 % of the canvas", "MultiplierPlate", "plate", fw=.8, fh=.64)
add(G, "swNumberPlateLit", "hud/number_plate_lit.webp", 1040, 320, "the same, lit (same outline)", "MultiplierPlate", "plate", fw=.8, fh=.64, lit=True)
add(G, "swFsPlate", "hud/fs_plate.webp", 724, 243, "FREE SPINS counter; paper field centred, 80 % x 57 %", "FreeSpinCounter, Win amount", "plate", fw=.66, fh=.66)
add(G, "swTitlePlate", "hud/title_plate.webp", 1078, 364, "big-win title; paper field 65 % x 38 %, centre at y 70 %", "Win", "plate", fw=.64, fh=.42, cy=.54, red=True)
add(G, "swPanel", "hud/panel.webp", 1060, 662, "pop-up sheet, light field; frame 110 px in from every edge at the corners; field inset 84 px; nine-sliced at 125 px", "FreeSpinAnimation, bar pop-ups, HTML cards", "panel")
add(G, "swReserveBoard", "hud/reserve_board.webp", 380, 1052, "RISING RESERVE blackboard; field x 36-344, y 70-960 completely empty", "ReserveBoard", "blackboard")
add(G, "swReserveStrike", "hud/reserve_strike.webp", 320, 90, "one vermilion chalk stroke, slightly slanted: crosses a retired digit out", "ReserveBoard", "strike")
add(G, "swSaleCounter", "hud/sale_counter.webp", 780, 336, "WHITE GLOVE SALE tally board; paper field x 62-718, y 34-214; sunken track x 62-718, y 246-292", "SaleCounter", "salecounter")
add(G, "swSaleFill", "hud/sale_fill.webp", 656, 46, "the track's fill, vermilion pill; 3-sliced at 23 px", "SaleCounter", "pill", rgb=(217, 72, 43))
add(G, "swSoldStamp", "hud/sold_stamp.webp", 960, 520, "the word SOLD! as a rubber stamp, ink 94 % of the canvas wide (the multiplier is typed beside it)", "SaleGavel", "stamp")
add(G, "swGavel", "hud/gavel.webp", 520, 520, "the gavel from the side, head upper left, handle to the lower right; it turns about the handle's end (460, 460)", "SaleGavel", "gavel")
add(G, "swLogo", "hud/logo.webp", 1600, 1000, "the game logo, ink touching the left and right canvas edges; if its height differs crop the canvas and say so (LOGO_ART in src/game/artMetrics.ts)", "Game, LoadingScreen, intro", "logo")

# ── 7. bet bar kit (nine-slice numbers in src/game/barKit.ts) ────────────────────────────────────────────────────
G = "bar"
add(G, "tlBarConsole", "bar/console.webp", 1077, 156, "bar strip; slice 78/78/20/20; flat dark field 75/76/10/11 in from the edges", "bar", "bar", kind="console")
add(G, "tlBarConsoleTall", "bar/console_tall.webp", 1088, 391, "the upright layout's panel; slice 100; flat dark field 33 px in; made by art/tools/bar_v7.py", "bar (portrait)", "bar", kind="console")
add(G, "tlBarPlate", "bar/plate.webp", 839, 240, "BALANCE / WIN / BET readout; slice 61; field 28/31/29/30", "bar, WinLines", "bar", kind="plate")
add(G, "tlBarPlateLit", "bar/plate_lit.webp", 839, 240, "the same, lit", "bar", "bar", kind="plate", lit=True)
for key, file, what, kind, lit in [("tlBarRound", "round", "round button, resting", "round", False), ("tlBarRoundLit", "round_lit", "under the pointer (brighter, never grey)", "round", True),
                                   ("tlBarRoundOn", "round_on", "ON (turbo, autoplay run): yellow face", "roundon", False), ("tlBarRoundOnLit", "round_on_lit", "turbo ON under the pointer", "roundon", True),
                                   ("tlBarRoundOn2", "round_on2", "super turbo ON: red face", "roundon", False), ("tlBarRoundOn2Lit", "round_on2_lit", "super turbo ON under the pointer", "roundon", True)]:
    add(G, key, f"bar/{file}.webp", 256, 256, f"{what}; 2-3 px margin, flat face 85 % of the width", "bar", "bar", kind=kind, lit=lit)
add(G, "tlBarSpin", "bar/spin.webp", 512, 512, "SPIN plate; 5-7 px margin, flat face 66.8 % of the width", "bar", "bar", kind="spin")
add(G, "tlBarSpinLit", "bar/spin_lit.webp", 512, 512, "the same, lit", "bar", "bar", kind="spin", lit=True)
add(G, "tlBarBuy", "bar/buy.webp", 640, 391, "BUY BONUS sign: the plate is rows 161-391, empty field x 42-597, y 188-358; a fan of feathers with the gavel stands on it (art/tools/bar_v7.py)", "bar, intro", "bar", kind="buy")
add(G, "tlBarBuyLit", "bar/buy_lit.webp", 640, 391, "the same, lit", "bar", "bar", kind="buy", lit=True)
for i in ["menu", "close", "minus", "plus", "auto", "turbo", "turbo2", "info", "paytable", "settings", "sound", "music", "spin", "play", "replay", "infinity"]:
    add(G, f"tlBarIcon_{i}", f"bar/icon_{i}.webp", 256, 256, f"icon {i}, paper white with a thin ink line, the mark about 78 % of the canvas", "bar", "icon", name=i)
for key, file, kind in [("tlPopTile", "tile", "tile"), ("tlPopTileHover", "tile_hover", "tilehover"), ("tlPopTileSel", "tile_sel", "tilesel")]:
    add(G, key, f"bar/{file}.webp", 240, 103, "option tile " + {"tile": "resting", "tilehover": "under the pointer", "tilesel": "selected"}[kind] + "; slice 33; field 8-9 px in", "bar pop-ups", "bar", kind=kind)
add(G, "tlPopCta", "bar/cta.webp", 320, 76, "START plate; slice 27", "bar pop-ups", "bar", kind="cta")
add(G, "tlPopCtaLit", "bar/cta_lit.webp", 320, 76, "the same, lit", "bar pop-ups", "bar", kind="cta", lit=True)
add(G, "tlSliderTrack", "bar/slider_track.webp", 761, 40, "volume groove, round ends inside 20 px", "bar menu, loading screen", "pill", rgb=(23, 56, 47), rim=True)
add(G, "tlSliderFill", "bar/slider_fill.webp", 761, 40, "its fill, same outline", "bar menu, loading screen", "pill", rgb=(47, 127, 147), rim=True)
add(G, "tlSliderKnob", "bar/slider_knob.webp", 72, 72, "slider knob", "bar menu", "bar", kind="knob")
add(G, "tlDivider", "bar/divider.webp", 421, 15, "thin rod with round ends", "replay summary", "pill", rgb=(224, 165, 46))

# ── 8. buy and ante cards ────────────────────────────────────────────────────────────────────────────────────────
G = "cards"
for i, (key, name) in enumerate([("reserve", "RISING RESERVE"), ("glove", "WHITE GLOVE SALE"), ("grandreserve", "GRAND RESERVE"), ("grandglove", "GRAND WHITE GLOVE"), ("warm", "WARM ROOM"), ("packed", "PACKED ROOM")]):
    add(G, f"swCard_{key}", f"cards/{key}.webp", 720, 360, f"{name}: picture only, no words; the lower left 30 % x 45 % is covered by the spins stub, keep it calm", "ModalBuyBonus", "card", opaque=True, preload=False, name=name, i=i)

# ── 9. scenes ────────────────────────────────────────────────────────────────────────────────────────────────────
G = "scenes"
for scene, what in [("mg", "main game: the auction house by day"), ("fg", "RISING RESERVE: the same hall in the evening"), ("sale", "WHITE GLOVE SALE: the private salon")]:
    add(G, f"swScene_{scene}", f"scenes/{scene}.webp", 1920, 1080, f"{what}; windows TRANSPARENT (the sky moves behind). The board covers x 555-1365; the bar the lowest 190 px", "SceneLife", "room", preload=True, scene=scene, tall=False)
for scene, what in [("mg", "main game"), ("fg", "RISING RESERVE"), ("sale", "WHITE GLOVE SALE")]:
    add(G, f"swScene_{scene}_tall", f"scenes/{scene}_tall.webp", 1080, 1920, f"{what}, portrait; windows transparent; the board covers y 480-1330, the bar the lowest 400 px; the band y 80-440 holds the logo (left) and the character (right)", "SceneLife (portrait)", "room", preload=True, scene=scene, tall=True)
add(G, "swSkyDay", "scenes/sky_day.webp", 1280, 720, "day sky with far treetops, no clouds; drawn 1.5x behind the hall and drifts", "SceneLife", "sky", opaque=True, night=False)
add(G, "swSkyNight", "scenes/sky_night.webp", 1280, 720, "night sky, moon upper right, treetops", "SceneLife", "sky", opaque=True, night=True)
for scene in ("mg", "fg"):
    add(G, f"swSeats_{scene}_tall", f"scenes/{scene}_tall_seats.webp", 1080, 300, "the front rows of chairs cut out of the portrait painting (art/tools/chairs.py), laid over it again at y 1620: the audience sits behind them", "SceneLife (portrait)", "room", preload=True, scene=scene, tall=True)
for scene in ("mg", "fg", "sale"):
    add(G, f"swSeats_{scene}", f"scenes/{scene}_seats.webp", 1920, 190, "the front rows of chairs cut out of the painting (art/tools/chairs.py), laid over it again at y 890: the audience sits behind them", "SceneLife", "room", preload=True, scene=scene, tall=False)
G = "scene pieces"
for i, (w, h) in enumerate([(420, 170), (340, 140), (300, 120), (220, 90)], 1):
    add(G, f"swCloud{i}", f"scenes/cloud{i}.webp", w, h, "flat-bottomed day cloud, drifts behind the windows", "SceneLife", "cloud", night=False)
for i in range(1, 3):
    add(G, f"swNightCloud{i}", f"scenes/night_cloud{i}.webp", 420, 130, "wisp of night cloud, drifts", "SceneLife", "cloud", night=True)
add(G, "swFlockUp", "scenes/flock_up.webp", 300, 130, "five small birds, wings up", "SceneLife", "flock", up=True)
add(G, "swFlockDown", "scenes/flock_down.webp", 300, 130, "the same five birds, wings down (same places)", "SceneLife", "flock", up=False)
add(G, "swFan", "scenes/fan.webp", 420, 420, "ceiling fan from below, four blades, turns about the canvas centre (drawn flattened to 30 % height)", "SceneLife", "fan")
add(G, "swLamp", "scenes/lamp.webp", 160, 520, "hanging lamp, rod up to the top edge; swings about (80, 0)", "SceneLife", "lamp", rgb=(224, 165, 46))
add(G, "swPerch", "scenes/perch.webp", 260, 460, "empty swinging perch on two cords; swings about (130, 0)", "SceneLife", "perch")
add(G, "swCurtain", "scenes/curtain.webp", 260, 760, "linen curtain gathered at the top; sways about (130, 0)", "SceneLife", "curtain")
add(G, "swPendulum", "scenes/pendulum.webp", 110, 330, "clock pendulum; swings about (55, 0)", "SceneLife", "pendulum")
for i, rgb in enumerate([(240, 197, 106), (217, 72, 43), (47, 127, 147)], 1):
    add(G, f"swLantern{i}", f"scenes/lantern{i}.webp", 180, 300, "round paper lantern on its cord; swings about (90, 0)", "SceneLife", "lantern", rgb=rgb)
add(G, "swTableLamp", "scenes/table_lamp.webp", 220, 320, "lit table lamp, stands on the canvas floor; its light flickers", "SceneLife", "tablelamp")
add(G, "swPennants", "scenes/pennants.webp", 620, 170, "five pennants on a hanging string; sways about its middle top", "SceneLife", "pennants")
for i in range(1, 9):
    add(G, f"swCrowd{i}", f"scenes/crowd{i}.webp", 260, 280, "one bird of the audience from behind, cut straight at the canvas floor; bobs, jumps on wins", "SceneLife", "crowd", i=i)

# ── 10. big wins, transition ─────────────────────────────────────────────────────────────────────────────────────
G = "big win"
for i, name in enumerate(["big", "super", "mega", "epic"]):
    add(G, f"swWinBg_{name}", f"win/bg_{name}.webp", 1920, 1080, f"{name.upper()} WIN backdrop; the middle 60 % x 45 % is an even bright field (title and amount)" + ("; also used for MAX WIN" if name == "epic" else ""), "BigWinFx", "winbg", opaque=True, i=i)
for kind, n, what in [("feather", 6, "single feather"), ("ribbon", 4, "curled paper streamer"), ("note", 4, "folded blank note"), ("token", 4, "round token, no writing")]:
    for i in range(1, n + 1):
        add(G, f"swFall_{kind}{i}", f"win/{kind}{i}.webp", 160, 160, f"{what} {i}, falls and turns", "WinPieces", "fall", kind=kind, i=i)
G = "transition"
add(G, "swDoorL", "transition/door_left.webp", 960, 1200, "left door leaf, opaque edge to edge; its RIGHT edge is the gap; half of the swan medallion on that edge at y 600 (radius up to 300); in portrait only the 540 px next to the gap are seen", "TransitionAnimation", "door", opaque=True, side=-1)
add(G, "swDoorR", "transition/door_right.webp", 960, 1200, "right door leaf, mirrored", "TransitionAnimation", "door", opaque=True, side=1)

# ── 11. side characters (until the rigs come) ────────────────────────────────────────────────────────────────────
G = "cast placeholder"

SLOTS = S
