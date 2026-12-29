"""Generate the Yacht Party math artifacts.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/run.py --smoke [mode ...]
    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/run.py --full [mode ...]
        [--no-sims] [--no-opt] [--no-natural] [--no-analysis] [--no-checks]

One of --smoke / --full is required: a bare run does nothing, so the full simulation and the
optimizer never start by accident (8 GB Mac; the full run needs Stone's go-ahead).

8-core / 8 GB Mac: each worker keeps one batch of books in RAM, so threads x batch x book size
has to stay well under 1.5 GB (4 x 1250 divides every full count below). Book sizes: see
design/logs/smoke_run.log.

--smoke: tiny counts, 2 threads x 250, NO optimization and NO analysis: a pipeline check. Its
books are valid rounds (design/check_books.py passes on them) but its lookup weights are raw
(library/SMOKE_RUN.txt marks them).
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
    smoke, full = "--smoke" in flags, "--full" in flags
    if smoke == full:
        sys.exit(__doc__)
    num_threads = 2 if smoke else 4
    rust_threads = 8
    batching_size = 250 if smoke else 1250
    compression = True
    profiling = False

    # 12-04: buys 50k for a thicker top end (Stone OK); 12-06: buy_fg_deluxe added (Stone: 250x buy)
    all_sims = {"base": int(1e5), "ante": int(1e5), "buy_fg": int(5e4), "buy_bonus": int(5e4),
                "buy_fg_deluxe": int(5e4)}
    if smoke:
        all_sims = {"base": 2000, "ante": 2000, "buy_fg": 500, "buy_bonus": 500, "buy_fg_deluxe": 500}
    # A misspelt mode used to fall through to "every mode" (base and ante re-simulated): refuse it.
    unknown = [a for a in sys.argv[1:] if not a.startswith("--") and a not in all_sims]
    if unknown:
        sys.exit(f"unknown mode(s) {unknown}; known: {list(all_sims)}")
    wanted = [m for m in sys.argv[1:] if m in all_sims]
    num_sim_args = {m: n for m, n in all_sims.items() if not wanted or m in wanted}
    run_conditions = {
        "run_sims": "--no-sims" not in flags,
        "run_optimization": full and "--no-opt" not in flags,
        "run_analysis": full and "--no-analysis" not in flags,
        "run_format_checks": "--no-checks" not in flags,
    }
    target_modes = list(num_sim_args.keys())

    config = GameConfig()
    gamestate = GameState(config)
    if run_conditions["run_optimization"] or run_conditions["run_analysis"]:
        optimization_setup_class = OptimizationSetup(config)

    if run_conditions["run_sims"]:
        # The SDK writes publish_files/lookUpTable_<mode>_0.csv only when it is missing, so a table
        # from an earlier run would sit next to the new books (payout-hash mismatch in
        # execute_all_tests). New books -> drop the old table first; create_books then publishes the
        # raw one and the optimizer (full run) overwrites it.
        for mode in target_modes:
            stale = os.path.join(config.publish_path, f"lookUpTable_{mode}_0.csv")
            if os.path.exists(stale):
                os.remove(stale)
        create_books(gamestate, config, num_sim_args, batching_size, num_threads, compression, profiling)

    generate_configs(gamestate)
    marker = os.path.join(config.library_path, "SMOKE_RUN.txt")
    if smoke:
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("Smoke run (run.py --smoke): tiny counts, NO optimization. Books are valid rounds for\n"
                         "event-shape checks and story fixtures; lookup weights are raw (RTP meaningless).\n")
    elif os.path.exists(marker):
        os.remove(marker)

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        generate_configs(gamestate)

    if full and "--no-natural" not in flags:
        # 12-04: the optimizer meets each feature fence's rate and mean but squeezes its spread (base SD
        # 10.7 < house A8 20-50; top-tier collect 1 in ~1,800 FGs vs the approved 1 in 26). Give every
        # feature fence its natural per-book distribution back, same probability and mean (RTP unchanged).
        # Idempotent; must run before the configs, the stat sheet and execute_all_tests.
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "design"))
        from natural_features import apply as natural_features
        natural_features(config.publish_path, modes=target_modes)   # 12-06: only the modes of this run
        generate_configs(gamestate)

    if run_conditions["run_analysis"]:
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "S1"}, {"symbol": "S2"}, {"symbol": "cardHook"},
                                                  {"symbol": "respin"}])

    if run_conditions["run_format_checks"]:
        execute_all_tests(config)
