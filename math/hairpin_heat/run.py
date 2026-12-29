"""Generate all Hairpin Heat math artifacts.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/run.py [mode ...]

8-core / 8 GB Mac: each worker keeps one batch of books in RAM, so threads x batch x book size has
to stay well under 1.5 GB. Books here are small (one board per spin, at most a few dozen spins), and
4 x 1250 divides every count below exactly.
"""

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
    num_threads = 4
    rust_threads = 8
    batching_size = 1250
    compression = True
    profiling = False

    all_sims = {
        "base": int(1e5),
        "buy_car": int(2e4),
        "buy_vs": int(2e4),
        "bonus": int(2e4),
        "super_bonus": int(2e4),
    }
    wanted = [m for m in sys.argv[1:] if m in all_sims]
    num_sim_args = {m: n for m, n in all_sims.items() if not wanted or m in wanted}
    flags = set(a for a in sys.argv[1:] if a.startswith("--"))
    run_conditions = {
        "run_sims": "--no-sims" not in flags,
        "run_optimization": "--no-opt" not in flags,
        "run_analysis": "--no-analysis" not in flags,
        "run_format_checks": "--no-checks" not in flags,
    }
    target_modes = list(num_sim_args.keys())

    config = GameConfig()
    gamestate = GameState(config)
    if run_conditions["run_optimization"] or run_conditions["run_analysis"]:
        optimization_setup_class = OptimizationSetup(config)

    if run_conditions["run_sims"]:
        create_books(gamestate, config, num_sim_args, batching_size, num_threads, compression, profiling)

    generate_configs(gamestate)

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        # Stone 2026-12-04: free games every 120 base spins (base table only; design/fg_cycle.py).
        if "base" in target_modes:
            import os
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "design"))
            from fg_cycle import apply_fg_cycle
            os.environ["FG_CYCLE_NEW_BASELINE"] = "1"
            apply_fg_cycle()
        generate_configs(gamestate)

    if run_conditions["run_analysis"]:
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter_fg"}, {"symbol": "scatter_sfg"}])

    if run_conditions["run_format_checks"]:
        execute_all_tests(config)
