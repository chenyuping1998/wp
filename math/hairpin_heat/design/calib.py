"""Raw base-game shape by kind of spin, against the reference sample.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/calib.py [spins]

Reference (307 natural spins): plain 20% hit, mean 0.16x; DUEL shown mean 3.45x;
DUEL not shown mean 0.45x; VOLLEY mean 3.69x; all spins about 0.70x.
"""
import os, sys, random, collections
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..')); ROOT = os.path.abspath(os.path.join(GAME, '..', '..'))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); os.chdir(ROOT)
from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 40000
random.seed(7)
config = GameConfig(); st = GameState(config)
st.betmode, st.criteria = 'base', 'basegame'
st.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
st.library = {}; st.recorded_events = {}; st._recorded_book_ids = {}; st._payout_ints = []; st.num_sims = 1
cat = collections.defaultdict(list)
for sim in range(n):
    st.sim = sim; st.reset_book(); st.play_round(None); st.temp_wins = []
    ev = st.book.events
    kinds = [e['type'] for e in ev]
    if 'fireReel' in kinds: k = 'volley'
    elif any(e['type'] == 'duelReel' and e['expanded'] for e in ev): k = 'duel shown'
    elif 'duelReel' in kinds: k = 'duel idle'
    else: k = 'plain'
    cat[k].append(st.final_win)
tot = sum(sum(v) for v in cat.values())
for k in ('plain', 'duel shown', 'duel idle', 'volley'):
    v = cat[k]
    if v:
        print(f'{k:11s} 1 in {n / len(v):6.1f}  hit {sum(x > 0 for x in v) / len(v):5.1%}  mean {sum(v) / len(v):6.2f}x  '
              f'p50 {sorted(v)[len(v) // 2]:5.1f}  max {max(v):8.1f}  per spin {sum(v) / n:.3f}')
allv = sorted(x for v in cat.values() for x in v)
print(f'all spins: hit {sum(x > 0 for x in allv) / n:.1%}  mean {tot / n:.3f}x  >=10x 1 in {n / max(1, sum(x >= 10 for x in allv)):.0f}  '
      f'>=25x 1 in {n / max(1, sum(x >= 25 for x in allv)):.0f}  >=100x 1 in {n / max(1, sum(x >= 100 for x in allv)):.0f}')
