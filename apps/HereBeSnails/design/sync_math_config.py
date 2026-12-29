"""Sync src/game/config.ts from the maths output.

    python sync_math_config.py [folder with config_fe_here_be_snails.json and feature_rules_here_be_snails.json]

The maths writes `symbols` as a list of single-key objects while the frontend indexes symbols by name (types.ts: `keyof
typeof config.symbols`). This script flattens that, keeps the pay table as bands of equal pay instead of one entry per
group size, stamps the studio and game identifiers and adds `feature`: every number the rules page, the intro and the
beasts quote, straight from the maths' own feature rules, and from design/measured.json how much more often a switch starts
a feature.

A mini run (library/MINI_RUN.txt) is accepted and said out loud: the numbers in it are the same as the full run's.
"""

import json
import sys
from collections import OrderedDict
from pathlib import Path

from game_settings import APP, GAME_ID, MATH, NAME

#: the pay table's order: the WILD first, then high to low
SYMBOL_ORDER = ["W", "H1", "H2", "M1", "M2", "L1", "L2"]
MODES = ["base", "salted", "wounded", "headcount", "gilt", "royalheadcount", "royalgilt"]


def bands(paytable):
    """[{"5": 0.5}, {"6": 1.0}, {"8": 2.5}, {"9": 2.5}, ...] -> [{from: 5, to: 5, pays: 0.5}, ..., {from: 14, to: None, pays: 500}]"""
    pays = sorted((int(size), pay) for entry in paytable or [] for size, pay in entry.items())
    out = []
    for size, pay in pays:
        if out and out[-1]["pays"] == pay and out[-1]["to"] == size - 1:
            out[-1]["to"] = size
        else:
            out.append({"from": size, "to": size, "pays": pay})
    if out:
        out[-1]["to"] = None
    return out


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else MATH / "library" / "configs"
    path = source / f"config_fe_{GAME_ID}.json"
    if not path.exists():
        raise SystemExit(f"maths config not found: {path}\nRun the maths first.")
    config = json.loads(path.read_text(encoding="utf-8"))
    config.update(providerName="igs", gameName=GAME_ID, gameID=NAME)
    config.pop("paylines", None)

    if list(config["betModes"]) != MODES:
        raise SystemExit(f"bet modes are {list(config['betModes'])}, the frontend knows {MODES}")
    flat = {}
    for entry in config["symbols"]:
        flat.update(entry)
    if set(flat) != set(SYMBOL_ORDER):
        raise SystemExit(f"symbols are {sorted(flat)}, the frontend knows {sorted(SYMBOL_ORDER)}")
    config["symbols"] = OrderedDict((name, {**flat[name], "paytable": bands(flat[name].get("paytable"))}) for name in SYMBOL_ORDER)
    for name, strips in config["paddingReels"].items():
        cells = [cell["name"] for strip in strips for cell in strip]
        if len(strips) != 7 or min(map(len, strips)) < 40 or "W" in cells:
            raise SystemExit(f"paddingReels.{name}: 7 strips of 40 cells or more without a WILD, please")
    config["feature"] = json.loads((source / f"feature_rules_{GAME_ID}.json").read_text(encoding="utf-8"))
    # how many times as often a feature starts with a switch on: measured on the published weights, rounded DOWN, because the
    # copy says "at least"
    measured = json.loads((MATH / "design" / "measured.json").read_text(encoding="utf-8"))["featureMultiples"]
    config["feature"]["timesAsOften"] = {mode: int(times) for mode, times in measured.items()}
    if set(measured) != {"salted", "wounded"} or min(config["feature"]["timesAsOften"].values()) < 2:
        raise SystemExit(f"measured.json featureMultiples: {measured}, the copy says 'at least N times as often' for salted and wounded")

    target = APP / "src" / "game" / "config.ts"
    target.write_text(
        "// Written by design/sync_math_config.py from the maths' own config. Do not edit: run it again.\n"
        "export default {\n" + "".join(f"\t{json.dumps(key)}: {json.dumps(value)},\n" for key, value in config.items())[:-2] + "\n} as const;\n",
        encoding="utf-8",
    )
    if (source.parent / "MINI_RUN.txt").exists():
        print("  NOTE: this library is a MINI run")
    print(f"wrote {target.relative_to(APP)}: {config['numReels']}x{config['numRows'][0]}, modes {', '.join(config['betModes'])}")


if __name__ == "__main__":
    main()
