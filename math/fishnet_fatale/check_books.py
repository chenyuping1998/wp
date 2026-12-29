"""Walk Fishnet Fatale's own published books and assert what the Game Info promises.

Same replay as check_reference_regression.py, with OUR paytable: every winInfo is the board's
8+ counts x the paytable; S pays 3/5/100x on the final board, never multiplied; pearls settle
only on a spin with a tumble win (base: x their sum; free game: their sum joins TOTAL, which
starts at 0 and never resets, then x TOTAL); setWin / finalWin add up; nothing passes 25,000x.
Fishnet Fatale (2026-12-13) adds: a buy of MATINEE opens 10 free spins, LATE SHOW / HEADLINER 15, MIDNIGHT GALA 20
(base-game trigger; retriggers +5 everywhere); every chip shown in MIDNIGHT GALA is 10x or more.
Math v2 (2026-12-14, SPEC 3.1b) adds:
  * ALL-STAR REVUE (revue, 1,000x): opens 20 free spins, every chip 10x or more, free spins drawn from FRS (twice
    the chips; checked board by board as windows of the strip, and the mode's chip rate against FRS's own).
  * every board is a window of the strip its mode promises: base spins BR0 / FRONT ROW BRB / VIP BOOTH BRV (the
    "more Neon Stars"), buys' trigger spin BR0, free spins FR0 or FRS (WCAP only in a capped round).
  * base / FRONT ROW / VIP BOOTH: the published free-game rate (LUT-weighted) is within 5% of the tuned period;
    wins are on the 1x bet (the replay's paytable and winLevel are 1x) and a capped round pays exactly 25,000x
    of the 1x bet; every mode has books that reach 25,000x.

  python check_books.py [mode ...]
"""
import csv
import io
import json
import sys

import zstandard as zstd

import check_reference_regression as ref

ref.USE_REFERENCE_PAYS = False
CAP = int(ref.C.wincap * 100)


def books(mode):
    # streamed line by line (the bonus books are ~2 GB once decompressed)
    with open(f"library/publish_files/books_{mode}.jsonl.zst", "rb") as f:
        for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(f), encoding="utf-8"):
            yield json.loads(line)


def strip_padding(b):
    """Our boards carry a padding row above and below; replay works on the visible 5 rows and the
    refill rule (old top padding falls in as the lowest new symbol)."""
    ev = []
    top = {}
    for e in b["events"]:
        e = json.loads(json.dumps(e))
        if e["type"] == "reveal":
            top = {r: col[0] for r, col in enumerate(e["board"])}
            e["board"] = [col[1:-1] for col in e["board"]]
        elif e["type"] == "tumbleBoard":
            new = []
            for r, col in enumerate(e["newSymbols"]):
                if col:
                    # newSymbols[0] is the new padding; the old padding lands under the rest
                    new.append(col[1:] + [top[r]])
                    top[r] = col[0]
                else:
                    new.append([])
            e["newSymbols"] = new
            for p in e["explodingSymbols"]:
                p["row"] -= 1
        ev.append(e)
    return {**b, "events": ev}


BUY_SPINS = {"matinee": 10, "bonus": 15, "super_bonus": 15, "gala": 20, "revue": 20}
CHIP_FLOOR = {"gala": 10, "revue": 10}

# which strip each mode's boards come from (game_config.py's reel_weights)
BASE_STRIP = {"base": "BR0", "ante": "BRB", "ante_vip": "BRV"}  # every buy's trigger spin: BR0
FREE_STRIP = {"super_bonus": "FRS", "revue": "FRS"}             # every other mode: FR0; WCAP only in capped rounds


def _fs_periods():
    from game_optimization import FS_HR_BASE, FS_HR_ANTE, FS_HR_VIP
    return {"base": FS_HR_BASE, "ante": FS_HR_ANTE, "ante_vip": FS_HR_VIP}


FS_PERIOD = _fs_periods()  # published free-game period must sit within FS_TOL of these
FS_TOL = 0.05


def _windows():
    """Every padded 7-cell window (by symbol name) of every reel of every strip."""
    out = {}
    for name, strip in ref.C.reels.items():
        per_reel = []
        for col in strip:
            n = len(col)
            per_reel.append({tuple(col[(s - 1 + j) % n] for j in range(7)) for s in range(n)})
        out[name] = per_reel
    return out


WINDOWS = _windows()


def strip_chip_rate(name):
    """Expected chips (M) on the 5 visible rows of a board drawn from this strip."""
    return sum(sum(col[(s + j) % len(col)] == "M" for s in range(len(col)) for j in range(5)) / len(col)
               for col in ref.C.reels[name])


def board_from(board, strip):
    return all(tuple(c["name"] for c in col) in WINDOWS[strip][r] for r, col in enumerate(board))


def own_promises(b, mode, stats=None):
    """The rules this game adds on top of the replay. stats (per mode) collects the free-spin chip count."""
    errs = []
    capped_round = b["payoutMultiplier"] == CAP
    for e in b["events"]:
        if e["type"] != "reveal":
            continue
        if e["gameType"] == "basegame":
            want = [BASE_STRIP.get(mode, "BR0")]
        else:
            want = [FREE_STRIP.get(mode, "FR0")] + (["WCAP"] if capped_round else [])
        if not any(board_from(e["board"], s) for s in want):
            errs.append(f"#{e['index']} {e['gameType']} board is not from {'/'.join(want)}")
        if stats is not None and e["gameType"] == "freegame" and not capped_round:
            stats["fs_boards"] += 1
            stats["fs_chips"] += sum(c["name"] == "M" for col in e["board"] for c in col[1:-1])
    if any(e["type"] == "wincap" for e in b["events"]) and b["payoutMultiplier"] != CAP:
        errs.append(f"capped round pays {b['payoutMultiplier']}, want {CAP} (25,000x of the 1x bet)")
    first = next((e for e in b["events"] if e["type"] == "freeSpinTrigger"), None)
    if mode in BUY_SPINS:
        if first is None:
            errs.append("buy with no free-spin trigger")
        elif first["totalFs"] != BUY_SPINS[mode]:
            errs.append(f"buy opened {first['totalFs']} free spins, want {BUY_SPINS[mode]}")
    elif first is not None and first["totalFs"] != 15:
        errs.append(f"base-game trigger opened {first['totalFs']} free spins, want 15")
    # the spins actually played: 1, 2, ... up to the last announced total (a capped round may stop early)
    played = [e for e in b["events"] if e["type"] == "updateFreeSpin"]
    if played:
        if [e["amount"] for e in played] != list(range(1, len(played) + 1)):
            errs.append("free-spin counter skips or repeats")
        capped = any(e["type"] == "wincap" for e in b["events"])
        if len(played) != played[-1]["total"] and not (capped and len(played) < played[-1]["total"]):
            errs.append(f"played {len(played)} free spins of {played[-1]['total']} announced")
    elif first is not None:
        errs.append("free spins triggered but none played")
    floor = CHIP_FLOOR.get(mode)
    if floor:
        for e in b["events"]:
            boards = []
            if e["type"] == "reveal":
                boards = e["board"]
            elif e["type"] == "tumbleBoard":
                boards = e["newSymbols"]
            for col in boards:
                for cell in col:
                    if cell.get("name") == "M" and cell.get("multiplier", floor) < floor:
                        errs.append(f"#{e['index']} chip x{cell['multiplier']} under x{floor}")
    return errs


def lut_weights(mode):
    return {int(r[0]): int(r[1]) for r in csv.reader(open(f"library/publish_files/lookUpTable_{mode}_0.csv"))}


def mode_promises(mode, stats):
    """Whole-mode rules (need every book): free-game rate, chip rate, the cap is reachable."""
    errs = []
    if stats["max_pay"] != CAP:
        errs.append(f"no book reaches 25,000x (max {stats['max_pay'] / 100}x)")
    if mode in FS_PERIOD:
        period = stats["w_total"] / stats["w_fs"]
        lo, hi = FS_PERIOD[mode] * (1 - FS_TOL), FS_PERIOD[mode] * (1 + FS_TOL)
        print(f"  {mode}: free game every {period:.1f} spins (tuned {FS_PERIOD[mode]}, allowed {lo:.1f}-{hi:.1f})")
        if not lo <= period <= hi:
            errs.append(f"free game every {period:.1f} spins, outside {lo:.1f}-{hi:.1f}")
    if stats["fs_boards"]:
        rate = stats["fs_chips"] / stats["fs_boards"]
        strip = FREE_STRIP.get(mode, "FR0")
        want = strip_chip_rate(strip)
        print(f"  {mode}: {rate:.3f} chips per free-spin board ({stats['fs_boards']} boards), {strip} gives {want:.3f}")
        if abs(rate / want - 1) > 0.05:
            errs.append(f"free-spin chip rate {rate:.3f}, {strip} gives {want:.3f}")
    return errs


def main(modes):
    bad = total = 0
    for mode in modes:
        n = 0
        w = lut_weights(mode)
        stats = {"fs_boards": 0, "fs_chips": 0, "max_pay": 0, "w_total": sum(w.values()), "w_fs": 0}
        for b in books(mode):
            n += 1
            stats["max_pay"] = max(stats["max_pay"], b["payoutMultiplier"])
            if any(e["type"] == "freeSpinTrigger" for e in b["events"]):
                stats["w_fs"] += w[b["id"]]
            errs = ref.check_book(strip_padding(b), mode) + own_promises(b, mode, stats)
            if b["payoutMultiplier"] > CAP:
                errs.append(f"payout {b['payoutMultiplier']} over the cap")
            # a capped round stops early; its last spin is clamped, so skip the per-spin sums there
            if b["payoutMultiplier"] == CAP:
                errs = [x for x in errs if "setWin" not in x and "finalWin" not in x and "tumbleWin" not in x]
            if errs:
                bad += 1
                if bad <= 8:
                    print(f"{mode} id {b['id']}:", *errs[:4], sep="\n  ")
        total += n
        print(f"{mode}: {n} books checked")
        for x in mode_promises(mode, stats):
            bad += 1
            print(f"{mode} (whole mode): {x}")
    print(f"\n{total} books, {bad} with differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["base", "ante", "ante_vip", "matinee", "bonus", "super_bonus", "gala", "revue"]))
