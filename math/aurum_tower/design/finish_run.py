"""Finish a run whose per-thread temp files all exist but whose parent hung
while joining the workers: merge the named mode's books/LUT/force parts, then
configs, optimizer, analysis and format checks for every mode.

    /Applications/anaconda3/envs/math-sdk/bin/python games/aurum_tower/design/finish_run.py [mode=num_sims ...]

Default: super_bonus=20000 (threads 10, batch 5000 — run.py's layout).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from gamestate import GameState  # noqa: E402
from game_config import GameConfig  # noqa: E402
from game_optimization import OptimizationSetup  # noqa: E402
from optimization_program.run_script import OptimizationExecution  # noqa: E402
from utils.game_analytics.run_analysis import create_stat_sheet  # noqa: E402
from utils.rgs_verification import execute_all_tests  # noqa: E402
from src.write_data.write_data import output_lookup_and_force_files  # noqa: E402
from src.write_data.write_configs import generate_configs  # noqa: E402


def main():
    merges = {"super_bonus": 20000}
    if len(sys.argv) > 1:
        merges = {}
        for item in sys.argv[1:]:
            mode, count = item.split("=")
            merges[mode] = int(count)
    config = GameConfig()
    gamestate = GameState(config)
    OptimizationSetup(config)
    for mode, num_sims in merges.items():
        for bm in config.bet_modes:
            if bm.get_name() == mode:
                gamestate.config.wincap = bm.get_wincap()
        gamestate.betmode = mode
        print("merging temp parts for", mode)
        output_lookup_and_force_files(10, 5000, config.game_id, mode, gamestate, num_sims=num_sims, compress=True)
    generate_configs(gamestate)
    all_modes = [bm.get_name() for bm in config.bet_modes]
    print("optimizing", all_modes)
    OptimizationExecution().run_all_modes(config, all_modes, 20)
    generate_configs(gamestate)
    create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}])
    execute_all_tests(config)
    print("finish done")


if __name__ == "__main__":
    main()
