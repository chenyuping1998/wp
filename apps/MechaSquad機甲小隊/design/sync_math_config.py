"""Sync src/game/config.ts from the math-sdk game MechaSquad (folder math-sdk/games/MechaSquad機甲小隊).

    python3 design/sync_math_config.py [path/to/math-sdk]

Prefers the SDK's own `config_fe_MechaSquad.json` (written by run.py). Until
the first full run has written it, the same fields are rebuilt from the game's
sources: paylines.json, reels/*.csv and the paytable / bet modes in
game_config.py (read as text, nothing under math-sdk is imported or written).
"""

import ast
import csv
import json
import os
import re
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_SDK = os.path.abspath(os.path.join(APP, "..", "..", "..", "math-sdk"))

GAME_ID = "MechaSquad"
PROVIDER_NAME = "igs"
FRONTEND_GAME_ID = "MechaSquad"

# Presentation order for the paytable modal: specials first, then high to low.
SYMBOL_ORDER = ["W", "MECH", "CORE", "S", "H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4"]
WILD_LIKE = {"W", "MECH"}


def from_sources(game_dir):
    text = open(os.path.join(game_dir, "game_config.py"), encoding="utf-8").read()

    pay = {}
    for kind, name, value in re.findall(r'\((\d), "?(\w+)"?\): ([\d.]+)', text):
        name = "W" if name == "WILD" else name
        pay.setdefault(name, []).append({kind: float(value) if "." in value else int(value)})

    symbols = {}
    for name in SYMBOL_ORDER:
        entry = {"paytable": pay.get(name)}
        if name in WILD_LIKE:
            entry["special_properties"] = ["wild"]
        if name == "S":
            entry["special_properties"] = ["scatter"]
        symbols[name] = entry

    lines = json.load(open(os.path.join(game_dir, "paylines.json"), encoding="utf-8"))

    def strip(name):
        with open(os.path.join(game_dir, "reels", f"{name}.csv"), encoding="utf-8") as handle:
            rows = [row for row in csv.reader(handle) if row]
        return [[{"name": row[reel]} for row in rows] for reel in range(len(rows[0]))]

    modes = OrderedDict()
    for block in re.finditer(r'BetMode\(\s*name="(\w+)",\s*cost=([\d.]+),\s*rtp=([\w.]+),.*?is_feature=(\w+),\s*is_buybonus=(\w+)', text, re.S):
        name, cost, rtp, feature, buy = block.groups()
        rtp_value = float(re.search(r"self\.rtp = ([\d.]+)", text).group(1)) if rtp == "self.rtp" else float(rtp)
        modes[name] = {
            "cost": float(cost),
            "feature": feature == "True",
            "buyBonus": buy == "True",
            "rtp": rtp_value,
            "max_win": float(re.search(r"self\.wincap = ([\d.]+)", text).group(1)),
        }

    return {
        "rtp": modes["base"]["rtp"],
        "numReels": 5,
        "numRows": [5] * 5,
        "betModes": modes,
        "paylines": {str(index): line for index, line in enumerate(lines)},
        "symbols": symbols,
        "paddingReels": {"basegame": strip("BR0"), "freegame": strip("FR0")},
    }


def main():
    sdk = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SDK
    game_dir = os.path.join(sdk, "games", GAME_ID)
    if not os.path.isdir(game_dir):
        # same rule as the SDK's game_dir(): the one folder that starts with the id (no junctions)
        hits = [d for d in os.listdir(os.path.join(sdk, "games")) if d.startswith(GAME_ID)]
        if len(hits) != 1:
            raise SystemExit(f"math folder for {GAME_ID}: {hits}")
        game_dir = os.path.join(sdk, "games", hits[0])
    source = os.path.join(game_dir, "library", "configs", f"config_fe_{GAME_ID}.json")
    if os.path.exists(source):
        config = json.load(open(source, encoding="UTF-8"))
        flat = {}
        for entry in config["symbols"]:
            flat.update(entry)
        missing = set(flat) - set(SYMBOL_ORDER)
        if missing:
            raise SystemExit(f"SYMBOL_ORDER is missing symbols emitted by the math: {sorted(missing)}")
        # symbols the paytable never names (Z: the zombie blocks lines and pays nothing) still get an entry,
        # so SymbolName covers every name a book can hold
        for name in SYMBOL_ORDER:
            flat.setdefault(name, {"paytable": [], "special_properties": []})
        config["symbols"] = OrderedDict((name, flat[name]) for name in SYMBOL_ORDER if name in flat)
        origin = f"math-sdk games/{GAME_ID}/library/configs/config_fe_{GAME_ID}.json"
    else:
        config = from_sources(game_dir)
        origin = f"math-sdk games/{GAME_ID} sources (game_config.py, paylines.json, reels/BR0 FR0)"

    identity = OrderedDict(providerName=PROVIDER_NAME, gameName=GAME_ID, gameID=FRONTEND_GAME_ID)
    out = identity | {key: value for key, value in config.items() if key not in identity}

    target = os.path.join(APP, "src", "game", "config.ts")
    with open(target, "w", encoding="UTF-8") as handle:
        handle.write(
            f"// Generated from {origin}\n"
            "// Regenerate with design/sync_math_config.py after re-running the math.\n"
            "export default " + json.dumps(out, indent="\t") + " as const;\n"
        )

    print(f"wrote {target}")
    print(f"  modes    {list(out['betModes'])}")
    print(f"  symbols  {list(out['symbols'])}")
    print(f"  grid     {out['numReels']}x{out['numRows'][0]}, {len(out['paylines'])} paylines")


if __name__ == "__main__":
    main()
