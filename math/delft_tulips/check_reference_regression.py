"""Replay the reference game's real rounds through Dragon Tide's rules and compare every amount.

The reference books (research folder, private; test data only, never shipped) carry each board,
refill and win. This walks them with OUR paytable, pearl rule, TOTAL rule and S pay, and checks
that every winInfo, boardMultiplierInfo, updateGlobalMult, setWin and finalWin comes out the same.

  python check_reference_regression.py [books_dir]
"""
import json
import sys
from collections import Counter
from pathlib import Path

from game_config import GameConfig

BOOKS = Path(sys.argv[1] if len(sys.argv) > 1 else
             "/Users/stone/stake-engine/research/xinstar-angelodin/天使奧丁/stake/books")
C = GameConfig()


# Dragon Tide changed L5 from the reference 0.25/0.75 to 0.2/0.7 (Stake pays in 0.1x steps,
# Stone 11-08). Replay with the reference values so this still checks the RULES exactly.
REFERENCE_PAYS = {"L5": {(8, 9): 0.25, (10, 11): 0.75, (12, 30): 2.0}}


USE_REFERENCE_PAYS = True


def pay(sym, n):
    for (lo, hi), v in (REFERENCE_PAYS.get(sym, {}) if USE_REFERENCE_PAYS else {}).items():
        if lo <= n <= hi:
            return v
    return C.paytable.get((n, sym), 0.0)


def board_wins(board):
    cnt = Counter(s["name"] for col in board for s in col if s["name"] not in ("S", "M"))
    return {sym: pay(sym, n) for sym, n in cnt.items() if n >= 8 and pay(sym, n) > 0}


def tumble(board, ev):
    gone = {(p["reel"], p["row"]) for p in ev["explodingSymbols"]}
    out = []
    for r, col in enumerate(board):
        keep = [s for i, s in enumerate(col) if (r, i) not in gone]
        out.append(list(ev["newSymbols"][r]) + keep)
    return out


def check_book(b, mode):
    errs, ev = [], b["events"]
    board, gametype, total_mult, spin_win, tumble_win, round_win = None, "basegame", 0, 0.0, 0.0, 0.0
    i = 0
    while i < len(ev):
        e = ev[i]
        t = e["type"]
        if t == "reveal":
            board, gametype, spin_win, tumble_win = e["board"], e["gameType"], 0.0, 0.0
        elif t == "winInfo":
            if e["wins"] and e["wins"][0]["symbol"] == "S":
                n = sum(1 for col in board for s in col if s["name"] == "S")
                want = C.scatter_pays[min(n, 6)] * 100 if n >= 4 else 0
                if round(want) != e["totalWin"]:
                    errs.append(f"#{e['index']} S pay ours {want} theirs {e['totalWin']}")
                spin_win += e["totalWin"] / 100
            else:
                wins = board_wins(board)
                ours = round(sum(wins.values()) * 100)
                if ours != e["totalWin"]:
                    errs.append(f"#{e['index']} tumble ours {ours} theirs {e['totalWin']} board {wins}")
                spin_win += e["totalWin"] / 100
                tumble_win += e["totalWin"] / 100
        elif t == "tumbleBoard":
            board = tumble(board, e)
        elif t == "boardMultiplierInfo":
            pearls = [s.get("multiplier", 0) for col in board for s in col if s["name"] == "M"]
            eye = sum(pearls)
            if eye != e.get("eyeSum"):
                errs.append(f"#{e['index']} eyeSum ours {eye} theirs {e.get('eyeSum')}")
            if gametype == "freegame":
                total_mult += eye
                mult = total_mult
            else:
                mult = eye
            if mult != e["winInfo"]["boardMult"]:
                errs.append(f"#{e['index']} boardMult ours {mult} theirs {e['winInfo']['boardMult']}")
            if round(tumble_win * 100) != e["winInfo"]["tumbleWin"]:
                errs.append(f"#{e['index']} tumbleWin ours {round(tumble_win*100)} theirs {e['winInfo']['tumbleWin']}")
            spin_win += tumble_win * (mult - 1)
        elif t == "updateGlobalMult":
            if gametype == "freegame" and e["globalMult"] != total_mult:
                errs.append(f"#{e['index']} globalMult ours {total_mult} theirs {e['globalMult']}")
            if e["globalMult"] == 0:
                total_mult = 0
        elif t == "setTotalWin":
            # our rule: pearls with no tumble win never multiply; check none was missed
            pearls = [s.get("multiplier", 0) for col in board for s in col if s["name"] == "M"]
            prev = ev[i - 1]["type"] if i else ""
            had_mult = any(x["type"] == "boardMultiplierInfo" for x in ev[max(0, i - 6):i])
            if pearls and tumble_win > 0 and not had_mult:
                errs.append(f"#{e['index']} pearls {pearls} with tumble win {tumble_win} but no settlement")
        elif t == "setWin":
            if abs(round(spin_win * 100) - e["amount"]) > 1:
                errs.append(f"#{e['index']} setWin ours {round(spin_win*100)} theirs {e['amount']}")
            lvl = C.get_win_level(spin_win, "standard")
            if lvl != e["winLevel"]:
                errs.append(f"#{e['index']} winLevel ours {lvl} theirs {e['winLevel']} ({spin_win}x)")
            round_win += spin_win
        elif t == "finalWin":
            if abs(round(round_win * 100) - e["amount"]) > 1:
                errs.append(f"#{e['index']} finalWin ours {round(round_win*100)} theirs {e['amount']}")
        i += 1
    return errs


def main():
    tot, bad = 0, 0
    for f in sorted(BOOKS.glob("books_*.jsonl")):
        mode = f.stem.replace("books_", "")
        for line in f.open():
            b = json.loads(line)
            tot += 1
            errs = check_book(b, mode)
            if errs:
                bad += 1
                print(f"{mode} id {b['id']}:", *errs[:5], sep="\n  ")
    print(f"\n{tot} rounds, {bad} with differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
