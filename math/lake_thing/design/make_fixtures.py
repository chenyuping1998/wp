"""One published book per situation for the client -> new-games/lake-thing/math-proto/fixtures/*.json + INDEX.md, and the three
worked examples at the end of EVENTS.md.

    python design/check_books.py --rows <rows dir>
    python design/make_fixtures.py <rows dir>

A fixture is the book exactly as published (id, payoutMultiplier, events, ...) plus `mode` and `scenario`. Ids change with
every generation: use the file names. Deterministic: same books in, same files out. A missing situation is an error.
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_books import CAP, MODES, lines_of  # noqa: E402

PUBLISH = os.path.join(HERE, "..", "library", "publish_files")
OUT = "/Users/stone/stake-engine/new-games/lake-thing/math-proto/fixtures"
EVENTS_MD = "/Users/stone/stake-engine/new-games/lake-thing/math-proto/EVENTS.md"


def quiet(r):
    """A paid spin without a feature, not capped."""
    return (r["feature"] == 0) & (r["capped"] == 0)


def pure(r):
    """Nothing but ways."""
    return quiet(r) & (r["breads"] == 0) & (r["jars"] == 0) & (r["scatters"] < 2)


def calm(r):
    """No ways, no jam, no tease."""
    return quiet(r) & (r["steps"] == 0) & (r["jars"] == 0) & (r["scatters"] < 2)


def between(low, high):
    return lambda r: quiet(r) & (r["base"] >= low * 100) & (r["base"] < high * 100)


def feature(n, *more):
    return lambda r: np.logical_and.reduce([(r["feature"] == n) & (r["capped"] == 0)] + [t(r) for t in more])


def cap(r):
    return r["pay"] == CAP


# file name -> (mode, test on the verifier's facts, how to choose among the matches, what it shows)
SCENES = {
    # --- the size of a win
    "dead": ("base", lambda r: pure(r) & (r["pay"] == 0), "short", "沒中獎、什麼都沒有"),
    "win-under-1x": ("base", lambda r: pure(r) & (r["pay"] > 0) & (r["pay"] < 100) & (r["steps"] == 1), "short", "一般得分，不到 1 倍，消一次"),
    "win-1-to-10x": ("base", lambda r: pure(r) & (r["pay"] >= 100) & (r["pay"] < 1000), "median", "一般得分，1–10 倍"),
    "win-over-10x": ("base", lambda r: pure(r) & (r["pay"] >= 1000) & (r["pay"] < 2500), "median", "只靠一般得分就 10 倍以上"),
    "chain-5": ("base", lambda r: quiet(r) & (r["steps"] >= 5) & (r["pay"] < 2500), "short", "連消 5 次以上"),
    "level-2": ("base", between(25, 50), "short", "25–50 倍（winLevel 2）"),
    "level-3": ("base", between(50, 100), "short", "50–100 倍（winLevel 3）"),
    "level-4": ("base", between(100, 200), "short", "100–200 倍（winLevel 4）"),
    "level-5": ("base", between(200, 25000), "median", "200 倍以上（winLevel 5）"),
    # --- the lake
    "one-log": ("base", lambda r: calm(r) & (r["logs"] == 1) & (r["segs"] == 1) & (r["stirred"] == 0) & (r["breads"] == 1), "short", "單根木頭：一片麵包，付數字的十分之一"),
    "two-logs-apart": ("base", lambda r: calm(r) & (r["logs"] == 2) & (r["segs"] == 2) & (r["stirred"] == 0), "short", "兩根木頭離得遠，湖沒動"),
    "two-together": ("base", lambda r: calm(r) & (r["run"] == 2) & (r["segs"] == 1) & (r["stirred"] == 0), "short", "一開盤就相鄰兩輪，相乘"),
    "same-reel-adds": ("base", lambda r: calm(r) & (r["logs"] == 1) & (r["segs"] == 1) & (r["breads"] == 2) & (r["stirred"] == 0), "short", "同一輪兩片麵包相加"),
    "stir-empty": ("base", lambda r: calm(r) & (r["gaps"] == 1) & (r["filled"] == 0) & (r["segs"] == 2), "short", "湖動了，沒補上：兩根木頭照漂"),
    "stir-filled": ("base", lambda r: calm(r) & (r["gaps"] == 1) & (r["filled"] == 1) & (r["segs"] == 1) & (r["run"] == 3), "short", "湖動了，補上：木頭不是木頭"),
    "stir-then-chain": ("base", lambda r: quiet(r) & (r["gaps"] == 1) & (r["filled"] == 0) & (r["steps"] >= 2) & (r["jars"] == 0), "stirchain", "湖動了以後新圖又得分，繼續連消"),
    "stir-two-gaps": ("base", lambda r: quiet(r) & (r["gaps"] == 2) & (r["filled"] == 1), "short", "兩個缺口一起動，只補上一個"),
    "stir-two-gaps-both": ("base", lambda r: quiet(r) & (r["gaps"] == 2) & (r["filled"] == 2), "short", "兩個缺口一起動，兩個都補上"),
    "stir-two-gaps-none": ("base", lambda r: quiet(r) & (r["gaps"] == 2) & (r["filled"] == 0), "short", "兩個缺口一起動，都沒補上"),
    "six-open": ("base", lambda r: quiet(r) & (r["run"] == 6), "median", "主遊戲六輪全開"),
    # --- jam
    "jam-hits": ("base", lambda r: quiet(r) & (r["jarsHit"] == 1) & (r["jarsEmpty"] == 0) & (r["steps"] == 0) & (r["scatters"] < 2), "short", "一罐果醬有噴到"),
    "jam-empty": ("base", lambda r: quiet(r) & (r["jarsHit"] == 0) & (r["jarsEmpty"] == 1) & (r["steps"] == 0) & (r["scatters"] < 2), "short", "一罐果醬是空的"),
    "jam-hits-and-empty": ("base", lambda r: quiet(r) & (r["jarsHit"] >= 1) & (r["jarsEmpty"] >= 1), "short", "同一手有噴到的、也有空的"),
    "jam-stacked": ("base", lambda r: quiet(r) & (r["jarsHit"] >= 2), "stacked", "兩罐以上噴到同一片，數字疊加"),
    "jam-four": ("base", lambda r: quiet(r) & (r["jars"] == 4), "short", "四罐（上限）"),
    # --- SCATTER
    "scatter-2": ("base", lambda r: quiet(r) & (r["scatters"] == 2) & (r["steps"] == 0) & (r["breads"] == 0) & (r["jars"] == 0), "tease", "2 個 SCATTER，有聽牌、沒觸發"),
    "scatter-3-hold": ("base", feature(1, lambda r: r["steps"] == 0), "median", "3 個 SCATTER → HOLD STILL 全場（中位大小）"),
    "scatter-4-big": ("base", feature(2, lambda r: r["steps"] == 0), "median", "4 個 SCATTER → THIS BIG 全場（中位大小）"),
    "scatter-falls": ("base", feature(1, lambda r: r["steps"] >= 2), "short", "觸發盤先連消，SCATTER 往下掉，再進免費遊戲"),
    "hold-six-open": ("base", feature(1, lambda r: r["fopen"] == 6), "median", "HOLD STILL 六輪全開"),
    "hold-stir-filled": ("base", feature(1, lambda r: r["ffilled"] >= 2), "short", "HOLD STILL 場內湖動了、補上兩次以上"),
    # --- the modes
    "tipoff-dead": ("tipoff", lambda r: r["pay"] == 0, "short", "A TIP-OFF 沒中獎"),
    "tipoff-hold": ("tipoff", feature(1), "median", "A TIP-OFF → HOLD STILL"),
    "tipoff-big": ("tipoff", feature(2), "median", "A TIP-OFF → THIS BIG"),
    "twologs-empty": ("twologs", lambda r: calm(r) & (r["filled"] == 0) & (r["gaps"] == 1), "short", "TWO LOGS 沒補上（最常見）"),
    "twologs-filled": ("twologs", lambda r: calm(r) & (r["filled"] == 1) & (r["gaps"] == 1), "short", "TWO LOGS 補上"),
    "twologs-hold": ("twologs", feature(1), "median", "TWO LOGS → HOLD STILL"),
    "twologs-big": ("twologs", feature(2), "median", "TWO LOGS → THIS BIG"),
    "holdstill-median": ("holdstill", feature(1), "median", "購買 HOLD STILL 全場（中位大小）"),
    "holdstill-low": ("holdstill", feature(1, lambda r: r["pay"] < 3500), "median", "購買 HOLD STILL，偏小"),
    "holdstill-high": ("holdstill", feature(1, lambda r: r["pay"] >= 50000), "median", "購買 HOLD STILL，500 倍以上"),
    "thisbig-median": ("thisbig", feature(2), "median", "購買 THIS BIG 全場（中位大小）"),
    "thisbig-high": ("thisbig", feature(2, lambda r: r["pay"] >= 150000), "median", "購買 THIS BIG，1,500 倍以上"),
    "endtoend-lowest": ("endtoend", lambda r: (r["pay"] == 6400) & (r["jars"] == 0), "short", "END TO END 最低：六輪都是 2，64 倍"),
    "endtoend-median": ("endtoend", lambda r: (r["capped"] == 0) & (r["steps"] == 0), "median", "END TO END 一手（中位大小）"),
    "endtoend-jam": ("endtoend", lambda r: (r["capped"] == 0) & (r["jarsHit"] >= 2), "median", "END TO END，果醬噴到兩罐以上"),
    "evenbigger-median": ("evenbigger", feature(2), "median", "購買 EVEN BIGGER 全場（中位大小）"),
    # --- 25,000x
    "cap-base-spin": ("base", lambda r: cap(r) & (r["feature"] == 0), "short", "封頂：主遊戲一手就到"),
    "cap-base-hold": ("base", lambda r: cap(r) & (r["feature"] == 1), "short", "封頂：從 HOLD STILL"),
    "cap-base-big": ("base", lambda r: cap(r) & (r["feature"] == 2), "short", "封頂：從 THIS BIG"),
    "cap-tipoff": ("tipoff", cap, "short", "封頂：A TIP-OFF"),
    "cap-twologs": ("twologs", cap, "short", "封頂：TWO LOGS"),
    "cap-holdstill": ("holdstill", cap, "short", "封頂：購買 HOLD STILL"),
    "cap-thisbig": ("thisbig", lambda r: cap(r) & (r["fspins"] < 8), "short", "封頂：購買 THIS BIG，沒玩完 8 局就到頂"),
    "cap-endtoend": ("endtoend", cap, "short", "封頂：END TO END"),
    "cap-evenbigger": ("evenbigger", cap, "short", "封頂：EVEN BIGGER"),
}


def candidates(r, test, how):
    """Row numbers, best first."""
    i = np.flatnonzero(test(r))
    if how == "median" and len(i):
        middle = np.sort(r["pay"][i])[len(i) // 2]
        return i[np.lexsort((i, r["events"][i], np.abs(r["pay"][i] - middle)))]
    return i[np.lexsort((i, r["events"][i]))]


def stirchain(book):
    kinds = [e["type"] for e in book["events"]]
    return "lakeStir" in kinds and "winInfo" in kinds[kinds.index("lakeStir"):]


def stacked(book):
    jars = next(e for e in book["events"] if e["type"] == "jamBurst")["jars"]
    cells = [(h["reel"], h["row"]) for j in jars for h in j["hits"]]
    return len(cells) > len(set(cells))


def tease(book):
    return sum(n > 0 for n in book["events"][0]["anticipation"]) >= 2


EXTRA = {"stirchain": stirchain, "stacked": stacked, "tease": tease}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def example(events):
    return "```json\n[\n" + ",\n".join(" " + compact(e) for e in events) + "\n]\n```\n"


def main(rows_dir):
    os.makedirs(OUT, exist_ok=True)
    for name in os.listdir(OUT):
        if name.endswith(".json") or name == "INDEX.md":
            os.remove(os.path.join(OUT, name))
    picks, missing = {}, []
    for mode in MODES:
        r = np.load(os.path.join(rows_dir, f"{mode}.npy"))
        want = {}  # row -> scenes that would take it
        lists = {}
        for scene, (m, test, how, _) in SCENES.items():
            if m == mode:
                lists[scene] = candidates(r, test, how)[:400 if how in EXTRA else 1].tolist()
                for row in lists[scene]:
                    want.setdefault(row, []).append(scene)
        books = {n: json.loads(line) for n, line in enumerate(lines_of(os.path.join(PUBLISH, f"books_{mode}.jsonl.zst"))) if n in want}
        for scene, rows in lists.items():
            check = EXTRA.get(SCENES[scene][2], lambda _: True)
            row = next((n for n in rows if check(books[n])), None)
            if row is None:
                missing.append(scene)
            else:
                picks[scene] = {**books[row], "mode": mode, "scenario": scene}
    table = []
    for scene, (mode, _, _, note) in SCENES.items():
        if scene not in picks:
            continue
        b = picks[scene]
        with open(os.path.join(OUT, scene + ".json"), "w", encoding="utf-8") as handle:
            head = {k: v for k, v in b.items() if k != "events"}
            handle.write(compact(head)[:-1] + ',"events":[\n' + ",\n".join(compact(e) for e in b["events"]) + "\n]}\n")
        table.append(f"| [{scene}.json]({scene}.json) | `{mode}` | {b['id']} | {b['payoutMultiplier'] / 100:,.1f}× | {len(b['events'])} | {note} |")
    with open(os.path.join(OUT, "INDEX.md"), "w", encoding="utf-8") as handle:
        handle.write("# 測試局索引\n\n由 `math-sdk/games/lake_thing/design/make_fixtures.py` 從發布牌本挑出，內容＝牌本原樣，另加 `mode`、`scenario` 兩個欄位。\n"
                     "**牌本重產之後 id 會變，請用檔名，不要記 id。** 事件格式見 `../EVENTS.md`。\n\n"
                     "| 檔案 | 模式 | book id | 贏分 | 事件數 | 內容 |\n|---|---|---|---|---|---|\n" + "\n".join(table) + "\n")
    # --- the examples of EVENTS.md
    big = picks["scatter-4-big"]["events"]
    last = max(i for i, e in enumerate(big) if e["type"] == "updateFreeSpin")
    text = open(EVENTS_MD, encoding="utf-8").read()
    head = text.split("## 5. 範例")[0]
    with open(EVENTS_MD, "w", encoding="utf-8") as handle:
        handle.write(head + "## 5. 範例\n每種情況一局完整牌本在 `fixtures/`（索引 `fixtures/INDEX.md`）。下面三組是從發布牌本原樣抄來的，每行一個事件。\n\n"
                     f"### 5.1 單根木頭（`fixtures/one-log.json`，`base`，整本）\n{example(picks['one-log']['events'])}\n"
                     f"### 5.2 湖動了、補上（`fixtures/stir-filled.json`，`base`，整本）\n{example(picks['stir-filled']['events'])}\n"
                     f"### 5.3 FG B 結束（`fixtures/scatter-4-big.json`，`base`，最後一局到 `finalWin`；前面的局見檔案）\n{example(big[last:])}")
    print(f"{len(picks)} fixtures written to {OUT}", "MISSING " + ", ".join(missing) if missing else "")
    return bool(missing)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
