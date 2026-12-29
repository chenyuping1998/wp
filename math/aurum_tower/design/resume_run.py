"""Finish a run whose base/bonus books already exist: re-simulate the modes
named on the command line (default: super_bonus), then configs, optimizer,
analysis and format checks for ALL modes.

    /Applications/anaconda3/envs/math-sdk/bin/python games/aurum_tower/design/resume_run.py [mode=count ...]

Default: super_bonus=20000. Same threads/batching as run.py so the temp file
layout matches what output_lookup_and_force_files expects.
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
from src.state.run_sims import create_books  # noqa: E402
from src.write_data.write_configs import generate_configs  # noqa: E402


def main():
    sims = {"super_bonus": 20000}
    if len(sys.argv) > 1:
        sims = {}
        for item in sys.argv[1:]:
            mode, count = item.split("=")
            sims[mode] = int(count)
    config = GameConfig()
    gamestate = GameState(config)
    OptimizationSetup(config)
    print("re-simulating", sims)
    create_books(gamestate, config, dict(sims), 5000, 10, True, False)
    generate_configs(gamestate)
    all_modes = [bm.get_name() for bm in config.bet_modes]
    OptimizationExecution().run_all_modes(config, all_modes, 20)
    generate_configs(gamestate)
    create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}])
    execute_all_tests(config)
    print("resume done")


if __name__ == "__main__":
    main()
