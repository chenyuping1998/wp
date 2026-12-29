#!/usr/bin/env python3
"""Fill src/dev/devBooks.json (the ?mock=1 server's books) from the maths' published books.

    python3 design/pick_dev_books.py [folder with books_<mode>.jsonl.zst] [--fixtures <folder of the maths' picked books>]

Real books only, picked BY SHAPE: the first book of a mode that has it, the shortest one where several do, so a new maths run
gives the same scenarios with other ids. Keys: `<mode>.<scenario>`, `<scenario>` (the first mode in MODES that has it) and
`mode_<mode>` = everything picked for that mode, which is what a buy or a boost plays when no book is forced.
`<mode>.fx-<name>` = the maths' own pick <name>.json (--fixtures): one book per situation, chosen by its checker.
Without --fixtures it takes them from where the maths writes them (math-proto/fixtures of the game's sources).
Needs the python with `zstandard` in it.
"""
import io
import json
import sys
from pathlib import Path

import zstandard

from game_settings import APP, MATH, SOURCES

ARGS = sys.argv[1:]
FIXTURES = Path(ARGS.pop(ARGS.index("--fixtures") + 1)) if "--fixtures" in ARGS else SOURCES / "math-proto" / "fixtures"
ARGS = [arg for arg in ARGS if arg != "--fixtures"]
SRC = Path(ARGS[0]) if ARGS else MATH / "library" / "publish_files"
OUT = APP / "src/dev/devBooks.json"
MODES = ["base", "tipoff", "twologs", "holdstill", "thisbig", "endtoend", "evenbigger"]


class Book:
    """what the shapes below ask about a book"""

    def __init__(self, book):
        self.pays, self.events = book["payoutMultiplier"], book["events"]
        cut = next((i for i, e in enumerate(self.events) if e["type"] == "freeSpinTrigger"), len(self.events))
        #: the paid spin alone, and the feature
        self.spin, self.rest = self.events[:cut], self.events[cut:]
        self.feature = self.rest[0]["feature"] if self.rest else None

    def of(self, kind, spin=None):
        return [e for e in (self.events if spin is None else spin) if e["type"] == kind]

    @property
    def paid(self):
        """the paid segments of the paid spin"""
        return [s for e in self.of("lakePay", self.spin) for s in e["segments"] if s["amount"] > 0]

    def came(self, spin=None):
        """per lakeStir: the reels that came up, of those that were stirred"""
        return [([r for r in e["reels"] if e["lake"][r] > 0], e["reels"]) for e in self.of("lakeStir", spin)]

    @property
    def plain(self):
        return self.feature is None

    @property
    def tease(self):
        return max(self.spin[0]["anticipation"]) if self.spin[0]["type"] == "reveal" else 0

    def last_reel(self, events):
        """the deals with the first five reels open and the last one shut until then: whether it came up"""
        came, open_before = [], False
        for e in events:
            if e["type"] == "reveal" and all(e["lake"][:5]) and not open_before:
                came.append(e["lake"][5] > 0)
            open_before = e["lake"][5] > 0 if "lake" in e else open_before
        return came

    def quiet_paying(self):
        """LEAVE IT UP: a spin in which a segment is counted that has a reel without bread in it, and one that is not paid"""
        pays = [s for e in self.of("lakePay", self.rest) for s in e["segments"]]
        return any(1 in s["values"] and s["amount"] > 0 for s in pays) and any(s["amount"] == 0 for s in pays)


SPIN = {
    "dead": lambda b: b.plain and b.pays == 0 and not b.of("lakeStir"),
    "smallWin": lambda b: b.plain and len(b.of("winInfo")) == 1 and not b.of("lakePay") and b.pays >= 40,
    "longTumble": lambda b: b.plain and len(b.of("winInfo")) >= 4,
    "manyWins": lambda b: b.plain and any(len(e["wins"]) >= 3 for e in b.of("winInfo")),
    "log": lambda b: b.plain and [len(s["values"]) for s in b.paid] == [1] and not b.of("winInfo"),
    "twoLogsApart": lambda b: b.plain and [len(s["values"]) for s in b.paid] == [1, 1],
    "twoLogsJoined": lambda b: b.plain and [len(s["values"]) for s in b.paid] == [2] and not b.of("lakeStir"),
    "logAndCreature": lambda b: b.plain and sorted(len(s["values"]) for s in b.paid)[:2] in ([1, 2], [1, 3]),
    "breadFalls": lambda b: b.plain and any(e["type"] == "tumbleBoard" and sum(n > 0 for n in e["lake"]) > sum(n > 0 for n in b.spin[0]["lake"]) for e in b.spin),
    "stirMiss": lambda b: b.plain and any(not came for came, _ in b.came()),
    "stirHit": lambda b: b.plain and any(came == reels and len(reels) == 1 for came, reels in b.came()),
    "stirTwo": lambda b: b.plain and any(len(reels) == 2 for _, reels in b.came()),
    "stirTwoHalf": lambda b: b.plain and any(len(reels) == 2 and len(came) == 1 for came, reels in b.came()),
    "stirWins": lambda b: b.plain and b.of("lakeStir") and any(e["type"] == "winInfo" for e in b.events[b.events.index(b.of("lakeStir")[0]):]),
    "jam": lambda b: b.plain and any(j["hits"] for e in b.of("jamBurst") for j in e["jars"]),
    "jamEmpty": lambda b: b.plain and b.of("jamBurst") and not any(j["hits"] for e in b.of("jamBurst") for j in e["jars"]),
    "jamTwice": lambda b: b.plain and any(len(cells) != len(set(cells)) for e in b.of("jamBurst") for cells in [[(h["reel"], h["row"]) for j in e["jars"] for h in j["hits"]]]),
    "whole": lambda b: b.plain and any(len(s["values"]) == 6 for s in b.paid),
    "teaseMiss": lambda b: b.plain and b.tease >= 2,
    "lastReelHit": lambda b: b.plain and b.last_reel(b.spin) == [True],
    "lastReelMiss": lambda b: b.plain and b.last_reel(b.spin) == [False],
    "big25": lambda b: b.plain and 2500 <= b.pays < 5000,
    "super50": lambda b: b.plain and 5000 <= b.pays < 10000,
    "mega100": lambda b: b.plain and 10000 <= b.pays < 20000,
    "epic200": lambda b: b.plain and 20000 <= b.pays < 2500000,
    "maxWin": lambda b: b.plain and b.pays == 2500000,
    "trigHold": lambda b: b.feature == "hold" and b.pays < 2500000 and b.quiet_paying(),
    "trigBig": lambda b: b.feature == "big" and b.pays < 2500000,
    "trigHoldWon": lambda b: b.feature == "hold" and b.pays < 2500000 and b.of("setWin", b.spin),
}
FEATURE = {
    "feature": lambda b: b.pays < 20000,
    "stirs": lambda b: b.pays < 2500000 and any(came for came, _ in b.came(b.rest)),
    "lastReelHit": lambda b: b.pays < 2500000 and True in b.last_reel(b.rest),
    "lastReelMiss": lambda b: b.pays < 2500000 and False in b.last_reel(b.rest),
    "best": lambda b: 100000 <= b.pays < 2500000,
    "early": lambda b: b.pays == 2500000 and b.of("updateFreeSpin")[-1]["amount"] < b.rest[0]["totalFs"],
    "maxWin": lambda b: b.pays == 2500000,
}
ONE_SPIN = {"feature": lambda b: b.pays < 10000, "wins": lambda b: b.of("winInfo"), "jam": lambda b: b.of("jamBurst"), "best": lambda b: 100000 <= b.pays < 2500000, "maxWin": lambda b: b.pays == 2500000}
WANTED = {**{mode: SPIN for mode in ("base", "tipoff", "twologs")}, **{mode: FEATURE for mode in ("holdstill", "thisbig", "evenbigger")}, "endtoend": ONE_SPIN}
#: shapes that cannot be in a mode: two logs always make the lake move, and with a gap between them no five in a row are open;
#: in TALLER THAN THE DOOR it never moves, and every reel is open from the start
NEVER = {("twologs", name) for name in ("dead", "smallWin", "log", "lastReelHit", "lastReelMiss")} | {(mode, name) for mode in ("thisbig", "evenbigger") for name in ("stirs", "lastReelHit", "lastReelMiss")}
#: look at this many books after the first hit for a shorter one
LOOK_ON = 3000


def main():
    out, missing = {}, []
    for mode in MODES:
        wanted = {name: test for name, test in WANTED[mode].items() if (mode, name) not in NEVER}
        found = {}
        with open(SRC / f"books_{mode}.jsonl.zst", "rb") as handle:
            for n, line in enumerate(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(handle), encoding="utf-8")):
                book = json.loads(line)
                seen = Book(book)
                for name, test in wanted.items():
                    first, size, _ = found.get(name, (n, 1 << 30, None))
                    if n - first <= LOOK_ON and len(line) < size and test(seen):
                        found[name] = (first, len(line), book)
        for name in wanted:
            if name not in found:
                missing.append(f"{mode}.{name}")
                continue
            book = found[name][2]
            # `criteria` and the like are the maths' own: the RGS never sends them
            entry = {"id": book["id"], "payoutMultiplier": book["payoutMultiplier"], "state": book["events"]}
            out[f"{mode}.{name}"] = [entry]
            out.setdefault(name, [entry])
            out.setdefault(f"mode_{mode}", []).append(entry)
    fixtures = sorted(FIXTURES.glob("*.json"))
    for file in fixtures:
        book = json.loads(file.read_text())
        out[f"{book['mode']}.fx-{file.stem}"] = [{"id": book["id"], "payoutMultiplier": book["payoutMultiplier"], "state": book["events"]}]
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{len(out)} keys, {OUT.stat().st_size // 1024} KB from {SRC}, {len(fixtures)} fixtures; not in this maths run: {', '.join(missing) or 'none'}")


if __name__ == "__main__":
    main()
