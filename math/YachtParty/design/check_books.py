"""Book assertions for Yacht Party, written independently of the round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/check_books.py --generate N
    /Applications/anaconda3/envs/math-sdk/bin/python games/YachtParty/design/check_books.py books_<mode>.jsonl[.zst] ...

`--generate N` plays N rounds of every mode x criteria through GameState.run_spin
(the same path run.py uses, criteria rejection included) and checks them in
memory; otherwise the given book files are checked (mode taken from the name).

Every book is rebuilt from its events alone, with the paytable and lines typed
here (not imported), and checked against EVENTS.md:
  * index 0.. in order; finalWin last = payoutMultiplier = last setTotalWin;
    setTotalWin never falls; every winInfo sums to its totalWin; sum(winInfo) =
    finalWin; amounts multiples of 0.1x; payout <= 20,000x.
  * base: <= 1 scatter per reel on every board; anticipation; every board's lines;
    respin iff a kind is paired (exactly 2, neither on the bottom row) and no kind
    >= 3; scatterRespin lists exactly the paired scatters (+1 row), every other
    scatter stays on its cell, new scatters only on reels that had none; cardHook
    after the last board on an ordinary cell of a scatter-free reel, into a kind
    with >= 2, never leaving both kinds >= 3, lines on the board before it;
    never both kinds >= 3; trigger iff >= 3 (S1 -> FREE 10/15/20, S2 -> BONUS 4).
  * FREE GAME: balloon prizes (no repeats, END last), retrigger +2 each, level2 = 4 W
    up front; per spin at most one special (reelIn only with F and no W, on a reel
    with no F, bringing exactly one W and no F; spotlight 1-3 / fireworks 3-6 cells, only with
    W, only on ordinary cells); lines and collect on the board after the special;
    collect = sum(F) x 100 x level x W with the level from the W collected BEFORE
    the spin; levelUp exactly when the level changes; spin count; no FREE GAME
    settles at 0.
  * BONUS: reveal = tracked seats and booths; RESPINS -1 then back to 4 on a drop;
    drops into empty seats; a champagneTower on every drop round and only then, doubling
    its reel's seats and booth, success iff it had any; every full reel collected in
    reel order into its booth; end at 0 RESPINS; settlement = the booths in reel
    order; no BONUS settles at 0.
  * wincap: only at 20,000x, nothing played after it, the last winInfo clamped.
  * buys (2026-12-06, game_config BUY_*): first board exactly four S1 (buy_fg), five S1
    (buy_fg_deluxe) or three S2 (buy_bonus), no respin, no hook; buy_fg balloons always +2 GAMES
    and never MORE HOSTS (wildPlus); buy_fg_deluxe at least one balloon prize; buy_bonus seats guests in each
    of its first five rounds (or every round before a cap that comes earlier).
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

# Typed by hand from SPEC §1.1 (x100, 2/3/4/5 of a kind), not imported from game_config.
PAY = {"H1": (50, 500, 2000, 20000), "H2": (0, 300, 1500, 10000), "H3": (0, 200, 1000, 5000),
       "H4": (0, 200, 1000, 5000), "F": (0, 100, 500, 2000), "L1": (0, 20, 250, 1000), "L2": (0, 20, 250, 1000),
       "L3": (0, 20, 100, 500), "L4": (0, 20, 100, 500), "L5": (0, 20, 100, 500)}
LINES = [[1, 1, 1, 1, 1], [0, 0, 0, 0, 0], [2, 2, 2, 2, 2], [1, 0, 0, 0, 1], [1, 2, 2, 2, 1],
         [2, 1, 0, 1, 2], [0, 1, 2, 1, 0], [2, 2, 1, 0, 0], [0, 0, 1, 2, 2], [2, 1, 1, 1, 0]]
SC = ("S1", "S2")
FG_MULTS = {2, 5, 10, 15, 20, 25, 50, 100, 200, 500, 5000}
BONUS_MULTS = {1, 2, 3, 4, 5, 8, 10, 20, 50}
PRIZES = {"wildPlus", "guestPlus", "freeSpinsPlus2", "level2", "reelIn"}
CAP = 2000000
LEVELS = (2500, 5000, 10000, 20000)
SPINS = {3: 10, 4: 15, 5: 20}
# Typed by hand from the 2026-12-06 buy rules (game_config docstring), not imported:
# mode -> (scatter kind, count on the first board)
BUYS = {"buy_fg": ("S1", 4), "buy_fg_deluxe": ("S1", 5), "buy_bonus": ("S2", 3)}
# buy_fg: +2 FREE GAMES always, MORE HOSTS (wildPlus) never (other prizes free)
BUY_BONUS_SURE_DROPS = 5


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def level(x100):
    return 1 + sum(1 for t in LEVELS if x100 >= t)


def ratio(w):
    return 10 if w >= 12 else 3 if w >= 8 else 2 if w >= 4 else 1


def lines(board):
    out = []
    for li, ln in enumerate(LINES):
        cells = [board[r][ln[r]] for r in range(5)]
        sym = next((s for s in cells if s != "W"), "W")
        if sym not in PAY:
            continue
        n = 0
        for s in cells:
            if s == sym or s == "W":
                n += 1
            else:
                break
        if n >= 2 and PAY[sym][n - 2]:
            out.append((li, sym, n, PAY[sym][n - 2], tuple((r, ln[r]) for r in range(n))))
    return sorted(out)


def as_lines(wins):
    return sorted((w["meta"]["lineIndex"], w["symbol"], w["kind"], w["win"],
                   tuple((p["reel"], p["row"]) for p in w["positions"])) for w in wins if "lineIndex" in w["meta"])


def cells(board, names):
    return [(r, w) for r in range(5) for w in range(3) if board[r][w] in names]


def anticipation(board):
    out, seen, k = [], {s: 0 for s in SC}, 0
    for r in range(5):
        if max(seen.values()) >= 2:
            k += 1
            out.append(k)
        else:
            out.append(0)
        for s in SC:
            seen[s] += board[r].count(s)
    return out


class Reader:
    def __init__(self, ev):
        self.ev, self.i = ev, 0

    def peek(self, t=None):
        e = self.ev[self.i]
        return e if t is None or e["type"] == t else None

    def take(self, t, msg=None):
        e = self.ev[self.i]
        need(e["type"] == t, msg or f"expected {t} at {self.i}, got {e['type']}")
        self.i += 1
        return e


def base_board(e):
    need(e["type"] == "reveal" and e["gameType"] == "basegame" and e["paddingPositions"] == [], "base reveal")
    need(len(e["board"]) == 5 and all(len(c) == 3 for c in e["board"]), "base board shape")
    names = [[c["name"] for c in col] for col in e["board"]]
    for col in e["board"]:
        for c in col:
            need(c["name"] in PAY or c["name"] in SC, f"base symbol {c['name']}")
            need(c.get("scatter", False) == (c["name"] in SC) and "multiplier" not in c and "wild" not in c,
                 "base symbol flags")
    need(all(sum(s in SC for s in col) <= 1 for col in names), "two scatters on one reel")
    need(e["anticipation"] == anticipation(names), "anticipation")
    return names


def check_lines_event(rd, board, stats):
    want = lines(board)
    win = sum(x[3] for x in want)
    if want:
        e = rd.take("winInfo", "lines without winInfo")
        need(as_lines(e["wins"]) == want and len(e["wins"]) == len(want), f"line wins {as_lines(e['wins'])} != {want}")
        need(e["totalWin"] == win and sum(w["win"] for w in e["wins"]) == win, "line winInfo total")
        for w in e["wins"]:
            need(w["meta"] == {"lineIndex": w["meta"]["lineIndex"], "multiplier": 1, "winWithoutMult": w["win"],
                               "globalMult": 1, "lineMultiplier": 1}, "line meta")
    return win


def paired(board):
    if max(sum(col.count(s) for col in board) for s in SC) >= 3:
        return []
    return [s for s in SC if len(cells(board, (s,))) == 2 and all(w != 2 for _, w in cells(board, (s,)))]


def check_base(rd, stats, mode):
    board = base_board(rd.take("reveal"))
    first = board
    win = check_lines_event(rd, board, stats)
    k = 0
    while True:
        pk = paired(board)
        if not pk:
            need(not rd.peek("scatterRespin"), "respin without a paired kind")
            break
        k += 1
        e = rd.take("scatterRespin", "paired kind without a respin")
        moved = [(r, w, board[r][w]) for r, w in cells(board, pk)]
        need(e["respin"] == k and e["moves"] == [{"reel": r, "row": w, "toRow": w + 1, "symbol": s} for r, w, s in moved],
             f"scatterRespin {e['moves']} != paired {moved}")
        stays = [(r, w, board[r][w]) for r, w in cells(board, SC) if board[r][w] not in pk]
        new = base_board(rd.take("reveal"))
        for r, w, s in moved:
            need(new[r][w + 1] == s, "a paired scatter did not move down one row")
        for r, w, s in stays:
            need(new[r][w] == s, "another scatter did not stay")
        held = {r for r, _, _ in moved + stays}
        need(len(cells(new, SC)) == len(moved) + len(stays) + sum(1 for r in range(5) if r not in held and
                                                                  any(s in SC for s in new[r])), "scatter bookkeeping")
        stats["respin boards"] += 1
        stats[f"respin pair {'+'.join(pk)}"] += 1
        board = new
        win += check_lines_event(rd, board, stats)
    stats["base rounds with a respin"] += k > 0
    if mode in BUYS:
        kind, count = BUYS[mode]
        need(sum(col.count(kind) for col in first) == count and k == 0,
             f"{mode}: first board must show exactly {count} {kind}")
    if rd.peek("cardHook"):
        e = rd.take("cardHook")
        need(mode not in BUYS, "hook in a buy mode")
        r, w = e["reel"], e["row"]
        counts = {s: sum(col.count(s) for col in board) for s in SC}
        need(not any(s in SC for s in board[r]), "hook on a reel with a scatter")
        need(e["fromSymbol"] == board[r][w] and e["toSymbol"] in SC and counts[e["toSymbol"]] >= 2, "cardHook kind / cell")
        board = [list(c) for c in board]
        board[r][w] = e["toSymbol"]
        stats[f"cardHook {e['toSymbol']} {counts[e['toSymbol']]}->{counts[e['toSymbol']] + 1}"] += 1
    counts = {s: sum(col.count(s) for col in board) for s in SC}
    need(not (counts["S1"] >= 3 and counts["S2"] >= 3), "both kinds at 3 or more")
    need(win < CAP, "base game at the cap")
    if win:
        e = rd.take("setWin", "base win without setWin")
        need(e["amount"] == win and e["winLevel"] == level(win), "base setWin")
    need(rd.take("setTotalWin")["amount"] == win, "base setTotalWin")
    feature = "FREE" if counts["S1"] >= 3 else "BONUS" if counts["S2"] >= 3 else None
    if feature:
        kind = "S1" if feature == "FREE" else "S2"
        e = rd.take("freeSpinTrigger", "three scatters without freeSpinTrigger")
        need(e["bonusType"] == feature and e["positions"] == [{"reel": r, "row": w} for r, w in cells(board, (kind,))],
             "trigger positions / type")
        need(e["totalFs"] == (SPINS[counts["S1"]] if feature == "FREE" else 4), "trigger totalFs")
        stats[f"trigger {kind}x{counts[kind]}"] += 1
    else:
        need(not rd.peek("freeSpinTrigger"), "trigger without three scatters")
    return win, feature, (e["totalFs"] if feature else 0)


def fg_board(e):
    need(e["type"] == "reveal" and e["gameType"] == "freegame" and e["anticipation"] == [0] * 5, "FG reveal")
    need(len(e["board"]) == 5 and all(len(c) == 3 for c in e["board"]), "FG board shape")
    names, mults = [], {}
    for r, col in enumerate(e["board"]):
        names.append([])
        for w, c in enumerate(col):
            need(c["name"] in PAY or c["name"] == "W", f"FG symbol {c['name']}")
            if c["name"] == "F":
                need(c.get("multiplier") in FG_MULTS and set(c) == {"name", "multiplier"}, "F multiplier")
                mults[(r, w)] = c["multiplier"]
            elif c["name"] == "W":
                need(c == {"name": "W", "wild": True}, "W shape")
            else:
                need(c == {"name": c["name"]}, "plain symbol shape")
            names[-1].append(c["name"])
    return names, mults


def check_fg(rd, base_win, base_total, stats, mode=None):
    prizes = rd.take("balloonPick")["prizes"]
    need(prizes and prizes[-1] == "end" and len(set(prizes)) == len(prizes) and set(prizes[:-1]) <= PRIZES, "balloon prizes")
    if mode == "buy_fg":
        need("freeSpinsPlus2" in prizes and "wildPlus" not in prizes,
             f"buy_fg balloons {prizes} (+2 FREE GAMES always, MORE HOSTS never)")
    if mode == "buy_fg_deluxe":
        need(len(prizes) >= 2, f"buy_fg_deluxe balloons {prizes} (at least one prize)")
    total = base_total + 2 * prizes.count("freeSpinsPlus2")
    if total != base_total:
        need(rd.take("freeSpinRetrigger")["totalFs"] == total, "retrigger")
    wilds = 0
    if "level2" in prizes:
        e = rd.take("levelUp")
        need(e == {**e, "wilds": 4, "multiplier": 2}, "level2 start")
        wilds = 4
    fg = 0
    capped = False
    st = collections.Counter()
    spins = 0
    while rd.peek("updateFreeSpin"):
        spins += 1
        e = rd.take("updateFreeSpin")
        need(e["amount"] == spins and e["total"] == total, "updateFreeSpin")
        board, mults = fg_board(rd.take("reveal"))
        has_w = any("W" in c for c in board)
        has_f = any("F" in c for c in board)
        specials = 0
        if rd.peek("reelIn"):
            specials += 1
            e = rd.take("reelIn")
            r = e["reel"]
            need(has_f and not has_w and "F" not in board[r], "reelIn rule (F, no W, replaced reel without F)")
            need(e["fromSymbols"] == board[r] and "W" in e["toSymbols"] and "F" not in e["toSymbols"] and
                 all(s in PAY or s == "W" for s in e["toSymbols"]) and len(e["toSymbols"]) == 3 and
                 e["toSymbols"].count("W") == 1, "reelIn cells (three, exactly one W, no F)")
            board[r] = list(e["toSymbols"])
            st["reelIn"] += 1
        for kind, lo, hi in (("spotlight", 1, 3), ("fireworks", 3, 6)):
            if rd.peek(kind):
                specials += 1
                e = rd.take(kind)
                need(has_w and lo <= len(e["cells"]) <= hi, f"{kind} rule")
                need([(c["reel"], c["row"]) for c in e["cells"]] == sorted((c["reel"], c["row"]) for c in e["cells"]),
                     f"{kind} order")
                for c in e["cells"]:
                    r, w = c["reel"], c["row"]
                    need(board[r][w] == c["fromSymbol"] and c["fromSymbol"] not in ("W", "F") and c["multiplier"] in FG_MULTS,
                         f"{kind} cell")
                    board[r][w] = "F"
                    mults[(r, w)] = c["multiplier"]
                st[kind] += 1
        need(specials <= 1, "more than one special in a spin")
        need(not rd.peek("reelIn") and not rd.peek("spotlight") and not rd.peek("fireworks"), "special out of order")
        wc, fc = cells(board, ("W",)), cells(board, ("F",))
        st["max F on board"] = max(st["max F on board"], max([mults[p] for p in fc], default=0))
        if any(mults[p] >= 500 for p in fc):
            st["top F seen"] += 1
        want = lines(board)
        win = sum(x[3] for x in want)
        lvl = ratio(wilds)
        collect = 0
        if wc and fc:
            guests = [{"reel": r, "row": w, "multiplier": mults[(r, w)]} for r, w in fc]
            collect = sum(mults[p] for p in fc) * 100 * lvl * len(wc)
            e = rd.take("wildCollect", "W and F without wildCollect")
            need(e["wilds"] == [{"reel": r, "row": w} for r, w in wc] and e["guests"] == guests and
                 e["levelMultiplier"] == lvl and e["win"] == collect, "wildCollect formula / lists / level timing")
            st["collects"] += 1
            st[f"collect level x{lvl}"] += 1
            if any(mults[p] >= 500 for p in fc):
                st["top F collected"] += 1
            win += collect
        else:
            need(not rd.peek("wildCollect"), "wildCollect without W and F")
        shown = 0
        if rd.peek("winInfo"):
            e = rd.take("winInfo")
            shown = e["totalWin"]
            need(sum(w["win"] for w in e["wins"]) == shown, "FG winInfo sum")
            got = [w for w in e["wins"] if "lineIndex" in w["meta"]]
            col = [w for w in e["wins"] if w["meta"].get("wildCollect")]
            need(len(got) + len(col) == len(e["wins"]) and len(col) == (1 if collect else 0), "FG winInfo entries")
            if col:
                c = col[0]
                need(c["symbol"] == "W" and c["kind"] == len(wc) and c["positions"] ==
                     [{"reel": r, "row": w} for r, w in wc + fc] and c["meta"]["multiplier"] == lvl * len(wc) and
                     c["meta"]["winWithoutMult"] == sum(mults[p] for p in fc) * 100 and c["meta"]["levelMultiplier"] == lvl
                     and c["meta"]["wilds"] == len(wc) and c["meta"]["guestMultipliers"] ==
                     [{"reel": r, "row": w, "multiplier": mults[(r, w)]} for r, w in fc], "collect entry")
            if base_win + fg + win < CAP:
                need(as_lines(got) == want and shown == win, f"FG lines/collect: shown {shown} want {win}")
                if col:
                    need(col[0]["win"] == collect, "collect entry amount")
        else:
            need(win == 0, "FG win without winInfo")
        if base_win + fg + win >= CAP:
            need(shown == CAP - base_win - fg, "FG cap clamp")
            capped = True
        fg += shown
        need(rd.take("setTotalWin")["amount"] == base_win + fg, "FG setTotalWin")
        if capped:
            need(rd.take("wincap")["amount"] == CAP, "wincap amount")
            break
        if wc:
            before = ratio(wilds)
            wilds += len(wc)
            if ratio(wilds) != before:
                e = rd.take("levelUp", "level change without levelUp")
                need(e["wilds"] == wilds and e["multiplier"] == ratio(wilds), "levelUp fields")
        need(not rd.peek("levelUp"), "levelUp without a level change")
    need(capped or spins == total, f"FG played {spins} of {total}")
    need(fg > 0, "a FREE GAME settled at 0")
    stats["FG"] += 1
    stats["FG spins"] += spins
    stats["FG with a collect"] += st["collects"] > 0
    stats["FG with spotlight"] += st["spotlight"] > 0
    stats["FG with fireworks"] += st["fireworks"] > 0
    stats["FG with reelIn"] += st["reelIn"] > 0
    stats["FG with a 500/5000 F on the board"] += st["top F seen"] > 0
    stats["FG collecting a 500/5000 F"] += st["top F collected"] > 0
    stats["FG reaching x2+"] += ratio(wilds) >= 2
    stats["FG reaching x3+"] += ratio(wilds) >= 3
    stats["FG reaching x10"] += ratio(wilds) >= 10
    stats["FG capped"] += capped
    for p in prizes[:-1]:
        stats[f"prize {p}"] += 1
    return fg, capped


def check_bonus(rd, base_win, stats, mode=None):
    seats, booths = {}, {}
    respins = 4
    rounds = collects = tower_ok = 0
    capped = False
    while rd.peek("reveal"):
        rounds += 1
        e = rd.take("reveal")
        need(e["gameType"] == "freegame" and e["paddingPositions"] == [] and e["anticipation"] == [0] * 5, "BONUS reveal")
        want = [[({"name": "F", "multiplier": seats[(r, w)]} if (r, w) in seats else {"name": "EMPTY"}) for w in range(3)]
                + [{"name": "BOOTH", "multiplier": booths[r]} if r in booths else {"name": "EMPTY"}] for r in range(5)]
        need(e["board"] == want, f"BONUS round {rounds} board != tracked state")
        respins -= 1
        need(rd.take("bonusRespins")["respins"] == respins, "bonusRespins -1")
        drop = rd.peek("seatDrop")
        if mode == "buy_bonus" and rounds <= BUY_BONUS_SURE_DROPS:
            need(drop is not None, f"buy_bonus round {rounds} without a seatDrop")
        if drop:
            rd.take("seatDrop")
            need(drop["guests"], "empty seatDrop")
            for f in drop["guests"]:
                p = (f["reel"], f["row"])
                need(0 <= f["row"] <= 2 and p not in seats and f["multiplier"] in BONUS_MULTS, "drop cell / value")
                seats[p] = f["multiplier"]
            q = rd.take("champagneTower", "drop round without a champagneTower")
            hit = sorted(p for p in seats if p[0] == q["reel"])
            ok = bool(hit) or q["reel"] in booths
            for p in hit:
                seats[p] *= 2
            if q["reel"] in booths:
                booths[q["reel"]] *= 2
            need(q["success"] == ok and q["guests"] == [{"reel": r, "row": w, "multiplier": seats[(r, w)]} for r, w in hit],
                 "champagneTower guests / success")
            need(q.get("booth") == booths.get(q["reel"]) and (("booth" in q) == (q["reel"] in booths)), "champagneTower booth")
            tower_ok += ok
        else:
            need(not rd.peek("champagneTower"), "champagneTower without a drop")
        for r in range(5):
            if all((r, w) in seats for w in range(3)):
                e = rd.take("boothCollect", f"full reel {r} not collected")
                taken = [{"reel": r, "row": w, "multiplier": seats.pop((r, w))} for w in range(3)]
                booths[r] = booths.get(r, 0) + sum(x["multiplier"] for x in taken)
                need(e["reel"] == r and e["guests"] == taken and e["booth"] == booths[r], "boothCollect")
                collects += 1
        need(not rd.peek("boothCollect"), "boothCollect on a reel that is not full")
        if drop:
            respins = 4
            need(rd.take("bonusRespins")["respins"] == 4, "bonusRespins back to 4")
        if base_win + 100 * sum(booths.values()) >= CAP:
            need(rd.take("wincap")["amount"] == CAP, "BONUS wincap")
            capped = True
            break
        need((respins == 0) == (not rd.peek("reveal")), f"BONUS end at round {rounds} with {respins} respins")
    paid = 100 * sum(booths.values())
    if capped:
        paid = CAP - base_win
    need(paid > 0, "a BONUS settled at 0")
    e = rd.take("winInfo", "BONUS settlement")
    need(e["totalWin"] == paid and sum(w["win"] for w in e["wins"]) == paid, "settlement sum")
    need([(w["positions"], w["symbol"], w["kind"], w["meta"]["multiplier"]) for w in e["wins"]] ==
         [([{"reel": r, "row": 3}], "BOOTH", 1, v) for r, v in sorted(booths.items())], "settlement entries")
    if not capped:
        need(all(w["win"] == 100 * w["meta"]["multiplier"] and w["meta"]["bonusCell"] is True for w in e["wins"]),
             "settlement amounts")
    stats["BONUS"] += 1
    stats["BONUS rounds"] += rounds
    stats["BONUS with a booth collect"] += collects > 0
    stats["BONUS booth collects"] += collects
    stats["BONUS tower successes"] += tower_ok
    stats["BONUS capped"] += capped
    return paid, capped


def check_book(book, stats, mode=None):
    ev = book["events"]
    need([e["index"] for e in ev] == list(range(len(ev))), "index not 0..n")
    pay = book["payoutMultiplier"]
    need(ev[-1]["type"] == "finalWin" and ev[-1]["amount"] == pay, "finalWin != payoutMultiplier")
    tot = [e["amount"] for e in ev if e["type"] == "setTotalWin"]
    need(tot[-1] == pay and all(b >= a for a, b in zip(tot, tot[1:])), "setTotalWin")
    need(sum(e["totalWin"] for e in ev if e["type"] == "winInfo") == pay, "sum(winInfo) != finalWin")
    need(pay % 10 == 0 and 0 <= pay <= CAP, "payout not a multiple of 0.1x or above the cap")
    need((pay == CAP) == any(e["type"] == "wincap" for e in ev), "wincap iff the payout is the cap")
    rd = Reader(ev)
    base_win, feature, total = check_base(rd, stats, mode)
    if mode in ("buy_fg", "buy_fg_deluxe"):
        need(feature == "FREE", f"{mode} without a FREE GAME")
    if mode == "buy_bonus":
        need(feature == "BONUS", "buy_bonus without a BONUS")
    if feature:
        if feature == "FREE":
            paid, _ = check_fg(rd, base_win, total, stats, mode)
            stats["FG win x100"] += paid
        else:
            paid, _ = check_bonus(rd, base_win, stats, mode)
            stats["BONUS win x100"] += paid
        e = rd.take("setWin")
        need(e["amount"] == paid and e["winLevel"] == level(paid), "feature setWin")
        need(rd.take("setTotalWin")["amount"] == base_win + paid, "feature setTotalWin")
        e = rd.take("freeSpinEnd")
        need(e["amount"] == paid and e["winLevel"] == level(paid), "freeSpinEnd")
    need(rd.peek()["type"] == "finalWin" and rd.i == len(ev) - 1, f"unexpected event {rd.peek()['type']} at {rd.i}")
    stats["books"] += 1
    stats["paying"] += pay > 0


def read_books(path):
    if path.endswith(".zst"):
        # 12-06: streamed (the deluxe file is ~66 MB compressed; decompressing it whole would need >1 GB)
        import zstandard
        h = open(path, "rb")
        lines_ = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(h), encoding="utf-8")
    else:
        lines_ = open(path, encoding="utf-8")
    for line in lines_:
        if line.strip():
            yield json.loads(line)


def run(label, books, mode=None, quiet=False):
    stats = collections.Counter()
    bad = n = 0
    for book in books:
        n += 1
        try:
            check_book(book, stats, mode)
        except (Fail, KeyError, IndexError, TypeError) as error:
            bad += 1
            if bad <= 5:
                print(f"  FAIL {label} book {book.get('id')}: {type(error).__name__}: {error}")
    if not quiet:
        extra = "  ".join(f"{k} {v}" for k, v in sorted(stats.items()) if not k.endswith("x100"))
        print(f"{label:24s} {n - bad}/{n} pass   {extra}", flush=True)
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


def main():
    os.chdir(ROOT)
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
