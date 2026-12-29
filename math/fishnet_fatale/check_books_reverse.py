"""Reverse tests for check_books.py's v2 assertions (2026-12-14, SPEC 3.1b): break each rule on purpose, in the
checker or in a book held in memory (never in library/), and confirm the checker reports it. Each test prints
CAUGHT or MISSED; the run fails on any MISSED, or if the unbroken rule already reports something.

  python check_books_reverse.py            (first SAMPLE books per mode for book rules; every book for mode rules)
"""
import copy
import itertools
import os
import sys

import check_books as cb

SAMPLE = int(os.environ.get("SAMPLE", 2000))
missed = 0


def sample(mode, n=SAMPLE):
    return list(itertools.islice(cb.books(mode), n))


def book_errs(bs, mode):
    out = []
    for b in bs:
        e = cb.ref.check_book(cb.strip_padding(b), mode) + cb.own_promises(b, mode)
        if b["payoutMultiplier"] > cb.CAP:
            e.append("over the cap")
        if b["payoutMultiplier"] == cb.CAP:
            e = [x for x in e if "setWin" not in x and "finalWin" not in x and "tumbleWin" not in x]
        out += e
    return out


def expect(name, errs, needle):
    global missed
    hit = [x for x in errs if needle in x]
    print(f"{'CAUGHT' if hit else 'MISSED'}  {name}: {len(hit)} reports" + (f", e.g. {hit[0]}" if hit else ""))
    missed += not hit


def clean(name, errs):
    global missed
    print(f"{'clean ' if not errs else 'DIRTY '}  {name}: {len(errs)} reports" + (f", e.g. {errs[0]}" if errs else ""))
    missed += bool(errs)


def full_stats(mode):
    w = cb.lut_weights(mode)
    st = {"fs_boards": 0, "fs_chips": 0, "max_pay": 0, "w_total": sum(w.values()), "w_fs": 0}
    for b in cb.books(mode):
        st["max_pay"] = max(st["max_pay"], b["payoutMultiplier"])
        if any(e["type"] == "freeSpinTrigger" for e in b["events"]):
            st["w_fs"] += w[b["id"]]
        cb.own_promises(b, mode, st)
    return st


def main():
    rv = sample("revue")
    clean("revue as published", book_errs(rv, "revue"))
    # 20 spins: the checker told the buy opens 15
    cb.BUY_SPINS["revue"] = 15
    expect("revue opens 20 (rule set to 15)", book_errs(rv, "revue"), "free spins, want 15")
    cb.BUY_SPINS["revue"] = 20
    # the buy's first spin triggers: drop the freeSpinTrigger from a book
    b = copy.deepcopy(rv[0])
    b["events"] = [e for e in b["events"] if e["type"] != "freeSpinTrigger"]
    expect("revue book without its free-spin trigger", cb.own_promises(b, "revue"), "buy with no free-spin trigger")
    # 20 spins played = declared: drop one played spin from a book
    b = copy.deepcopy(next(x for x in rv if x["payoutMultiplier"] < cb.CAP))
    i = max(k for k, e in enumerate(b["events"]) if e["type"] == "updateFreeSpin")
    b["events"] = [e for k, e in enumerate(b["events"]) if k != i]
    expect("revue book with a free spin removed", cb.own_promises(b, "revue"), "free spins of")
    # chips 10x+: floor raised to 12, and a x5 chip planted in a book
    cb.CHIP_FLOOR["revue"] = 12
    expect("revue chip floor (rule set to x12)", book_errs(rv, "revue"), "under x12")
    cb.CHIP_FLOOR["revue"] = 10
    b = copy.deepcopy(rv[0])
    rev = next(e for e in b["events"] if e["type"] == "reveal" and e["gameType"] == "freegame"
               and any(c["name"] == "M" for col in e["board"] for c in col))
    next(c for col in rev["board"] for c in col if c["name"] == "M")["multiplier"] = 5
    expect("revue book with a planted x5 chip", cb.own_promises(b, "revue"), "under x10")
    # FRS: the checker told the free spins come from FR0
    cb.FREE_STRIP["revue"] = "FR0"
    expect("revue free spins on FRS (rule set to FR0)", book_errs(rv, "revue"), "freegame board is not from FR0")
    cb.FREE_STRIP["revue"] = "FRS"

    for mode, strip, wrong in (("ante", "BRB", "BR0"), ("ante_vip", "BRV", "BRB")):
        bs = sample(mode)
        clean(f"{mode} as published", book_errs(bs, mode))
        # more Neon Stars: the checker told the base spins come from the less starry strip
        cb.BASE_STRIP[mode] = wrong
        expect(f"{mode} base spins on {strip} (rule set to {wrong})", book_errs(bs, mode), f"basegame board is not from {wrong}")
        cb.BASE_STRIP[mode] = strip
        # wins on the 1x bet: big-win tiers computed on the mode price instead
        real = cb.ref.C.get_win_level
        cost = {"ante": 3.0, "ante_vip": 6.0}[mode]
        cb.ref.C.get_win_level = lambda amount, key, real=real, cost=cost: real(amount / cost, key)
        expect(f"{mode} winLevel on the 1x bet (rule set to win / price)", book_errs(bs, mode), "winLevel")
        cb.ref.C.get_win_level = real
        # cap on the 1x bet: a capped round paying 25,000x of the 3x / 6x price
        capped = next((x for x in cb.books(mode) if x["payoutMultiplier"] == cb.CAP), None)
        b = copy.deepcopy(capped)
        b["payoutMultiplier"] = int(cb.CAP * cost)
        expect(f"{mode} capped round paying 25,000x of the price", cb.own_promises(b, mode), "capped round pays")

    for mode in ("ante", "ante_vip", "revue"):
        st = full_stats(mode)
        clean(f"{mode} whole mode as published", cb.mode_promises(mode, st))
        expect(f"{mode} without a 25,000x book", cb.mode_promises(mode, {**st, "max_pay": cb.CAP - 100}), "no book reaches")
        if mode in cb.FS_PERIOD:
            real = cb.FS_PERIOD[mode]
            cb.FS_PERIOD[mode] = {"ante": 140, "ante_vip": 34}[mode]  # the next cheaper spin mode's period
            expect(f"{mode} free-game period (rule set to {cb.FS_PERIOD[mode]})", cb.mode_promises(mode, st), "free game every")
            cb.FS_PERIOD[mode] = real
        else:
            cb.FREE_STRIP[mode] = "FR0"
            expect(f"{mode} chip rate (rule set to FR0's)", cb.mode_promises(mode, st), "free-spin chip rate")
            cb.FREE_STRIP[mode] = "FRS"

    print(f"\n{missed} missed or dirty")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
