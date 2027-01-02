"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real KO Arcade books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/KOArcade像素擂台/library/publish_files. One key per presentation path (super move
column / row / 2 / 3 hits, win tiers, KOs, a double KO in one spin, the boss, challengers, wincap); each key
gets up to N matching books. Rewritten 2026-12-18 for KO Arcade's superMove / damage / ko events;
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
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("KOArcade")]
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


def supers(b):
    """the super moves of the base spin"""
    return [e for e in first_spin(b) if e["type"] == "superMove"]


def kos(b):
    return ev(b, "ko")


def trig(b):
    t = ev(b, "freeSpinTrigger")
    return t[0]["bonusType"] if t else None


def scat2(b):
    reveal = b["events"][0]
    return sum(any(c["name"] == "S" for c in col[1:6]) for col in reveal["board"]) == 2


P = lambda b: b["payoutMultiplier"]
S = supers
HITS = lambda b: S(b)[0]["hits"] if S(b) else []
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0 and not S(b)),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not S(b) and not trig(b)),
        "baseScatter2": (2, lambda b: not trig(b) and scat2(b)),
        "superColumn": (2, lambda b: len(HITS(b)) == 1 and HITS(b)[0]["kind"] == "column" and P(b) > 0),
        "superRow": (2, lambda b: len(HITS(b)) == 1 and HITS(b)[0]["kind"] == "row" and P(b) > 0),
        "superTwo": (1, lambda b: len(HITS(b)) == 2 and P(b) > 0),
        "superThree": (1, lambda b: len(HITS(b)) == 3),
        "superDry": (1, lambda b: S(b) and P(b) == 0),
        "midWin": (2, lambda b: not trig(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: not trig(b) and 2500 <= P(b) < 5000),
        "superWin": (1, lambda b: not trig(b) and 5000 <= P(b) < 10000),
        "megaWin": (1, lambda b: not trig(b) and P(b) >= 10000),
        "naturalFg": (1, lambda b: trig(b) == "FG" and b["criteria"] == "freegame" and len(kos(b)) >= 2),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "super_move": {
        "buySuper": (2, lambda b: b["criteria"] == "x1" and P(b) > 0),
        "powerX3": (1, lambda b: b["criteria"] == "x3"),
        "powerX25": (1, lambda b: b["criteria"] == "x25"),
        "powerCap": (1, lambda b: P(b) == 500000),
    },
    "super_every": {"readyX2": (1, lambda b: b["criteria"] == "x2"), "readyCap": (1, lambda b: P(b) == 100000)},
    "double_super": {"doubleX10": (1, lambda b: b["criteria"] == "x10"), "doubleCap": (1, lambda b: P(b) == 250000)},
    "bonus": {
        "bonusNoKo": (1, lambda b: not kos(b)),
        "bonus": (2, lambda b: 1 <= len(kos(b)) <= 3),
        "bonusDoubleKo": (1, lambda b: any(a["index"] + 1 == c["index"] for a, c in zip(kos(b), kos(b)[1:]))),
        "bonusBoss": (1, lambda b: len(kos(b)) >= 5),
        "bonusChallenger": (1, lambda b: any(e["challenger"] for e in kos(b))),
    },
    "super_bonus": {
        "superBonus": (2, lambda b: 2 <= len(kos(b)) <= 4),
        "superBonusBoss": (1, lambda b: len(kos(b)) >= 5),
    },
}
ORDER = ["baseNoWin", "baseWin", "baseScatter2", "superColumn", "superRow", "superTwo", "superThree", "superDry",
         "midWin", "bigWin", "superWin", "megaWin", "buySuper", "powerX3", "powerX25", "powerCap", "readyX2", "readyCap", "doubleX10", "doubleCap",
         "bonusNoKo", "bonus", "bonusDoubleKo", "bonusBoss",
         "bonusChallenger", "superBonus", "superBonusBoss", "naturalFg", "wincap"]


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
