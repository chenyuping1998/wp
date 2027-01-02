"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real Mecha Squad books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/MechaSquad機甲小隊/library/publish_files. One key per presentation path (no mech, a mech
without cores, one core, 3x3, multiplier steps, each mode, win tiers, wincap); each key gets up to N matching books.
Keep src/dev/mockRgs.ts ORDER in step.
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
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("MechaSquad")]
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


def moves(b, first=True):
    """mechMove events (of the base spin only when first)"""
    return [e for e in (first_spin(b) if first else b["events"]) if e["type"] == "mechMove"]


def steps(b, first=True):
    return [s for e in moves(b, first) for s in e["steps"]]


def size(b, first=True):
    return max([s["size"] for s in steps(b, first)] or [0])


def mult(b, first=True):
    return max([s["multiplier"] for s in steps(b, first)] or [0])


def trig(b):
    t = ev(b, "freeSpinTrigger")
    return t[0]["bonusType"] if t else None


def count(b, name):
    return sum(c["name"] == name for col in b["events"][0]["board"] for c in col[1:6])


P = lambda b: b["payoutMultiplier"]
quiet = lambda b: not trig(b)
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0 and not count(b, "MECH")),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not count(b, "MECH") and quiet(b)),
        "baseScatter2": (1, lambda b: quiet(b) and count(b, "S") == 2),
        "mechIdle": (1, lambda b: count(b, "MECH") and not moves(b) and P(b) > 0 and quiet(b)),
        "mechOne": (2, lambda b: len(steps(b)) == 1 and P(b) > 0 and quiet(b)),
        "mechBig": (2, lambda b: size(b) == 3 and P(b) > 0 and quiet(b)),
        "midWin": (1, lambda b: quiet(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: quiet(b) and 2500 <= P(b) < 5000),
        "superWin": (1, lambda b: quiet(b) and 5000 <= P(b) < 10000),
        "naturalFg": (1, lambda b: trig(b) == "FG" and b["criteria"] == "freegame"),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "scramble": {"scramble": (2, lambda b: P(b) > 0 and quiet(b))},
    "hangar": {"hangar": (2, lambda b: len(steps(b)) >= 2 and P(b) > 0 and quiet(b))},
    "bonus": {
        "bonus": (1, lambda b: size(b, False) == 3),
        "bonusMult": (1, lambda b: mult(b, False) >= 5),
    },
    "super_bonus": {"superBonus": (1, lambda b: mult(b, False) >= 3)},
    "mega_bonus": {"megaBonus": (1, lambda b: mult(b, False) >= 5)},
}
ORDER = ["baseNoWin", "baseWin", "baseScatter2", "mechIdle", "mechOne", "mechBig", "midWin", "bigWin",
         "superWin", "scramble", "hangar", "bonus", "bonusMult", "superBonus", "megaBonus", "naturalFg", "wincap"]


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
