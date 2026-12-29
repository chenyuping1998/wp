"""Natural value of every criteria cell, from the C++ prototype -> design/natural_ref.json (used by solve_weights.py).

    new-games/marginalia/qa/heavy.sh "lake natural ref" python games/lake_thing/design/make_natural_ref.py [multiplier]

A cell of game_config.GameConfig.QUOTAS is a condition on what is drawn (deck, number of SCATTERs), so its probability is known
exactly and its mean comes from running dog.cpp with exactly those tables. 4 threads, a few MB.
"""

import copy
import json
import os
import sys

import crosscheck_proto as proto
from game_config import PROTO_KEY

HERE = os.path.dirname(os.path.abspath(__file__))
TIMES = float(sys.argv[1]) if len(sys.argv) > 1 else 1
P = json.load(open(proto.PROTO + "/params.json", encoding="utf-8"))
DECKS = {"cold": ["cold"], "warm": ["warm"], "gap": ["gap13", "gap24", "gap35", "gap46"], "long": ["long"], "logs": ["hungry"]}
KEEP = ("any", "near", "stretch", "bridge", "mus", "mus_land", "line", "coin", "line_hit")


def conditioned(mode, cell):
    """(params with only this cell left, its exact probability) for a paid-spin mode."""
    p = copy.deepcopy(P)
    t = p["tables"][PROTO_KEY[mode]]
    odds, total = t["scatter"], sum(t["scatter"])
    counts = {"hold": (3,), "big": (4, 5, 6)}.get(cell, (0, 1, 2))
    prob = sum(odds[n] for n in counts) / total
    t["scatter"] = [odds[n] / total / prob if n in counts else 0 for n in range(7)]
    if t["scatter"][0] >= 1:
        t["scatter"] = [1, 0, 0, 0, 0, 0, 0]
    if cell in DECKS:
        decks = [s for s in t["sets"] if s["name"] in DECKS[cell]]
        share = sum(s["w"] for s in decks)
        prob *= share / sum(s["w"] for s in t["sets"])
        for s in decks:
            s["w"] /= share
        t["sets"] = decks
    return p, prob


def row(r, prob):
    cap = r["ge"]["25000"]
    return {"p": prob, "n": r["n"], "mean": r["mean"], "mean_se": r["mean_se"], "sd": r["sd"], "hit": r["hit"], "min": r["min"], "cap": cap,
            "meanBelowCap": (r["mean"] - cap * 25000) / (1 - cap), "x": {k: r["x"][k] for k in KEEP}}


if __name__ == "__main__":
    out = {}
    for mode, cells in (
        ("base", {"cold": 4e7, "warm": 4e7, "gap": 6e7, "long": 3e7, "hold": 1.6e7, "big": 1e7}),
        ("tipoff", {"cold": 2e7, "warm": 2e7, "gap": 3e7, "long": 2e7, "hold": 1.2e7, "big": 1e7}),
        ("twologs", {"logs": 4e7, "hold": 1.2e7, "big": 1e7}),
        ("endtoend", {"spin": 5e7}), ("holdstill", {"feature": 1.6e7}), ("thisbig", {"feature": 1.6e7}), ("evenbigger", {"feature": 1.2e7}),
    ):
        out[mode] = {}
        for cell, hands in cells.items():
            p, prob = conditioned(mode, cell) if mode in ("base", "tipoff", "twologs") else (P, 1)
            r = out[mode][cell] = row(proto.design.play(p, PROTO_KEY[mode], hands * TIMES, seed=20261226), prob)
            print(f"{mode:<11}{cell:<8} p {prob:.3e}  mean {r['mean']:.4f} +- {r['mean_se']:.4f}  sd {r['sd']:.1f}  hit {r['hit']:.5f}  cap {r['cap']:.2e}", flush=True)
    with open(os.path.join(HERE, "natural_ref.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)
