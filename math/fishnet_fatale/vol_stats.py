"""Dragon Tide volatility report from the published LUTs (weighted), plus how often a base
spin shows a x100+ pearl (streams the base books).

  python vol_stats.py [publish_dir]     (default library/publish_files)
"""
import csv
import io
import json
import math
import sys
from pathlib import Path

import zstandard as zstd

PUB = Path(sys.argv[1] if len(sys.argv) > 1 else "library/publish_files")
COST = {"base": 1.0, "ante": 1.25, "bonus": 100.0, "super_bonus": 200.0}


def lut(mode):
    return {int(r[0]): (int(r[1]), int(r[2]) / 100) for r in csv.reader(open(PUB / f"lookUpTable_{mode}_0.csv"))}


for mode, cost in COST.items():
    rows = lut(mode)
    W = sum(w for w, _ in rows.values())
    mean = sum(w * x for w, x in rows.values()) / W
    sd = math.sqrt(sum(w * (x - mean) ** 2 for w, x in rows.values()) / W)
    hit = sum(w for w, x in rows.values() if x > 0) / W
    p = lambda t: sum(w for w, x in rows.values() if x >= t) / W
    share = lambda t: sum(w * x for w, x in rows.values() if x >= t) / W / mean
    tails = "  ".join(f">={t}x 1/{1 / p(t):,.0f}" if p(t) else f">={t}x -" for t in (25, 100, 1000, 5000, 20000))
    print(f"{mode:12s} RTP {mean / cost * 100:.3f}  hit 1/{1 / hit:.2f}  sd {sd / cost:.1f}x  {tails}  "
          f"RTP from >=100x {share(100):.0%}, >=1000x {share(1000):.0%}")

rows = lut("base")
W = sum(w for w, _ in rows.values())
seen = wasted = 0.0
with open(PUB / "books_base.jsonl.zst", "rb") as f:
    for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(f), encoding="utf-8"):
        b = json.loads(line)
        ev = b["events"]
        cut = next((i for i, e in enumerate(ev) if e["type"] == "freeSpinTrigger"), len(ev))
        spin = ev[:cut]
        vis = [s["multiplier"] for e in spin if e["type"] == "reveal" for col in e["board"] for s in col[1:-1] if s["name"] == "M"]
        vis += [s["multiplier"] for e in spin if e["type"] == "tumbleBoard" for col in e["newSymbols"] for s in col[1:] if s["name"] == "M"]
        if vis and max(vis) >= 100:
            w = rows[b["id"]][0] / W
            seen += w
            if not any(e["type"] == "boardMultiplierInfo" for e in spin):
                wasted += w
print(f"base spin shows a x100+ pearl: 1 in {1 / seen:,.1f} spins (wasted 1 in {1 / wasted:,.1f})")
