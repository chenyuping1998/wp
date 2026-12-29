"""dist/snails-playtest/stub-data.js from the published books: weighted pools + a named scenario catalogue.

    python design/check_books.py --rows <rows dir>        # first: the facts per book come from the verifier's replay
    python design/build_stub.py <rows dir> [out.js]

    window.__STUB_DATA__      = {MODE: {cost, pool: [id...], books: {id: book}}}   (MODE = upper-case mode key)
    window.__STUB_CATALOGUE__ = {MODE: {scenario: id}}

`pool` is drawn with the lookup table's weights. Ids change with every generation: use scenario names, not ids.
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
from check_books import MODES, lines_of  # noqa: E402

PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
OUT = "/Users/stone/stake-engine/dist/snails-playtest/stub-data.js"
POOL = {"base": 2500, "salted": 400, "wounded": 400}
X = 100  # one bet


def quiet(r):
    """A paid spin without a feature."""
    return r["feature"] == 0


def only(slot):
    return lambda r: quiet(r) & (r["kills"] == 1) & (r[f"k{slot}"] == 1) & (r["strikes"] == 0)


def one_reward(name):
    return lambda r: quiet(r) & (r["kills"] == 1) & (r[name] == 1) & (r["strikes"] == 0)


def stage(n):
    return lambda r: quiet(r) & (np.maximum(r["lion"], r["owl"]) == n)


def between(low, high):
    return lambda r: quiet(r) & (r["base"] >= low * X) & (r["base"] < high * X)


# name -> (test on the verifier's facts, how to choose among the matches, what it shows)
SPIN = {
    "dead": (lambda r: r["pay"] == 0, "short", "沒中獎"),
    "smallWin": (lambda r: quiet(r) & (r["tumbles"] == 1) & (r["kills"] == 0) & (r["clusters"] == 1), "short", "一組 5 連以上，消一次，沒打死怪物"),
    "multiCluster": (lambda r: quiet(r) & (r["clusters"] >= 2) & (r["kills"] == 0), "short", "同一次消除有兩組以上"),
    "longTumble": (lambda r: quiet(r) & (r["tumbles"] >= 5) & (r["kills"] <= 1), "short", "連消 5 次以上"),
    "kill_dragon": (only(0), "short", "只打死龍"),
    "kill_hare": (only(1), "short", "只打死兔"),
    "kill_cat": (only(2), "short", "只打死貓"),
    "wildReward": (one_reward("rWild"), "short", "獎勵：WILD 散放"),
    "bigWildReward": (one_reward("rBig"), "short", "獎勵：2×2 WILD"),
    "symbolsReward": (one_reward("rSym"), "short", "獎勵：幾格變成下一隻怪物的剋星"),
    "prizeReward": (one_reward("rPrize"), "short", "獎勵：直接給分"),
    "chain2": (lambda r: quiet(r) & (r["kills"] == 2) & (r["settles"] == 2), "short", "獎勵再打死一隻：連鎖 2"),
    "chain3": (lambda r: quiet(r) & (r["kills"] == 3) & (r["settles"] == 3), "short", "連鎖 3"),
    "chain4": (lambda r: quiet(r) & (r["kills"] >= 4) & (r["settles"] >= 4), "short", "連鎖 4 以上，沒有特色"),
    "chainClimb": (lambda r: (r["climb"] == 1) & (r["capped"] == 0), "short", "龍→兔→貓→蝸牛依序倒下，進特色"),
    "twoAtOnce": (lambda r: quiet(r) & (r["kills"] == 2) & (r["settles"] == 1), "short", "同一段盤面倒兩隻，獎勵依倒下順序排隊"),
    "strikeOut": (lambda r: quiet(r) & (r["strikes"] == 1) & (r["kills"] == 1), "short", "STRUCK OUT：剩 30 以下被劃掉"),
    "nearMiss": (lambda r: quiet(r) & (r["near"] == 1), "short", "怪物剩 20 以下，差一點"),
    **{f"boss{n}": (stage(n), "short", f"頭目獎第 {n} 段") for n in (1, 2, 3, 4)},
    "bothBosses": (lambda r: quiet(r) & (r["lion"] >= 1) & (r["owl"] >= 1), "short", "獅王和貓頭鷹后同一手都有獎"),
    "trigSeason": (lambda r: (r["feature"] == 1) & (r["capped"] == 0), "median", "蝸牛 → HEAD COUNT，中位數大小"),
    "trigGold": (lambda r: (r["feature"] == 2) & (r["capped"] == 0), "median", "蝸牛 → GILT TRIP，中位數大小"),
    "snailTwice": (lambda r: (r["k3"] >= 2) & (r["capped"] == 0), "short", "同一手打死兩次蝸牛：第二次給直接分"),
    "big25": (between(25, 50), "short", "付費那一手 25–50 倍（winLevel 2）"),
    "big50": (between(50, 100), "short", "付費那一手 50–100 倍（winLevel 3）"),
    "big100": (between(100, 200), "short", "付費那一手 100–200 倍（winLevel 4）"),
    "big200": (between(200, 1e9), "short", "付費那一手 200 倍以上（winLevel 5）"),
}
SEASON = {
    "seasonTypical": (lambda r: (r["capped"] == 0) & (r["fkills"] >= 2), "median", "中位數大小的 HEAD COUNT"),
    "seasonManyKills": (lambda r: (r["capped"] == 0) & (r["fkills"] >= 9), "short", "打死 9 隻以上"),
    "seasonAddSpins": (lambda r: (r["capped"] == 0) & (r["fadds"] > 0), "median", "貓或蝸牛給加局"),
    "seasonBoss4": (lambda r: (r["capped"] == 0) & (np.maximum(r["flion"], r["fowl"]) == 4), "median", "結尾頭目獎第 4 段（100 倍）"),
    "seasonBothBosses": (lambda r: (r["capped"] == 0) & (r["flion"] >= 1) & (r["fowl"] >= 1), "median", "結尾兩隻頭目都有獎"),
    "seasonStrikeOut": (lambda r: (r["capped"] == 0) & (r["fstrikes"] >= 2), "median", "羽毛筆劃掉兩隻以上"),
    "seasonNoKill": (lambda r: (r["capped"] == 0) & (r["fkills"] == 0), "median", "整場沒有打死怪物"),
}
GOLD = {
    "goldTypical": (lambda r: r["capped"] == 0, "median", "中位數大小的 GILT TRIP"),
    "goldHigh": (lambda r: (r["capped"] == 0) & (r["fwins"] >= 8), "median", "8 頁以上有中"),
    "goldDead": (lambda r: r["fwins"] <= 1, "median", "只有一頁有中，倍數幾乎沒動"),
}
ANY = {"maxWin": (lambda r: r["capped"] == 1, "short", "25,000 倍封頂")}
SCENARIOS = {
    **{m: {**SPIN, **ANY} for m in ("base", "salted", "wounded")},
    **{m: {**SEASON, **ANY} for m in ("headcount", "royalheadcount")},
    **{m: {**GOLD, **ANY} for m in ("gilt", "royalgilt")},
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
    rng, data, catalogue = random.Random(20261224), {}, {}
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
        print(f"  {mode:<15} pool {len(pool):>5}  books {len(books):>5}  scenarios {len(catalogue[mode.upper()])}"
              + (f"  none for: {', '.join(missing)}" if missing else ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".tmp", "w", encoding="utf-8") as handle:
        handle.write("window.__STUB_DATA__=" + json.dumps(data, separators=(",", ":")) + "\n")
        handle.write("window.__STUB_CATALOGUE__=" + json.dumps(catalogue) + "\n")
    os.replace(out + ".tmp", out)  # the client may be reading it
    with open(os.path.join(os.path.dirname(out), "scenarios.json"), "w", encoding="utf-8") as handle:
        json.dump({m: {n: {"id": catalogue[m.upper()].get(n), "shows": s[2]} for n, s in SCENARIOS[m].items()}
                   for m in MODES}, handle, ensure_ascii=False, indent=1)
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB) and scenarios.json")


if __name__ == "__main__":
    main()
