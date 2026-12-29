"""Independent replay of every Sold to the Swan book against SPEC.md section 3 and 4.

    python design/check_books.py [mode ...] [--dir library/publish_files] [--rows DIR]
    python design/check_books.py --selftest [--dir ...]      # corrupts books in memory; every corruption must be caught

Imports nothing from the game code. The line table is read from the prototype (math-proto/swan.cpp `L`), the paytable from
math-proto/params.json. The board is rebuilt from `reveal` + every `rowPush`; the event list has to match the replay
event by event, field by field (an extra, missing or reordered event is an error). `criteria` in the books is not used.

--rows DIR saves one row of facts per book (<mode>.npy) for design/measure.py and design/build_stub.py.
"""

import argparse
import copy
import csv
import io
import json
import os
import random
import re
import sys
from multiprocessing import Pool

import numpy as np
import zstandard as zstd

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = "/Users/stone/stake-engine/new-games/early-bid/math-proto"
MODES = ("base", "warm", "packed", "reserve", "glove", "grandreserve", "grandglove")
BUY = {"reserve": ("reserve", 3, 2), "grandreserve": ("reserve", 3, 3), "glove": ("glove", 4, 1),
       "grandglove": ("glove", 4, 4)}  # feature, scatters shown, lowest number at the start
CAP = 2_500_000
PLAIN = ("L4", "L3", "L2", "L1", "H5", "H4", "H3", "H2", "H1")
KEYS = {
    "reveal": {"board", "gameType", "anticipation"},
    "paddleRaise": {"paddles", "digits"},
    "winInfo": {"totalWin", "wins"},
    "updateTumbleWin": {"amount"},
    "rowPush": {"newRow"},
    "swanCall": {"woke", "digit", "digits"},
    "bidRead": {"digits", "length", "value", "lineWin", "amount"},
    "reserveUp": {"reserve", "count", "target"},
    "reserveCount": {"count", "target"},
    "saleStart": {"target", "digits", "reserveStart"},
    "saleCount": {"count", "target", "added"},
    "freeSpinTrigger": {"totalFs", "positions", "feature", "reserveStart"},
    "updateFreeSpin": {"amount", "total"},
    "freeSpinRetrigger": {"totalFs", "positions"},
    "freeSpinEnd": {"amount", "winLevel"},
    "setWin": {"amount", "winLevel"},
    "setTotalWin": {"amount"},
    "wincap": {"amount"},
    "finalWin": {"amount"},
}
# facts per book. Paid spin first, then the feature.
ROW = np.dtype([(n, "i4") for n in (
    "pay", "scatters", "tease", "up", "raise1", "pushes", "line", "len", "value", "win", "asleep", "woke", "gap",
    "feature", "fpay", "spins", "retrig", "reserveEnd", "fup", "fhit", "f2", "f3", "f4", "fasleep", "bids", "flen",
    "fvalue", "fpushes", "wins", "stepCap", "late", "lateBid", "capped", "events", "fmaxwin", "freeRaise")])


def load_rules():
    src = open(f"{PROTO}/swan.cpp", encoding="utf-8").read()
    body = re.search(r"L\[NL\]\[5\]=\{(.*?)\};", src, re.S).group(1)
    lines = [tuple(map(int, m)) for m in re.findall(r"\{(\d),(\d),(\d),(\d),(\d)\}", body)]
    assert len(lines) == 20 == len(set(lines)) and all(0 <= r <= 3 for l in lines for r in l)
    table = json.load(open(f"{PROTO}/params.json", encoding="utf-8"))["paytable_3_4_5"]
    pay = {(s, n + 3): round(v * 100) for s, row in table.items() for n, v in enumerate(row) if v}
    return lines, pay


LINES, PAY = load_rules()


class Bad(Exception):
    """The book breaks a rule."""


def need(ok, *what):
    if not ok:
        raise Bad(" ".join(map(str, what)))


def names(cells, where):
    out = []
    for c in cells:
        n = c["name"]
        need(n in PLAIN or n in ("W", "P", "S"), "unknown symbol", n, where)
        need(set(c) == {"name"} | ({"scatter"} if n == "S" else {"wild"} if n == "W" else set()), "symbol keys", c)
        out.append(n)
    return out


def score(board):
    """Every paying line as (lineIndex, symbol, kind, amount)."""
    found = []
    for index, rows in enumerate(LINES):
        cells = [board[reel][rows[reel]] for reel in range(5)]
        target = next((c for c in cells if c != "W"), "W")
        if target == "S":  # a line stops at a scatter: only the wilds before it are left, and they need five
            continue
        run = 0
        for c in cells:
            if c != target and c != "W":
                break
            run += 1
        if (target, run) in PAY:
            found.append((index, target, run, PAY[target, run]))
    return found


def level(amount):
    x = amount / 100
    return 5 if x >= 200 else 4 if x >= 100 else 3 if x >= 50 else 2 if x >= 25 else 1


class Replay:
    def __init__(self, book, mode):
        self.book, self.mode, self.events, self.at = book, mode, book["events"], 0
        self.tally = 0  # uncapped, x100
        self.free = 0  # won inside the feature, uncapped, x100
        self.capped = False
        self.row = dict.fromkeys(ROW.names, 0)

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

    # --- pieces
    def reveal(self, game):
        e = self.take("reveal", gameType=game)
        need(len(e["board"]) == 5 and all(len(c) == 4 for c in e["board"]), "board shape")
        board = [names(c, "board") for c in e["board"]]
        need(all(c.count("P") <= 1 for c in board), "two paddles on a reel")
        need(all(c.count("S") <= 1 for c in board), "two scatters on a reel")
        cells = [(r, c.index("S")) for r, c in enumerate(board) if "S" in c]
        tease = [0] * 5
        if len(cells) >= 2:
            for step, reel in enumerate(range(cells[1][0] + 1, 5)):
                tease[reel] = step + 1
        need(e["anticipation"] == tease, "anticipation", e["anticipation"], "should be", tease)
        return board, cells

    def paddles(self, board, digits, floors, pushed):
        """PADDLEs on the board raise their bidder and turn WILD. Returns how many."""
        spots = [(reel, row) for reel in range(5) for row in range(4) if board[reel][row] == "P"]
        need(not pushed or all(row == 0 for _, row in spots), "paddle left below the new row")
        if not spots:
            need(self.peek() != "paddleRaise", "paddleRaise without a paddle")
            return 0
        e = self.take("paddleRaise")
        need([(p["reel"], p["row"]) for p in e["paddles"]] == spots, "paddle cells", e["paddles"], spots)
        for p in e["paddles"]:
            need(set(p) == {"reel", "row", "digit", "kind"}, "paddle fields", p)
            r = p["reel"]
            if digits[r]:
                need(p["kind"] == "raise" and p["digit"] == min(9, digits[r] + 1), "raise", p, "from", digits[r])
                self.row["raise1"] += 1
            else:
                need(p["kind"] == "open" and floors[r] <= p["digit"] <= 9, "open", p, "lowest", floors[r])
            need(type(p["digit"]) is int, "digit type")
            digits[r] = p["digit"]
            board[r][p["row"]] = "W"
        need(e["digits"] == digits, "digits", e["digits"], digits)
        return len(spots)

    def wins(self, board, running):
        """winInfo + updateTumbleWin when the board pays. Returns (amount, how many lines)."""
        want = score(board)
        if not want:
            need(self.peek() != "winInfo", "winInfo on a board that pays nothing")
            return 0, 0
        e = self.take("winInfo", totalWin=sum(w[3] for w in want))
        got = []
        for w in e["wins"]:
            need(set(w) == {"symbol", "kind", "win", "positions", "meta"} and set(w["meta"]) == {"lineIndex"}, "win keys")
            i = w["meta"]["lineIndex"]
            need(w["positions"] == [{"reel": r, "row": LINES[i][r]} for r in range(w["kind"])], "win positions", w)
            got.append((i, w["symbol"], w["kind"], w["win"]))
        need(got == want, "line wins", got, "should be", want)
        self.take("updateTumbleWin", amount=running + e["totalWin"])
        return e["totalWin"], len(want)

    def push(self, board, high):
        new = names(self.take("rowPush")["newRow"], "newRow")
        need(len(new) == 5 and "S" not in new, "new row", new)
        need(not high or not any(n[0] == "L" for n in new), "A K Q J in the sale", new)
        for reel in range(5):
            board[reel] = [new[reel]] + board[reel][:3]

    def settle(self, amount, base):
        self.tally += amount
        if not base:
            self.free += amount
        if self.tally >= CAP:
            self.capped = True
            self.take("wincap", amount=CAP)
        elif amount:
            self.take("setWin", amount=amount, winLevel=level(amount))
        else:
            need(self.peek() != "setWin", "setWin for nothing")
        self.take("setTotalWin", amount=min(self.tally, CAP))

    def read(self, digits, line):
        """bidRead: the digits open without a gap from reel 1, as one multiplier. Returns (length, value, win)."""
        text = "".join(map(str, digits)).split("0")[0]
        need(len(digits) == 5 and all(type(d) is int and 0 <= d <= 9 for d in digits), "digits", digits)
        value = int(text) if text else 0
        win = line * value if text else line
        if text and line:
            self.take("bidRead", digits=list(digits), length=len(text), value=value, lineWin=line, amount=win)
        else:
            need(self.peek() != "bidRead", "bidRead without a win or a first digit")
        return len(text), value, win

    def spin(self, board, lowest, free, on_raise=None):
        """One spin after its reveal, up to bidRead."""
        digits, line, pushes, bids = [0] * 5, 0, 0, 0
        while True:
            n = self.paddles(board, digits, [lowest] * 5, pushes > 0)
            bids += n
            if n and on_raise:
                on_raise(n)
            amount, _ = self.wins(board, line)
            if not amount:
                need(self.peek() != "rowPush", "push without a win")
                break
            line += amount
            pushes += 1
            self.push(board, high=False)
        asleep = woke = False
        if line and not digits[0] and any(digits):
            asleep = True
            e = self.take("swanCall")
            woke = e["woke"]
            need(type(woke) is bool and (woke or not free), "the swan always wakes in free spins")
            if woke:
                need(lowest <= e["digit"] <= 9, "swan digit", e["digit"], "lowest", lowest)
                digits[0] = e["digit"]
            else:
                need(e["digit"] == 0, "digit of a sleeping swan")
            need(e["digits"] == digits, "swan digits", e["digits"], digits)
        else:
            need(self.peek() != "swanCall", "swanCall out of place")
        length, value, win = self.read(digits, line)
        return dict(line=line, pushes=pushes, bids=bids, digits=digits, asleep=asleep, woke=woke, length=length,
                    value=value, win=win)

    # --- features
    def reserve(self, cells, start):
        self.take("freeSpinTrigger", totalFs=10, positions=self.pos(cells), feature="reserve", reserveStart=start)
        r, total, played, lowest, meter = self.row, 10, 0, start, 0

        def count(n):
            nonlocal meter
            if lowest < 9:
                meter += n
                self.take("reserveCount", count=meter, target=5)

        while played < total:
            self.take("updateFreeSpin", amount=played, total=total)
            played += 1
            board, spots = self.reveal("freegame")
            need(self.mode != "grandreserve" or any("P" in c for c in board), "GRAND RESERVE spin without a paddle")
            before = r["raise1"]
            s = self.spin(board, lowest, True, count)
            r["freeRaise"] += r["raise1"] - before
            r["raise1"] = before
            r["fup"] += s["bids"] > 0
            r["fhit"] += s["win"] > 0
            r["fasleep"] += s["asleep"]
            r["bids"] += s["bids"]
            if s["win"]:
                r["f2"] += s["length"] == 2
                r["f3"] += s["length"] == 3
                r["f4"] += s["length"] >= 4
            r["fmaxwin"] = max(r["fmaxwin"], min(s["win"], CAP))
            if s["win"] and s["value"] > r["fvalue"]:
                r["fvalue"], r["flen"] = s["value"], s["length"]
            self.settle(s["win"], False)
            if self.capped:
                break
            if len(spots) >= 2:
                total += 2 if len(spots) == 2 else 4
                r["retrig"] += 1
                self.take("freeSpinRetrigger", totalFs=total, positions=self.pos(spots))
            while meter >= 5 and lowest < 9:
                lowest += 1
                meter = 0 if lowest == 9 else meter - 5
                self.take("reserveUp", reserve=lowest, count=meter, target=5)
        r["spins"], r["reserveEnd"] = played, lowest

    def sale(self, cells, start):
        r = self.row
        self.take("freeSpinTrigger", totalFs=0, positions=self.pos(cells), feature="glove", reserveStart=start)
        digits = list(self.take("saleStart", target=20, reserveStart=start)["digits"])
        need(digits[2:] == [0, 0, 0] and start <= digits[0] <= 9 and 1 <= digits[1] <= 9, "opening digits", digits)
        board, spots = self.reveal("freegame")
        flat = [c for col in board for c in col]
        need(not spots and "P" not in flat and not any(c[0] == "L" for c in flat), "sale opening board", flat)
        line = count = pushes = 0
        before = r["raise1"]
        while True:
            at = count
            n = self.paddles(board, digits, [start, 1, 1, 1, 1], pushes > 0)
            r["bids"] += n
            if at >= 18 and n:
                r["lateBid"] = 1
            amount, lines = self.wins(board, line)
            if amount:
                line += amount
                count += lines
                self.take("saleCount", count=count, target=20, added=lines)
            if count >= 20 or pushes == 60:
                break
            if count >= 18:
                r["late"] = 1
            pushes += 1
            self.push(board, high=True)
        r["freeRaise"] = r["raise1"] - before
        r["raise1"] = before
        length, value, win = self.read(digits, line)
        need(length >= 2 or not line, "the first two bidders are always up")
        r["flen"], r["fvalue"], r["fpushes"], r["wins"], r["stepCap"] = length, value, pushes, count, int(count < 20)
        r["fmaxwin"] = min(win, CAP)
        self.settle(win, False)

    @staticmethod
    def pos(cells):
        return [{"reel": r, "row": w} for r, w in cells]

    # --- a whole book
    def run(self):
        r, mode = self.row, self.mode
        board, cells = self.reveal("basegame")
        opening = [list(c) for c in board]
        s = self.spin(board, 1, False)
        self.settle(s["win"], True)
        n = len(cells)
        r.update(scatters=n, tease=int(n >= 2 and cells[1][0] < 4), up=s["bids"], pushes=s["pushes"], line=s["line"],
                 len=s["length"], value=s["value"], win=min(s["win"], CAP), asleep=s["asleep"], woke=s["woke"],
                 gap=int(s["win"] > 0 and any(s["digits"][s["length"]:])))
        need(mode != "packed" or any("P" in c for c in opening), "PACKED ROOM spin without a paddle")
        if mode in BUY:
            feature, shown, start = BUY[mode]
            need(n == shown and not s["win"] and not s["bids"], "bought feature: paid spin", n, s["win"], s["bids"])
        else:
            feature, start = ("reserve" if n == 3 else "glove" if n >= 4 else None), 1
        if feature and not self.capped:
            r["feature"] = 1 if feature == "reserve" else 2
            (self.reserve if feature == "reserve" else self.sale)(cells, start)
            r["fpay"] = min(self.free, CAP)
            self.take("freeSpinEnd", amount=min(self.free, CAP), winLevel=level(min(self.free, CAP)))
        pay = min(self.tally, CAP)
        self.take("finalWin", amount=pay)
        need(self.at == len(self.events), "events after finalWin")
        need(self.book["payoutMultiplier"] == pay, "payoutMultiplier", self.book["payoutMultiplier"], pay)
        need(round((self.book["baseGameWins"] + self.book["freeGameWins"]) * 100) >= pay, "base/free split")
        need(mode not in BUY or pay > 0, "a bought feature paid nothing")
        need(not feature or pay > 0, "a feature round paid nothing")
        r["pay"], r["capped"], r["events"] = pay, int(self.capped), len(self.events)
        return r


def lines_of(path):
    with open(path, "rb") as handle:
        with zstd.ZstdDecompressor().stream_reader(handle) as reader:
            for line in io.TextIOWrapper(reader, encoding="utf-8"):
                if line.strip():
                    yield line


def check_mode(job):
    mode, folder, rows_dir = job
    path = os.path.join(folder, f"books_{mode}.jsonl.zst")
    table = [tuple(map(int, r)) for r in csv.reader(open(os.path.join(folder, f"lookUpTable_{mode}_0.csv")))]
    rows, errors, n = np.zeros(len(table), ROW), [], 0
    for n, text in enumerate(lines_of(path), start=1):
        book = json.loads(text)
        try:
            need(book["id"] == n - 1, "id", book["id"], "on line", n - 1)
            need(n <= len(table) and table[n - 1][0] == n - 1 and table[n - 1][1] > 0, "lookup table row", n - 1)
            need(table[n - 1][2] == book["payoutMultiplier"], "lookup payout", table[n - 1][2])
            rows[n - 1] = tuple(Replay(book, mode).run().values())
        except (Bad, KeyError, IndexError, TypeError, ValueError) as err:
            errors.append(f"{mode} book {book.get('id')}: {type(err).__name__} {err}")
    if n != len(table):
        errors.append(f"{mode}: {n} books, {len(table)} table rows")
    if rows_dir:
        os.makedirs(rows_dir, exist_ok=True)
        np.save(os.path.join(rows_dir, f"{mode}.npy"), rows)
    return mode, n, errors


# --- the verifier has to be able to fail ---------------------------------------------------------------------------
def corruptions():
    """name -> function(book) that breaks one rule; returns False when the book has nothing to break."""

    def of(kind, test=lambda e: True):
        return lambda b: [e for e in b["events"] if e["type"] == kind and test(e)]

    def edit(pick, change):
        def run(book):
            found = pick(book)
            if not found:
                return False
            return change(found[len(found) // 2], book) is not False
        return run

    def swap(a, b_):
        def run(book):
            ev = book["events"]
            for i in range(len(ev) - 1):
                if ev[i]["type"] == a and ev[i + 1]["type"] == b_:
                    ev[i], ev[i + 1] = ev[i + 1], ev[i]
                    ev[i]["index"], ev[i + 1]["index"] = i, i + 1
                    return True
            return False
        return run

    def drop(kind):
        def run(book):
            ev = book["events"]
            for i, e in enumerate(ev):
                if e["type"] == kind:
                    del ev[i]
                    for j, x in enumerate(ev):
                        x["index"] = j
                    return True
            return False
        return run

    def bump(key, by):
        return lambda e, b: e.__setitem__(key, e[key] + by)

    def other(name):
        return "H1" if name != "H1" else "H2"

    def digit(e, _b):
        e["paddles"][0]["digit"] = e["paddles"][0]["digit"] % 9 + 1

    def carry(e, _b):
        e["paddles"][0]["digit"] = 10

    def all_lies(book):  # money scaled consistently from bidRead to the end: only the digits can tell
        reads = of("bidRead")(book)
        if len(reads) != 1 or book["payoutMultiplier"] != reads[0]["amount"]:
            return False
        for e in book["events"]:
            if e["type"] in ("bidRead", "setWin", "setTotalWin", "finalWin", "freeSpinEnd") and e["amount"]:
                e["amount"] *= 2
        reads[0]["value"] *= 2
        book["payoutMultiplier"] *= 2
        return True

    def extra_line(e, _b):
        w = copy.deepcopy(e["wins"][0])
        e["wins"].append(w)
        e["totalWin"] += w["win"]

    def winning_cell(kind):
        """Change one plain cell of a paid line (any other cell could be a legal book of its own)."""
        def run(book):
            ev = book["events"]
            for e, after in zip(ev, ev[1:]):
                if e["type"] != kind or after["type"] != "winInfo":
                    continue
                for w in after["wins"]:
                    for p in w["positions"]:
                        cells, i = (e["board"][p["reel"]], p["row"]) if kind == "reveal" else (e["newRow"], p["reel"])
                        if (kind == "reveal" or p["row"] == 0) and cells[i]["name"] == w["symbol"] != "W":
                            cells[i] = {"name": other(w["symbol"])}
                            return True
            return False
        return run

    def push_dropped(book):  # in a sale, a push between two dead boards can be legally absent
        return not of("saleStart")(book) and drop("rowPush")(book)

    return {
        "cell of a paid line changed": winning_cell("reveal"),
        "new cell of a paid line changed": winning_cell("rowPush"),
        "scatter in a new row": edit(of("rowPush"), lambda e, b: e["newRow"].__setitem__(2, {"name": "S", "scatter": True})),
        "digit changed": edit(of("paddleRaise"), digit),
        "digit 10": edit(of("paddleRaise"), carry),
        "kind flipped": edit(of("paddleRaise"), lambda e, b: e["paddles"][0].__setitem__("kind", "raise" if e["paddles"][0]["kind"] == "open" else "open")),
        "paddle row wrong": edit(of("paddleRaise"), lambda e, b: e["paddles"][0].__setitem__("row", (e["paddles"][0]["row"] + 1) % 4)),
        "line paid twice": edit(of("winInfo"), extra_line),
        "line win changed": edit(of("winInfo"), lambda e, b: e["wins"][0].__setitem__("win", e["wins"][0]["win"] + 10)),
        "line index changed": edit(of("winInfo"), lambda e, b: e["wins"][0]["meta"].__setitem__("lineIndex", (e["wins"][0]["meta"]["lineIndex"] + 1) % 20)),
        "kind of a win changed": edit(of("winInfo"), lambda e, b: e["wins"][0].__setitem__("kind", 3 + (e["wins"][0]["kind"] - 2) % 3)),
        "running total wrong": edit(of("updateTumbleWin"), bump("amount", 10)),
        "push dropped": push_dropped,
        "winInfo dropped": drop("winInfo"),
        "paddleRaise dropped": drop("paddleRaise"),
        "swanCall dropped": drop("swanCall"),
        "swan asleep in free spins": edit(of("swanCall", lambda e: e["woke"]), lambda e, b: False if b["events"][0]["gameType"] and not of("freeSpinTrigger")(b) else e.update(woke=False)),
        "swan digit below the reserve": edit(of("swanCall", lambda e: e["woke"]), lambda e, b: e.update(digit=0)),
        "bidRead dropped": drop("bidRead"),
        "bidRead value": edit(of("bidRead"), bump("value", 1)),
        "bidRead length": edit(of("bidRead"), bump("length", -1)),
        "bidRead amount": edit(of("bidRead"), bump("amount", 10)),
        "bidRead lineWin": edit(of("bidRead"), bump("lineWin", 10)),
        "money doubled everywhere": all_lies,
        "setWin amount": edit(of("setWin"), bump("amount", 10)),
        "winLevel": edit(of("setWin"), bump("winLevel", 1)),
        "setTotalWin amount": edit(of("setTotalWin"), bump("amount", 10)),
        "finalWin amount": edit(of("finalWin"), bump("amount", 10)),
        "payoutMultiplier": lambda b: b.__setitem__("payoutMultiplier", b["payoutMultiplier"] + 10) or True,
        "reserveCount": edit(of("reserveCount"), bump("count", 1)),
        "reserveUp value": edit(of("reserveUp"), bump("reserve", 1)),
        "reserveUp dropped": drop("reserveUp"),
        "retrigger spins": edit(of("freeSpinRetrigger"), bump("totalFs", 1)),
        "retrigger dropped": drop("freeSpinRetrigger"),
        "updateFreeSpin total": edit(of("updateFreeSpin"), bump("total", 1)),
        "saleCount": edit(of("saleCount"), bump("count", 1)),
        "saleStart digit": edit(of("saleStart"), lambda e, b: e["digits"][1] < 8 and (e["digits"].__setitem__(1, e["digits"][1] + 1) or True)),
        "anticipation": edit(of("reveal"), lambda e, b: e["anticipation"].__setitem__(4, e["anticipation"][4] + 1)),
        "trigger cell": edit(of("freeSpinTrigger"), lambda e, b: e["positions"][0].__setitem__("row", (e["positions"][0]["row"] + 1) % 4)),
        "wincap dropped": drop("wincap"),
        "events swapped": swap("winInfo", "updateTumbleWin"),
        "extra field": edit(of("setTotalWin"), lambda e, b: e.__setitem__("note", 1)),
    }


def selftest(folder):
    """Each corruption, on up to 40 books per mode that have something to break: caught every time."""
    rng, caught, missed = random.Random(7), {}, []
    pool = []
    for mode in MODES:
        path = os.path.join(folder, f"books_{mode}.jsonl.zst")
        if not os.path.exists(path):
            continue
        cap, take = [], []
        for i, text in enumerate(lines_of(path)):
            if i < 1500:
                take.append(text)
            if '"wincap"' in text and len(cap) < 5:
                cap.append(text)
            if i > 1500 and len(cap) >= 5:
                break
        pool += [(mode, t) for t in rng.sample(take, min(400, len(take))) + cap]
    for mode, text in pool:
        Replay(json.loads(text), mode).run()  # the untouched books pass
    for name, change in corruptions().items():
        tried = hit = 0
        rng.shuffle(pool)
        for mode, text in pool:
            book = json.loads(text)
            if not change(book):
                continue
            tried += 1
            try:
                Replay(book, mode).run()
                missed.append(f"{name}: {mode} book {book['id']}")
            except (Bad, KeyError, IndexError, TypeError, ValueError):
                hit += 1
            if tried >= 200:
                break
        caught[name] = (hit, tried)
        print(f"  {name:<30} caught {hit}/{tried}")
    ok = not missed and all(t for _, t in caught.values())
    print(f"SELFTEST {'PASS' if ok else 'FAIL'}: {len(caught)} corruptions, {len(pool)} clean books passed")
    for m in missed[:10]:
        print("  missed:", m)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modes", nargs="*")
    ap.add_argument("--dir", default=os.path.join(HERE, "..", "library", "publish_files"))
    ap.add_argument("--rows")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(not selftest(a.dir))
    bad = 0
    with Pool(a.jobs) as pool:
        for mode, n, errors in pool.imap(check_mode, [(m, a.dir, a.rows) for m in (a.modes or MODES)]):
            bad += len(errors)
            print(f"{'PASS' if not errors else 'FAIL'}  {mode:<13} {n:>7,} books replayed, {len(errors)} wrong")
            for e in errors[:5]:
                print("     ", e[:400])
    print("RESULT:", "FAIL" if bad else "PASS")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
