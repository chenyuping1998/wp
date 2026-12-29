"""Generate all Tunnel Teller math artifacts.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/run.py [mode ...] [--no-sims]
        [--no-opt] [--no-analysis] [--no-checks] [--smoke]

8-core / 8 GB Mac: each worker keeps one batch of books in RAM, so threads x batch x book size has
to stay well under 1.5 GB. A BONUS book is the large one (a 6x5 reveal every round, about 12
rounds, 15 rounds in bonus_plus); see design/logs/smoke_run.log for measured sizes. 4 x 1250
divides every count below exactly.

--smoke: tiny counts, 2 threads x 250, for a pipeline check only. Its books are valid game
rounds but its lookup tables are NOT optimized (library/SMOKE_RUN.txt marks them).
"""

import os
import shutil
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
    smoke = "--smoke" in flags
    num_threads = 2 if smoke else 4
    rust_threads = 8
    batching_size = 250 if smoke else 1250
    compression = True
    profiling = False

    all_sims = {
        "base": int(1e5),
        "buy_coin": int(2e4),
        "bonus": int(2e4),
        "bonus_plus": int(2e4),
    }
    if smoke:
        all_sims = {"base": 2000, "buy_coin": 500, "bonus": 500, "bonus_plus": 500}
    wanted = [m for m in sys.argv[1:] if m in all_sims]
    num_sim_args = {m: n for m, n in all_sims.items() if not wanted or m in wanted}
    run_conditions = {
        "run_sims": "--no-sims" not in flags,
        "run_optimization": "--no-opt" not in flags and not smoke,
        "run_analysis": "--no-analysis" not in flags and not smoke,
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
    if smoke:
        with open(os.path.join(config.library_path, "SMOKE_RUN.txt"), "w", encoding="utf-8") as handle:
            handle.write("Smoke run (run.py --smoke): tiny counts, NO optimization. Books are valid rounds for\n"
                         "event-shape checks and story fixtures; lookup weights are raw (RTP meaningless).\n")

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        # Stone 2026-11-27: every BONUS fence keeps the game's own shape. Keep the optimizer's
        # tables, then reweight the BONUS fences from them (design/reweight_bonus.py).
        # Math v2 (2026-12-02, coordinator on Stone's "每 12 手一次，倍數大小不變"): base's paying
        # spins keep their raw shape too (base_fence=True), or the optimizer thins the prize-ore
        # spins to 1 in ~41 (design/logs/prize_ore_v2_published_1202.log; raw shape 1 in 12.3).
        kept = os.path.join(config.library_path, "optimizer_tables_run")
        os.makedirs(kept, exist_ok=True)
        for mode in target_modes:
            shutil.copy(os.path.join(config.publish_path, f"lookUpTable_{mode}_0.csv"), kept)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "design"))
        from reweight_bonus import reweight
        reweight(kept, base_fence=True)
        # Stone 2026-12-04: BONUS every 80 base spins (base table only; design/bonus_cycle.py).
        from bonus_cycle import apply_bonus_cycle
        os.environ["BONUS_CYCLE_NEW_BASELINE"] = "1"
        apply_bonus_cycle()
        generate_configs(gamestate)

    if run_conditions["run_analysis"]:
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}, {"symbol": "teller"}, {"symbol": "vault"}])

    if run_conditions["run_format_checks"]:
        execute_all_tests(config)
