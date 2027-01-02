"""Fill src/dev/devBooks.json (the ?mock=1 dev server) with real Hero Squad books.

    python design/pick_dev_books.py [publish_files_dir]

Default: math-sdk/games/HeroSquad英雄小隊/library/publish_files. One key per presentation path (each shape,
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
    hits = [d for d in games.iterdir() if d.is_dir() and d.name.startswith("HeroSquad")]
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


def base_heroes(b):
    return [e for e in first_spin(b) if e["type"] == "heroReel"]


def max_sticky(b):
    """most sticky heroes on the board at once (counted after each heroMove)"""
    alive, best = set(), 0
    for e in b["events"]:
        if e["type"] in ("heroReel",) and e.get("sticky"):
            alive.add(e["id"])
        elif e["type"] == "heroMove":
            for h in e["heroes"]:
                if h["left"]:
                    alive.discard(h["id"])
        best = max(best, len(alive))
    return best


def trig(b):
    t = ev(b, "freeSpinTrigger")
    return t[0]["bonusType"] if t else None


def scat2(b):
    reveal = b["events"][0]
    return sum(any(c["name"] == "S" for c in col[1:6]) for col in reveal["board"]) == 2


P = lambda b: b["payoutMultiplier"]
H = base_heroes
SHAPES = {
    "base": {
        "baseNoWin": (2, lambda b: P(b) == 0 and not H(b)),
        "baseWin": (3, lambda b: 0 < P(b) < 500 and not H(b) and not trig(b)),
        "baseScatter2": (2, lambda b: not trig(b) and scat2(b)),
        "heroColumn": (2, lambda b: len(H(b)) == 1 and H(b)[0]["shape"] == "column" and H(b)[0]["multiplier"] > 1 and P(b) > 0),
        "heroRow": (2, lambda b: len(H(b)) == 1 and H(b)[0]["shape"] == "row" and H(b)[0]["multiplier"] > 1 and P(b) > 0),
        "heroCross": (2, lambda b: len(H(b)) == 1 and H(b)[0]["shape"] == "cross" and H(b)[0]["multiplier"] > 1 and P(b) > 0),
        "heroWildOnly": (2, lambda b: len(H(b)) == 1 and H(b)[0]["multiplier"] == 1 and P(b) > 0),
        "heroDry": (1, lambda b: len(H(b)) == 1 and P(b) == 0),
        "heroBigMult": (1, lambda b: any(h["multiplier"] >= 50 for h in H(b)) and P(b) > 0),
        "heroTwo": (2, lambda b: len(H(b)) == 2 and P(b) > 0),
        "midWin": (2, lambda b: not trig(b) and 1000 <= P(b) < 2500),
        "bigWin": (1, lambda b: not trig(b) and 2500 <= P(b) < 5000),
        "superWin": (1, lambda b: not trig(b) and 5000 <= P(b) < 10000),
        "megaWin": (1, lambda b: not trig(b) and P(b) >= 10000),
        "naturalFg": (1, lambda b: trig(b) == "FG" and b["criteria"] == "freegame" and ev(b, "heroMove")),
        "naturalSfg": (1, lambda b: trig(b) == "SFG" and b["criteria"] == "freegame" and ev(b, "heroLevelUp")),
        "wincap": (1, lambda b: b["criteria"] == "wincap"),
    },
    "hero_strike": {"buyHero": (2, lambda b: P(b) > 0)},
    "bonus": {
        "bonus": (1, lambda b: not ev(b, "freeSpinRetrigger") and ev(b, "heroLevelUp")),
        "bonusRetrigger": (2, lambda b: len(ev(b, "freeSpinRetrigger")) >= 1 and ev(b, "heroMove")),
        "bonusSquad": (1, lambda b: max_sticky(b) >= 3),
        "bonusLevel3": (1, lambda b: any(e["level"] == 3 for e in ev(b, "heroLevelUp"))),
    },
    "super_bonus": {
        "superBonus": (2, lambda b: any(e["level"] == 3 for e in ev(b, "heroLevelUp"))),
        "superRetrigger": (1, lambda b: len(ev(b, "freeSpinRetrigger")) >= 1),
    },
}
ORDER = ["baseNoWin", "baseWin", "baseScatter2", "heroColumn", "heroRow", "heroCross", "heroWildOnly", "heroDry",
         "heroBigMult", "heroTwo", "midWin", "bigWin", "superWin", "megaWin", "buyHero", "bonus", "bonusRetrigger",
         "bonusSquad", "bonusLevel3", "superBonus", "superRetrigger", "naturalFg", "naturalSfg", "wincap"]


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
