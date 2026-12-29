"""Generate the Tan Lines (Aurum Tower machine) math artifacts.

    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/run.py --mini [mode ...]
    /Applications/anaconda3/envs/math-sdk/bin/python games/tan_lines/run.py --full [mode ...]
        [--no-sims] [--no-opt] [--no-natural] [--no-analysis] [--no-checks]

One of --mini / --full is required: a bare run does nothing, so the full simulation never starts by accident.
--mini is the whole pipeline (sims, optimizer, natural_features, configs, checks) at small counts: a cheap
end-to-end check of all seven modes before the full run. Its tables are not for release (library/MINI_RUN.txt).

8-core / 8 GB Mac (memory: math-sim-speed): each worker keeps one batch of books in RAM, ~25 KB per free-game
spin, so threads x batch x book size has to stay under ~1 GB. Free games opening higher up the ladder run longer
(12-16 natural: x1 11 spins, x2 ~16, x5 ~35, x12 ~54), so the batch is per mode, and every count divides exactly
by threads x batch (an uneven split silently drops sims).
"""

import os
import sys

from gamestate import GameState
from game_config import GameConfig
from game_optimization import OptimizationSetup
from optimization_program.run_script import OptimizationExecution
from utils.game_analytics.run_analysis import create_stat_sheet
from utils.rgs_verification import execute_all_tests
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    flags = set(a for a in sys.argv[1:] if a.startswith("--"))
    mini, full = "--mini" in flags, "--full" in flags
    if mini == full:
        sys.exit(__doc__)
    num_threads = 2 if mini else 4
    rust_threads = 8
    compression = True
    profiling = False

    # mode: (sims, batch)
    all_runs = {
        "base": (int(1e5), 1250),
        "ante": (int(1e5), 1250),
        "power": (int(1e5), 1250),
        "bonus": (int(5e4), 625),
        "round16": (int(5e4), 500),
        "draw": (int(5e4), 250),
        "semifinal": (int(2.5e4), 250),
    }
    if mini:
        all_runs = {m: (4000 if m in ("base", "ante", "power") else 1500, 250) for m in all_runs}
    unknown = [a for a in sys.argv[1:] if not a.startswith("--") and a not in all_runs]
    if unknown:
        sys.exit(f"unknown mode(s) {unknown}; known: {list(all_runs)}")
    wanted = [m for m in sys.argv[1:] if m in all_runs]
    runs = {m: v for m, v in all_runs.items() if not wanted or m in wanted}
    for m, (n, b) in runs.items():
        assert n % (num_threads * b) == 0, f"{m}: {n} sims do not split into {num_threads} x {b}"
    run_conditions = {
        "run_sims": "--no-sims" not in flags,
        "run_optimization": "--no-opt" not in flags,
        "run_natural": "--no-natural" not in flags,
        "run_analysis": "--no-analysis" not in flags,
        "run_format_checks": "--no-checks" not in flags,
    }
    target_modes = list(runs.keys())

    config = GameConfig()
    gamestate = GameState(config)
    optimization_setup_class = OptimizationSetup(config)

    if run_conditions["run_sims"]:
        for mode, (n, batch) in runs.items():
            # The SDK writes lookUpTable_<mode>_0.csv only when it is missing: drop the old one with the old books.
            stale = os.path.join(config.publish_path, f"lookUpTable_{mode}_0.csv")
            if os.path.exists(stale):
                os.remove(stale)
            # create_books deletes the temp folder when it is done; one call per mode needs it back each time
            os.makedirs(gamestate.output_files.temp_path, exist_ok=True)
            create_books(gamestate, config, {mode: n}, batch, num_threads, compression, profiling)

    generate_configs(gamestate)
    marker = os.path.join(config.library_path, "MINI_RUN.txt")
    if mini:
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("Mini run (run.py --mini): small counts, whole pipeline. Not for release.\n")
    elif os.path.exists(marker) and not wanted:
        os.remove(marker)

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        generate_configs(gamestate)

    if run_conditions["run_optimization"] and run_conditions["run_natural"]:
        # House-rules A8: the optimizer keeps each fence's rate and mean but squeezes its spread. Give every fence
        # its natural per-book distribution back (same rate and mean, RTP unchanged); only the modes of this run.
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "design"))
        from natural_features import apply as natural_features
        natural_features(config.publish_path, modes=target_modes)
        generate_configs(gamestate)

    if run_conditions["run_analysis"]:
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}])

    if run_conditions["run_format_checks"]:
        execute_all_tests(config)
