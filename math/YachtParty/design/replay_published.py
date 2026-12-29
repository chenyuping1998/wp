"""Replay published books through the current round logic (2026-12-06: proof that the buy-round code
changes leave base / ante untouched).

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/replay_published.py \
        [--every K] [mode ...]           (default: base ante, every 10th book + every feature / cap book)

Each sampled book is replayed with its own id (the SDK's book id is its sim number; reset_seed(sim)
seeds sim + 1) and its own criteria, and the whole book (events, payout, base/free game wins,
criteria) must come out identical. A difference means the round logic or the mode's conditions
changed since the books were written.
"""
import io
import json
import os
import sys

import zstandard

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402


def stream(path):
    with open(path, "rb") as fh:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8"):
            if line.strip():
                yield json.loads(line)


def main():
    args = sys.argv[1:]
    every = 10
    if "--every" in args:
        i = args.index("--every")
        every = int(args[i + 1])
        del args[i:i + 2]
    modes = args or ["base", "ante"]
    config = GameConfig()
    state = GameState(config)
    pub = os.path.join(GAME, "library", "publish_files")
    bad_total = 0
    for mode in modes:
        state.betmode = mode
        state.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
        state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, []
        n = same = 0
        by_criteria = {}
        first_bad = None
        for book in stream(os.path.join(pub, f"books_{mode}.jsonl.zst")):
            bid, crit = book["id"], book["criteria"]
            if bid % every and crit not in ("freegame", "bonus", "wincap"):
                continue
            state.criteria = crit
            state.library = {}
            state.run_spin(bid)
            got = json.loads(json.dumps(state.library[bid + 1]))
            n += 1
            ok = got == book
            same += ok
            by_criteria[crit] = by_criteria.get(crit, 0) + 1
            if not ok and first_bad is None:
                first_bad = bid
        bad_total += n - same
        print(f"{mode:6s} replayed {n} books ({', '.join(f'{k} {v}' for k, v in sorted(by_criteria.items()))}): "
              f"{same} identical, {n - same} different" + (f" (first id {first_bad})" if first_bad else ""), flush=True)
    sys.exit(1 if bad_total else 0)


if __name__ == "__main__":
    main()
