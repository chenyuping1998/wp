"""Generate the lake_thing math artifacts.

    /Applications/anaconda3/envs/math-sdk/bin/python games/lake_thing/run.py --mini [mode ...]
    /Applications/anaconda3/envs/math-sdk/bin/python games/lake_thing/run.py --full [mode ...] [--no-sims] [--no-checks]

One of --mini / --full is required, so the full simulation never starts by accident. --mini is the whole pipeline at
small counts (library/MINI_RUN.txt marks it): the client's first books, not for release.

Steps: books (SDK create_books) -> weights (design/solve_weights.py, no optimizer) -> configs -> RGS format checks.
8 GB Mac: a book is 1-15 KB of JSON; threads x batch stays at 4 x 1250 (half of it where the features are long), and every
count divides by threads x batch.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "design"))

from game_config import GameConfig, check_params, feature_rules  # noqa: E402
from gamestate import GameState  # noqa: E402
from solve_weights import main as solve_weights  # noqa: E402
from src.state.run_sims import create_books  # noqa: E402
from src.write_data.write_configs import generate_configs  # noqa: E402
from utils.rgs_verification import execute_all_tests  # noqa: E402

FULL = {
    "base": (100_000, 1250), "tipoff": (100_000, 1250), "twologs": (100_000, 1250), "holdstill": (100_000, 625),
    "thisbig": (100_000, 625), "endtoend": (100_000, 1250), "evenbigger": (50_000, 625),
}
MINI = {m: ((10000, 1250) if m in ("base", "tipoff", "twologs", "endtoend") else (4000, 500)) for m in FULL}

if __name__ == "__main__":
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]
    mini, full = "--mini" in flags, "--full" in flags
    if mini == full or flags - {"--mini", "--full", "--no-sims", "--no-checks"}:
        sys.exit(__doc__)
    if set(wanted) - set(FULL):
        sys.exit(f"unknown mode(s) {set(wanted) - set(FULL)}; known: {list(FULL)}")
    threads = 2 if mini else 4
    runs = {m: v for m, v in (MINI if mini else FULL).items() if not wanted or m in wanted}
    for mode, (sims, batch) in runs.items():
        assert sims % (threads * batch) == 0, f"{mode}: {sims} sims do not split into {threads} x {batch}"

    check_params()
    config = GameConfig()
    gamestate = GameState(config)

    if "--no-sims" not in flags:
        for mode, (sims, batch) in runs.items():
            stale = os.path.join(config.publish_path, f"lookUpTable_{mode}_0.csv")
            if os.path.exists(stale):
                os.remove(stale)  # the SDK only writes it when it is missing
            os.makedirs(gamestate.output_files.temp_path, exist_ok=True)  # create_books deletes it after each call
            create_books(gamestate, config, {mode: sims}, batch, threads, True, False)
        marker = os.path.join(config.library_path, "MINI_RUN.txt")
        if mini:
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write("Mini run (run.py --mini): small counts, whole pipeline. Not for release.\n")
        elif os.path.exists(marker) and not wanted:
            os.remove(marker)

    solve_weights(list(runs))
    have_all = all(os.path.exists(os.path.join(config.publish_path, f"books_{m}.jsonl.zst")) for m in FULL)
    if have_all:
        generate_configs(gamestate)
        with open(os.path.join(config.library_path, "configs", "feature_rules_lake_thing.json"), "w", encoding="utf-8") as handle:
            json.dump(feature_rules(), handle, indent=1)
        if "--no-checks" not in flags:
            execute_all_tests(config)
    print("run.py finished")
