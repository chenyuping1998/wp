"""Dragon Tide: re-run only the optimizer on the books already in library/ (no simulation),
then rewrite the configs, the stat sheet and the format checks. Use it to retune
game_optimization.py targets without the ~2 h book run.

  MODES=base,bonus RUST_THREADS=6 python3 run_opt.py
"""
import os

from gamestate import GameState
from game_config import GameConfig
from game_optimization import OptimizationSetup
from optimization_program.run_script import OptimizationExecution
from utils.game_analytics.run_analysis import create_stat_sheet
from utils.rgs_verification import execute_all_tests
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    modes = os.environ.get("MODES", "base,ante,bonus,super_bonus").split(",")
    rust_threads = int(os.environ.get("RUST_THREADS", 6))
    config = GameConfig()
    gamestate = GameState(config)
    OptimizationSetup(config)
    # the optimizer reads bet modes, fences and bias from math_config.json, so write it first
    generate_configs(gamestate)
    OptimizationExecution().run_all_modes(config, modes, rust_threads)
    generate_configs(gamestate)
    create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}, {"symbol": "pearl"}])
    execute_all_tests(config)
