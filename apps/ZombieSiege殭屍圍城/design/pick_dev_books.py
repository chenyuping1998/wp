"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real Zombie Siege books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/ZombieSiege殭屍圍城/library/publish_files. One key per presentation path (each shape,
shots that miss / hit one / hit many / two rows, rescue x2, lifts, a big dawn, SFG / MFG, win tiers, wincap);
each key gets up to N matching books. Rewritten 2026-12-18 for the survivor events (was Hero Squad's hero keys);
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
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("ZombieSiege")]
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


def shots(b, first=True):
    """survivorShot events (of the base spin only when first)"""
    return [e for e in (first_spin(b) if first else b["events"]) if e["type"] == "survivorShot"]


def hits(b, first=True):
    return sum(len(s["targets"]) for e in shots(b, first) for s in e["shots"])


def lifts(b):
    return sum(len(s["lifted"]) for e in shots(b, False) for s in e["shots"])


def max_sticky_mult(b):
    return max([w["multiplier"] for e in b["events"] for w in e.get("stickyWilds", [])] or [0])


def trig(b):
    t = ev(b, "freeSpinTrigger")
    return t[0]["bonusType"] if t else None


def scat2(b):
    reveal = b["events"][0]
    return sum(any(c["name"] == "S" for c in col[1:6]) for col in reveal["board"]) == 2


P = lambda b: b["payoutMultiplier"]
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0 and not shots(b)),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not shots(b) and not trig(b)),
        "baseScatter2": (2, lambda b: not trig(b) and scat2(b)),
        "shotMiss": (1, lambda b: shots(b) and hits(b) == 0),
        "shotOne": (2, lambda b: hits(b) == 1 and P(b) > 0 and not trig(b)),
        "shotMany": (2, lambda b: hits(b) >= 3 and P(b) > 0 and not trig(b)),
        "shotTwoRows": (1, lambda b: any(len(e["shots"]) >= 2 for e in shots(b)) and P(b) > 0),
        "midWin": (2, lambda b: not trig(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: not trig(b) and 2500 <= P(b) < 5000),
        "superWin": (1, lambda b: not trig(b) and 5000 <= P(b) < 10000),
        "naturalFg": (1, lambda b: trig(b) == "FG" and b["criteria"] == "freegame"),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "alarm": {"alarm": (2, lambda b: P(b) > 0 and not trig(b))},
    "rescue": {"rescueShot": (2, lambda b: hits(b) >= 2 and P(b) > 0 and not trig(b))},
    "bonus": {
        "bonus": (1, lambda b: lifts(b) >= 2),
        "bonusDawnBig": (1, lambda b: max_sticky_mult(b) >= 8),
    },
    "super_bonus": {"superBonus": (2, lambda b: lifts(b) >= 1)},
    "mega_bonus": {"megaBonus": (2, lambda b: lifts(b) >= 2)},
}
ORDER = ["baseNoWin", "baseWin", "baseScatter2", "shotMiss", "shotOne", "shotMany", "shotTwoRows", "midWin", "bigWin",
         "superWin", "alarm", "rescueShot", "bonus", "bonusDawnBig", "superBonus", "megaBonus", "naturalFg",
         "wincap"]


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
