"""Dragon Tide math v3: re-simulate super_bonus only (wasted and opening-board pearls 10x+),
small batches for the 8 GB Mac; then MODES=super_bonus python run_opt.py."""
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books

if __name__ == "__main__":
    config = GameConfig()
    config.write_event_list = False
    gamestate = GameState(config)
    create_books(gamestate, config, {"super_bonus": 50000}, 1250, 4, True, False)
