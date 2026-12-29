"""Pure rules of Here Be Snails on integer cells. No SDK state in here: the gamestate and design/natural_check.py call
the same functions, so what is cross-checked against core.h is what writes the books.

A board is a flat list of 35 cells, index = reel * 5 + row, row 0 = top. Money is in tenths of the bet, uncapped.
`emit(type, **fields)` receives the EVENTS.md events; pass `mute` to play without them.
"""

import random
from bisect import bisect_right

from game_config import (
    BOSS_STAGES, BOSS_TENTHS, CELLS, DAMAGE, FULL_HP, NAMES, PAY10, REELS, ROWS, SLOT_SYMBOL, STRIKE_MAX_HP, SYMBOL_SLOT,
    TRANSFORM, W,
)

BIT = [1 << i for i in range(CELLS)]
ALL = (1 << CELLS) - 1
_TOP = sum(BIT[reel * ROWS] for reel in range(REELS))
_NOT_TOP, _NOT_BOTTOM = ALL & ~_TOP, ALL & ~(_TOP << (ROWS - 1))
# Event fragments are shared, never edited after they are emitted: books stay small in memory.
SYM = [{"name": n} for n in NAMES[:6]] + [{"name": "W", "wild": True}]
POS = [{"reel": i // ROWS, "row": i % ROWS} for i in range(CELLS)]
FLAT = [0] * REELS
HUGE = 1 << 60


def mute(_type, **_fields):
    """Event sink that drops everything."""


# --- drawing -----------------------------------------------------------------------------------------------------
def deal_board(table, rnd=random.random):
    """core.h: a cell copies its left neighbour or the one above it with probability `stick`, else it is drawn."""
    first, stick = table["first"], table["stick"]
    total, grid = table["first_total"], [0] * CELLS
    for i in range(CELLS):
        if i and rnd() < stick:
            grid[i] = grid[i - ROWS] if i >= ROWS and (i % ROWS == 0 or rnd() < 0.5) else grid[i - 1]
        else:
            grid[i] = bisect_right(first, rnd() * total)
    return grid


def pick(weights, total, rnd=random.random):
    """Index by weight."""
    x = rnd() * total
    for index, weight in enumerate(weights):
        x -= weight
        if x < 0:
            return index
    return max(i for i, w in enumerate(weights) if w)


# --- clusters ----------------------------------------------------------------------------------------------------
def clusters(grid):
    """[(symbol, size, cell mask)]: 5 or more of one symbol joined by their sides. A WILD counts as every symbol and
    may belong to several clusters; a cluster always holds at least one real symbol."""
    masks = [0] * 7
    for bit, cell in zip(BIT, grid):
        masks[cell] |= bit
    wild, found = masks[W], []
    for symbol in range(6):
        left = masks[symbol]
        ok = left | wild
        if ok.bit_count() < 5:
            continue
        while left:
            mask = left & -left
            while True:
                grown = (
                    mask | mask << ROWS | mask >> ROWS | (mask & _NOT_BOTTOM) << 1 | (mask & _NOT_TOP) >> 1
                ) & ok
                if grown == mask:
                    break
                mask = grown
            left &= ~mask
            size = mask.bit_count()
            if size >= 5:
                found.append((symbol, size, mask))
    return found


def cells_of(mask):
    """Cell indexes of a mask, left to right, top to bottom."""
    out = []
    while mask:
        low = mask & -mask
        out.append(low.bit_length() - 1)
        mask ^= low
    return out


def board_json(grid):
    return [[SYM[c] for c in grid[i:i + ROWS]] for i in range(0, CELLS, ROWS)]


def beast_json(slot, hp, full=None):
    return {"slot": slot, "symbol": NAMES[SLOT_SYMBOL[slot]], "hp": hp, "maxHp": full or FULL_HP[slot]}


# --- one spin ----------------------------------------------------------------------------------------------------
class Spin:
    """What one spin did. Money in tenths, multiplier included, uncapped."""

    __slots__ = ("win", "clusters", "prizes", "tumbles", "kills", "strikes", "feature", "added", "mult", "best")

    def __init__(self, mult):
        self.win = self.clusters = self.prizes = self.tumbles = self.strikes = self.added = self.best = 0
        self.kills = [0, 0, 0, 0]
        self.feature = None
        self.mult = mult


def play_spin(table, grid, hp, mult, emit, room=HUGE, beasts=True, rewards=None, per_kill=0, season_share=None,
              spins_left=0, rnd=random.random):
    """core.h `spin`, from the dealt board on. Changes `grid` and `hp` in place.

    season_share: paid spin - the first SNAIL draws HEAD COUNT (that share) or GILT TRIP, a later one pays its prize.
    spins_left: season - how many spins may still be added before the 30th. room: what is left below the cap, for
    the running total on screen (tenths).
    """
    out = Spin(mult)
    refill, clump = table["refill"], table.get("clump", 0)
    total = table["refill_total"]
    while True:
        dead = []
        # --- clear until nothing pays
        while True:
            found = clusters(grid)
            if not found:
                break
            out.tumbles += 1
            gone, step, wins = 0, 0, []
            for symbol, size, mask in found:
                pay = PAY10[symbol][size]
                step += pay
                gone |= mask
                wins.append(pay)
            step *= mult
            out.win += step
            out.clusters += step
            if step > out.best:
                out.best = step
            if emit is not mute:
                emit("winInfo", totalWin=step * 10, wins=[
                    {"symbol": NAMES[symbol], "clusterSize": size, "win": pay * mult * 10,
                     "positions": [POS[i] for i in cells_of(mask)],
                     "meta": {"globalMult": mult, "winWithoutMult": pay * 10}}
                    for (symbol, size, mask), pay in zip(found, wins)
                ])
            struck = None
            if beasts:
                struck = damage(found, hp, dead, table["strike"], emit, rnd)
            if emit is not mute:
                emit("updateTumbleWin", amount=min(out.win, room) * 10)
            if struck:
                slot, left = struck
                out.strikes += 1
                emit("strikeOut", slot=slot, symbol=NAMES[SLOT_SYMBOL[slot]], damage=left, hp=0)
            # --- the cleared cells leave, the rest fall, new ones enter on top
            new = []
            for reel in range(REELS):
                start = reel * ROWS
                holes = gone >> start & 31
                if not holes:
                    new.append([])
                    continue
                keep = [grid[start + row] for row in range(ROWS) if not holes >> row & 1]
                fresh = [bisect_right(refill, rnd() * total) for _ in range(ROWS - len(keep))]
                if clump:  # max-win books only
                    below = keep[0] if keep else fresh[-1]
                    for k in range(len(fresh) - 1, -1, -1):
                        if below != W and rnd() < clump:
                            fresh[k] = below
                        below = fresh[k]
                grid[start:start + ROWS] = fresh + keep
                new.append([SYM[c] for c in fresh])
            if emit is not mute:
                emit("tumbleBoard", explodingSymbols=[POS[i] for i in cells_of(gone)], newSymbols=new)
        if not dead:
            break
        # --- the board has settled: rewards in the order the beasts fell
        changed = False
        for slot in dead:
            out.kills[slot] += 1
            hp[slot] = FULL_HP[slot]
            if per_kill:
                mult += per_kill
                emit("updateGlobalMult", globalMult=mult)
            changed |= give_reward(slot, rewards[slot], grid, mult, out, emit, room, season_share, spins_left, rnd)
            emit("beastSpawn", beasts=[beast_json(slot, FULL_HP[slot])])
        if not changed:
            break
    out.mult = mult
    return out


def damage(found, hp, dead, strike, emit, rnd):
    """10 per cleared cell to the matching beast, slots 0 to 5; a beast already down takes nothing until it is
    replaced. Then one beast (not a boss) hit this step and left with 30 or less may be struck out.
    Returns (slot, health it had left) or None. New dead slots are appended in order."""
    sums = [0] * 6
    for symbol, size, _ in found:
        sums[SYMBOL_SLOT[symbol]] += size * DAMAGE
    hits, weak = [], []
    for slot, hurt in enumerate(sums):
        if not hurt or hp[slot] <= 0:
            continue
        left = hp[slot] = max(0, hp[slot] - hurt)
        hits.append({"slot": slot, "symbol": NAMES[SLOT_SYMBOL[slot]], "damage": hurt, "hp": left})
        if slot < 4:
            if not left:
                dead.append(slot)
            elif left <= STRIKE_MAX_HP:
                weak.append(slot)
    if hits:
        emit("beastDamage", hits=hits)
    if weak and rnd() < strike:
        slot = weak[int(rnd() * len(weak))]
        left, hp[slot] = hp[slot], 0
        dead.append(slot)
        return slot, left
    return None


def give_reward(slot, table, grid, mult, out, emit, room, season_share, spins_left, rnd):
    """One defeated beast's reward. Returns True when it changed the board."""
    name, weights = NAMES[SLOT_SYMBOL[slot]], table["weights"]
    other = weights[4]
    if other and (out.feature if season_share is not None else out.added >= spins_left):
        weights = weights[:4] + (0,)  # one feature per paid spin; no extra spin past the 30th
    total = sum(weights)
    kind = pick(weights, total, rnd) if total > 0 else 3
    if kind == 0 or kind == 2:
        low, high = table["wild_n"] if kind == 0 else table["sym_n"]
        to = W if kind == 0 else TRANSFORM[slot]
        free = [i for i, c in enumerate(grid) if c != W and c != to]
        spots = sorted(random.sample(free, min(len(free), low + int(rnd() * (high - low + 1)))))
        for i in spots:
            grid[i] = to
        emit("beastReward", slot=slot, symbol=name, reward="wild" if kind == 0 else "symbols", toSymbol=NAMES[to],
             positions=[POS[i] for i in spots])
        return True
    if kind == 1:
        corner = int(rnd() * (REELS - 1)) * ROWS + int(rnd() * (ROWS - 1))
        spots = [corner, corner + 1, corner + ROWS, corner + ROWS + 1]
        for i in spots:
            grid[i] = W
        emit("beastReward", slot=slot, symbol=name, reward="bigWild", toSymbol="W", positions=[POS[i] for i in spots])
        return True
    if kind == 3:
        low, high = table["prize_x"]
        plain = 10 * (low + int(rnd() * (high - low + 1)))
        out.win += plain * mult
        out.prizes += plain * mult
        emit("beastReward", slot=slot, symbol=name, reward="prize", prize=plain * mult * 10, prizeWithoutMult=plain * 10)
        emit("updateTumbleWin", amount=min(out.win, room) * 10)
        return False
    if season_share is not None:
        out.feature = "season" if rnd() < season_share else "gold"
        emit("beastReward", slot=slot, symbol=name, reward=out.feature)
        return False
    add = min(table["add"], spins_left - out.added)
    out.added += add
    emit("beastReward", slot=slot, symbol=name, reward="addSpins", spins=add)
    return False


def boss_stage(hurt):
    """0 to 4 from the damage a boss has taken."""
    return sum(hurt >= need for need in BOSS_STAGES)


def boss_prizes(hp, emit):
    """The highest stage each boss reached, LION first, never multiplied. Returns tenths."""
    total = 0
    for slot in (4, 5):
        hurt = FULL_HP[slot] - hp[slot]
        stage = boss_stage(hurt)
        if stage:
            total += BOSS_TENTHS[stage]
            emit("bossPrize", boss="LION" if slot == 4 else "OWL", slot=slot, damage=hurt, stage=stage,
                 prize=BOSS_TENTHS[stage] * 10)
    return total


# --- features ----------------------------------------------------------------------------------------------------
def play_season(setup, table, rewards, max_spins, emit, begin, settle, close, watch=None):
    """core.h `freeGame`. begin(spin number, total) opens a spin; settle(win, retrigger) books it and returns True
    once the round is capped; close(boss tenths) books the bosses at the end."""
    hp, mult, total, played = list(FULL_HP), setup["mult"], setup["spins"], 0
    emit("beastSpawn", beasts=[beast_json(s, hp[s]) for s in range(6)])
    emit("updateGlobalMult", globalMult=mult)
    while played < total:
        played += 1
        room = begin(played, total)
        grid = deal_board(table)
        emit("reveal", board=board_json(grid), gameType="freegame", anticipation=FLAT)
        spin = play_spin(table, grid, hp, mult, emit, room, rewards=rewards, per_kill=setup["per_kill"],
                         spins_left=max_spins - total)
        mult = spin.mult
        total += spin.added
        if watch:
            watch(spin)
        if settle(spin.win, (total, spin.added) if spin.added else None):
            return hp, mult, played
    close(boss_prizes(hp, emit))
    return hp, mult, played


def play_gold(setup, table, emit, begin, settle, watch=None):
    """core.h `bonusGame`: no beasts; a page that wins doubles the multiplier of the next one."""
    mult, now, spins = setup["mult"], setup["mult"], setup["spins"]
    emit("updateGlobalMult", globalMult=mult)
    pages = 0
    for page in range(1, spins + 1):
        room = begin(page, spins)
        if mult != now:
            emit("updateGlobalMult", globalMult=mult)
            now = mult
        grid = deal_board(table)
        emit("reveal", board=board_json(grid), gameType="freegame", anticipation=FLAT)
        spin = play_spin(table, grid, None, mult, emit, room, beasts=False)
        if spin.win:
            pages += 1
            mult *= 2
        if watch:
            watch(spin)
        if settle(spin.win, None):
            break
    return pages, mult
