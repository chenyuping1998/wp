"""Independent replay of every lake_thing book against SPEC.md section 4 and EVENTS.md.

    python design/check_books.py [mode ...] [--dir library/publish_files] [--rows DIR]
    python design/check_books.py --selftest [--dir ...]      # corrupts books in memory; every corruption must be caught

Imports nothing from the game code. Numbers come from math-proto/params.json, the contract from math-proto/EVENTS.md. The board is
rebuilt from `reveal`, every `tumbleBoard` and every `lakeStir`; wins, gaps, jam, numbers, segments and money are worked out
again from names and values, and the event list has to match the replay event by event, field by field: an extra, missing or
reordered event is an error. What the game draws at random (cells, values, amounts of JAM) has to be legal by params.json.

SPEC section 4, where it is checked:
 1 board, ways, no WILD ........... cells(), pays()       2.1 one S per reel, none refilled .. paid(), cells()
 2.2 chain ........................ chain()               2.3 the lake stirs, once ........... spin()
 2.4 JAM, once, 4 at most ......... jam()                 2.5 segments ....................... lake_pay()
 3 values 2-10, +1-6 .............. cells()               4 HOLD STILL ....................... hold()
 5 THIS BIG ....................... big()                 6 order, cap ....................... paid(), settle()
 7 multiples of 0.1 ............... file()                8 paytable ......................... PAY
 9 the seven modes ................ paid(), bought(), file()

--rows DIR saves one row of facts per book (<mode>.npy) for design/measure.py and design/make_fixtures.py.
"""

import argparse
import copy
import csv
import io
import json
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
import zstandard as zstd

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open("/Users/stone/stake-engine/new-games/lake-thing/math-proto/params.json", encoding="utf-8"))
OLD_KEY = {"base": "base", "tipoff": "sniff", "twologs": "hungry", "holdstill": "show", "thisbig": "walk", "endtoend": "sixpack",
           "evenbigger": "grandwalk"}  # SPEC section 4, item 10
MODES = tuple(OLD_KEY)
PRICE = {"base": 1, "tipoff": 3, "twologs": 6, "holdstill": 100, "thisbig": 250, "endtoend": 500, "evenbigger": 1000}  # item 9
NATURAL = {"hold": {"spins": 8, "open": 0}, "big": {"spins": 8}}  # items 4 and 5
BOUGHT = {"holdstill": ("hold", 12, 3), "thisbig": ("big", 8, 6), "evenbigger": ("big", 12, 6)}  # item 9: feature, spins, open
CAP = 25000 * 100
REELS, ROWS = 6, 4
SYMBOLS = ["H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4", "L5"]
# item 8, typed from the table in SPEC.md, then held against params.json
SPEC_PAY = {"H1": (.5, 1.2, 3, 8), "H2": (.4, 1, 2, 5), "H3": (.3, .7, 1.4, 3.5), "H4": (.2, .5, 1, 2.5), "H5": (.2, .4, .8, 2),
            "L1": (.1, .2, .4, 1), "L2": (.1, .2, .4, 1), "L3": (.1, .2, .3, .8), "L4": (.1, .2, .3, .8), "L5": (.1, .2, .3, .8)}
assert {k: tuple(v) for k, v in P["paytable"].items()} == SPEC_PAY
PAY = {(s, n + 3): round(x * 100) for s, row in SPEC_PAY.items() for n, x in enumerate(row)}

KEYS = {
    "reveal": {"board", "gameType", "anticipation", "lake"},
    "winInfo": {"totalWin", "wins"},
    "updateTumbleWin": {"amount"},
    "tumbleBoard": {"explodingSymbols", "newSymbols", "lake"},
    "lakeStir": {"reels", "explodingSymbols", "newSymbols", "lake"},
    "jamBurst": {"jars", "lake"},
    "lakePay": {"amount", "segments"},
    "backsGrow": {"added", "lake", "product"},
    "freeSpinTrigger": {"totalFs", "feature", "source", "positions", "lake"},
    "updateFreeSpin": {"amount", "total"},
    "freeSpinEnd": {"amount", "winLevel"},
    "setWin": {"amount", "winLevel"},
    "setTotalWin": {"amount"},
    "wincap": {"amount"},
    "finalWin": {"amount"},
}
# facts per book; names starting with f are the feature's, the others the paid spin's
ROW = np.dtype([(n, "i4") for n in (
    "pay", "base", "ways", "lake", "steps", "near", "stirred", "gaps", "filled", "bridge", "jars", "jarsHit", "jarsEmpty", "run",
    "logs", "segs", "scatters", "feature", "fpay", "fways", "fspins", "fstirred", "ffilled", "fjars", "fjarsHit", "fopen", "fproduct", "fbread",
    "fdry", "capped", "events", "s3", "s4", "s5", "s6", "breads", "filledPay", "topBread",
)])


class Bad(Exception):
    """The book breaks a rule."""


def need(ok, *what):
    if not ok:
        raise Bad(" ".join(map(str, what)))


def whole(x):
    return type(x) is int


def cells(columns, where, one=False, scatter=False):
    """Checks every cell; returns plain tuples (name, value). one: THIS BIG, where BREAD and JAM are always 1."""
    out = []
    for column in columns:
        mine = []
        for c in column:
            name = c.get("name")
            if name == "B":
                need(set(c) == {"name", "value"} and whole(c["value"]) and (c["value"] == 1 if one else 2 <= c["value"] <= 10), "bread", c, where)
                mine.append(("B", c["value"]))
            elif name == "J":
                need(set(c) == {"name", "value"} and whole(c["value"]) and (c["value"] == 1 if one else 1 <= c["value"] <= 6), "jam", c, where)
                mine.append(("J", c["value"]))
            elif name == "S":
                need(scatter and c == {"name": "S", "scatter": True}, "scatter", c, where)
                mine.append(("S", 0))
            else:
                need(name in SPEC_PAY and set(c) == {"name"}, "cell", c, where)
                mine.append((name, 0))
        out.append(mine)
    return out


def pays(board):
    """Every winning symbol: {name: (reels, ways, amount, cells)}. Each way is built reel by reel and counted."""
    found = {}
    for symbol in SYMBOLS:
        rows = [[r for r in range(ROWS) if board[c][r][0] == symbol] for c in range(REELS)]
        reach = next((c for c in range(REELS) if not rows[c]), REELS)
        if reach < 3:
            continue
        ways = [()]
        for c in range(reach):
            ways = [w + (r,) for w in ways for r in rows[c]]
        found[symbol] = (reach, len(ways), len(ways) * PAY[symbol, reach], sorted((c, r) for c in range(reach) for r in rows[c]))
    return found


def numbers(board):
    return [sum(v for n, v in column if n == "B") for column in board]


def level(amount):
    return 1 + sum(amount >= floor for floor in (2500, 5000, 10000, 20000))


def spots(positions):
    need(all(set(p) == {"reel", "row"} and whole(p["reel"]) and whole(p["row"]) for p in positions), "position", positions)
    out = [(p["reel"], p["row"]) for p in positions]
    need(len(set(out)) == len(out) and all(0 <= c < REELS and 0 <= r < ROWS for c, r in out), "positions", out)
    need(out == sorted(out), "positions are not listed reel by reel, top to bottom", out)
    return out


class Replay:
    def __init__(self, book, mode):
        self.mode, self.events, self.at, self.tally, self.capped = mode, book["events"], 0, 0, False
        self.book, self.row = book, {n: 0 for n in ROW.names}

    # --- event cursor
    def peek(self):
        return self.events[self.at]["type"] if self.at < len(self.events) else None

    def take(self, kind, **want):
        need(self.at < len(self.events), "missing", kind, "at the end")
        e = self.events[self.at]
        need(e["type"] == kind, "expected", kind, "got", e["type"], "at", self.at)
        need(e["index"] == self.at, "index", e["index"], "at", self.at)
        need(set(e) == KEYS[kind] | {"index", "type"}, "fields of", kind, sorted(e))
        for key, value in want.items():
            need(e[key] == value and type(e[key]) is type(value), kind, key, e[key], "should be", value)
        self.at += 1
        return e

    # --- pieces of a spin. held: reels that count as open whatever is on them; backs: the six numbers of THIS BIG
    def lake(self, board, held, backs):
        """The number over every reel for the board as it lies."""
        now = numbers(board)
        if backs:
            return [a + b for a, b in zip(backs, now)]
        return [n if n else 1 if h else 0 for n, h in zip(now, held)]

    def fall(self, board, e, gone, one):
        """Cells leave, the rest falls, the new ones enter on top."""
        need(spots(e["explodingSymbols"]) == sorted(gone), e["type"], "cells that leave", e["explodingSymbols"], "should be", sorted(gone))
        need(len(e["newSymbols"]) == REELS, "newSymbols reels")
        fresh = cells(e["newSymbols"], e["type"], one)
        for c in range(REELS):
            stay = [board[c][r] for r in range(ROWS) if (c, r) not in gone]
            need(len(fresh[c]) + len(stay) == ROWS, "new cells on reel", c, len(fresh[c]))
            board[c] = fresh[c] + stay

    def chain(self, board, s, held, backs, room, one):
        """Until nothing pays."""
        while True:
            found = pays(board)
            s["near"] |= bool(self.closed_between(board, held))
            if not found:
                need(self.peek() != "winInfo", "winInfo on a board that pays nothing")
                return
            e = self.take("winInfo")
            need([w["symbol"] for w in e["wins"]] == [x for x in SYMBOLS if x in found], "winning symbols", [w["symbol"] for w in e["wins"]], list(found))
            total = 0
            for w in e["wins"]:
                reach, ways, amount, where = found[w["symbol"]]
                need(set(w) == {"symbol", "kind", "ways", "win", "positions"}, "win keys", w)
                need((w["kind"], w["ways"], w["win"]) == (reach, ways, amount) and whole(w["win"]), "win", w["symbol"], w["kind"], w["ways"], w["win"], "should be", reach, ways, amount)
                need(spots(w["positions"]) == where, "paying cells of", w["symbol"])
                total += amount
            need(e["totalWin"] == total and whole(e["totalWin"]), "totalWin", e["totalWin"], total)
            s["ways"] += total
            s["steps"] += 1
            self.take("updateTumbleWin", amount=min(s["ways"], room))
            gap = self.closed_between(board, held)
            gone = {(c, r) for c in range(REELS) for r in range(ROWS) if board[c][r][0] in found}  # the whole kind, on every reel
            e = self.take("tumbleBoard")
            self.fall(board, e, gone, one)
            need(e["lake"] == self.lake(board, held, backs), "tumbleBoard lake", e["lake"], self.lake(board, held, backs))
            s["bridge"] |= any(numbers(board)[c] for c in gap)

    @staticmethod
    def closed_between(board, held):
        """Closed reels whose left and right neighbours are open."""
        up = [bool(h) or bool(n) for h, n in zip(held, numbers(board))]
        return [c for c in range(1, REELS - 1) if up[c - 1] and up[c + 1] and not up[c]]

    def jam(self, board, s, held, backs):
        """Every JAM once, reel by reel, top to bottom; each adds its number to the BREAD that touches it."""
        jars = [(c, r, board[c][r][1]) for c in range(REELS) for r in range(ROWS) if board[c][r][0] == "J"]
        need(len(jars) <= 4, "more than 4 jars in a spin", len(jars))  # a JAM never leaves, so these are all of them
        if not jars:
            need(self.peek() != "jamBurst", "jamBurst without a JAM")
            return
        e, want = self.take("jamBurst"), []
        for c, r, add in jars:
            hits = []
            for cc in range(REELS):
                for rr in range(ROWS):
                    if abs(cc - c) <= 1 and abs(rr - r) <= 1 and board[cc][rr][0] == "B":
                        board[cc][rr] = ("B", board[cc][rr][1] + add)
                        hits.append({"reel": cc, "row": rr, "value": board[cc][rr][1]})
            want.append({"reel": c, "row": r, "value": add, "hits": hits})
            s["jarsHit"] += bool(hits)
            s["jarsEmpty"] += not hits
        need(e["jars"] == want, "jars", e["jars"], "should be", want)
        need(e["lake"] == self.lake(board, held, backs), "jamBurst lake", e["lake"])
        s["jars"] = len(jars)

    def spin(self, opening, held=(False,) * REELS, backs=None):
        """Everything between a reveal and the settlement."""
        board, one, room = opening, backs is not None, CAP - self.tally
        s = dict(ways=0, lake=0, steps=0, near=0, stirred=0, gaps=0, filled=0, bridge=0, jars=0, jarsHit=0, jarsEmpty=0, run=0, logs=0, segs=0, dry=0, best=0)
        self.chain(board, s, held, backs, room, one)
        gap = [] if one else self.closed_between(board, held)
        if gap:
            e = self.take("lakeStir", reels=gap)
            gone = {(c, r) for c in gap for r in range(ROWS) if board[c][r][0] in SPEC_PAY}
            self.fall(board, e, gone, one)
            need(e["lake"] == self.lake(board, held, backs), "lakeStir lake", e["lake"])
            s["stirred"], s["gaps"], s["filled"] = 1, len(gap), sum(bool(numbers(board)[c]) for c in gap)
            s["bridge"] |= bool(s["filled"])
            self.chain(board, s, held, backs, room, one)
        need(self.peek() != "lakeStir", "the lake stirs", "twice" if gap else "without a gap")
        self.jam(board, s, held, backs)
        s["board"], s["best"] = board, max((v for column in board for n, v in column if n == "B"), default=0)
        if one:
            now = numbers(board)
            for c in range(REELS):
                backs[c] += now[c]
            self.take("backsGrow", added=now, lake=list(backs), product=int(np.prod([int(b) for b in backs], dtype=object)))
            return s
        now, line = numbers(board), self.lake(board, held, None)
        s["numbers"] = line
        if any(now):
            s["lake"] = self.lake_pay(line, now, s)
            self.take("updateTumbleWin", amount=min(s["ways"] + s["lake"], room))
        else:
            need(self.peek() != "lakePay", "lakePay without BREAD")
        return s

    def lake_pay(self, line, now, s):
        """One reel alone pays a tenth of its number, neighbours multiply, segments add up."""
        want, c = [], 0
        while c < REELS:
            if not line[c]:
                c += 1
                continue
            end = c
            while end + 1 < REELS and line[end + 1]:
                end += 1
            product = 1
            for n in line[c:end + 1]:
                product *= n
            fed = any(now[c:end + 1])
            amount = 0 if not fed else product * 10 if end == c else product * 100
            want.append({"from": c, "to": end, "values": line[c:end + 1], "product": product, "amount": amount})
            if fed:
                s["run"] = max(s["run"], end - c + 1)
                s["logs"] += end == c
                s["segs"] += 1
            else:
                s["dry"] += 1
            c = end + 1
        total = sum(w["amount"] for w in want)
        self.take("lakePay", segments=want, amount=total)
        return total

    def settle(self, win):
        """[wincap] -> [setWin] -> setTotalWin; amounts are what the cap leaves."""
        paid = min(win, CAP - self.tally)
        self.tally += paid
        self.capped = self.tally == CAP
        if self.capped:
            self.take("wincap", amount=CAP)
            self.row["capped"] = 1
        if paid:
            self.take("setWin", amount=paid, winLevel=level(paid))
        self.take("setTotalWin", amount=self.tally)
        return paid

    def reveal(self, game, tease, one=False, scatter=False):
        e = self.take("reveal", gameType=game)
        need(len(e["board"]) == REELS and all(len(c) == ROWS for c in e["board"]), "board shape")
        board = cells(e["board"], "reveal", one, scatter)
        scattered = [c for c in range(REELS) for n, _ in board[c] if n == "S"]
        need(len(set(scattered)) == len(scattered), "two SCATTERs on one reel")
        want = [0] * REELS
        if tease and len(scattered) >= 2:
            for step, c in enumerate(range(scattered[1] + 1, REELS)):
                want[c] = step + 1
        need(e["anticipation"] == want, "anticipation", e["anticipation"], want)
        return e, board, len(scattered)

    # --- the three kinds of round
    def paid(self):
        e, board, scatters = self.reveal("basegame", True, scatter=self.mode != "endtoend")
        need(e["lake"] == numbers(board), "reveal lake", e["lake"])
        opening = [any(n == "B" for n, _ in column) for column in board]
        s, r = self.spin(board), self.row
        if self.mode == "twologs":
            need(s["stirred"], "TWO LOGS without a stir")
            need(any(opening[c] and opening[c + 2] for c in range(4)), "TWO LOGS without two reels one apart")
        if self.mode == "endtoend":
            need(all(opening), "END TO END without BREAD on every reel")
            need(s["run"] == 6 and s["lake"] >= 6400, "END TO END pays at least 64x", s["lake"])
        r["base"] = self.settle(s["ways"] + s["lake"])
        for name in ("ways", "lake", "steps", "near", "stirred", "gaps", "filled", "bridge", "jars", "jarsHit", "jarsEmpty", "run", "logs", "segs"):
            r[name] = s[name]
        r["scatters"], r["breads"], r["topBread"] = scatters, sum(n == "B" for column in s["board"] for n, _ in column), s["best"]
        r["filledPay"] = s["lake"] if s["filled"] else 0
        if scatters >= 3 and not self.capped:
            feature = "hold" if scatters == 3 else "big"
            self.feature(feature, NATURAL[feature]["spins"], NATURAL["hold"]["open"], "scatter", s["board"])

    def bought(self):
        feature, spins, up = BOUGHT[self.mode]
        e, board, scatters = self.reveal("basegame", False, scatter=True)
        need(scatters == (3 if feature == "hold" else 4), "SCATTERs on a bought board", scatters)
        need(e["lake"] == [0] * REELS and not any(n in "BJ" for column in board for n, _ in column) and not pays(board), "a bought board shows more than its SCATTERs")
        self.settle(0)
        self.row["scatters"] = scatters
        self.feature(feature, spins, up, "buy", board)

    def feature(self, feature, spins, up, source, board):
        r, before = self.row, self.tally
        where = [{"reel": c, "row": w} for c in range(REELS) for w in range(ROWS) if board[c][w][0] == "S"]
        e = self.take("freeSpinTrigger", totalFs=spins, feature=feature, source=source, positions=where)
        lake = e["lake"]
        need(len(lake) == REELS and all(whole(n) and n in (0, 1) for n in lake) and sum(lake) == (6 if feature == "big" else up), "freeSpinTrigger lake", lake)
        r["feature"] = 1 if feature == "hold" else 2
        (self.hold if feature == "hold" else self.big)(spins, lake, r)
        r["fpay"] = self.tally - before
        need(r["fpay"] > 0, "a feature that pays nothing")
        self.take("freeSpinEnd", amount=r["fpay"], winLevel=level(r["fpay"]))

    def count(self, s, r):
        r["fways"] += s["ways"]
        for name in ("stirred", "filled", "jars", "jarsHit"):
            r["f" + name] += s[name]
        r["fdry"] += s["dry"]

    def hold(self, spins, lake, r):
        held = [bool(n) for n in lake]
        for number in range(1, spins + 1):
            self.take("updateFreeSpin", amount=number, total=spins)
            e, board, _ = self.reveal("freegame", False)
            need(e["lake"] == self.lake(board, held, None), "reveal lake", e["lake"])
            s = self.spin(board, tuple(held))
            held = [h or n > 0 for h, n in zip(held, numbers(s["board"]))]  # once open, open to the end
            self.count(s, r)
            r["fspins"], r["fopen"], r["fbread"] = number, sum(held), r["fbread"] + (s["segs"] > 0)
            self.settle(s["ways"] + s["lake"])
            if self.capped:
                break

    def big(self, spins, _lake, r):
        backs = [1] * REELS
        for number in range(1, spins + 1):
            self.take("updateFreeSpin", amount=number, total=spins)
            e, board, _ = self.reveal("freegame", False, one=True)
            need(any(numbers(board)), "THIS BIG: a spin without BREAD")
            need(e["lake"] == self.lake(board, None, backs), "reveal lake", e["lake"])
            before = list(backs)
            s = self.spin(board, (True,) * REELS, backs)
            need(all(b >= a for a, b in zip(before, backs)) and sum(backs) > sum(before), "THIS BIG: a spin that grows nothing")
            self.count(s, r)
            r["fspins"], r["fbread"], r["fopen"] = number, r["fbread"] + 1, 6
            self.settle(s["ways"])
            if self.capped:
                return
            product = 1
            for b in backs:
                product *= b
            if self.tally + product * 100 >= CAP:  # the product can only grow: the round is over
                break
        need(number == spins or self.tally + product * 100 >= CAP, "THIS BIG ended early")
        self.take("lakePay", amount=product * 100, segments=[{"from": 0, "to": 5, "values": list(backs), "product": product, "amount": product * 100}])
        r["fproduct"] = min(product, 1 << 30)
        self.settle(product * 100)

    def run(self):
        need(set(self.book) >= {"id", "payoutMultiplier", "events"}, "book fields", sorted(self.book))
        (self.bought if self.mode in BOUGHT else self.paid)()
        self.take("finalWin", amount=self.tally)
        need(self.at == len(self.events), "events after finalWin")
        need(self.book["payoutMultiplier"] == self.tally and whole(self.book["payoutMultiplier"]), "payoutMultiplier", self.book["payoutMultiplier"], self.tally)
        need(self.tally % 10 == 0 and self.tally <= CAP, "not a multiple of 0.1x, or over the cap", self.tally)
        self.row["pay"], self.row["events"] = self.tally, len(self.events)
        return self.row


def lines_of(path):
    with open(path, "rb") as handle:
        yield from io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(handle), encoding="utf-8")


def file(job):
    """One mode: every book, the lookup table, index.json. Returns (mode, books, problems, facts)."""
    mode, folder, rows_dir = job
    index = {m["name"]: m for m in json.load(open(os.path.join(folder, "index.json"), encoding="utf-8"))["modes"]}
    problems = []
    if mode not in index or index[mode]["cost"] != PRICE[mode] or set(index) != set(MODES):
        problems.append(f"index.json: {index.get(mode)} {sorted(index)}")
        return mode, 0, problems, None
    table = list(csv.reader(open(os.path.join(folder, index[mode]["weights"]), encoding="utf-8")))
    rows = np.zeros(len(table), ROW)
    n = 0
    for n, line in enumerate(lines_of(os.path.join(folder, index[mode]["events"])), start=1):
        book = json.loads(line)
        try:
            need(n <= len(table), "more books than weights")
            book_id, weight, pay = (int(x) for x in table[n - 1])
            facts = Replay(book, mode).run()
            need(book_id == book["id"] and pay == book["payoutMultiplier"] and weight > 0, "lookup table row", table[n - 1], book["id"], book["payoutMultiplier"])
            for name, value in facts.items():
                rows[name][n - 1] = value
        except (Bad, KeyError, IndexError, TypeError, ValueError) as error:
            problems.append(f"{mode} book {book.get('id')}: {type(error).__name__} {error}")
            if len(problems) > 20:
                break
    if n != len(table):
        problems.append(f"{mode}: {n} books, {len(table)} weights")
    if not (rows["pay"] == CAP).any():
        problems.append(f"{mode}: no 25,000x book")
    if rows_dir:
        np.save(os.path.join(rows_dir, f"{mode}.npy"), rows)
    return mode, n, problems, {"capped": int((rows["pay"] == CAP).sum()), "max events": int(rows["events"].max())}


# --- the checker checked -------------------------------------------------------------------------------------------
def corruptions():
    """name -> function(events, rng) that breaks a book in place, or returns False when the book has nothing to break."""
    def first(events, kind, test=lambda e: True):
        return next((e for e in events if e["type"] == kind and test(e)), None)

    def edit(kind, change, test=lambda e: True):
        def run(events, _rng):
            e = first(events, kind, test)
            if e is None:
                return False
            return change(e) is not False
        return run

    def drop(kind):
        def run(events, _rng):
            e = first(events, kind)
            if e is None:
                return False
            events.remove(e)
            for i, x in enumerate(events):
                x["index"] = i
        return run

    def bread_cell(e):
        return next((c for column in e["board"] for c in column if c["name"] == "B"), None)

    def bump(key, by=10):
        def run(e):
            e[key] += by
        return run

    def dull(e):  # a paying cell that did not leave
        e["explodingSymbols"].pop()

    def new_scatter(e):
        column = next(c for c in e["newSymbols"] if c)
        column[0] = {"name": "S", "scatter": True}

    def swap_reel(e):
        e["reels"] = [r + 1 for r in e["reels"]]

    def five(e):
        plain = [(c, i) for c in e["board"] for i, x in enumerate(c) if x["name"] in SPEC_PAY]
        for c, i in plain[:5]:
            c[i] = {"name": "J", "value": 1}

    def segment(e):
        e["segments"][0]["amount"] += 10
        e["amount"] += 10

    def hit(e):
        jar = next(j for j in e["jars"] if j["hits"])
        jar["hits"][0]["value"] += 1

    return {
        "ways one too many": edit("winInfo", lambda e: e["wins"][0].update(ways=e["wins"][0]["ways"] + 1)),
        "win 0.1x too high": edit("winInfo", lambda e: (e["wins"][0].update(win=e["wins"][0]["win"] + 10), e.update(totalWin=e["totalWin"] + 10))[0]),
        "a paying cell missing": edit("winInfo", lambda e: e["wins"][0]["positions"].pop() and None),
        "a cell of the kind stays": edit("tumbleBoard", dull),
        "SCATTER in a refill": edit("tumbleBoard", new_scatter),
        "SCATTER in the stirred reel": edit("lakeStir", new_scatter),
        "tumble lake": edit("tumbleBoard", lambda e: e.update(lake=[n + 1 for n in e["lake"]])),
        "the wrong reel is stirred": edit("lakeStir", swap_reel),
        "the stir is left out": drop("lakeStir"),
        "the jam is left out": drop("jamBurst"),
        "a hit off by one": edit("jamBurst", hit, lambda e: any(j["hits"] for j in e["jars"])),
        "a jar too many": edit("reveal", five),
        "a log pays its full number": edit("lakePay", lambda e: e["segments"][0].update(amount=e["segments"][0]["product"] * 100), lambda e: e["segments"][0]["from"] == e["segments"][0]["to"]),
        "segment 0.1x too high": edit("lakePay", segment),
        "bread of 1": edit("reveal", lambda e: False if bread_cell(e) is None or bread_cell(e)["value"] == 1 else bread_cell(e).update(value=1)),
        "bread of 11": edit("reveal", lambda e: False if bread_cell(e) is None else bread_cell(e).update(value=11)),
        "backs forget a bread": edit("backsGrow", lambda e: e.update(lake=[max(1, n - 1) for n in e["lake"]])),
        "product": edit("backsGrow", bump("product", 1)),
        "setWin": edit("setWin", bump("amount")),
        "winLevel": edit("setWin", bump("winLevel", 1)),
        "setTotalWin": edit("setTotalWin", bump("amount")),
        "running total": edit("updateTumbleWin", bump("amount")),
        "a spin too many": edit("freeSpinTrigger", bump("totalFs", 1)),
        "a reel opened for free": edit("freeSpinTrigger", lambda e: False if 0 not in e["lake"] else e["lake"].__setitem__(e["lake"].index(0), 1)),
        "feature total": edit("freeSpinEnd", bump("amount")),
        "finalWin": edit("finalWin", bump("amount")),
        "anticipation": edit("reveal", lambda e: e.update(anticipation=[1] + e["anticipation"][1:])),
        "an event twice": lambda events, _rng: events.insert(1, copy.deepcopy(events[0])),
        "wincap left out": drop("wincap"),
        "scatter off its reel": edit("freeSpinTrigger", lambda e: e["positions"].pop() and None),
    }


def selftest(folder):
    """Every corruption has to be caught in every book it can be made in (first 400 books of each mode + every capped one)."""
    rng, tried, missed = random.Random(1), {}, []
    for mode in MODES:
        books = []
        for n, line in enumerate(lines_of(os.path.join(folder, f"books_{mode}.jsonl.zst"))):
            if n >= 400 and '"wincap"' not in line:
                continue
            books.append(json.loads(line))
            if len(books) > 420:
                break
        for book in books:
            Replay(book, mode).run()  # sound before it is broken
            for name, damage in corruptions().items():
                broken = copy.deepcopy(book)
                if damage(broken["events"], rng) is False:
                    continue
                tried[name] = tried.get(name, 0) + 1
                try:
                    Replay(broken, mode).run()
                    missed.append((name, mode, book["id"]))
                except (Bad, KeyError, IndexError, TypeError, ValueError):
                    pass
    for name in corruptions():
        print(f"  {name:<32} {tried.get(name, 0):>6} books broken, {sum(m[0] == name for m in missed)} missed")
    never = [n for n in corruptions() if not tried.get(n)]
    print("SELFTEST", "FAIL" if missed or never else "PASS", missed[:5], "never possible:" if never else "", never or "")
    return not missed and not never


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("modes", nargs="*")
    parser.add_argument("--dir", default=os.path.join(HERE, "..", "library", "publish_files"))
    parser.add_argument("--rows")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--jobs", type=int, default=3)
    a = parser.parse_args()
    if a.selftest:
        sys.exit(not selftest(a.dir))
    if a.rows:
        os.makedirs(a.rows, exist_ok=True)
    failed = False
    with Pool(a.jobs, maxtasksperchild=1) as pool:
        for mode, n, problems, facts in pool.imap(file, [(m, a.dir, a.rows) for m in (a.modes or MODES)], chunksize=1):
            failed |= bool(problems)
            print(f"{mode:<11} {n:>7} books  {'FAIL' if problems else 'PASS'}  {facts or ''}", flush=True)
            for p in problems[:8]:
                print("    ", p[:600])
    print("CHECK BOOKS", "FAIL" if failed else "PASS")
    sys.exit(failed)
