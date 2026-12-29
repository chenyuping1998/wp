"""Book assertions for Tunnel Teller, written independently of the round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/check_books.py --generate N
    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/check_books.py books_<mode>.jsonl[.zst] ...

`--generate N` plays N rounds of every mode x criteria through GameState.run_spin
(the same path run.py uses, criteria rejection included) and checks them in
memory; otherwise the given book files are checked.

Every book: index 0.. in order; finalWin last and = payoutMultiplier = last
setTotalWin; setTotalWin never falls; every winInfo sums to its totalWin;
sum(winInfo.totalWin) = finalWin; every amount a multiple of 10 (0.1x).
Base board (re-derived from the events alone): coinReveal cells = the C cells;
sack multiplier = 1 + coins, sacks only on reels 2-4; the 50 lines and the coin
prize recomputed from the v2 paytable (PAY); cloverKey only on a two-scatter board, on an
H1-L3 cell of a reel without a scatter; freeSpinTrigger iff three scatters.
BONUS (state rebuilt from the events, then every event checked against it):
    reference rules  reveal rows 1-4 = the tracked grid; RESPINS -1 then 3 on a
                     landing, end exactly at 0 / full grid / cap; drops into
                     empty open cells under a pile, multiplier and coin kind from
                     the pile; a pot in the first empty open cell (counted before
                     collecting), collecting every coin in landing order.
    [OURS-1] TELLER  never two in one BONUS, none drawn while she is on the grid;
                     lands in the first empty open cell of her column; collects
                     every round from her landing round on; added = every other
                     lower cell; nothing cleared.
    [OURS-2] vault   opens exactly when its column's rows 3 and 4 are open (one
                     "open" event right after that key); every round each open
                     vault adds its column (TELLER included); never cleared.
    [OURS-3] keys    one bonusUnlock per KEY, left to right, 1-4 cells, each a
                     locked cell of the top-most row that still had one.
    [OURS-5]         no POT/TELLER over a full column, no KEY with nothing locked.
    [OURS-7] cap     wincap only at 15,000x; settlement clamped to it.
    [OURS-9]         no BONUS settles at 0.
    buy_coin         the base board shows at least one prize (multiplier) coin.
    bonus            math v3: UPPER_PLUS (POT, TELLER x2); bonus_plus UPPER_GRAND
                     (POT x2, KEY x2, TELLER x12). Before v3: bonus_plus UPPER_PLUS; books: the
                     upper-row POT / KEY / TELLER rates per mode are printed so the
                     KEY rate can be compared with bonus (same) and POT with 2x.
    settlement       one winInfo entry per lower cell (column order) then per
                     vault; sum = BONUS win; freeSpinEnd = setWin.
"""
import collections
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME)
sys.path.insert(0, ROOT)

# Math v2 paytable (2026-12-02), x100, typed by hand from the decision (v1 x 0.70 rounded to
# 0.1x), not imported from game_config, so a config typo fails here.
# v1 was {"H1": (40, 110, 1050), "H2": (30, 90, 900), "H3": (30, 80, 750), "H4": (20, 60, 600),
#         "L1": (20, 50, 450), "L2": (10, 30, 300), "L3": (10, 20, 150), "W": (0, 0, 1500)}
PAY = {"H1": (30, 80, 730), "H2": (20, 60, 630), "H3": (20, 60, 520), "H4": (10, 40, 420),
       "L1": (10, 30, 310), "L2": (10, 20, 210), "L3": (10, 20, 100), "W": (0, 0, 1050)}
PAYING = ("H1", "H2", "H3", "H4", "L1", "L2", "L3")
PILES = {"COINS": "bronze", "GOLDS": "silver", "BULLION": "gold"}
CAP = 1500000
LEVELS = (2500, 5000, 10000, 20000)
with open(os.path.join(GAME, "paylines.json"), encoding="utf-8") as _h:
    LINES = json.load(_h)


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def level(x100):
    return 1 + sum(1 for t in LEVELS if x100 >= t)


def lines_x100(board, pots):
    out = []
    for li, ln in enumerate(LINES):
        cells = [board[r][ln[r]] for r in range(5)]
        sym = next((s for s in cells if s not in ("W", "POT")), "W")
        if sym not in PAY:
            continue
        n = 0
        for s in cells:
            if s == sym or s in ("W", "POT"):
                n += 1
            else:
                break
        if n < 3 or PAY[sym][n - 3] == 0:
            continue
        m = 1
        for r in range(n):
            m *= pots.get((r, ln[r]), 1)
        out.append((li, sym, n, PAY[sym][n - 3] * m))
    return out


def check_base(ev, stats, mode=None):
    rv = ev[0]
    need(rv["type"] == "reveal" and rv["gameType"] == "basegame", "first event is not the base reveal")
    need(rv["paddingPositions"] == [] and len(rv["board"]) == 5 and all(len(c) == 3 for c in rv["board"]), "base board shape")
    names = [[c["name"] for c in col] for col in rv["board"]]
    i = 1
    coins = [(r, w) for r in range(5) for w in range(3) if names[r][w] == "C"]
    flips = {}
    if coins:
        need(ev[i]["type"] == "coinReveal", "coins without coinReveal")
        for c in ev[i]["coins"]:
            flips[(c["reel"], c["row"])] = c
        need(sorted(flips) == coins, "coinReveal cells != coin cells")
        stats["prize coins"] += sum(1 for c in flips.values() if c["type"] == "multiplier")
        for c in flips.values():
            need(c["type"] in ("wild", "multiplier"), "coin type")
            if c["type"] == "multiplier":
                need(2 <= c["multiplier"] <= 30, "coin multiplier outside 2-30")
        i += 1
    if mode == "buy_coin":
        need(any(c["type"] == "multiplier" for c in flips.values()), "buy_coin board without a prize coin")
    pots = {(r, w): 1 + len(coins) for r in range(5) for w in range(3) if names[r][w] == "POT"}
    need(all(r in (1, 2, 3) for r, _ in pots), "sack outside reels 2-4")
    if pots:
        need(ev[i]["type"] == "potMultiplier", "sack without potMultiplier")
        need({(p["reel"], p["row"]): p["multiplier"] for p in ev[i]["pots"]} == pots and ev[i]["coins"] == len(coins),
             "sack multiplier != 1 + coins")
        i += 1
    scat = [(r, w) for r in range(5) for w in range(3) if names[r][w] == "S"]
    board = [list(col) for col in names]
    for (r, w), c in flips.items():
        board[r][w] = "W" if c["type"] == "wild" else "M"
    if ev[i]["type"] == "cloverKey":
        k = ev[i]
        need(len(scat) == 2, "spark on a board without exactly two scatters")
        need(k["fromSymbol"] in PAYING and names[k["reel"]][k["row"]] == k["fromSymbol"], "spark on a non-paying cell")
        need(all(r != k["reel"] for r, _ in scat), "spark on a reel that has a scatter")
        board[k["reel"]][k["row"]] = "S"
        scat.append((k["reel"], k["row"]))
        stats["spark"] += 1
        i += 1
    win = sum(x[3] for x in lines_x100(board, pots))
    prize = [c["multiplier"] for c in flips.values() if c["type"] == "multiplier"]
    win += 100 * sum(prize)
    shown = 0
    if ev[i]["type"] == "winInfo":
        wi = ev[i]
        shown = wi["totalWin"]
        need(sum(w["win"] for w in wi["wins"]) == shown, "base winInfo sum")
        cp = [w for w in wi["wins"] if w["symbol"] == "C"]
        need(len(cp) == (1 if prize else 0), "coin prize entry")
        i += 1
    need(shown == min(win, CAP), f"base win shown {shown} != recomputed {win}")
    if shown:
        need(ev[i]["type"] == "setWin" and ev[i]["amount"] == shown and ev[i]["winLevel"] == level(shown), "base setWin")
        i += 1
    need(ev[i]["type"] == "setTotalWin" and ev[i]["amount"] == shown, "base setTotalWin")
    i += 1
    if shown >= CAP:
        need(ev[i]["type"] == "wincap", "base cap without wincap")
        i += 1
    trig = len(scat) >= 3 and shown < CAP
    need((ev[i]["type"] == "freeSpinTrigger") == trig, "freeSpinTrigger iff three scatters")
    if trig:
        need(sorted((p["reel"], p["row"]) for p in ev[i]["positions"]) == sorted(scat), "trigger positions")
        need(ev[i]["totalFs"] == 3 and ev[i]["bonusType"] == "BONUS", "trigger fields")
        i += 1
    return i, shown, trig


def check_bonus(ev, i, base_win, stats):
    unlocked = {(c, r) for c in range(6) for r in range(2)}
    grid = {}                    # (c, r) -> [name, mult]; insertion = landing order
    vaults = {}
    teller, tellers = None, 0
    respins = 3
    total = lambda: sum(v[1] for v in grid.values()) + sum(vaults.values())  # noqa: E731
    capped = False
    rounds = 0
    while ev[i]["type"] == "reveal":
        rounds += 1
        rv = ev[i]
        need(rv["gameType"] == "freegame" and len(rv["board"]) == 6 and all(len(c) == 5 for c in rv["board"]), "BONUS board shape")
        upper = [col[0] for col in rv["board"]]
        for u in upper:
            stats["upper cells"] += 1
            if u["name"] in ("POT", "KEY", "TELLER"):
                stats[f"upper {u['name']}"] += 1
        for c in range(6):
            for r in range(4):
                cell = rv["board"][c][r + 1]
                if (c, r) not in unlocked:
                    need(cell == {"name": "LOCKED"}, f"round {rounds} ({c},{r}) should be LOCKED")
                elif (c, r) not in grid:
                    need(cell == {"name": "EMPTY"}, f"round {rounds} ({c},{r}) should be EMPTY")
                else:
                    need(cell == {"name": grid[(c, r)][0], "multiplier": grid[(c, r)][1]}, f"round {rounds} ({c},{r}) value")
        free_at_start = {c: [(c, r) for r in range(4) if (c, r) in unlocked and (c, r) not in grid] for c in range(6)}
        for c, u in enumerate(upper):
            if u["name"] in ("POT", "TELLER"):
                need(free_at_start[c], f"[OURS-5] {u['name']} over full column {c}")
            if u["name"] in PILES:
                need("multiplier" in u, "pile without multiplier")
        tl = [c for c, u in enumerate(upper) if u["name"] == "TELLER"]
        need(len(tl) <= 1 and not (tl and teller is not None), "[OURS-1] second TELLER")
        if any(u["name"] == "KEY" for u in upper):
            need(len(unlocked) < 24, "[OURS-5] KEY with nothing locked")
        i += 1
        respins -= 1
        need(ev[i]["type"] == "bonusRespins" and ev[i]["respins"] == respins and ev[i]["totalMultiplier"] == total(),
             f"round {rounds} first bonusRespins")
        i += 1
        keys = [c for c, u in enumerate(upper) if u["name"] == "KEY"]
        for c in keys:
            e = ev[i]
            need(e["type"] == "bonusUnlock" and e["keys"] == [{"reel": c, "row": 0}], "[OURS-3] one bonusUnlock per key, in order")
            cells = [(p["reel"], p["row"] - 1) for p in e["positions"]]
            need(1 <= len(cells) <= 4, "[OURS-3] 1-4 cells per key")
            for cell in cells:
                need(cell not in unlocked, "[OURS-3] unlocking an open cell")
                top = min(r for cc in range(6) for r in range(4) if (cc, r) not in unlocked)
                need(cell[1] == top, "[OURS-3] not the top-most locked row")
                unlocked.add(cell)
            stats["keys"] += 1
            stats[f"key cells {len(cells)}"] += 1
            i += 1
            opened = [col for col in range(6) if col not in vaults and (col, 2) in unlocked and (col, 3) in unlocked]
            if opened:
                need(ev[i]["type"] == "bonusVault" and ev[i]["action"] == "open" and
                     [v["reel"] for v in ev[i]["vaults"]] == opened, "[OURS-2] vault open event")
                for col in opened:
                    vaults[col] = 0
                stats["vault opened"] += 1
                i += 1
        dropped = False
        if ev[i]["type"] == "bonusDrop":
            for c in ev[i]["coins"]:
                cell = (c["reel"], c["row"] - 1)
                u = upper[c["reel"]]
                need(u["name"] in PILES and c["multiplier"] == u["multiplier"] and c["coin"] == PILES[u["name"]]
                     and c["fromReel"] == c["reel"], "drop not matching its pile")
                need(cell in unlocked and cell not in grid, "drop into a full or locked cell")
                grid[cell] = [PILES[u["name"]].upper(), u["multiplier"]]
            dropped = True
            i += 1
        pots = 0
        for c, u in enumerate(upper):
            if u["name"] != "POT":
                continue
            e = ev[i]
            free = [(c, r) for r in range(4) if (c, r) in unlocked and (c, r) not in grid]
            coins = [p for p, v in grid.items() if v[0] in ("BRONZE", "SILVER", "GOLD")]
            need(e["type"] == "bonusCollect" and (e["pot"]["reel"], e["pot"]["row"] - 1) == free[0], "pot cell")
            need([(x["reel"], x["row"] - 1, x["multiplier"]) for x in e["collected"]] == [(p[0], p[1], grid[p][1]) for p in coins],
                 "pot collected list / order")
            s = sum(grid[p][1] for p in coins)
            need(e["multiplier"] == s, "pot sum")
            for p in coins:
                del grid[p]
            grid[free[0]] = ["POT", s]
            pots += 1
            i += 1
        landed_teller = False
        if tl and teller is None:
            e = ev[i]
            c = tl[0]
            free = [(c, r) for r in range(4) if (c, r) in unlocked and (c, r) not in grid]
            need(e["type"] == "bonusCollector" and e["action"] == "land" and
                 (e["position"]["reel"], e["position"]["row"] - 1) == free[0] and e["fromReel"] == c, "[OURS-1] land cell")
            teller = free[0]
            grid[teller] = ["TELLER", 0]
            tellers += 1
            landed_teller = True
            i += 1
        if teller is not None:
            e = ev[i]
            others = [(p, v[1]) for p, v in sorted(grid.items()) if p != teller and v[1]]
            added = sum(m for _, m in others)
            before = {p: v[1] for p, v in grid.items()}
            grid[teller][1] += added
            need(e["type"] == "bonusCollector" and e["action"] == "collect" and e["added"] == added and
                 e["multiplier"] == grid[teller][1] and e["totalMultiplier"] == total() and
                 [(x["reel"], x["row"] - 1, x["multiplier"]) for x in e["collected"]] == [(p[0], p[1], m) for p, m in others],
                 "[OURS-1] collect")
            need(all(grid[p][1] == m for p, m in before.items() if p != teller), "[OURS-1] collector cleared a cell")
            i += 1
        if vaults:
            e = ev[i]
            exp = []
            for col in sorted(vaults):
                add = sum(v[1] for (c, _), v in grid.items() if c == col)
                vaults[col] += add
                exp.append({"reel": col, "added": add, "multiplier": vaults[col]})
            need(e["type"] == "bonusVault" and e["action"] == "collect" and e["vaults"] == exp and e["totalMultiplier"] == total(),
                 "[OURS-2] vault collect")
            i += 1
        if dropped or pots or landed_teller:
            respins = 3
            need(ev[i]["type"] == "bonusRespins" and ev[i]["respins"] == 3 and ev[i]["totalMultiplier"] == total(),
                 "reset bonusRespins")
            i += 1
        full = all(p in grid for p in unlocked)
        if base_win + 100 * total() >= CAP:
            need(ev[i]["type"] == "wincap" and ev[i]["amount"] == CAP, "[OURS-7] cap without wincap")
            capped = True
            i += 1
            break
        need((ev[i]["type"] != "reveal") == (respins == 0 or full), f"round {rounds}: BONUS end condition")
    stats["teller BONUS"] += tellers > 0
    need(tellers <= 1, "[OURS-1] more than one TELLER")
    bonus = 100 * total()
    paid = min(bonus, CAP - base_win) if capped else bonus
    need(paid > 0, "[OURS-9] a BONUS settled at 0")
    e = ev[i]
    need(e["type"] == "winInfo" and e["totalWin"] == paid and sum(w["win"] for w in e["wins"]) == paid, "settlement sum")
    cells = [w for w in e["wins"] if w["symbol"] != "VAULT"]
    vlt = [w for w in e["wins"] if w["symbol"] == "VAULT"]
    need([(w["positions"][0]["reel"], w["positions"][0]["row"] - 1) for w in cells] == sorted(grid), "settlement cell order")
    need([w["meta"]["vaultReel"] for w in vlt] == sorted(vaults) and all(w["positions"] == [] for w in vlt), "settlement vaults")
    if not capped:
        need(all(w["win"] == 100 * w["meta"]["multiplier"] for w in e["wins"]), "settlement entry amounts")
    i += 1
    need(ev[i]["type"] == "setWin" and ev[i]["amount"] == paid and ev[i]["winLevel"] == level(paid), "BONUS setWin")
    need(ev[i + 1]["type"] == "setTotalWin" and ev[i + 1]["amount"] == base_win + paid, "BONUS setTotalWin")
    need(ev[i + 2]["type"] == "freeSpinEnd" and ev[i + 2]["amount"] == paid and ev[i + 2]["winLevel"] == level(paid), "freeSpinEnd")
    stats["BONUS"] += 1
    stats["BONUS rounds"] += rounds
    stats["capped"] += capped
    return i + 3, paid


def check_book(book, stats, mode=None):
    ev = book["events"]
    need([e["index"] for e in ev] == list(range(len(ev))), "index not 0..n")
    need(ev[-1]["type"] == "finalWin" and ev[-1]["amount"] == book["payoutMultiplier"], "finalWin != payoutMultiplier")
    tot = [e["amount"] for e in ev if e["type"] == "setTotalWin"]
    need(tot[-1] == book["payoutMultiplier"] and all(b >= a for a, b in zip(tot, tot[1:])), "setTotalWin")
    need(sum(e["totalWin"] for e in ev if e["type"] == "winInfo") == book["payoutMultiplier"], "sum(winInfo) != finalWin")
    need(book["payoutMultiplier"] % 10 == 0, "payout not a multiple of 0.1x")
    i, base_win, trig = check_base(ev, stats, mode)
    if trig:
        i, _ = check_bonus(ev, i, base_win, stats)
    need(ev[i]["type"] == "finalWin" and i == len(ev) - 1, f"unexpected event {ev[i]['type']} at {i}")


def read_books(path):
    if path.endswith(".zst"):
        import zstandard
        with open(path, "rb") as h:
            data = zstandard.ZstdDecompressor().stream_reader(h).read()
        lines = io.StringIO(data.decode("utf-8"))
    else:
        lines = open(path, encoding="utf-8")
    for line in lines:
        if line.strip():
            yield json.loads(line)


def run(label, books, mode=None):
    stats = collections.Counter()
    bad = n = 0
    for book in books:
        n += 1
        try:
            check_book(book, stats, mode)
        except (Fail, KeyError, IndexError) as error:
            bad += 1
            if bad <= 5:
                print(f"  FAIL {label} book {book.get('id')}: {type(error).__name__}: {error}")
    cells = stats.pop("upper cells", 0)
    rates = {k: stats.pop(f"upper {k}", 0) for k in ("POT", "KEY", "TELLER")}
    extra = "  ".join(f"{k} {v}" for k, v in sorted(stats.items()))
    if cells:
        extra += "  | upper row per 10,000 cells: " + " ".join(f"{k} {10000 * v / cells:.1f}" for k, v in rates.items())
    print(f"{label:28s} {n - bad}/{n} pass   {extra}", flush=True)
    return bad


def generate(n):
    os.chdir(ROOT)
    from game_config import GameConfig
    from gamestate import GameState
    from src.wins.win_manager import WinManager
    config = GameConfig()
    state = GameState(config)
    bad = 0
    for bm in config.bet_modes:
        for d in bm.get_distributions():
            state.betmode, state.criteria = bm.get_name(), d._criteria
            state.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
            state.library, state.recorded_events, state._recorded_book_ids, state._payout_ints = {}, {}, {}, []
            count = max(5, n // 20) if d._criteria == "wincap" else n
            books = []
            for sim in range(count):
                state.run_spin(sim)
                books.append(state.library[sim + 1])
                state.library = {}
            bad += run(f"{bm.get_name()}/{d._criteria}", books, bm.get_name())
    return bad


def check_config():
    import game_config as G
    doubled = {k for k in G.UPPER_BASE if G.UPPER_PLUS[k] == 2 * G.UPPER_BASE[k] and G.UPPER_BASE[k]}
    same = {k for k in G.UPPER_BASE if G.UPPER_PLUS[k] == G.UPPER_BASE[k]}
    need(doubled == {"POT", "TELLER"} and same == set(G.UPPER_BASE) - {"POT", "TELLER"},
         f"UPPER_PLUS must double POT and TELLER only (doubled {sorted(doubled)})")
    config = G.GameConfig()
    for bm in config.bet_modes:
        for d in bm.get_distributions():
            if d._criteria == "wincap":
                continue
            want = {"bonus": G.UPPER_PLUS, "bonus_plus": G.UPPER_GRAND}.get(bm.get_name(), G.UPPER_BASE)
            need(d._conditions["upper"] == want, f"{bm.get_name()}/{d._criteria} upper-row weights")
            need(d._conditions["min_prize_coins"] == (1 if bm.get_name() == "buy_coin" else 0),
                 f"{bm.get_name()}/{d._criteria} min_prize_coins")
    need(G.UPPER_GRAND == {k: {"POT": 2, "KEY": 2, "TELLER": 12}.get(k, 1) * v for k, v in G.UPPER_BASE.items()},
         "UPPER_GRAND must be POT x2, KEY x2, TELLER x12")
    print("config: bonus (80) doubles POT and TELLER; bonus_plus (250) POT x2 KEY x2 TELLER x12; buy_coin requires a prize coin")


def main():
    os.chdir(ROOT)
    check_config()
    if "--generate" in sys.argv:
        n = int(sys.argv[sys.argv.index("--generate") + 1])
        sys.exit(1 if generate(n) else 0)
    bad = 0
    for path in sys.argv[1:]:
        name = os.path.basename(path)
        mode = name[len("books_"):].split(".")[0] if name.startswith("books_") else None
        bad += run(name, read_books(path), mode)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
