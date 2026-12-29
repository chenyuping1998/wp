"""Independent replay of every Here Be Snails book against SPEC.md section 4 and EVENTS.md.

    python design/check_books.py [mode ...] [--dir library/publish_files] [--rows DIR]
    python design/check_books.py --selftest [--dir ...]      # corrupts books in memory; every corruption must be caught

Imports nothing from the game code. Numbers come from math-proto/params.json, the event contract from EVENTS.md. The
board is rebuilt from `reveal`, every `tumbleBoard` and every `beastReward`; clusters are found again by a flood fill
on cell sets; the event list has to match the replay event by event, field by field (an extra, missing or reordered
event is an error). What the game draws at random (cells, reward kinds, amounts) has to be legal by params.json.

EVENTS.md addendum, where it is checked:
 1 mode keys ........ files()      2 globalMult field ... KEYS       3 order of the triggering spin ... paid(), settle()
 4 cap order/values . settle()     5 freeSpinEnd ........ feature()  6 paddingReels ................... files()
 7 STRUCK OUT ....... spin()       8 total after the season's bosses ... feature()

--rows DIR saves one row of facts per book (<mode>.npy) for design/measure.py and design/build_stub.py.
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
P = json.load(open("/Users/stone/stake-engine/new-games/marginalia/math-proto/params.json", encoding="utf-8"))
OLD_KEY = {"base": "base", "salted": "ante3", "wounded": "ante6", "headcount": "season", "gilt": "gold",
           "royalheadcount": "season_x", "royalgilt": "gold_x"}  # EVENTS.md addendum 1
MODES = tuple(OLD_KEY)
MODE = {new: P["modes"][old] for new, old in OLD_KEY.items()}
SPINS = ("base", "salted", "wounded")
CAP = P["cap_x"] * 100
REELS, ROWS, NEED = P["board"]["reels"], P["board"]["rows"], P["board"]["min_cluster"]
PLAIN = [s for s in P["symbols"] if s != "W"]
SLOTS = [b["symbol"] for b in P["beasts"]]
SLOT_OF = {s: i for i, s in enumerate(SLOTS)}
FULL = [b["hp"] for b in P["beasts"]]
HIT, STRIKE = P["damage_per_symbol"], P["strike_out"]["max_hp"]
STAGES, STAGE_PAY = P["boss"]["thresholds"], [round(x * 100) for x in P["boss"]["prizes_x"]]
TURNS_INTO = {0: "L1", 1: "M2", 2: "M1"}
PAY = {}
for _s in PLAIN:
    for _band, _tenths in zip(P["paytable_tenths"]["bands"], P["paytable_tenths"][_s]):
        _lo, _hi = (int(_band[:-1]), REELS * ROWS) if _band.endswith("+") else (int(_band.split("-")[0]), int(_band.split("-")[-1]))
        for _n in range(_lo, _hi + 1):
            assert (_s, _n) not in PAY
            PAY[_s, _n] = _tenths * 10
assert len(PAY) == 6 * (REELS * ROWS - NEED + 1)

KEYS = {
    "beastSpawn": {"beasts"},
    "reveal": {"board", "gameType", "anticipation"},
    "winInfo": {"totalWin", "wins"},
    "beastDamage": {"hits"},
    "updateTumbleWin": {"amount"},
    "strikeOut": {"slot", "symbol", "damage", "hp"},
    "tumbleBoard": {"explodingSymbols", "newSymbols"},
    "updateGlobalMult": {"globalMult"},
    "bossPrize": {"boss", "slot", "damage", "stage", "prize"},
    "freeSpinTrigger": {"totalFs", "feature", "startMult", "perKill", "source", "positions"},
    "updateFreeSpin": {"amount", "total"},
    "freeSpinRetrigger": {"totalFs", "added"},
    "freeSpinEnd": {"amount", "winLevel"},
    "setWin": {"amount", "winLevel"},
    "setTotalWin": {"amount"},
    "wincap": {"amount"},
    "finalWin": {"amount"},
}
REWARD_KEYS = {
    "wild": {"toSymbol", "positions"}, "bigWild": {"toSymbol", "positions"}, "symbols": {"toSymbol", "positions"},
    "prize": {"prize", "prizeWithoutMult"}, "season": set(), "gold": set(), "addSpins": {"spins"},
}
# facts per book; names starting with f are the feature's
ROW = np.dtype([(n, "i4") for n in (
    "pay", "base", "tumbles", "k0", "k1", "k2", "k3", "kills", "settles", "climb", "strikes", "near", "lion", "owl",
    "clusters", "step", "rWild", "rBig", "rSym", "rPrize", "feature", "fpay", "fspins", "fk0", "fk1", "fk2", "fk3", "fkills",
    "fstrikes", "fmult", "fadds", "flion", "fowl", "fwins", "fbest", "fBig", "fbosspay", "capped", "events", "maxrun",
    "ftumbles", "peek", "fpeek", "fpeekspins", "fstrikespins", "together", "ftogether", "faddrewards",
    "snailprize", "fsnailprize",
)] + [(n, "i2", (size,)) for n, size in (
    # histograms: steps by number of clusters (paid spin, feature); feature spins by tumbles, by beasts defeated
    ("hclusters", 12), ("hfclusters", 12), ("hftumbles", 64), ("hfkills", 40),
)])


class Bad(Exception):
    """The book breaks a rule."""


def need(ok, *what):
    if not ok:
        raise Bad(" ".join(map(str, what)))


def cells(columns, where):
    """Names of plain cells; a WILD may never be dealt."""
    out = []
    for column in columns:
        need(all(c in ({"name": s} for s in PLAIN) for c in column), "dealt cell", column, where)
        out.append([c["name"] for c in column])
    return out


def flood(board):
    """Every cluster of 5+ as (symbol, frozenset of (reel, row)). WILDs join any cluster they touch."""
    found = []
    for symbol in PLAIN:
        mine = {(c, r) for c in range(REELS) for r in range(ROWS) if board[c][r] == symbol}
        usable = mine | {(c, r) for c in range(REELS) for r in range(ROWS) if board[c][r] == "W"}
        if len(usable) < NEED:
            continue
        while mine:
            start = mine.pop()
            group, edge = {start}, [start]
            while edge:
                c, r = edge.pop()
                for cell in ((c - 1, r), (c + 1, r), (c, r - 1), (c, r + 1)):
                    if cell in usable and cell not in group:
                        group.add(cell)
                        edge.append(cell)
            mine -= group
            if len(group) >= NEED:
                found.append((symbol, frozenset(group)))
    return found


def level(amount):
    return 1 + sum(amount >= floor for floor in (2500, 5000, 10000, 20000))


ORDER = ["H1", "H2", "M1", "M2", "L1", "L2"]  # EVENTS.md 16: the order of winInfo.wins


def stage_of(damage):
    return sum(damage >= t for t in STAGES)


def spots(positions):
    need(all(set(p) == {"reel", "row"} and type(p["reel"]) is int and type(p["row"]) is int for p in positions), "position", positions)
    out = [(p["reel"], p["row"]) for p in positions]
    need(len(set(out)) == len(out) and all(0 <= c < REELS and 0 <= r < ROWS for c, r in out), "positions", out)
    need(out == sorted(out), "positions are not listed reel by reel, top to bottom", out)
    return out


def beast(slot, hp):
    return {"slot": slot, "symbol": SLOTS[slot], "hp": hp, "maxHp": FULL[slot]}


class Replay:
    def __init__(self, book, mode):
        self.book, self.mode, self.events, self.at = book, mode, book["events"], 0
        self.tally = 0  # uncapped, x100
        self.capped = False
        self.row = {n: [0] * ROW[n].shape[0] if ROW[n].shape else 0 for n in ROW.names}

    # --- event cursor
    def peek(self):
        return self.events[self.at]["type"] if self.at < len(self.events) else None

    def take(self, kind, **want):
        need(self.at < len(self.events), "missing", kind, "at the end")
        e = self.events[self.at]
        need(e["type"] == kind, "expected", kind, "got", e["type"], "at", self.at)
        need(e["index"] == self.at, "index", e["index"], "at", self.at)
        keys = {"slot", "symbol", "reward"} | REWARD_KEYS[e["reward"]] if kind == "beastReward" else KEYS[kind]
        need(set(e) == keys | {"index", "type"}, "fields of", kind, sorted(e))
        for key, value in want.items():
            need(e[key] == value and type(e[key]) is type(value), kind, key, e[key], "should be", value)
        self.at += 1
        return e

    def absent(self, kind, why):
        need(self.peek() != kind, kind, why)

    # --- pieces
    def reveal(self, game):
        e = self.take("reveal", gameType=game, anticipation=[0] * REELS)
        need(len(e["board"]) == REELS and all(len(c) == ROWS for c in e["board"]), "board shape")
        return cells(e["board"], "reveal")

    def spin(self, board, hp, mult, game, state):
        """One spin after its reveal. game: base, season or gold. state: feature (base), left (season)."""
        s = dict(win=0, tumbles=0, kills=[0] * 4, strikes=0, settles=0, order=[], clusters=0, step=0, feature=None,
                 added=0, wild=0, big=0, sym=0, prize=0, peek=0, together=0, adds=0, snailprize=0, sizes=[0] * 12)
        room, fell = CAP - self.tally, []
        while True:
            found = flood(board)
            if not found:
                self.absent("winInfo", "on a board that pays nothing")
                if not fell:
                    break
                s["settles"] += 1
                changed = False
                for slot in fell:
                    mult, moved = self.reward(slot, board, hp, mult, game, state, s, room)
                    changed |= moved
                fell = []
                if not changed:
                    break
                continue
            s["tumbles"] += 1
            # payouts
            e = self.take("winInfo")
            got = {}
            need([w["symbol"] for w in e["wins"]] == sorted((w["symbol"] for w in e["wins"]), key=ORDER.index), "wins order")
            for w in e["wins"]:
                need(set(w) == {"symbol", "clusterSize", "win", "positions", "meta"} and set(w["meta"]) == {"globalMult", "winWithoutMult"}, "win keys", w)
                where = frozenset(spots(w["positions"]))
                need((w["symbol"], where) not in got, "cluster listed twice", w["symbol"])
                got[w["symbol"], where] = w
            need(set(got) == set(found), "clusters", sorted((s_, len(c)) for s_, c in got), "should be", sorted((s_, len(c)) for s_, c in found))
            total = 0
            for (symbol, where), w in got.items():
                plain = PAY[symbol, len(where)]
                want = {"clusterSize": len(where), "win": plain * mult, "meta": {"globalMult": mult, "winWithoutMult": plain}}
                need(all(w[k] == v for k, v in want.items()), "cluster", symbol, {k: w[k] for k in want}, "should be", want)
                total += plain * mult
            need(e["totalWin"] == total and type(e["totalWin"]) is int, "totalWin", e["totalWin"], total)
            s["win"] += total
            s["clusters"] = max(s["clusters"], len(found))
            s["sizes"][len(found)] += 1
            standing = len(fell)
            s["step"] = max(s["step"], total)
            # damage
            weak = []
            if game == "gold":
                self.absent("beastDamage", "in GILT TRIP")
            else:
                hits = []
                for slot in range(6):
                    size = sum(len(where) for symbol, where in found if SLOT_OF[symbol] == slot)
                    if size and hp[slot]:
                        hp[slot] = max(0, hp[slot] - HIT * size)
                        hits.append({"slot": slot, "symbol": SLOTS[slot], "damage": HIT * size, "hp": hp[slot]})
                        if slot < 4 and not hp[slot]:
                            fell.append(slot)
                        elif slot < 4 and hp[slot] <= STRIKE:
                            weak.append(slot)
                if hits:
                    self.take("beastDamage", hits=hits)
                else:
                    self.absent("beastDamage", "when no health changed")
            self.take("updateTumbleWin", amount=min(s["win"], room))
            if self.peek() == "strikeOut":
                e = self.take("strikeOut", hp=0)
                slot = e["slot"]
                need(slot in weak, "STRUCK OUT on slot", slot, "candidates", weak)
                need(e["symbol"] == SLOTS[slot] and e["damage"] == hp[slot] > 0, "strikeOut", e, "health", hp[slot])
                hp[slot] = 0
                fell.append(slot)
                s["strikes"] += 1
                self.absent("strikeOut", "twice in one step")
            s["peek"] += bool(weak)  # a beast hit in this step is left on 1-30: the quill may come
            s["together"] += len(fell) - standing >= 2
            # the board falls
            e = self.take("tumbleBoard")
            gone = set().union(*(where for _, where in found))
            out = spots(e["explodingSymbols"])
            need(set(out) == gone, "exploding cells")
            need(len(e["newSymbols"]) == REELS, "newSymbols reels")
            fresh = cells(e["newSymbols"], "tumbleBoard")
            for c in range(REELS):
                stay = [board[c][r] for r in range(ROWS) if (c, r) not in gone]
                need(len(fresh[c]) + len(stay) == ROWS, "new cells on reel", c, len(fresh[c]))
                board[c] = fresh[c] + stay
        s["mult"] = mult
        return s

    def reward(self, slot, board, hp, mult, game, state, s, room):
        """The rewards of one fallen beast, in the order they fell. Returns (multiplier, board changed)."""
        need(hp[slot] == 0, "reward for a living beast")
        s["kills"][slot] += 1
        s["order"].append(slot)
        if game == "season":
            mult += state["per"]
            self.take("updateGlobalMult", globalMult=mult)
        e = self.take("beastReward", slot=slot, symbol=SLOTS[slot])
        kind, odds = e["reward"], P[game]["rewards"][str(slot)]
        changed = False
        if kind in ("wild", "symbols"):
            need(odds.get("wild" if kind == "wild" else "sym", 0) > 0, kind, "is not a reward of slot", slot, "in", game)
            to = "W" if kind == "wild" else TURNS_INTO[slot]
            low, high = odds["wild_n" if kind == "wild" else "sym_n"]
            where = spots(e["positions"])
            free = sum(c not in ("W", to) for column in board for c in column)
            need(low <= len(where) <= high or len(where) == free < low, kind, "cells", len(where), "allowed", low, high)
            need(e["toSymbol"] == to and all(board[c][r] not in ("W", to) for c, r in where), kind, "target cells")
        elif kind == "bigWild":
            need(odds.get("big", 0) > 0, "bigWild is not a reward of slot", slot, "in", game)
            to, where = "W", spots(e["positions"])
            c, r = min(where)
            need(e["toSymbol"] == "W" and set(where) == {(c, r), (c, r + 1), (c + 1, r), (c + 1, r + 1)} and len(where) == 4, "2x2 WILD", where)
        elif kind == "prize":
            second = game == "base" and slot == 3
            need(s["feature"] if second else odds.get("prize", 0) > 0, "prize is not a reward of slot", slot, "in", game)
            low, high = odds["prize_x_if_feature_already_won" if second else "prize_x"]
            plain = e["prizeWithoutMult"]
            need(type(plain) is int and plain % 100 == 0 and low * 100 <= plain <= high * 100, "prize", plain, "range", low, high)
            need(e["prize"] == plain * mult and type(e["prize"]) is int, "prize", e["prize"], "should be", plain * mult)
            s["win"] += e["prize"]
            s["snailprize"] += slot == 3
            self.take("updateTumbleWin", amount=min(s["win"], room))
        elif kind == "addSpins":
            need(game == "season" and odds.get("add", 0) > 0, "addSpins is not a reward of slot", slot, "in", game)
            left = state["left"] - s["added"]
            need(left > 0 and e["spins"] == min(odds["add_spins"], left), "addSpins", e["spins"], "left", left)
            s["added"] += e["spins"]
            s["adds"] += 1
        else:
            need(kind in ("season", "gold") and game == "base" and slot == 3 and not s["feature"], "feature out of place", kind, slot)
            s["feature"] = kind
        if kind in ("wild", "symbols", "bigWild"):
            for c, r in where:
                board[c][r] = to
            changed = True
        key = {"wild": "wild", "bigWild": "big", "symbols": "sym", "prize": "prize"}.get(kind)
        if key:
            s[key] += 1
        hp[slot] = FULL[slot]
        self.take("beastSpawn", beasts=[beast(slot, FULL[slot])])
        return mult, changed

    def bosses(self, hp):
        """bossPrize for each boss that reached a stage, LION before OWL, never multiplied."""
        total, stages = 0, []
        for slot, boss in ((4, "LION"), (5, "OWL")):
            damage = FULL[slot] - hp[slot]
            stage = stage_of(damage)
            stages.append(stage)
            if stage:
                self.take("bossPrize", boss=boss, slot=slot, damage=damage, stage=stage, prize=STAGE_PAY[stage - 1])
                total += STAGE_PAY[stage - 1]
        self.absent("bossPrize", "without a stage")
        return total, stages

    def settle(self, win, retrigger=None, own=True):
        """[freeSpinRetrigger] [wincap] [setWin] setTotalWin; amounts are what the cap leaves."""
        paid = min(win, CAP - self.tally)
        self.tally += win
        self.capped = self.tally >= CAP
        if retrigger and not self.capped:
            self.take("freeSpinRetrigger", totalFs=retrigger[0], added=retrigger[1])
        if self.capped:
            self.take("wincap", amount=CAP)
        if paid and own:
            self.take("setWin", amount=paid, winLevel=level(paid))
        self.take("setTotalWin", amount=min(self.tally, CAP))
        return paid

    # --- the paid spin
    def paid(self):
        hp, r = list(MODE[self.mode].get("start_hp", FULL[:4])) + FULL[4:], self.row
        self.take("beastSpawn", beasts=[beast(slot, hp[slot]) for slot in range(6)])
        s = self.spin(self.reveal("basegame"), hp, 1, "base", {})
        bosses, (lion, owl) = self.bosses(hp)
        self.settle(s["win"] + bosses)
        k = s["kills"]
        climb = [x for i, x in enumerate(s["order"]) if x not in s["order"][:i]]
        r.update(base=min(self.tally, CAP), tumbles=s["tumbles"], k0=k[0], k1=k[1], k2=k[2], k3=k[3], kills=sum(k), settles=s["settles"],
                 climb=int(climb == [0, 1, 2, 3] and s["settles"] >= 4), strikes=s["strikes"], lion=lion, owl=owl, clusters=s["clusters"], step=min(s["step"], CAP),
                 near=int(not sum(k) and any(0 < hp[i] <= 20 for i in range(4))), rWild=s["wild"], rBig=s["big"], rSym=s["sym"], rPrize=s["prize"],
                 peek=s["peek"], together=s["together"], snailprize=s["snailprize"], hclusters=s["sizes"])
        if s["feature"] and not self.capped:
            f = P[s["feature"]]
            self.feature(dict(feature=s["feature"], spins=f["spins"], mult=f["mult_start"], per=f.get("mult_per_kill", 0)), "snail")
        else:
            self.absent("freeSpinTrigger", "without a feature")

    # --- the features
    def feature(self, f, source):
        r, before, game = self.row, min(self.tally, CAP), f["feature"]
        self.take("freeSpinTrigger", totalFs=f["spins"], feature=game, startMult=f["mult"], perKill=f["per"], source=source, positions=[])
        hp, mult, shown, total, played, run = list(FULL), f["mult"], f["mult"], f["spins"], 0, 0
        r["feature"] = 1 if game == "season" else 2
        if game == "season":
            self.take("beastSpawn", beasts=[beast(slot, FULL[slot]) for slot in range(6)])
        self.take("updateGlobalMult", globalMult=mult)
        while played < total and not self.capped:
            played += 1
            self.take("updateFreeSpin", amount=played, total=total)
            if mult != shown:
                self.take("updateGlobalMult", globalMult=mult)
                shown = mult
            s = self.spin(self.reveal("freegame"), hp, mult, game, {"per": f["per"], "left": P["season"]["max_spins"] - total})
            total += s["added"]
            paid = self.settle(s["win"], (total, s["added"]) if s["added"] else None)
            mult = shown = s["mult"]
            if game == "gold" and s["win"]:
                mult *= 2
            run = run + 1 if s["win"] else 0
            r["maxrun"] = max(r["maxrun"], run)
            r["fwins"] += s["win"] > 0
            r["fbest"] = max(r["fbest"], paid)
            r["fadds"] += s["added"]
            r["fstrikes"] += s["strikes"]
            r["fBig"] += s["big"]
            r["ftumbles"] += s["tumbles"]
            r["fpeek"] += s["peek"]
            r["fpeekspins"] += s["peek"] > 0
            r["fstrikespins"] += s["strikes"] > 0
            r["ftogether"] += s["together"]
            r["faddrewards"] += s["adds"]
            r["fsnailprize"] += s["snailprize"]
            r["hfclusters"] = [a + b for a, b in zip(r["hfclusters"], s["sizes"])]
            r["hftumbles"][min(s["tumbles"], 63)] += 1
            r["hfkills"][min(sum(s["kills"]), 39)] += 1
            for slot in range(4):
                r[f"fk{slot}"] += s["kills"][slot]
        if game == "season" and not self.capped:
            bosses, (r["flion"], r["fowl"]) = self.bosses(hp)
            if bosses:
                r["fbosspay"] = self.settle(bosses, own=False)
        r["fspins"], r["fmult"], r["fkills"] = played, mult, sum(r[f"fk{slot}"] for slot in range(4))
        r["fpay"] = min(self.tally, CAP) - before
        self.take("freeSpinEnd", amount=r["fpay"], winLevel=level(r["fpay"]))
        need(r["fpay"] > 0, "a feature paid nothing")

    # --- a whole book
    def run(self):
        r, m = self.row, MODE[self.mode]
        need(set(self.book) == {"id", "payoutMultiplier", "events", "criteria", "baseGameWins", "freeGameWins"}, "book keys", sorted(self.book))
        if self.mode in SPINS:
            self.paid()
        else:
            f = P[m["feature"]]
            self.feature(dict(feature=m["feature"], spins=m.get("spins", f["spins"]), mult=m["mult_start"],
                              per=m.get("mult_per_kill", f.get("mult_per_kill", 0))), "buy")
        pay = min(self.tally, CAP)
        self.take("finalWin", amount=pay)
        need(self.at == len(self.events), "events after finalWin")
        need(self.book["payoutMultiplier"] == pay and type(self.book["payoutMultiplier"]) is int, "payoutMultiplier", self.book["payoutMultiplier"], pay)
        need(pay % 10 == 0, "payout is not a multiple of 0.1x", pay)
        need(r["fpay"] + r["base"] == pay, "paid spin + feature", r["base"], r["fpay"], pay)
        need(self.mode in SPINS or pay > 0, "a bought feature paid nothing")
        r["pay"], r["capped"], r["events"] = pay, int(self.capped), len(self.events)
        # the partition of game_config: every book in exactly one criteria
        cell = ("feature" if self.mode not in SPINS else "season" if r["feature"] == 1 else "gold" if r["feature"] == 2 else
                "boss" if max(r["lion"], r["owl"]) >= 3 else "multi" if r["kills"] >= 2 else "basegame" if pay else "0")
        need(self.book["criteria"] in ((cell, "wincap") if self.capped else (cell,)), "criteria", self.book["criteria"], "should be", cell)
        return r


def lines_of(path):
    with open(path, "rb") as handle:
        with zstd.ZstdDecompressor().stream_reader(handle) as reader:
            for line in io.TextIOWrapper(reader, encoding="utf-8"):
                if line.strip():
                    yield line


def files(folder):
    """index.json and the client's config: mode keys, prices, RTPs, blur strips."""
    errors = []

    def want(ok, *what):
        if not ok:
            errors.append(" ".join(map(str, what)))

    modes = json.load(open(os.path.join(folder, "index.json"), encoding="utf-8"))["modes"]
    want([m["name"] for m in modes] == list(MODES), "index.json modes", [m["name"] for m in modes])
    want(all(m["cost"] == MODE[m["name"]]["cost"] for m in modes if m["name"] in MODE), "index.json prices")
    fe = json.load(open(os.path.join(folder, "..", "configs", "config_fe_here_be_snails.json"), encoding="utf-8"))
    want({k: (v["cost"], v["rtp"]) for k, v in fe["betModes"].items()} == {k: (v["cost"], v["rtp"]) for k, v in MODE.items()}, "client bet modes")
    want(set(fe["paddingReels"]) == {"basegame", "freegame"}, "paddingReels", list(fe["paddingReels"]))
    for game, reels in fe["paddingReels"].items():
        strips = [[c["name"] for c in reel] for reel in reels]
        want(len(strips) == REELS and all(len(s) >= 40 for s in strips), game, "strips", [len(s) for s in strips])
        want({c for s in strips for c in s} == set(PLAIN), game, "strip symbols", {c for s in strips for c in s})
        size = len(strips[0])
        paying = [top for top in range(size) if flood([[s[(top + r) % len(s)] for r in range(ROWS)] for s in strips])]
        want(not paying, game, "blur windows that show a win", paying)
    return errors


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
        except (Bad, KeyError, IndexError, TypeError, ValueError, AttributeError) as err:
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
            return bool(found) and change(found[len(found) // 2], book) is not False
        return run

    def number(events):
        for i, e in enumerate(events):
            e["index"] = i
        return True

    def swap(a, b_):
        def run(book):
            ev = book["events"]
            for i in range(len(ev) - 1):
                if ev[i]["type"] == a and ev[i + 1]["type"] == b_:
                    ev[i], ev[i + 1] = ev[i + 1], ev[i]
                    return number(ev)
            return False
        return run

    def drop(kind, test=lambda e: True):
        def run(book):
            ev = book["events"]
            for i, e in enumerate(ev):
                if e["type"] == kind and test(e):
                    del ev[i]
                    return number(ev)
            return False
        return run

    def bump(key, by):
        return lambda e, b: e.__setitem__(key, e[key] + by)

    def other(name):
        return "H1" if name != "H1" else "H2"

    def winning_cell(book):
        """Change one cell of a paid cluster on the board it was dealt with."""
        ev = book["events"]
        for e, after in zip(ev, ev[1:]):
            if e["type"] == "reveal" and after["type"] == "winInfo":
                p = after["wins"][0]["positions"][0]
                e["board"][p["reel"]] = list(e["board"][p["reel"]])
                e["board"][p["reel"]][p["row"]] = {"name": other(e["board"][p["reel"]][p["row"]]["name"])}
                return True
        return False

    def new_wild(e, _b):
        reel = next(i for i, c in enumerate(e["newSymbols"]) if c)
        e["newSymbols"][reel][0] = {"name": "W", "wild": True}

    def early_reward(book):
        """A beast's reward is moved to before the last step that still paid: the board had not settled."""
        ev = book["events"]
        for i, e in enumerate(ev):
            if e["type"] == "beastReward":
                start = i - (ev[i - 1]["type"] == "updateGlobalMult")
                back = next((j for j in range(start - 1, -1, -1) if ev[j]["type"] == "winInfo"), None)
                stop = next(j for j in range(i, len(ev)) if ev[j]["type"] == "beastSpawn") + 1
                block = ev[start:stop]
                del ev[start:stop]
                ev[back:back] = block
                return number(ev)
        return False

    def kill_order(book):
        """Two beasts fell before the same settle: their rewards change places."""
        ev = book["events"]
        for i in range(len(ev) - 1):
            if ev[i]["type"] == "beastSpawn" and ev[i + 1]["type"] == "beastReward" and len(ev[i]["beasts"]) == 1:
                first = max(j for j in range(i) if ev[j]["type"] == "beastReward")
                last = next(j for j in range(i + 1, len(ev)) if ev[j]["type"] == "beastSpawn")
                if ev[first]["slot"] == ev[i + 1]["slot"]:
                    return False
                ev[first:last + 1] = ev[i + 1:last + 1] + ev[first:i + 1]
                return number(ev)
        return False

    def money_doubled(book):
        """Every amount doubled consistently: only the paytable can tell."""
        if not 0 < book["payoutMultiplier"] < CAP // 4:
            return False
        for e in book["events"]:
            for key in ("amount", "totalWin", "prize", "prizeWithoutMult"):
                if key in e and e["type"] != "updateFreeSpin":
                    e[key] *= 2
            for w in e.get("wins", ()):
                w["win"] *= 2
                w["meta"]["winWithoutMult"] *= 2
            if "winLevel" in e:
                e["winLevel"] = level(e["amount"])
        book["payoutMultiplier"] *= 2
        return True

    def empty_set_win(book):
        """setWin 0 before the setTotalWin of a spin that won nothing."""
        ev = book["events"]
        for i in range(1, len(ev)):
            if ev[i]["type"] == "setTotalWin" and ev[i - 1]["type"] == "reveal":
                ev.insert(i, {"index": i, "type": "setWin", "amount": 0, "winLevel": 0})
                return number(ev)
        return False

    def cap_after_set_win(book):
        return swap("wincap", "setWin")(book)

    def spin_after_cap(book):
        ev = book["events"]
        at = next((i for i, e in enumerate(ev) if e["type"] == "wincap"), None)
        old = next((i for i, e in enumerate(ev) if e["type"] == "updateFreeSpin"), None)
        if at is None or old is None:
            return False
        end = next(i for i in range(old, len(ev)) if ev[i]["type"] == "setTotalWin")
        close = next(i for i, e in enumerate(ev) if e["type"] == "freeSpinEnd")
        ev[close:close] = copy.deepcopy(ev[old:end + 1])
        return number(ev)

    def end_is_whole_round(book):
        """freeSpinEnd carries the round total instead of the feature's own win."""
        ends = of("freeSpinEnd")(book)
        if not ends or ends[0]["amount"] == book["payoutMultiplier"]:
            return False
        ends[0]["amount"] = book["payoutMultiplier"]
        ends[0]["winLevel"] = level(ends[0]["amount"])
        return True

    def feature_before_boss(book):
        """freeSpinTrigger moved to right after the SNAIL's reward."""
        ev = book["events"]
        at = next((i for i, e in enumerate(ev) if e["type"] == "freeSpinTrigger" and e["source"] == "snail"), None)
        if at is None:
            return False
        trigger = ev.pop(at)
        got = next(i for i, e in enumerate(ev) if e["type"] == "beastReward" and e["reward"] in ("season", "gold"))
        ev.insert(got + 2, trigger)
        return number(ev)

    def one_hit(change):
        return lambda e, b: change(e["hits"][len(e["hits"]) // 2])

    def one_win(change):
        return lambda e, b: change(e["wins"][len(e["wins"]) // 2])

    def extra_win(e, _b):
        e["wins"].append(copy.deepcopy(e["wins"][0]))
        e["totalWin"] += e["wins"][0]["win"]

    def consistent_hp(book):
        """A beast's health and the hit both off by 10: only the cell count can tell."""
        for e in of("beastDamage")(book):
            for h in e["hits"]:
                if h["hp"] >= 10:
                    h["damage"] += 10
                    h["hp"] -= 10
                    return True
        return False

    board_reward = lambda e: e["reward"] in ("wild", "symbols", "bigWild")  # noqa: E731
    return {
        "cell of a paid cluster changed": winning_cell,
        "WILD dealt from the top": edit(of("tumbleBoard"), new_wild),
        "new cell missing": edit(of("tumbleBoard"), lambda e, b: next(c for c in e["newSymbols"] if c).pop()),
        "exploding cell missing": edit(of("tumbleBoard"), lambda e, b: e["explodingSymbols"].pop()),
        "wrong hp": edit(of("beastDamage"), one_hit(lambda h: h.__setitem__("hp", h["hp"] + 10))),
        "wrong damage and hp together": consistent_hp,
        "damage dropped": drop("beastDamage"),
        "wrong cluster win": edit(of("winInfo"), one_win(lambda w: w.__setitem__("win", w["win"] + 10))),
        "wrong cluster size": edit(of("winInfo"), one_win(lambda w: w.__setitem__("clusterSize", w["clusterSize"] + 1))),
        "cluster paid twice": edit(of("winInfo"), extra_win),
        "cluster cell left out": edit(of("winInfo"), one_win(lambda w: w["positions"].pop())),
        "winWithoutMult": edit(of("winInfo"), one_win(lambda w: w["meta"].__setitem__("winWithoutMult", w["meta"]["winWithoutMult"] + 10))),
        "wrong mult in a win": edit(of("winInfo"), one_win(lambda w: w["meta"].__setitem__("globalMult", w["meta"]["globalMult"] + 1))),
        "totalWin": edit(of("winInfo"), bump("totalWin", 10)),
        "money doubled everywhere": money_doubled,
        "running total wrong": edit(of("updateTumbleWin"), bump("amount", 10)),
        "wrong mult announced": edit(of("updateGlobalMult"), bump("globalMult", 1)),
        "mult dropped": drop("updateGlobalMult"),
        "mult field renamed": edit(of("updateGlobalMult"), lambda e, b: e.__setitem__("multiplier", e.pop("globalMult"))),
        "mult after the reward": swap("updateGlobalMult", "beastReward"),
        "reward before the board settled": early_reward,
        "rewards in the wrong order": kill_order,
        "reward dropped": drop("beastReward"),
        "reward cell wrong": edit(of("beastReward", board_reward), lambda e, b: e["positions"].__setitem__(0, dict(e["positions"][1]))),
        "too many WILDs": edit(of("beastReward", lambda e: e["reward"] == "wild"), lambda e, b: e["positions"].extend({"reel": i, "row": 0} for i in range(7))),
        "direct prize": edit(of("beastReward", lambda e: e["reward"] == "prize"), bump("prize", 100)),
        "prize not in the range": edit(of("beastReward", lambda e: e["reward"] == "prize"), lambda e, b: e.update(prize=e["prize"] * 60, prizeWithoutMult=e["prizeWithoutMult"] * 60)),
        "extra spins": edit(of("beastReward", lambda e: e["reward"] == "addSpins"), bump("spins", 1)),
        "strike-out health": edit(of("strikeOut"), bump("damage", 10)),
        "strike-out of another beast": edit(of("strikeOut"), lambda e, b: e.update(slot=(e["slot"] + 1) % 4, symbol=SLOTS[(e["slot"] + 1) % 4])),
        "strike-out of a boss": edit(of("strikeOut"), lambda e, b: e.update(slot=4, symbol="H1")),
        "strike-out dropped": drop("strikeOut"),
        "strike-out before the total": swap("updateTumbleWin", "strikeOut"),
        "beast back at the wrong health": edit(of("beastSpawn", lambda e: len(e["beasts"]) == 1), lambda e, b: e["beasts"][0].__setitem__("hp", e["beasts"][0]["hp"] - 10)),
        "start health": edit(of("beastSpawn", lambda e: len(e["beasts"]) == 6), lambda e, b: e["beasts"][3].__setitem__("hp", e["beasts"][3]["hp"] - 10)),
        "boss stage": edit(of("bossPrize"), bump("stage", 1)),
        "boss prize": edit(of("bossPrize"), bump("prize", 10)),
        "boss damage": edit(of("bossPrize"), bump("damage", 10)),
        "boss prize dropped": drop("bossPrize"),
        "boss prize after setWin": swap("bossPrize", "setWin"),
        "no total after the season's bosses": lambda b: any(x["type"] == "bossPrize" and y["type"] == "setTotalWin" for x, y in zip(b["events"], b["events"][1:])) and next(
            (b["events"].pop(i + 1) and number(b["events"]) for i, (x, y) in enumerate(zip(b["events"], b["events"][1:])) if x["type"] == "bossPrize" and y["type"] == "setTotalWin"), False),
        "setWin amount": edit(of("setWin"), bump("amount", 10)),
        "winLevel": edit(of("setWin"), bump("winLevel", 1)),
        "setTotalWin amount": edit(of("setTotalWin"), bump("amount", 10)),
        "feature before the spin is over": feature_before_boss,
        "trigger start multiplier": edit(of("freeSpinTrigger"), bump("startMult", 1)),
        "trigger perKill": edit(of("freeSpinTrigger"), bump("perKill", 1)),
        "trigger source": edit(of("freeSpinTrigger"), lambda e, b: e.__setitem__("source", "buy" if e["source"] == "snail" else "snail")),
        "spin number from 0": edit(of("updateFreeSpin"), bump("amount", -1)),
        "spin total": edit(of("updateFreeSpin"), bump("total", 1)),
        "retrigger dropped": drop("freeSpinRetrigger"),
        "retrigger added": edit(of("freeSpinRetrigger"), bump("added", 1)),
        "freeSpinEnd includes the paid spin": end_is_whole_round,
        "wincap dropped": drop("wincap"),
        "wincap after setWin": cap_after_set_win,
        "a spin after the cap": spin_after_cap,
        "finalWin amount": edit(of("finalWin"), bump("amount", 10)),
        "payoutMultiplier": lambda b: b.__setitem__("payoutMultiplier", b["payoutMultiplier"] + 10) or True,
        "extra field": edit(of("setTotalWin"), lambda e, b: e.__setitem__("note", 1)),
        "events swapped": swap("winInfo", "updateTumbleWin"),
        "wins out of order": edit(of("winInfo", lambda e: len({w["symbol"] for w in e["wins"]}) > 1), lambda e, b: e["wins"].reverse()),
        "win positions out of order": edit(of("winInfo"), one_win(lambda w: w["positions"].reverse())),
        "exploding cells out of order": edit(of("tumbleBoard"), lambda e, b: e["explodingSymbols"].reverse()),
        "reward cells out of order": edit(of("beastReward", board_reward), lambda e, b: e["positions"].reverse()),
        "setWin of 0 on a losing spin": empty_set_win,
        "wrong criteria": lambda b: b["criteria"] != "wincap" and (b.__setitem__("criteria", "multi" if b["criteria"] != "multi" else "basegame") or True),
    }


def selftest(folder):
    """Each corruption on up to 200 books that have something to break: caught every time."""
    rng, missed, pool, tally = random.Random(7), [], [], {}
    for mode in MODES:
        path = os.path.join(folder, f"books_{mode}.jsonl.zst")
        if not os.path.exists(path):
            continue
        cap, take = [], []
        for i, text in enumerate(lines_of(path)):
            if i < 1500:
                take.append(text)
            if '"wincap", "amount"' in text and len(cap) < 5:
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
            if not change(book) or book == json.loads(text):
                continue
            tried += 1
            try:
                Replay(book, mode).run()
                missed.append(f"{name}: {mode} book {book['id']}")
            except (Bad, KeyError, IndexError, TypeError, ValueError, AttributeError):
                hit += 1
            if tried >= 200:
                break
        tally[name] = tried
        print(f"  {name:<36} caught {hit}/{tried}")
    ok = not missed and all(tally.values())
    print(f"SELFTEST {'PASS' if ok else 'FAIL'}: {len(tally)} corruptions, {len(pool)} clean books passed")
    print("  nothing to break:", [n for n, t in tally.items() if not t])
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
    wrong = files(a.dir)
    bad = len(wrong)
    print(f"{'PASS' if not wrong else 'FAIL'}  index.json, client config, blur strips", *wrong)
    with Pool(a.jobs) as pool:
        for mode, n, errors in pool.imap(check_mode, [(m, a.dir, a.rows) for m in (a.modes or MODES)]):
            bad += len(errors)
            print(f"{'PASS' if not errors else 'FAIL'}  {mode:<15} {n:>7,} books replayed, {len(errors)} wrong")
            for e in errors[:5]:
                print("     ", e[:500])
    print("RESULT:", "FAIL" if bad else "PASS")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
