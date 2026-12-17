"""Sync src/game/config.ts from the math-sdk output.

    python sync_math_config.py [path/to/math-sdk] [--out path/to/config.ts]

The math SDK writes `config_fe_<game_id>.json`, but its `symbols` field is a
list of single-key objects while the frontend indexes symbols by name
(`types.ts`: `keyof typeof config.symbols`). This script flattens that and
stamps the studio/game identifiers.

It also writes `feature`: the free-game rules the frontend tells the player
about (trigger cells, spins, the ladder, points per step, the step each buy
opens on) read from games/tan_lines/game_config.py, and DRAW's step odds
computed from the PUBLISHED lookup weights joined to the books' recorded
`draw_step` (library/forces/force_record_draw.json). The odds are checked
against game_config.DRAW_ODDS; a drift of more than 0.1 point fails the sync.
"""

import csv

import json
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_SDK = os.path.abspath(os.path.join(APP, "..", "..", "..", "math-sdk"))

GAME_ID = "tan_lines"
PROVIDER_NAME = "igs"
FRONTEND_GAME_ID = "TanLines"
FRONTEND_GAME_NAME = "tan_lines"

# Presentation order for the paytable modal: specials first, then high to low.
SYMBOL_ORDER = ["W", "S", "H1", "H2", "H3", "H4", "L1", "L2", "L3", "L4"]


def feature_block(sdk):
    game = os.path.join(sdk, "games", GAME_ID)
    sys.path[:0] = [sdk, game]
    import game_config as g  # noqa: E402  (the math's own constants, not copies)

    # DRAW: share of the published weight on each recorded opening step
    step_of = {}
    for rec in json.load(open(os.path.join(game, "library", "forces", "force_record_draw.json"))):
        for cond in rec["search"]:
            if cond["name"] == "draw_step":
                for book in rec["bookIds"]:
                    step_of[book] = int(cond["value"])
    weight, total = {}, 0
    with open(os.path.join(game, "library", "publish_files", "lookUpTable_draw_0.csv")) as handle:
        for row in csv.reader(handle):
            book, w = int(row[0]), int(row[1])
            if book not in step_of:
                raise SystemExit(f"DRAW book {book} has no recorded draw_step")
            weight[step_of[book]] = weight.get(step_of[book], 0) + w
            total += w
    odds = {step: round(100 * weight.get(step, 0) / total, 2) for step in sorted(g.DRAW_ODDS)}
    for step, want in g.DRAW_ODDS.items():
        if abs(odds[step] - want) > 0.1:
            raise SystemExit(f"DRAW step {step}: published {odds[step]}% vs game_config {want}%")

    return OrderedDict(
        triggerCells=g.FS_TRIGGER_CELLS,
        freeSpins=g.FS_START,
        pointsPerStep=g.POINTS_PER_STEP,
        spinsPerStep=g.FS_PER_STEP,
        ladder=list(g.LADDER),
        # the ladder step each buy opens on (spins = freeSpins + spinsPerStep x step)
        buyStartStep=dict(g.BUY_START_STEP),
        # DRAW: percent of rounds opening on each step (published weights)
        drawOdds={str(k): v for k, v in odds.items()},
    )


def main():
    args = [a for a in sys.argv[1:]]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i : i + 2]
    sdk = args[0] if args else DEFAULT_SDK
    source = os.path.join(sdk, "games", GAME_ID, "library", "configs", f"config_fe_{GAME_ID}.json")
    if not os.path.exists(source):
        raise SystemExit(f"math config not found: {source}\nRun games/{GAME_ID}/run.py first.")

    config = json.load(open(source, encoding="UTF-8"))
    config["providerName"] = PROVIDER_NAME
    config["gameName"] = FRONTEND_GAME_NAME
    config["gameID"] = FRONTEND_GAME_ID

    flat = {}
    for entry in config["symbols"]:
        flat.update(entry)

    missing = set(flat) - set(SYMBOL_ORDER)
    if missing:
        raise SystemExit(f"SYMBOL_ORDER is missing symbols emitted by the math: {sorted(missing)}")
    config["symbols"] = OrderedDict((name, flat[name]) for name in SYMBOL_ORDER if name in flat)
    config["feature"] = feature_block(sdk)

    target = out or os.path.join(APP, "src", "game", "config.ts")
    with open(target, "w", encoding="UTF-8") as handle:
        handle.write(
            f"// Generated from math-sdk games/{GAME_ID}/library/configs/config_fe_{GAME_ID}.json\n"
            "// Regenerate with design/sync_math_config.py after re-running the math.\n"
            "export default " + json.dumps(config, indent="\t") + " as const;\n"
        )

    print(f"wrote {target}")
    print(f"  modes    {list(config['betModes'])}")
    print(f"  symbols  {list(config['symbols'])}")
    print(f"  grid     {config['numReels']}x{config['numRows'][0]}, {len(config['paylines'])} paylines")
    print(f"  feature  {json.dumps(config['feature'])}")


if __name__ == "__main__":
    main()
