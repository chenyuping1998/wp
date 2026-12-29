"""dist/lake-playtest/stub-data.js from the published books: weighted pools + a named scenario catalogue.

    python design/check_books.py --rows <rows dir>        # first: the facts per book come from the verifier's replay
    python design/build_stub.py <rows dir> [out.js]

    window.__STUB_DATA__      = {MODE: {cost, pool: [id...], books: {id: book}}}   (MODE = upper-case mode key)
    window.__STUB_CATALOGUE__ = {MODE: {scenario: id}}

The ids are the books' own (`id` in the book, first column of the lookup table). `pool` is drawn with the lookup table's
weights. Ids change with every generation: use scenario names, not ids. The names are those of the client's own picks
(src/dev/devBooks.json, design/pick_dev_books.py), so a plan that names a scenario works on both.
Deterministic: same books in, same file out. A scenario no book shows is listed, not an error. Never shipped.
"""

import csv
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_books import BOUGHT, CAP, MODES, REELS, lines_of  # noqa: E402

PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "dist", "lake-playtest", "stub-data.js"))
POOL = {"base": 2500, "tipoff": 400, "twologs": 400}
#: a scenario that needs more than the facts looks into this many of its best candidates
LOOK = 4000


# --- what the facts say -------------------------------------------------------------------------------------------
def quiet(r):
    """A paid spin without a feature."""
    return r["feature"] == 0


def calm(r):
    """... without ways, jam or a tease."""
    return quiet(r) & (r["steps"] == 0) & (r["jars"] == 0) & (r["scatters"] < 2)


def between(low, high):
    return lambda r: quiet(r) & (r["pay"] >= low * 100) & (r["pay"] < high * 100)


def below_cap(r):
    return r["pay"] < CAP


# --- what only the book says --------------------------------------------------------------------------------------
def of(book, kind):
    return [e for e in book["events"] if e["type"] == kind]


def up(lake):
    return sum(n > 0 for n in lake)


def many_wins(book):
    return any(len(e["wins"]) >= 3 for e in of(book, "winInfo"))


def bread_falls(book):
    return any(up(e["lake"]) > up(book["events"][0]["lake"]) for e in of(book, "tumbleBoard"))


def stir_wins(book):
    kinds = [e["type"] for e in book["events"]]
    return "winInfo" in kinds[kinds.index("lakeStir"):]


def jam_twice(book):
    cells = [(h["reel"], h["row"]) for e in of(book, "jamBurst") for j in e["jars"] for h in j["hits"]]
    return len(cells) > len(set(cells))


def tease(book):
    return max(book["events"][0]["anticipation"]) >= 2


def quiet_paying(book):
    """HOLD STILL: a segment is paid with a reel in it that has no bread, and in some spin a segment is not paid."""
    kinds = [e["type"] for e in book["events"]]
    pays = [s for e in book["events"][kinds.index("freeSpinTrigger"):] if e["type"] == "lakePay" for s in e["segments"]]
    return any(1 in s["values"] and s["amount"] > 0 for s in pays) and any(s["amount"] == 0 for s in pays)


def last_reel(came):
    """The first five reels are open as the sixth comes down, and it was not open before: `came` = it brings bread."""
    def test(book):
        lake = [0] * REELS
        for e in book["events"]:
            if e["type"] == "reveal" and up(e["lake"][:-1]) == REELS - 1 and not lake[-1] and (e["lake"][-1] > 0) == came:
                return True
            lake = e.get("lake", lake)
        return False
    return test


# name -> (test on the verifier's facts, how to choose among the matches, what it shows, test on the book or None)
SPIN = {
    "dead": (lambda r: calm(r) & (r["pay"] == 0) & (r["breads"] == 0), "short", "沒中獎"),
    "smallWin": (lambda r: quiet(r) & (r["steps"] == 1) & (r["breads"] == 0) & (r["pay"] >= 40), "short", "一般得分，消一次，沒有零件"),
    "longTumble": (lambda r: quiet(r) & (r["steps"] >= 4), "short", "連消 4 次以上"),
    "manyWins": (lambda r: quiet(r) & (r["steps"] >= 1), "short", "同一次有三種以上圖騰得分", many_wins),
    "log": (lambda r: quiet(r) & (r["steps"] == 0) & (r["segs"] == 1) & (r["logs"] == 1), "short", "單獨一輪開著：付數字的十分之一"),
    "twoLogsApart": (lambda r: quiet(r) & (r["segs"] == 2) & (r["logs"] == 2), "short", "兩個單獨的輪，各付各的"),
    "twoLogsJoined": (lambda r: quiet(r) & (r["segs"] == 1) & (r["run"] == 2) & (r["stirred"] == 0), "short", "一落下就相鄰兩輪，相乘"),
    "logAndCreature": (lambda r: quiet(r) & (r["logs"] >= 1) & (r["run"] >= 2), "short", "同一手有單獨的、也有相乘的"),
    "breadFalls": (lambda r: quiet(r) & (r["steps"] >= 1) & (r["breads"] >= 1), "short", "連消補圖才開的輪", bread_falls),
    "stirMiss": (lambda r: quiet(r) & (r["gaps"] == 1) & (r["filled"] == 0), "short", "缺口重補一次，沒補上"),
    "stirHit": (lambda r: quiet(r) & (r["gaps"] == 1) & (r["filled"] == 1), "short", "缺口重補一次，補上"),
    "stirTwo": (lambda r: quiet(r) & (r["gaps"] == 2), "short", "兩個缺口一起重補"),
    "stirTwoHalf": (lambda r: quiet(r) & (r["gaps"] == 2) & (r["filled"] == 1), "short", "兩個缺口只補上一個"),
    "stirWins": (lambda r: quiet(r) & (r["stirred"] == 1) & (r["steps"] >= 1), "short", "重補之後又有一般得分", stir_wins),
    "jam": (lambda r: quiet(r) & (r["jarsHit"] >= 1), "short", "3×3 加值，有碰到"),
    "jamEmpty": (lambda r: quiet(r) & (r["jars"] >= 1) & (r["jarsHit"] == 0), "short", "3×3 加值，沒碰到"),
    "jamTwice": (lambda r: quiet(r) & (r["jarsHit"] >= 2), "short", "同一片被加兩次", jam_twice),
    "whole": (lambda r: quiet(r) & (r["run"] == 6), "short", "六輪全開"),
    "lastReelHit": (lambda r: quiet(r) & (r["run"] == 6), "short", "前五輪都開著，第 6 輪也落下來", last_reel(True)),
    "lastReelMiss": (lambda r: quiet(r) & (r["run"] >= 5), "short", "前五輪都開著，第 6 輪沒有", last_reel(False)),
    "teaseMiss": (lambda r: quiet(r) & (r["scatters"] == 2), "short", "2 個 SCATTER，等兩輪以上，沒觸發", tease),
    "big25": (between(25, 50), "short", "25–50 倍（winLevel 2）"),
    "super50": (between(50, 100), "short", "50–100 倍（winLevel 3）"),
    "mega100": (between(100, 200), "short", "100–200 倍（winLevel 4）"),
    "epic200": (between(200, CAP / 100), "short", "200 倍以上（winLevel 5）"),
    "maxWin": (lambda r: quiet(r) & (r["pay"] == CAP), "short", "25,000 倍封頂，一手就到"),
    "trigHold": (lambda r: (r["feature"] == 1) & below_cap(r), "median", "3 個 SCATTER → 第一種免費遊戲，中位數大小", quiet_paying),
    "trigBig": (lambda r: (r["feature"] == 2) & below_cap(r), "median", "4 個 SCATTER → 第二種免費遊戲，中位數大小"),
    "trigHoldWon": (lambda r: (r["feature"] == 1) & (r["base"] > 0) & below_cap(r), "median", "觸發那一手自己也有贏分"),
}
FEATURE = {
    "feature": (lambda r: below_cap(r), "median", "中位數大小的一場"),
    "best": (lambda r: (r["pay"] >= 100000) & below_cap(r), "short", "1,000 倍以上，沒到頂"),
    "maxWin": (lambda r: r["pay"] == CAP, "short", "25,000 倍封頂"),
}
HOLD = {
    "stirs": (lambda r: (r["ffilled"] >= 1) & below_cap(r), "median", "場內缺口補上過"),
    "lastReelHit": (lambda r: (r["fopen"] == 6) & below_cap(r), "short", "場內前五輪都開著，第 6 輪也落下來", last_reel(True)),
    "lastReelMiss": (lambda r: (r["fopen"] >= 5) & below_cap(r), "short", "場內前五輪都開著，第 6 輪沒有", last_reel(False)),
}
ONE_SPIN = {
    "feature": (lambda r: r["pay"] < 10000, "short", "一手，不到 100 倍"),
    "wins": (lambda r: (r["steps"] >= 1) & below_cap(r), "short", "一手，另外有一般得分"),
    "jam": (lambda r: (r["jars"] >= 1) & below_cap(r), "short", "一手，有 3×3 加值"),
    "best": (lambda r: (r["pay"] >= 100000) & below_cap(r), "short", "一手 1,000 倍以上"),
    "maxWin": (lambda r: r["pay"] == CAP, "short", "25,000 倍封頂"),
}


def early(mode):
    spins = BOUGHT[mode][1]
    return {"early": (lambda r: (r["pay"] == CAP) & (r["fspins"] < spins), "short", "還沒玩完就到頂")}


SCENARIOS = {
    **{m: SPIN for m in ("base", "tipoff", "twologs")},
    "holdstill": {**FEATURE, **HOLD, **early("holdstill")},
    **{m: {**FEATURE, **early(m)} for m in ("thisbig", "evenbigger")},
    "endtoend": ONE_SPIN,
}
assert set(SCENARIOS) == set(MODES), "a mode without scenarios"


def ranked(rows, test, how):
    """Row numbers, best first: fewest events, or the payout closest to the matches' median."""
    at = np.flatnonzero(test(rows))
    if how == "short" or not len(at):
        return at[np.lexsort((at, rows["events"][at]))]
    pay = rows["pay"][at]
    return at[np.lexsort((at, rows["events"][at], np.abs(pay - np.median(pay))))]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    rows_dir, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else OUT
    index = {m["name"]: m for m in json.load(open(os.path.join(PUBLISH, "index.json"), encoding="utf-8"))["modes"]}
    rng, data, catalogue = random.Random(20261226), {}, {}
    for mode in MODES:
        rows = np.load(os.path.join(rows_dir, f"{mode}.npy"))
        table = [[int(x) for x in row] for row in csv.reader(open(os.path.join(PUBLISH, index[mode]["weights"]), encoding="utf-8"))]
        # the payouts too: a library whose weights alone were solved again fits the old facts, another run of books does not
        if len(table) != len(rows) or any(pay != row for (_, _, pay), row in zip(table, rows["pay"].tolist())):
            raise SystemExit(f"{mode}: the facts are from another generation, run check_books.py --rows again")
        ids = [row[0] for row in table]
        pool = rng.choices(range(len(table)), weights=[row[1] for row in table], k=POOL.get(mode, 120))
        best = {name: ranked(rows, test, how)[:LOOK if more else 1].tolist() for name, (test, how, _, *more) in SCENARIOS[mode].items()}
        drawn, want = set(pool), {n for list_ in best.values() for n in list_}
        lines = {n: line for n, line in enumerate(lines_of(os.path.join(PUBLISH, index[mode]["events"]))) if n in drawn or n in want}
        picks = {}
        for name, (_, _, _, *more) in SCENARIOS[mode].items():
            row = next((n for n in best[name] if not more or more[0](json.loads(lines[n]))), None)
            if row is not None:
                picks[name] = row
        books = {str(ids[n]): json.loads(lines[n]) for n in sorted(drawn | set(picks.values()))}
        wrong = [key for key, book in books.items() if str(book["id"]) != key]
        assert not wrong, f"{mode}: the lookup table's ids are not the books' own: {wrong[:5]}"
        data[mode.upper()] = {"cost": index[mode]["cost"], "pool": [ids[n] for n in pool], "books": books}
        catalogue[mode.upper()] = {name: ids[n] for name, n in picks.items()}
        missing = [name for name in SCENARIOS[mode] if name not in picks]
        print(f"  {mode:<11} pool {len(pool):>5}  books {len(books):>5}  scenarios {len(picks)}" + (f"  none for: {', '.join(missing)}" if missing else ""), flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out + ".tmp", "w", encoding="utf-8") as handle:
        handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
        handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
    os.replace(out + ".tmp", out)  # the client may be reading it
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "scenarios.json"), "w", encoding="utf-8") as handle:
        json.dump({m: {n: {"id": catalogue[m.upper()].get(n), "shows": s[2]} for n, s in SCENARIOS[m].items()} for m in MODES}, handle, ensure_ascii=False, indent=1)
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB) and scenarios.json")


if __name__ == "__main__":
    main()
