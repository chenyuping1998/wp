"""Score the RAW (unoptimized) distributions with stakecli.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/raw_stakecli.py OUT_DIR [base_n] [bonus_n]
    STAKE_NO_UPDATE_CHECK=1 stakecli compliance OUT_DIR

Unconditioned rounds (base: natural spins; bonus / bonus_plus: the bought BONUS) are
written as weight-1 lookup tables plus stub books (finalWin only) into OUT_DIR, which
should be a scratch folder. RTP / cross-mode lines are meaningless here; the tail,
volatility and hit-rate lines show how far the raw shape is from the star tiers.
"""
import sys, os, json, random
ROOT='/Users/stone/stake-engine/math-sdk'; GAME=ROOT+'/games/TunnelTeller'
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); os.chdir(ROOT)
from game_config import GameConfig
from gamestate import GameState
from src.wins.win_manager import WinManager
out = sys.argv[1]; nb = int(sys.argv[2]) if len(sys.argv) > 2 else 100000; nf = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
os.makedirs(out, exist_ok=True)
config = GameConfig(); st = GameState(config)
modes = []
for mode, crit, n in (("base", "basegame", nb), ("bonus", "freegame", nf), ("bonus_plus", "freegame", nf)):
    st.betmode, st.criteria = mode, crit
    st.win_manager = WinManager('basegame', 'freegame', config.wincap)
    trig = None if mode == 'base' else st.get_current_distribution_conditions()['trigger']
    random.seed(20261127 + len(mode))
    with open(f'{out}/lookUpTable_{mode}_0.csv', 'w') as f, open(f'{out}/books_{mode}.jsonl', 'w') as g:
        for sim in range(n):
            st.sim = sim; st.reset_book(); st.play_round(trig); st.temp_wins = []
            p = int(round(st.final_win * 100))
            f.write(f'{sim + 1},1,{p}\n')
            g.write(json.dumps({"id": sim + 1, "payoutMultiplier": p, "events": [{"index": 0, "type": "finalWin", "amount": p}]}) + '\n')
    cost = st.get_current_betmode().get_cost()
    modes.append({"name": mode, "cost": cost, "events": f"books_{mode}.jsonl.zst", "weights": f"lookUpTable_{mode}_0.csv"})
import zstandard
for m in modes:
    raw = open(f"{out}/books_{m['name']}.jsonl", 'rb').read()
    open(f"{out}/books_{m['name']}.jsonl.zst", 'wb').write(zstandard.ZstdCompressor(level=3).compress(raw))
    os.remove(f"{out}/books_{m['name']}.jsonl")
json.dump({"modes": modes}, open(f'{out}/index.json', 'w'), indent=2)
print('wrote', out)
