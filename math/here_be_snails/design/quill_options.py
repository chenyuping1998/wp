"""How often the quill would peek under different display rules (SPEC §10 item 16), at published weights.

    python design/quill_options.py [mode ...]

A peek needs a small beast (slot 0-3) hit in this tumble and left on 1-30 health. Real strike-outs are always shown.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_books import lines_of  # noqa: E402

PUB = os.path.join(HERE, "..", "library", "publish_files")
RULES = ["every peek", "once per beast per spin", "once per spin", "left on 20 or less", "left on 10",
         "20 or less, once per spin", "real strike-outs only"]


def count(mode):
    weights = [int(line.split(",")[1]) for line in open(os.path.join(PUB, f"lookUpTable_{mode}_0.csv"))]
    out = {"paid spin": Counter(), "HEAD COUNT": Counter()}
    for text, w in zip(lines_of(os.path.join(PUB, f"books_{mode}.jsonl.zst")), weights):
        events, where, seen, any_, low_ = json.loads(text)["events"], "paid spin", set(), False, False
        for i, e in enumerate(events):
            kind = e["type"]
            if kind == "freeSpinTrigger":
                if e["feature"] == "gold":
                    break
                where = "HEAD COUNT"
                out[where]["rounds"] += w
            elif kind == "reveal":
                seen, any_, low_ = set(), False, False
                out[where]["spins"] += w
            elif kind == "winInfo":
                out[where]["tumbles"] += w
            elif kind == "beastDamage":
                c = out[where]
                weak = {h["slot"]: h["hp"] for h in e["hits"] if h["slot"] < 4 and 0 < h["hp"] <= 30}
                if not weak:
                    continue
                struck = events[i + 2]["type"] == "strikeOut"
                low = min(weak.values())
                for rule, show in zip(RULES, (True, bool(set(weak) - seen), not any_, low <= 20, low <= 10, low <= 20 and not low_, False)):
                    c[rule] += w * (show or struck)
                c["struck"] += w * struck
                seen |= set(weak)
                any_ = True
                low_ |= low <= 20
    return out


if __name__ == "__main__":
    for mode in sys.argv[1:] or ["base", "headcount", "royalheadcount"]:
        for where, c in count(mode).items():
            if not c["tumbles"]:
                continue
            print(f"\n{mode}, {where}: {c['tumbles'] / c['spins']:.3f} tumbles per spin; a peek is real {c['struck'] / c['every peek']:.1%}")
            for rule in RULES:
                per_round = f", {c[rule] / c['rounds']:.2f} per feature" if c["rounds"] else ""
                print(f"  {rule:<28} {c[rule] / c['tumbles']:6.1%} of paying tumbles, 1 in {c['spins'] / c[rule]:.1f} spins{per_round}, real {c['struck'] / c[rule]:.0%}")
