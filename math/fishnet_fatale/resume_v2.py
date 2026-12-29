"""Dragon Tide: finish a run that stopped after the bonus books were simulated (8 GB Mac ran
out of memory with 3 x 16,666 FG books per worker).

1. combine the bonus temp files already in library/temp_multi_threaded_files
2. simulate super_bonus in small batches (4 workers x 1,250 books x 10 batches) and skip the
   per-worker event list, so each worker holds ~1/13 of the books it held before
Then run run_opt.py (optimizer, configs, stat sheet, format checks).
"""
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books
from src.write_data.write_data import output_lookup_and_force_files

if __name__ == "__main__":
    config = GameConfig()
    config.write_event_list = False
    gamestate = GameState(config)
    gamestate.betmode = "bonus"
    for bm in config.bet_modes:
        if bm.get_name() == "bonus":
            gamestate.config.wincap = bm.get_wincap()
    output_lookup_and_force_files(3, 50000, config.game_id, "bonus", gamestate, num_sims=50000, compress=True)
    create_books(gamestate, config, {"super_bonus": 50000}, 1250, 4, True, False)
