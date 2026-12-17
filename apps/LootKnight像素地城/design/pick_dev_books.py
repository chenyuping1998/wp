"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real Loot Knight books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/LootKnight像素地城/library/publish_files. Keeps Hairpin Heat's
28 shape keys (baseCar3, superSlash2, wincap ...) so every presentation path and
every QA tool that names a key still works; each key gets up to N matching books.
(Rewritten 2026-12-04: the inherited script was Wild Alchemy's.)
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
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("LootKnight")]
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


def base_cars(b):
    return [e for e in first_spin(b) if e["type"] == "carReel"]


def base_duels(b):
    return [e for e in first_spin(b) if e["type"] == "duelReel"]


def trig(b):
    t = ev(b, "freeSpinTrigger")
    return t[0]["bonusType"] if t else None


def scat2(b):
    reveal = b["events"][0]
    return sum(any(c["name"] == "S" for c in col[1:6]) for col in reveal["board"]) == 2


P = lambda b: b["payoutMultiplier"]
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0 and not base_cars(b) and not base_duels(b)),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not base_cars(b) and not base_duels(b) and not trig(b)),
        "baseScatter2": (2, lambda b: not trig(b) and scat2(b)),
        "baseCar1": (2, lambda b: len(base_cars(b)) == 1 and len(base_cars(b)[0]["cells"]) == 1 and P(b) > 0),
        "baseCar3": (2, lambda b: len(base_cars(b)) == 1 and len(base_cars(b)[0]["cells"]) == 3 and P(b) > 0),
        "baseCar4": (2, lambda b: len(base_cars(b)) == 1 and len(base_cars(b)[0]["cells"]) == 4 and P(b) > 0),
        "baseCar5": (2, lambda b: len(base_cars(b)) == 1 and len(base_cars(b)[0]["cells"]) == 5 and P(b) > 0),
        "baseCarDry": (1, lambda b: len(base_cars(b)) == 1 and P(b) == 0),
        "baseCarBigMult": (1, lambda b: any(c["multiplier"] >= 50 for c in base_cars(b)) and P(b) > 0),
        "baseCarTwo": (2, lambda b: len(base_cars(b)) == 2 and P(b) > 0),
        "baseDuelShown": (3, lambda b: len(base_duels(b)) == 1 and base_duels(b)[0]["expanded"]),
        "baseDuelIdle": (2, lambda b: base_duels(b) and not any(d["expanded"] for d in base_duels(b))),
        "baseDuelTwo": (1, lambda b: len(base_duels(b)) == 2 and all(d["expanded"] for d in base_duels(b))),
        "midWin": (2, lambda b: not trig(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: not trig(b) and 2500 <= P(b) < 5000),
        "superWin": (1, lambda b: not trig(b) and 5000 <= P(b) < 10000),
        "megaWin": (1, lambda b: not trig(b) and P(b) >= 10000),
        "naturalFg": (1, lambda b: trig(b) == "FG" and b["criteria"] == "freegame" and ev(b, "carReel")),
        "naturalSfg": (1, lambda b: trig(b) == "SFG" and b["criteria"] == "freegame" and ev(b, "duelSpin")),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "buy_car": {"buyCar": (2, lambda b: P(b) > 0)},
    "buy_vs": {"buyDuel": (2, lambda b: any(d["expanded"] for d in base_duels(b)))},
    "bonus": {
        "bonus": (1, lambda b: not ev(b, "freeSpinRetrigger") and ev(b, "carReel") and ev(b, "duelReel")),
        "bonusRetrigger": (2, lambda b: len(ev(b, "freeSpinRetrigger")) >= 1),
    },
    "super_bonus": {
        "superNoSlash": (1, lambda b: not ev(b, "duelSpin")),
        "superSlash1": (2, lambda b: len(ev(b, "duelSpin")) == 1),
        "superSlash2": (1, lambda b: len(ev(b, "duelSpin")) == 2),
        "superSlash3": (1, lambda b: len(ev(b, "duelSpin")) >= 3),
    },
}
ORDER = ["baseNoWin", "baseWin", "baseScatter2", "baseCar1", "baseCar3", "baseCar4", "baseCar5", "baseCarDry",
         "baseCarBigMult", "baseCarTwo", "baseDuelShown", "baseDuelIdle", "baseDuelTwo", "midWin", "bigWin",
         "superWin", "megaWin", "buyCar", "buyDuel", "bonus", "bonusRetrigger", "superNoSlash", "superSlash1",
         "superSlash2", "superSlash3", "naturalFg", "naturalSfg", "wincap"]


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
