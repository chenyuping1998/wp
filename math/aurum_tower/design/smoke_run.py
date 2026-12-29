"""Small end-to-end run: assertions, a few hundred books per mode, configs.

    /Applications/anaconda3/envs/math-sdk/bin/python games/aurum_tower/design/smoke_run.py [base bonus super] [--out DIR] [--compress]

Default: writes plain .jsonl books into library/books so
new-games/aurum-tower/qa/regress_books.py --l4-three 0.1 --super-start 1 can
check the rules on them. NOTE the default also overwrites library/lookup_tables,
library/forces, library/configs and publish_files/index.json with smoke-size
data.

--out DIR   write everything under DIR/wild_alchemy/library instead, leaving
            the real library untouched (use this for measurements);
--compress  .jsonl.zst books (what design/block_shares.py reads fastest);
            regress_books.py needs the plain default.

Single thread, batches of 100 books, so memory stays flat. The main guard
matters: run_sims spawns worker processes that re-import this module.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from game_optimization import OptimizationSetup  # noqa: E402
from src.state.run_sims import create_books  # noqa: E402
from src.write_data.write_configs import generate_configs  # noqa: E402


def parse(argv):
    counts, out, compress = [], None, False
    args = iter(argv)
    for arg in args:
        if arg == "--out":
            out = os.path.abspath(next(args))
        elif arg == "--compress":
            compress = True
        else:
            counts.append(int(arg))
    return (counts[:3] or [2000, 300, 300]), out, compress


def main():
    counts, out, compress = parse(sys.argv[1:])
    if out:
        # OutputFiles reads this module global when the game state is built.
        import src.config.output_filenames as output_filenames

        output_filenames.PATH_TO_GAMES = out
        print("writing to", os.path.join(out, "wild_alchemy", "library"))
    config = GameConfig()
    OptimizationSetup(config)
    for bm in config.bet_modes:
        print("mode", bm.get_name(), "rtp", bm.get_rtp(), "cost", bm.get_cost())
    config.output_regular_json = False
    gamestate = GameState(config)
    create_books(
        gamestate,
        config,
        {"base": counts[0], "bonus": counts[1], "super_bonus": counts[2]},
        batch_size=100,
        threads=1,
        compress=compress,
        profiling=False,
    )
    generate_configs(gamestate)
    print("done")


if __name__ == "__main__":
    main()
