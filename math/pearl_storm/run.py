"""Dragon Tide: simulate books, optimise, analyse, verify.

  SIMS=2000 PROBE=1 python3 run.py  -> quick natural-distribution probe, no optimizer
"""
import os

from gamestate import GameState
from game_config import GameConfig
from game_optimization import OptimizationSetup
from optimization_program.run_script import OptimizationExecution
from utils.game_analytics.run_analysis import create_stat_sheet
from utils.rgs_verification import execute_all_tests
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":

    num_threads = int(os.environ.get("THREADS", 4))
    rust_threads = int(os.environ.get("RUST_THREADS", 8))
    # Each worker keeps one batch of books in RAM (~270 KB per free-game book). 8 GB Mac:
    # threads x batch x 270 KB <= ~1.5 GB. 1250 divides 100k and 50k sims by 4 threads exactly.
    batching_size = int(os.environ.get("BATCH", 1250))
    compression = True
    profiling = False

    sims = int(os.environ.get("SIMS", 1e5))
    probe = os.environ.get("PROBE") == "1"
    num_sim_args = {"base": sims, "ante": sims, "bonus": sims // 2, "super_bonus": sims // 2}

    run_conditions = {
        "run_sims": True,
        "run_optimization": not probe,
        "run_analysis": not probe,
        "run_format_checks": not probe,
    }
    target_modes = ["base", "ante", "bonus", "super_bonus"]

    config = GameConfig()
    gamestate = GameState(config)
    if run_conditions["run_optimization"] or run_conditions["run_analysis"]:
        optimization_setup_class = OptimizationSetup(config)

    if run_conditions["run_sims"]:
        create_books(
            gamestate,
            config,
            num_sim_args,
            batching_size,
            num_threads,
            compression,
            profiling,
        )

    generate_configs(gamestate)

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        generate_configs(gamestate)

    if run_conditions["run_analysis"]:
        custom_keys = [{"symbol": "scatter"}, {"symbol": "pearl"}]
        create_stat_sheet(gamestate, custom_keys=custom_keys)

    if run_conditions["run_format_checks"]:
        execute_all_tests(config)
