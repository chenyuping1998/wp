"""Hand-laid boards for every reading R1-R11 in game_calculations.py. Needs no simulation.

    /Applications/anaconda3/envs/math-sdk/bin/python games/lake_thing/design/test_rules.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..")]
import game_calculations as g  # noqa: E402
from game_config import BREAD, JAM, SCATTER  # noqa: E402

CODE = {n: i for i, n in enumerate(("H1", "H2", "H3", "H4", "H5", "L1", "L2", "L3", "L4", "L5"))}


def cell(text):
    if text == "S":
        return SCATTER
    if text[0] in "BJ":
        return (BREAD if text[0] == "B" else JAM) + int(text[1:])
    return CODE[text]


def grid(rows):
    """Four lines of six names -> grid[reel][row]."""
    lines = [r.split() for r in rows]
    assert len(lines) == 4 and all(len(r) == 6 for r in lines), rows
    return [[cell(lines[row][reel]) for row in range(4)] for reel in range(6)]


class Holes:
    """Scripted cells for the holes: {(kind, reel): [names, ...]} used from the front."""

    def __init__(self, script=None, filler=None):
        self.script = {k: v.split() for k, v in (script or {}).items()}
        self.filler, self.calls = filler, []

    def __call__(self, reel, count, kind):
        self.calls.append((kind, reel, count))
        stock = self.script.get((kind, reel))
        if stock:
            taken, self.script[kind, reel] = stock[:count], stock[count:]
            assert len(taken) == count, (kind, reel, taken)
            return [cell(c) for c in taken]
        assert self.filler, ("nothing scripted for", kind, reel, count)
        return [cell(self.filler[reel])] * count


# no symbol reaches reel 3: a board that pays nothing by itself
DEAD = ["H1 L1 H2 L2 H3 L3", "H4 L4 H5 L5 H1 L1", "H2 L2 H3 L3 H4 L4", "H5 L5 H2 L1 H5 L2"]


def put(rows, **cells):
    """put(DEAD, r1c2="B3"): row 1, reel 2 counted from 0."""
    lines = [r.split() for r in rows]
    for key, name in cells.items():
        lines[int(key[1])][int(key[3])] = name
    return [" ".join(r) for r in lines]


def run(rows, script=None, filler=None, **how):
    events = []
    spin = g.play_spin(grid(rows), Holes(script, filler), lambda t, **f: events.append((t, f)), **how)
    return spin, events


def types(events):
    return [t for t, _ in events]


def check(what, got, want):
    assert got == want, f"{what}: got {got}, want {want}"


# R1
s, e = run(DEAD)
check("dead board", (s.win, types(e)), (0, ["reveal"]))
base = ["H1 H1 H1 L1 H1 H1", "H1 L2 H1 L3 L4 L5", "L1 H1 L2 L3 L4 L5", "L1 L3 L4 L5 H1 H2"]
check("ways 2x2x2, stops at the empty reel", g.ways(grid(base)), [(0, 3, 8, 40)])
check("starts at reel 1 only", g.ways(grid(["L1 H1 H1 H1 H1 H1", "L2 H2 H2 H2 H2 H2", "L3 H3 H3 H3 H3 H3", "L4 H4 H4 H4 H4 H4"])), [])
check("six reels 2^6", g.ways(grid(["L5 L5 L5 L5 L5 L5", "L5 L5 L5 L5 L5 L5", "H1 H2 H3 H4 H5 L1", "H1 H2 H3 H4 H5 L1"])), [(9, 6, 64, 512)])
check("two symbols at once", [w[:3] for w in g.ways(grid(["H1 H1 H1 L1 L1 L2", "H2 H2 H2 H2 L3 L4", "H3 L4 L5 L1 L2 L3", "H4 L5 L4 L3 L2 L1"]))],
      [(0, 3, 1), (1, 4, 1)])
check("bread, jam and scatter do not join", g.ways(grid(["B2 B2 B2 B2 B2 B2", "J1 J1 J1 J1 J1 J1", "S S S S S S", "H1 L1 H2 L2 H3 L3"])), [])

# R2: cells of the winning symbol leave on reels that did not pay too; the rest falls; refills enter on top
s, e = run(base, {("tumble", 0): "L1 H2", ("tumble", 1): "H4 H5", ("tumble", 2): "H3 H3", ("tumble", 4): "L2 L3", ("tumble", 5): "L1"})
check("types of one step", types(e), ["reveal", "winInfo", "updateTumbleWin", "tumbleBoard"])
check("paying cells", len(e[1][1]["wins"][0]["positions"]), 6)
check("all H1 leave", len(e[3][1]["explodingSymbols"]), 9)
check("reel 1 after the fall", s.grid[0], [CODE["L1"], CODE["H2"], CODE["L1"], CODE["L1"]])
check("reel 5 after the fall", s.grid[4], [CODE["L2"], CODE["L3"], CODE["L4"], CODE["L4"]])
check("ways money", (s.ways, s.lake, s.steps), (40, 0, 1))

# R7: one log pays a tenth
s, e = run(put(DEAD, r2c3="B7"))
check("one log", (s.win, s.numbers, types(e)), (7, [0, 0, 0, 7, 0, 0], ["reveal", "lakePay", "updateTumbleWin"]))
# R6 + R7: same reel adds, neighbours multiply, segments add
s, _ = run(put(DEAD, r0c0="B2", r1c0="B3", r3c1="B4", r2c4="B6"))
check("5x4 + a log of 6", (s.win, [x[4] for x in s.segments], s.stirred), (206, [200, 6], []))

# R4: a gap. Reel 2 empties (JAM stays and falls) and is filled once
s, e = run(put(DEAD, r0c0="B2", r1c2="B3", r1c1="J1"), {("stir", 1): "H1 L2 H4"})
check("stir without bread", (s.stirred, s.filled, s.win), ([1], [], 5))  # the jam fell out of reach first
check("order", types(e), ["reveal", "lakeStir", "jamBurst", "lakePay", "updateTumbleWin"])
check("the jam fell to the bottom", s.grid[1][3], JAM + 1)
check("empty jam", (s.jars, s.empty, e[2][1]["jars"]), (1, 1, [{"reel": 1, "row": 3, "value": 1, "hits": []}]))
# R4: filled -> tail, back, head: 2 x 5 x 3
s, e = run(put(DEAD, r0c0="B2", r1c2="B3"), {("stir", 1): "H1 B5 H4 L2"})
check("stir with bread", (s.filled, s.win, s.numbers), ([1], 300, [2, 5, 3, 0, 0, 0]))
check("the stir event", (e[1][1]["reels"], len(e[1][1]["explodingSymbols"]), e[1][1]["lake"]), ([1], 4, [2, 5, 3, 0, 0, 0]))
# R4: two gaps at once, one filled
s, _ = run(put(DEAD, r0c0="B2", r1c2="B3", r0c4="B2"), {("stir", 1): "H1 L1 H4 L2", ("stir", 3): "B2 L4 H5 L5"})
check("two gaps, one filled", (s.stirred, s.filled, s.win), ([1, 3], [3], 2 + 3 * 2 * 2 * 10))
# R4: edges and pairs are no gaps
for cells in ({"r0c1": "B2"}, {"r0c0": "B2", "r0c3": "B2"}, {"r0c4": "B2"}, {"r0c0": "B2", "r0c1": "B2"}):
    check(f"no gap {cells}", run(put(DEAD, **cells))[0].stirred, [])
# R4: SCATTER in a gap reel stays
s, _ = run(put(DEAD, r0c0="B2", r1c1="S", r1c2="B2"), {("stir", 1): "H1 L1 H4"})
check("scatter falls", s.grid[1], [CODE["H1"], CODE["L1"], CODE["H4"], SCATTER])
# R4: the stir can start a new chain, whose new gap is left alone
s, e = run(put(DEAD, r0c0="B2", r0c2="B2", r1c4="H2"),
           {("stir", 1): "H2 L3 L4 L5", ("tumble", 0): "L1", ("tumble", 1): "L2", ("tumble", 2): "L4", ("tumble", 4): "B2"})
check("a chain after the stir", types(e)[:5], ["reveal", "lakeStir", "winInfo", "updateTumbleWin", "tumbleBoard"])
check("the second gap (reel 4) is left alone", (s.stirred, s.filled, s.numbers, s.lake), ([1], [], [2, 0, 2, 0, 2, 0], 6))
# R4: a chain comes before the stir
s, e = run(put(["H1 H1 H1 L1 L2 L3", "B2 L4 L5 H2 H3 H4", "L1 L2 B2 L4 L5 H5", "L2 L3 L4 L5 H5 H4"]),
           {("tumble", 0): "L5", ("tumble", 1): "H5", ("tumble", 2): "H2", ("stir", 1): "L1 H3 H4 H5"})
check("chain, then stir", types(e)[:5], ["reveal", "winInfo", "updateTumbleWin", "tumbleBoard", "lakeStir"])
check("chain money + two logs", (s.ways, s.lake), (5, 4))

# R5: two jams add up, corners count, the edge cuts, no money for a jam
s, e = run(put(DEAD, r1c1="B2", r0c0="J3", r2c2="J4", r0c5="J6"))
check("jams stack", (s.win, s.jars, s.empty), (9, 3, 1))
check("burst order and values", e[1][1]["jars"], [
    {"reel": 0, "row": 0, "value": 3, "hits": [{"reel": 1, "row": 1, "value": 5}]},
    {"reel": 2, "row": 2, "value": 4, "hits": [{"reel": 1, "row": 1, "value": 9}]},
    {"reel": 5, "row": 0, "value": 6, "hits": []},
])
s, _ = run(put(DEAD, r0c1="B2", r2c1="J6"))
check("two rows away is out of reach", (s.win, s.empty), (2, 1))
s, _ = run(put(DEAD, r0c1="B2", r1c1="B3", r1c2="J1"))
check("one jam feeds every bread near it", s.numbers, [0, 7, 0, 0, 0, 0])

# R9 + R7: HOLD STILL
old = [True, False, False, False, False, False]
s, e = run(DEAD, opened=old)
check("an open reel without bread pays nothing", (s.win, s.numbers, types(e)), (0, [1, 0, 0, 0, 0, 0], ["reveal"]))
s, _ = run(put(DEAD, r0c0="B3"), opened=old)
check("one open reel with bread is a log", s.win, 3)
s, e = run(put(DEAD, r0c1="B3"), opened=old)
check("1 x 3 in one segment", (s.win, s.numbers), (30, [1, 3, 0, 0, 0, 0]))
check("opened grows", s.opened, [True, True, False, False, False, False])
s, _ = run(put(DEAD, r0c2="B3"), {("stir", 1): "H1 L1 H4 L2"}, opened=old)
check("an old reel makes a gap, no bread there: 1 | 3", (s.stirred, s.win), ([1], 3))
s, _ = run(put(DEAD, r0c2="B3"), {("stir", 1): "H1 B2 H4 L2"}, opened=old)
check("filled: 1 x 2 x 3", s.win, 60)
s, _ = run(put(DEAD, r0c5="B2"), {("stir", 1): "H1 L1 H4 L2"}, opened=[True, False, True, False, False, False])
check("reels opened at the start stir without bread", (s.stirred, s.win, [x[4] for x in s.segments]), ([1], 2, [0, 0, 2]))

# R8: THIS BIG
backs = [1] * 6
s, e = run(put(DEAD, r0c0="B1", r1c0="B1", r0c3="B1", r1c4="J1"), backs=backs)
check("numbers", (backs, s.win, s.stirred), ([3, 1, 1, 3, 1, 1], 0, []))
check("event", e[-1], ("backsGrow", {"added": [2, 0, 0, 2, 0, 0], "lake": [3, 1, 1, 3, 1, 1], "product": 9}))
check("live numbers on the reveal", e[0][1]["lake"], [3, 1, 1, 2, 1, 1])


def feature(play, boards, *args, before=0, **kw):
    """Runs a feature on scripted boards with a ledger. Returns (paid list, spins, result)."""
    log, paid, ledger, stock = [], [], [before], iter(boards)

    def settle(tenths):
        paid.append(tenths)
        ledger[0] += tenths
        return ledger[0] >= g.CAP10

    result = play(*args, lambda: grid(next(stock)), Holes(filler=["H1", "L1", "H4", "L5", "H3", "L2"]),
                  lambda t, **f: log.append((t, f)), lambda n, t: g.CAP10 - ledger[0], settle, **kw)
    return paid, log, result


paid, log, backs = feature(g.play_this_big, [put(DEAD, r0c0="B1"), put(DEAD, r0c1="B1", r0c0="B1"), put(DEAD, r3c5="B1")], 3, 1)
check("THIS BIG pays once at the end: 3 x 2 x 2", (paid, backs, types(log)[-1]), ([0, 0, 0, 120], [3, 2, 1, 1, 1, 2], "lakePay"))
full = put(["B1 B1 B1 B1 B1 B1"] * 4)
paid, log, backs = feature(g.play_this_big, [full] * 8, 8, 1)
check("R11: 5^6 = 15,625 goes on, 9^6 ends it", (paid, backs), ([0, 0, 9 ** 6 * 10], [9] * 6))
paid, log, backs = feature(g.play_this_big, [full] * 8, 8, 1, before=(25000 - 15625) * 10)
check("R11: what the round has won already counts", (paid, backs), ([0, 5 ** 6 * 10], [5] * 6))

# R9: reels stay open over the spins
paid, log, opened = feature(g.play_hold_still, [put(DEAD, r0c5="B2"), DEAD, put(DEAD, r0c4="B3")], 3, [True] + [False] * 5)
check("HOLD STILL", (paid, opened), ([2, 0, 30], [True, False, False, False, True, True]))
paid, log, opened = feature(g.play_hold_still, [["B10 B10 B10 B10 B10 B10"] + DEAD[1:]] * 3, 3, [False] * 6)
check("the cap ends the feature", paid, [10 ** 7])

print("test_rules.py: all readings hold")
