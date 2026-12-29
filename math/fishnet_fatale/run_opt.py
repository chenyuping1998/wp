"""Re-run only the optimizer on the books already in library/ (no simulation), then rewrite the configs, the stat
sheet and the format checks (from Dragon Tide). Fishnet Fatale v2 (12-14): MODES is required; SKIP_STATS=1 skips the
stat sheet / format checks, STATS_ONLY=1 skips the optimizer.

  MODES=ante RUST_THREADS=6 python3 run_opt.py
  STATS_ONLY=1 python3 run_opt.py
"""
import os

from gamestate import GameState
from game_config import GameConfig
from game_optimization import OptimizationSetup
from optimization_program.run_script import OptimizationExecution
from utils.game_analytics.run_analysis import create_stat_sheet
from utils.rgs_verification import execute_all_tests
from src.write_data.write_configs import generate_configs
from src.config.paths import PROJECT_PATH

if __name__ == "__main__":
    # Fishnet Fatale v2 (12-14): no default any more; a bare run used to re-optimise base/ante/bonus/super_bonus,
    # whose published tables must stay as v1. Name the modes: MODES=ante python3 run_opt.py
    modes = [m for m in os.environ.get("MODES", "").split(",") if m]
    # STATS_ONLY=1: no optimizer at all, only the configs, the stat sheet and the format checks (run it once after
    # the last optimizer call; the optimizer is not reproducible run to run)
    stats_only = os.environ.get("STATS_ONLY") == "1"
    assert modes or stats_only, "set MODES=<mode>[,<mode>...] (or STATS_ONLY=1)"
    # SKIP_STATS=1: optimise and rewrite the configs only (the stat sheet and format checks read every mode's books)
    skip_stats = os.environ.get("SKIP_STATS") == "1"
    rust_threads = int(os.environ.get("RUST_THREADS", 6))
    config = GameConfig()
    gamestate = GameState(config)
    OptimizationSetup(config)
    # the optimizer reads bet modes, fences and bias from math_config.json, so write it first
    generate_configs(gamestate)
    if not stats_only:
        OptimizationExecution().run_all_modes(config, modes, rust_threads)
        generate_configs(gamestate)
    if not skip_stats:
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}, {"symbol": "pearl"}])
        # execute_all_tests writes games/<id>/library/stats_summary.json relative to the SDK root; the optimizer
        # chdirs there, a STATS_ONLY run has not
        os.chdir(PROJECT_PATH)
        execute_all_tests(config)
