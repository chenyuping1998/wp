"""dist/earlybid-playtest/stub-data.js from the published books: weighted pools + a named scenario catalogue.

    python design/check_books.py --rows <rows dir>        # first: the facts per book come from the verifier's replay
    python design/build_stub.py <rows dir> [out.js]

    window.__STUB_DATA__      = {MODE: {cost, pool: [id...], books: {id: book}}}   (MODE = upper-case mode key)
    window.__STUB_CATALOGUE__ = {MODE: {scenario: id}}

`pool` is drawn with the lookup table's weights. Ids change with every generation: use scenario names, not ids.
Deterministic: same books in, same file out. This file is never shipped.
"""

import csv
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_books import MODES, lines_of  # noqa: E402

PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
OUT = "/Users/stone/stake-engine/dist/earlybid-playtest/stub-data.js"
POOL = {"base": 2500, "warm": 400, "packed": 400}
X = 100  # one bet

# name -> (test on the verifier's facts, how to choose among the matches, what it shows)
SPIN = {
    "dead": (lambda r: (r["pay"] == 0) & (r["up"] == 0) & (r["scatters"] == 0), "short", "沒中獎、沒舉牌、沒 SCATTER"),
    "paddleNoWin": (lambda r: (r["pay"] == 0) & (r["up"] == 1), "short", "舉了一塊牌但沒中獎"),
    "twoPaddlesNoWin": (lambda r: (r["pay"] == 0) & (r["up"] == 2), "short", "舉了兩塊牌但沒中獎"),
    "win": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["up"] == 0) & (r["pushes"] == 1), "short", "一般線獎，推一次，沒有牌"),
    "longPush": (lambda r: (r["feature"] == 0) & (r["pushes"] >= 6), "short", "連推 6 次以上"),
    "digit1": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["len"] == 1) & (r["value"] >= 2) & (r["asleep"] == 0), "short", "只接一位，而且不是 1"),
    "digit1x1": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["len"] == 1) & (r["value"] == 1) & (r["asleep"] == 0), "short", "只接一位，而且是 1（×1）"),
    "digit2": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["len"] == 2) & (r["asleep"] == 0), "short", "接成兩位，天鵝自己有牌"),
    "digit3": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["len"] == 3), "short", "接成三位"),
    "digit4": (lambda r: (r["feature"] == 0) & (r["win"] > 0) & (r["len"] >= 4), "short", "接成四位以上（極少，可能沒有）"),
    "swanAsleep": (lambda r: (r["feature"] == 0) & (r["asleep"] == 1) & (r["woke"] == 0), "short", "天鵝拍：睡回去，倍數沒有"),
    "swanWakes": (lambda r: (r["feature"] == 0) & (r["woke"] == 1) & (r["len"] == 2), "short", "天鵝拍：醒來，接成兩位"),
    "swanWakesTriple": (lambda r: (r["feature"] == 0) & (r["woke"] == 1) & (r["len"] >= 3), "short", "天鵝拍：醒來，接成三位"),
    "raisePlus1": (lambda r: (r["feature"] == 0) & (r["raise1"] >= 1) & (r["win"] > 0) & (r["len"] >= 1), "short", "已開的牌再 +1"),
    "voidGap": (lambda r: (r["feature"] == 0) & (r["gap"] == 1) & (r["asleep"] == 0) & (r["len"] >= 1), "short", "中間斷開：有倍數，但後面有一塊牌不算"),
    "scatterTease": (lambda r: (r["feature"] == 0) & (r["scatters"] == 2) & (r["tease"] == 1) & (r["pay"] == 0), "short", "兩個 SCATTER，後面的輪子慢下來，沒中"),
    "big20": (lambda r: (r["feature"] == 0) & (r["pay"] >= 20 * X) & (r["pay"] < 30 * X), "short", "主遊戲 20–30 倍"),
    "big50": (lambda r: (r["feature"] == 0) & (r["pay"] >= 50 * X) & (r["pay"] < 75 * X), "short", "主遊戲 50–75 倍"),
    "big100": (lambda r: (r["feature"] == 0) & (r["pay"] >= 100 * X) & (r["pay"] < 160 * X), "short", "主遊戲 100–160 倍"),
    "big250": (lambda r: (r["feature"] == 0) & (r["pay"] >= 250 * X), "short", "主遊戲 250 倍以上"),
    "fgA": (lambda r: (r["feature"] == 1) & (r["capped"] == 0) & (r["win"] == 0), "median", "3 SCATTER → RISING RESERVE，中位數大小"),
    "fgAAfterWin": (lambda r: (r["feature"] == 1) & (r["capped"] == 0) & (r["pushes"] >= 2), "short", "觸發的那一手自己也中獎：SCATTER 已被推走"),
    "fgARetrigger": (lambda r: (r["feature"] == 1) & (r["retrig"] >= 1) & (r["capped"] == 0), "short", "局中 SCATTER 加局"),
    "reserveUp": (lambda r: (r["feature"] == 1) & (r["reserveEnd"] >= 3) & (r["capped"] == 0), "median", "RISING RESERVE 淘汰兩個以上數字"),
    "fgB": (lambda r: (r["feature"] == 2) & (r["capped"] == 0) & (r["win"] == 0), "median", "4 SCATTER → WHITE GLOVE SALE，中位數大小"),
}
RESERVE = {
    "fgA": (lambda r: r["capped"] == 0, "median", "中位數大小"),
    "fgALow": (lambda r: (r["pay"] < 20 * X), "median", "很低的一場"),
    "fgARetrigger": (lambda r: (r["retrig"] >= 1) & (r["capped"] == 0), "median", "局中加局"),
    "fgARetriggerTwice": (lambda r: (r["retrig"] >= 2) & (r["capped"] == 0), "short", "加局兩次以上"),
    "reserveUp": (lambda r: (r["reserveEnd"] >= 4) & (r["capped"] == 0), "median", "淘汰好幾個數字"),
    "reserveTop": (lambda r: (r["reserveEnd"] >= 7) & (r["capped"] == 0), "short", "淘汰到 7 以上（grandreserve 才常見）"),
    "swanWakes": (lambda r: (r["fasleep"] >= 2) & (r["capped"] == 0), "median", "免費遊戲的天鵝拍（一定醒）"),
    "digit3": (lambda r: (r["f3"] >= 1) & (r["capped"] == 0), "median", "局中接成三位"),
    "digit4": (lambda r: (r["f4"] >= 1) & (r["capped"] == 0), "short", "局中接成四位以上"),
}
GLOVE = {
    "glove20": (lambda r: (r["capped"] == 0) & (r["wins"] == 20), "median", "剛好第 20 條中獎線收場"),
    "gloveOver20": (lambda r: (r["capped"] == 0) & (r["wins"] >= 23), "short", "最後一步一次中好幾條，超過 20"),
    "gloveGoing": (lambda r: (r["late"] == 1) & (r["capped"] == 0) & (r["lateBid"] == 0), "median", "停在 18／19 條再推，沒有新牌"),
    "gloveLateBid": (lambda r: (r["lateBid"] == 1) & (r["capped"] == 0), "median", "18／19 條時又來一塊牌"),
    "gloveNoBid": (lambda r: (r["bids"] == 0) & (r["wins"] >= 20), "median", "整場沒有新牌，只用開場兩塊"),
    "digit3": (lambda r: (r["flen"] == 3) & (r["capped"] == 0), "median", "接成三位"),
    "digit4": (lambda r: (r["flen"] >= 4) & (r["capped"] == 0), "short", "接成四位"),
    "stepCap": (lambda r: r["stepCap"] == 1, "short", "推滿 60 次還沒 20 條（約 1/3,800）"),
}
ANY = {"maxWin": (lambda r: r["capped"] == 1, "short", "25,000 倍封頂")}
SCENARIOS = {
    **{m: {**SPIN, **ANY} for m in ("base", "warm", "packed")},
    **{m: {**RESERVE, **ANY} for m in ("reserve", "grandreserve")},
    **{m: {**GLOVE, **ANY} for m in ("glove", "grandglove")},
}


def choose(rows, test, how):
    """One id among the matches: fewest events, or the payout closest to the matches' median."""
    ids = np.flatnonzero(test(rows))
    if not len(ids):
        return None
    if how == "short":
        return int(ids[np.lexsort((ids, rows["events"][ids]))[0]])
    pay = rows["pay"][ids]
    return int(ids[np.lexsort((rows["events"][ids], np.abs(pay - np.median(pay))))[0]])


def main():
    rows_dir, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else OUT
    cost = {m["name"]: m["cost"] for m in json.load(open(os.path.join(PUBLISH, "index.json")))["modes"]}
    rng, data, catalogue = random.Random(20261223), {}, {}
    for mode in MODES:
        rows = np.load(os.path.join(rows_dir, f"{mode}.npy"))
        weights = [int(r[1]) for r in csv.reader(open(os.path.join(PUBLISH, f"lookUpTable_{mode}_0.csv")))]
        assert len(weights) == len(rows), f"{mode}: rows are from another generation, rerun check_books.py --rows"
        pool = rng.choices(range(len(weights)), weights=weights, k=POOL.get(mode, 120))
        names = {n: choose(rows, test, how) for n, (test, how, _) in SCENARIOS[mode].items()}
        catalogue[mode.upper()] = {n: i for n, i in names.items() if i is not None}
        keep, books = set(pool) | set(catalogue[mode.upper()].values()), {}
        for i, line in enumerate(lines_of(os.path.join(PUBLISH, f"books_{mode}.jsonl.zst"))):
            if i in keep:
                books[str(i)] = json.loads(line)
        data[mode.upper()] = {"cost": cost[mode], "pool": pool, "books": books}
        missing = [n for n, i in names.items() if i is None]
        print(f"  {mode:<13} pool {len(pool):>5}  books {len(books):>5}  scenarios {len(catalogue[mode.upper()])}"
              + (f"  none for: {', '.join(missing)}" if missing else ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
        handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
    with open(os.path.join(os.path.dirname(out), "scenarios.json"), "w", encoding="utf-8") as handle:
        json.dump({m: {n: {"id": catalogue[m.upper()].get(n), "shows": s[2]} for n, s in SCENARIOS[m].items()}
                   for m in MODES}, handle, ensure_ascii=False, indent=1)
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB) and scenarios.json")


if __name__ == "__main__":
    main()
