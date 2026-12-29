"""Re-simulate super_bonus only, small batches for the 8 GB Mac; then MODES=super_bonus python run_opt.py.
Plumed Altar math v2 (2026-11-24): the tier runs on FRS (twice the gems) with normal pearl values.
(Dragon Tide math v3 used it for the 10x+ pearls.)
  cd games/delft_tulips && PYTHONPATH=../.. /Applications/anaconda3/envs/math-sdk/bin/python resim_super.py"""
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books

if __name__ == "__main__":
    config = GameConfig()
    config.write_event_list = False
    gamestate = GameState(config)
    create_books(gamestate, config, {"super_bonus": 50000}, 1250, 4, True, False)
