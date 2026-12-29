"""Assert the free-game and super-free-game flow on the PUBLISHED books (the reference regression has
no feature round left once the volley rounds are skipped, so nothing else guards this).

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/check_feature_flow.py

Per feature round:
  * 3 scatters on the trigger board -> bonusType FG, 4 -> SFG; both start with 10 spins;
  * free game: a board with 2 scatters adds 2 spins, 3 scatters add 4, anything else adds none
    (freeSpinRetrigger.totalFs is the running total and lists those scatter cells);
  * super free game: no VS and no scatter on any board; the only retriggers are +3 per extra board
    unlocked (points crossing a multiple of duel_step, four at most);
  * updateFreeSpin.amount counts 1..N with total == the running total; the round plays exactly as many
    spins as the final total unless it hit the max win;
  * extra boards (after duelSpin) are not counted as spins and show only KILL specials;
  * freeSpinEnd.amount == the sum of the feature's setWin amounts (capped), finalWin == payoutMultiplier.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, "..")); ROOT = os.path.abspath(os.path.join(GAME, "..", ".."))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); os.chdir(ROOT)
from game_config import GameConfig  # noqa: E402

config = GameConfig(); PAD = 1 if config.include_padding else 0
PUB = os.path.join(GAME, "library", "publish_files")
CAP = int(config.wincap * 100)


def names(reveal):
    return [c["name"] for col in reveal["board"] for c in col[PAD:PAD + 5]]


def check(b, stats):
    ev = b["events"]
    trig = [i for i, e in enumerate(ev) if e["type"] == "freeSpinTrigger"]
    if not trig:
        return
    assert len(trig) == 1
    t = ev[trig[0]]
    first = next(e for e in ev if e["type"] == "reveal")
    sc = names(first).count("S")
    assert (sc, t["bonusType"]) in ((3, "FG"), (4, "SFG")), (sc, t["bonusType"])
    assert t["totalFs"] == config.fs_start == 10 and len(t["positions"]) == sc
    sfg = t["bonusType"] == "SFG"
    total, spins, points, extras, pending_extra = 10, 0, 0, 0, False
    capped = b["payoutMultiplier"] >= CAP
    i = trig[0] + 1
    board_scatters = 0
    while i < len(ev):
        e = ev[i]; k = e["type"]
        if k == "updateFreeSpin":
            spins += 1
            assert e["amount"] == spins and e["total"] == total, (b["id"], e, spins, total)
        elif k == "reveal":
            n = names(e)
            if pending_extra:
                assert set(x for x in n if x in ("CAR", "VS", "S", "KILL")) <= {"KILL"}, b["id"]
                assert n.count("KILL") == min(extras + 1, config.max_kills), (b["id"], n.count("KILL"), extras)
                pending_extra = False; board_scatters = 0
            else:
                board_scatters = n.count("S")
                if sfg:
                    assert "VS" not in n and "S" not in n and "KILL" not in n, (b["id"], "special on a super board")
                else:
                    assert "KILL" not in n and board_scatters <= 3, b["id"]
        elif k == "duelProgress":
            assert sfg; points = e["points"]
        elif k == "freeSpinRetrigger":
            if sfg:
                assert not e["positions"], b["id"]
                total += config.duel_add_fs
                stats["sfg_retrig"] += 1
            else:
                add = config.fg_retrigger.get(board_scatters, 0)
                assert add and len(e["positions"]) == board_scatters, (b["id"], board_scatters)
                total += add
                stats["fg_retrig"][board_scatters] = stats["fg_retrig"].get(board_scatters, 0) + 1
                board_scatters = 0
            assert e["totalFs"] == total, (b["id"], e["totalFs"], total)
        elif k == "duelSpin":
            assert sfg; extras += 1; pending_extra = True
            assert e["count"] == extras <= min(points // config.duel_step, config.max_duel_spins), (b["id"], e, points)
        elif k == "setTotalWin" and not sfg and not pending_extra:
            # a free-game board with 2 or 3 scatters MUST be followed by its retrigger (unless the round was capped)
            if board_scatters in config.fg_retrigger and not capped:
                assert ev[i + 1]["type"] == "freeSpinRetrigger", (b["id"], "missing retrigger", board_scatters)
        elif k == "freeSpinEnd":
            feature = sum(x["amount"] for x in ev[trig[0]:i] if x["type"] == "setWin")
            if not capped:
                assert spins == total, (b["id"], spins, total)
                assert e["amount"] == feature, (b["id"], e["amount"], feature)
                if sfg:
                    assert extras == min(points // config.duel_step, config.max_duel_spins), (b["id"], extras, points)
        i += 1
    assert ev[-1]["type"] == "finalWin" and ev[-1]["amount"] == b["payoutMultiplier"], b["id"]
    stats["sfg" if sfg else "fg"] += 1
    stats["spins"] += spins
    stats["extras"][extras] = stats["extras"].get(extras, 0) + (1 if sfg else 0)


for mode in ("base", "bonus", "super_bonus"):
    stats = {"fg": 0, "sfg": 0, "spins": 0, "fg_retrig": {}, "sfg_retrig": 0, "extras": {}}
    p = subprocess.Popen(["zstd", "-dc", os.path.join(PUB, f"books_{mode}.jsonl.zst")], stdout=subprocess.PIPE)
    for line in p.stdout:
        check(json.loads(line), stats)
    n = stats["fg"] + stats["sfg"]
    print(f"{mode:12s} feature rounds {n:6d} (FG {stats['fg']}, SFG {stats['sfg']})  spins/round {stats['spins'] / max(n, 1):5.2f}  "
          f"FG retriggers by scatters {dict(sorted(stats['fg_retrig'].items()))}  SFG +3 x{stats['sfg_retrig']}  extra boards {dict(sorted(stats['extras'].items()))}  OK")
print("feature flow holds on the published books")
