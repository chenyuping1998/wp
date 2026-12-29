"""Natural (unconditioned) shares of the base game by kind of spin, for design/weigh_books.py.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/natural_stats.py [spins]
Writes design/natural_base.json: per kind, share of spins and share of those that pay.
"""
import os, sys, random, collections, json
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..')); ROOT = os.path.abspath(os.path.join(GAME, '..', '..'))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); os.chdir(ROOT)
from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
random.seed(20261114)
config = GameConfig(); st = GameState(config)
out = {}
for mode, crit in (('base', 'basegame'), ('buy_fire', 'basegame'), ('buy_vs', 'basegame')):
    st.betmode, st.criteria = mode, crit
    st.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
    st.library = {}; st.recorded_events = {}; st._recorded_book_ids = {}; st._payout_ints = []; st.num_sims = 1
    layout = st.get_current_distribution_conditions()['force_layout']
    cnt = collections.Counter(); pay = collections.Counter(); tot = collections.defaultdict(float)
    m = n if mode == 'base' else n // 4
    for sim in range(m):
        st.sim = sim; st.reset_book(); st.play_round(layout); st.temp_wins = []
        ev = st.book.events; kinds = [e['type'] for e in ev]
        if 'fireReel' in kinds: k = 'volley'
        elif any(e['type'] == 'duelReel' and e['expanded'] for e in ev): k = 'duel_shown'
        elif 'duelReel' in kinds: k = 'duel_idle'
        else: k = 'plain'
        cnt[k] += 1; pay[k] += st.final_win > 0; tot[k] += st.final_win
    out[mode] = {k: {'share': cnt[k] / m, 'pays': pay[k] / cnt[k], 'mean': tot[k] / cnt[k]} for k in cnt}
    print(mode, {k: (round(v['share'], 4), round(v['pays'], 4), round(v['mean'], 2)) for k, v in out[mode].items()})
json.dump(out, open(os.path.join(HERE, 'natural_base.json'), 'w'), indent=1)
