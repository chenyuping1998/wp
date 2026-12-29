"""Sync src/game/config.ts from the maths output.

    python sync_math_config.py [folder with config_fe_lake_thing.json and feature_rules_lake_thing.json]

The maths writes `symbols` as a list of single-key objects while the frontend indexes symbols by name (types.ts: `keyof
typeof config.symbols`). This script flattens that, turns the pay table into [{kind, pays}], stamps the studio and game
identifiers and adds `feature`: every number the rules page and the intro quote, from the maths' own feature rules, and from
design/measured.json how much more often a boost starts a feature.

A mini run (library/MINI_RUN.txt) is accepted and said out loud: the numbers in it are the same as the full run's.
"""

import json
import sys
from collections import OrderedDict
from pathlib import Path

from game_settings import APP, GAME_ID, MATH, NAME

#: the pay table's order, high to low, then what pays by rules of its own
SYMBOL_ORDER = ["H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4", "L5", "B", "J", "S"]
MODES = ["base", "tipoff", "twologs", "holdstill", "thisbig", "endtoend", "evenbigger"]
REELS = 6
#: how many times as often a feature starts with a boost on, as the frozen rules have it (SPEC 4.9): the maths' own measurement has
#: to agree with these, to the nearest whole number, or this script stops
TIMES_AS_OFTEN = {"tipoff": 8, "twologs": 4}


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
    pays = lambda table: [{"kind": int(kind), "pays": pay} for kind, pay in sorted((int(k), v) for entry in table or [] for k, v in entry.items())]
    config["symbols"] = OrderedDict((name, {**flat[name], "paytable": pays(flat[name].get("paytable"))}) for name in SYMBOL_ORDER)
    for name, strips in config["paddingReels"].items():
        if len(strips) != REELS or min(map(len, strips)) < 40:
            raise SystemExit(f"paddingReels.{name}: {REELS} strips of 40 cells or more, please")

    rules = json.loads((source / f"feature_rules_{GAME_ID}.json").read_text(encoding="utf-8"))
    natural = rules["features"]["natural"]
    if not rules["logPaysTenthOfNumber"] or rules["stirsPerSpin"] != 1:
        raise SystemExit("the rules page says a log pays a tenth of its number, and that the lake moves once a spin")
    # `open`: how many reels are up when the first spin starts. In TALLER THAN THE DOOR that is all of them, each at 1
    big = lambda rule: {"feature": "big", "spins": rule["spins"], "open": REELS}
    if any(rule.get("start", 1) != 1 for rule in (natural["big"], rules["features"]["thisbig"], rules["features"]["evenbigger"])):
        raise SystemExit("the rules page says every number starts at 1 in TALLER THAN THE DOOR")
    config["feature"] = {
        "minReels": rules["minReels"],
        "maxWays": rules["ways"],
        "bread": rules["breadValues"],
        "jam": rules["jamValues"],
        "maxJars": rules["maxJars"],
        "logShare": 0.1,
        "scatters": rules["scatters"],
        "features": {
            "natural_hold": {"feature": "hold", **natural["hold"]},
            "natural_big": big(natural["big"]),
            "holdstill": {"feature": "hold", "spins": rules["features"]["holdstill"]["spins"], "open": rules["features"]["holdstill"]["open"]},
            "thisbig": big(rules["features"]["thisbig"]),
            "endtoend": {"feature": "none", "spins": 1, "open": REELS, "least": rules["endtoendMinimum"]},
            "evenbigger": big(rules["features"]["evenbigger"]),
        },
        "timesAsOften": TIMES_AS_OFTEN,
    }
    measured = MATH / "design" / "measured.json"
    if measured.exists():
        rate = {mode: entry["paid"]["feature"] for mode, entry in json.loads(measured.read_text(encoding="utf-8")).items() if mode in ("base", *TIMES_AS_OFTEN)}
        found = {mode: rate[mode] / rate["base"] for mode in TIMES_AS_OFTEN}
        # the copy says "more than N times as often": the whole number below what the published books give
        wrong = {mode: round(times, 3) for mode, times in found.items() if int(times) != TIMES_AS_OFTEN[mode]}
        if wrong:
            raise SystemExit(f"measured.json: a feature starts {wrong} times as often, the copy says more than {TIMES_AS_OFTEN}")
        print("  timesAsOften: measured " + ", ".join(f"{mode} {times:.2f}" for mode, times in found.items()))
    else:
        print("  timesAsOften: NOT MEASURED yet (no measured.json): the frozen rules' own figures, SPEC 4.9")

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
