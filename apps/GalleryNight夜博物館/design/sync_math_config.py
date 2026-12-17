"""Sync src/game/config.ts from the math-sdk output.

    python sync_math_config.py [path/to/math-sdk]

The math SDK writes `config_fe_<game_id>.json`, but its `symbols` field is a
list of single-key objects while the frontend indexes symbols by name
(`types.ts`: `keyof typeof config.symbols`). This script flattens that and
stamps the studio/game identifiers.
"""

import csv
import hashlib
import json
import os
import sys
from collections import OrderedDict
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_SDK = os.path.abspath(os.path.join(APP, "..", "..", "..", "math-sdk"))

MATH_ID = "GalleryNight"  # math-sdk game_id; folder games/GalleryNight夜博物館 is found by prefix
GAME_NAME = "gallery_night"
PROVIDER_NAME = "igs"
FRONTEND_GAME_ID = "GalleryNight"

# Presentation order for the paytable modal: specials first, then high to low.
SYMBOL_ORDER = ["W", "S", "H1", "H2", "H3", "H4", "L1", "L2", "L3", "L4"]


def sync_published_maxima(config, config_path):
    """Advertise the maximum available in each published distribution."""
    config_path = Path(config_path)
    bundle = config_path.parents[1] / "publish_files"
    index = json.loads((bundle / "index.json").read_text(encoding="utf-8"))
    for mode in index["modes"]:
        with (bundle / mode["weights"]).open(encoding="utf-8", newline="") as lookup:
            maximum = max(int(payout) for _, weight, payout in csv.reader(lookup) if int(weight) > 0)
        config["betModes"][mode["name"]]["max_win"] = maximum // 100 if maximum % 100 == 0 else maximum / 100

    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=4), encoding="utf-8")
    backend_path = config_path.with_name("config.json")
    backend = json.loads(backend_path.read_text(encoding="utf-8"))
    backend["frontendConfig"]["sha256"] = hashlib.sha256(config_path.read_bytes()).hexdigest()
    for mode in backend["bookShelfConfig"]:
        mode["maxWin"] = config["betModes"][mode["name"]]["max_win"]
    backend_path.write_text(json.dumps(backend, ensure_ascii=False, indent=4), encoding="utf-8")


def main():
    sdk = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SDK
    games = os.path.join(sdk, "games")
    found = [n for n in os.listdir(games) if n.startswith(MATH_ID) and os.path.isdir(os.path.join(games, n))]
    if len(found) != 1:
        raise SystemExit(f"expected one games/{MATH_ID}* folder, found {found}")
    folder = found[0]
    source = os.path.join(games, folder, "library", "configs", f"config_fe_{MATH_ID}.json")
    if not os.path.exists(source):
        raise SystemExit(f"math config not found: {source}\nRun games/{folder}/run.py first.")

    config = json.loads(Path(source).read_text(encoding="utf-8"))
    sync_published_maxima(config, source)
    config["providerName"] = PROVIDER_NAME
    config["gameName"] = GAME_NAME
    config["gameID"] = FRONTEND_GAME_ID

    flat = {}
    for entry in config["symbols"]:
        flat.update(entry)

    missing = set(flat) - set(SYMBOL_ORDER)
    if missing:
        raise SystemExit(f"SYMBOL_ORDER is missing symbols emitted by the math: {sorted(missing)}")
    config["symbols"] = OrderedDict((name, flat[name]) for name in SYMBOL_ORDER if name in flat)

    target = os.path.join(APP, "src", "game", "config.ts")
    with open(target, "w", encoding="UTF-8") as handle:
        handle.write(
            f"// Generated from math-sdk games/{folder}/library/configs/config_fe_{MATH_ID}.json\n"
            "// Regenerate with design/sync_math_config.py after re-running the math.\n"
            "export default " + json.dumps(config, indent="\t") + " as const;\n"
        )

    print(f"wrote {target}")
    print(f"  modes    {list(config['betModes'])}")
    print(f"  symbols  {list(config['symbols'])}")
    print(f"  grid     {config['numReels']}x{config['numRows'][0]}, {len(config['paylines'])} paylines")


if __name__ == "__main__":
    main()
