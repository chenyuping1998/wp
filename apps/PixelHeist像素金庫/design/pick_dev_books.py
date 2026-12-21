"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real Pixel Heist books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/PixelHeist像素金庫/library/publish_files. One key per presentation path (each shape,
x1 heroes, two heroes, level-ups, a full squad of sticky heroes, retriggers, win tiers, wincap); each key
gets up to N matching books. Rewritten 2026-12-06 for the hero events (was Loot Knight's car / duel keys);
keep src/dev/mockRgs.ts ORDER in step.
"""
import json
import sys
from pathlib import Path

import zstandard as zstd

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[2]
OUT = APP / "src/dev/devBooks.json"


def bundle_dir():
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve()
    games = ROOT / "math-sdk/games"
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("PixelHeist")]
    assert len(hits) == 1, hits
    return hits[0] / "library/publish_files"


def books(bundle, mode):
    with open(bundle / f"books_{mode}.jsonl.zst", "rb") as f:
        text = zstd.ZstdDecompressor().stream_reader(f).read().decode("utf-8")
    for line in text.splitlines():
        if line.strip():
            yield json.loads(line)


def ev(b, t):
    return [e for e in b["events"] if e["type"] == t]


def first_spin(b):
    """events up to the first setTotalWin (the base spin)"""
    out = []
    for e in b["events"]:
        out.append(e)
        if e["type"] == "setTotalWin":
            break
    return out


def respins(b):
    return ev(b, "respin")


def landed(b, name):
    return sum(1 for r in respins(b) for l in r["landed"] if l["name"] == name)


def grand(b):
    e = ev(b, "holdSpinEnd")
    return bool(e and e[0]["grand"])


def trig(b):
    t = ev(b, "holdSpinTrigger")
    return t[0]["bonusType"] if t else None


def vaults(b):
    reveal = b["events"][0]
    return sum(c["name"] == "V" for col in reveal["board"] for c in col[1:5])


P = lambda b: b["payoutMultiplier"]
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not trig(b)),
        "baseVaults5": (2, lambda b: not trig(b) and vaults(b) == 5),
        "midWin": (2, lambda b: not trig(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: not trig(b) and 2500 <= P(b) < 5000),
        "naturalHs": (1, lambda b: trig(b) == "HS" and b["criteria"] == "freegame"),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "heat": {"heat": (2, lambda b: P(b) > 0 and not trig(b))},
    "inside": {"inside": (1, lambda b: trig(b) == "HS")},
    "bonus": {
        "bonus": (1, lambda b: landed(b, "D") >= 1 and landed(b, "K") == 0),
        "bonusKey": (2, lambda b: landed(b, "K") >= 1),
        "bonusTwoKeys": (1, lambda b: landed(b, "K") >= 2),
        "bonusGrand": (1, grand),
    },
    "super_bonus": {"superBonus": (2, lambda b: landed(b, "K") >= 1)},
    "mega_bonus": {"megaBonus": (2, lambda b: landed(b, "D") >= 2)},
}
ORDER = ["baseNoWin", "baseWin", "baseVaults5", "midWin", "bigWin", "heat", "inside", "bonus", "bonusKey",
         "bonusTwoKeys", "bonusGrand", "superBonus", "megaBonus", "naturalHs", "wincap"]


def main():
    bundle = bundle_dir()
    picked = {k: [] for k in ORDER}
    for mode, shapes in SHAPES.items():
        for b in books(bundle, mode):
            for key, (n, test) in shapes.items():
                if len(picked[key]) < n:
                    try:
                        ok = test(b)
                    except (IndexError, KeyError):
                        ok = False
                    if ok:
                        picked[key].append({"id": b["id"], "payoutMultiplier": P(b), "state": b["events"]})
            if all(len(picked[k]) >= n for k, (n, _) in shapes.items()):
                break
    missing = [k for k in ORDER if not picked[k]]
    OUT.write_text(json.dumps(picked, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB) from {bundle}")
    print("  " + " ".join(f"{k}:{len(v)}" for k, v in picked.items()))
    if missing:
        raise SystemExit(f"no book for: {missing}")


if __name__ == "__main__":
    main()
