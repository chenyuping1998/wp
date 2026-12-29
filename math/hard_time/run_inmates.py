"""Build the digger's and the bruiser's math modes (SPEC.md "選角：三位囚犯").

    cd math-sdk; PYTHONPATH=. /Applications/anaconda3/envs/math-sdk/bin/python games/hard_time/run_inmates.py --mini|--full [mode ...] [--no-sims]

Use this, not run.py: run.py simulates and optimises the boss and the three buys
again, and those four are published (math v3) and must not move by a byte.

Steps: books of the hands without a feature (SDK create_books) -> library/inmates_raw
-> design/build_inmates.py: weights, plus the boss's own feature books at the
boss's own weights -> library/publish_files -> configs -> format checks.
The four published modes are hashed before and after.
"""

import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "design"))

from build_inmates import build  # noqa: E402
from game_config import INMATE_BOOKS, INMATES, GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.state.run_sims import create_books  # noqa: E402
from src.write_data.write_configs import make_be_config, make_fe_config, make_index_config  # noqa: E402
from utils.rgs_verification import execute_all_tests  # noqa: E402

THREADS, BATCH = 4, 1250
PUBLISHED = ("base", "bonus", "bonus_hits", "bonus_epic")


def hashes(folder):
    """sha256 of the eight files of the published modes."""
    out = {}
    for mode in PUBLISHED:
        for name in (f"books_{mode}.jsonl.zst", f"lookUpTable_{mode}_0.csv"):
            with open(os.path.join(folder, name), "rb") as handle:
                out[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    return out


if __name__ == "__main__":
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    modes = [a for a in sys.argv[1:] if not a.startswith("--")] or list(INMATES)
    if ("--mini" in flags) == ("--full" in flags) or set(modes) - set(INMATES):
        sys.exit(__doc__)
    sims = sum(INMATE_BOOKS.values()) // (12 if "--mini" in flags else 1)
    batch = BATCH if "--full" in flags else sims // THREADS
    assert sims % (THREADS * batch) == 0, (sims, batch)

    config = GameConfig()
    gamestate = GameState(config)
    before = hashes(config.publish_path)
    raw = os.path.join(config.library_path, "inmates_raw")
    os.makedirs(raw, exist_ok=True)
    if "--no-sims" not in flags:
        for mode in modes:
            os.makedirs(gamestate.output_files.temp_path, exist_ok=True)  # create_books deletes it after each call
            create_books(gamestate, config, {mode: sims}, batch, THREADS, True, False)
            for name in (f"books_{mode}.jsonl.zst", f"lookUpTable_{mode}_0.csv"):
                shutil.move(os.path.join(config.publish_path, name), os.path.join(raw, name))
    for mode in modes:
        build(mode, mini="--mini" in flags)
    if all(os.path.exists(os.path.join(config.publish_path, f"books_{m}.jsonl.zst")) for m in INMATES):
        make_fe_config(gamestate)
        make_be_config(gamestate)
        make_index_config(gamestate)
        execute_all_tests(config)
    assert hashes(config.publish_path) == before, "a published mode changed"
    print("published modes unchanged; run_inmates.py finished")
