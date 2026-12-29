"""RAM and time per book for the full-run plan: one batch of each mode, criteria in the quota
proportions, kept in memory as the SDK keeps a batch (state.library).

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/ram_time.py [N] [--trace]

N books per mode (default 1250). --trace measures the held batch with tracemalloc (slows the loop
~2-4x, so time without it). Pure round time: no JSON writing, no worker start-up, no merge."""
import gc, os, resource, sys, time, tracemalloc
GAME = "/Users/stone/stake-engine/math-sdk/games/YachtParty"
sys.path.insert(0, GAME); sys.path.insert(0, "/Users/stone/stake-engine/math-sdk")
os.chdir("/Users/stone/stake-engine/math-sdk")
from game_config import GameConfig
from gamestate import GameState
from src.wins.win_manager import WinManager

config = GameConfig(); state = GameState(config)
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
TRACE = "--trace" in sys.argv
BATCH = int(ARGS[0]) if ARGS else 1250
for bm in config.bet_modes:
    dists = bm.get_distributions()
    plan = []
    for d in dists:
        plan += [d._criteria] * max(1, round(BATCH * d._quota))
    plan = plan[:BATCH]
    gc.collect()
    if TRACE:
        tracemalloc.start()
    t0 = time.time()
    keep = {}
    for sim, crit in enumerate(plan):
        state.betmode, state.criteria = bm.get_name(), crit
        state.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
        state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, []
        state.library = {}
        state.run_spin(sim)
        keep[sim] = state.library[sim + 1]
    dt = time.time() - t0
    cur, peak = tracemalloc.get_traced_memory() if TRACE else (0, 0)
    if TRACE:
        tracemalloc.stop()
    print(f"{bm.get_name():10s} {len(plan)} books in {dt:.1f}s ({dt / len(plan) * 1000:.1f} ms/book, one core); " +
          (f"held {cur / 2**20:.1f} MB = {cur / len(plan) / 1024:.0f} KB/book (peak {peak / 2**20:.1f} MB)" if TRACE else "untraced"))
    del keep
print(f"process max RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20:.0f} MB")
