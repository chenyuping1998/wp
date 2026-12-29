"""Pure rules of Sold to the Swan on integer cells. No SDK state in here: the gamestate and design/natural_check.py
call the same functions, so what is cross-checked against swan.cpp is what writes the books.

grid[reel][row], row 0 = top. Money is in tenths of the bet. `emit(type, **fields)` receives the SPEC section 4 events;
pass `mute` to play without them.
"""

import random
from bisect import bisect_right
from itertools import accumulate

from game_config import (
    H5, NAMES, P, PAY10, PAYLINES, RESERVE_SPINS, RESERVE_TARGET, RETRIGGER, S, SALE_MAX_STEPS, SALE_OPEN,
    SALE_TARGET, STICK, SYMBOL_WEIGHTS, W,
)

_CUM_ALL = tuple(accumulate(SYMBOL_WEIGHTS))
_CUM_HIGH = tuple(accumulate(SYMBOL_WEIGHTS[H5:]))  # the sale deals no A K Q J


def mute(_type, **_fields):
    """Event sink that drops everything."""


# --- drawing -----------------------------------------------------------------------------------------------------
def deal(below, high_only=False, rnd=random.random):
    """One plain cell; `below` is the cell under it (None at the bottom). WILD, PADDLE and SCATTER are never copied."""
    if below is not None and below < W and rnd() < STICK:
        return below
    if high_only:
        return H5 + min(bisect_right(_CUM_HIGH, rnd() * _CUM_HIGH[-1]), len(_CUM_HIGH) - 1)
    return min(bisect_right(_CUM_ALL, rnd() * _CUM_ALL[-1]), W)


def deal_column(high_only=False):
    """Four cells, dealt from the bottom up."""
    column, below = [0] * 4, None
    for row in (3, 2, 1, 0):
        below = column[row] = deal(below, high_only)
    return column


def draw_digit(weights, lowest):
    """A digit from `lowest` to 9 by weight. Digits never come from a strip."""
    x = random.random() * sum(weights[lowest:])
    for digit in range(lowest, 10):
        x -= weights[digit]
        if x < 0:
            return digit
    return 9


def draw_scatter_reels(probability, count=None):
    """Which reels carry a scatter: independent per reel, conditioned on `count` (a set of allowed totals)."""
    while True:
        reels = [random.random() < probability for _ in range(5)]
        if count is None or sum(reels) in count:
            return reels


def draw_board(table, scatter_count=None):
    """Opening board of a spin: plain cells, at most one paddle and one scatter per reel."""
    forced = random.choices(range(5), weights=table["chip"])[0] if table["force"] else -1
    scatters = draw_scatter_reels(table["scatter"], scatter_count)
    grid, scatter_cells = [], []
    for reel in range(5):
        column, paddle = deal_column(), -1
        if reel == forced or random.random() < table["chip"][reel]:
            paddle = random.randrange(4)
            column[paddle] = P
        if scatters[reel]:
            row = random.randrange(4)
            while row == paddle:
                row = random.randrange(4)
            column[row] = S
            scatter_cells.append((reel, row))
        grid.append(column)
    return grid, scatter_cells


def draw_trigger_board(scatters):
    """The paid spin of a bought feature: exactly `scatters` SCATTERs, no paddle, no line win."""
    while True:
        grid = [deal_column() for _ in range(5)]
        cells = [(reel, random.randrange(4)) for reel in sorted(random.sample(range(5), scatters))]
        for reel, row in cells:
            grid[reel][row] = S
        if not line_wins(grid)[0]:
            return grid, cells


def anticipation(scatter_cells, trigger=2):
    """SDK meaning: 1, 2, 3... on every reel after the one that carries the 2nd scatter, else 0."""
    out = [0] * 5
    reels = sorted(reel for reel, _ in scatter_cells)
    if len(reels) >= trigger:
        for step, reel in enumerate(range(reels[trigger - 1] + 1, 5), start=1):
            out[reel] = step
    return out


# --- rules -------------------------------------------------------------------------------------------------------
def line_wins(grid):
    """(total tenths, [(line index, symbol, count, tenths)]). A line stops at SCATTER; WILD stands for the rest."""
    total, wins = 0, []
    for index, rows in enumerate(PAYLINES):
        symbol, count = -1, 0
        for reel in range(5):
            cell = grid[reel][rows[reel]]
            if cell == W:
                count += 1
            elif cell == S:
                break
            elif symbol < 0:
                symbol = cell
                count += 1
            elif cell == symbol:
                count += 1
            else:
                break
        if count < 3:
            continue
        if symbol < 0:
            symbol = W
        pay = PAY10[symbol][count]
        if pay:
            total += pay
            wins.append((index, symbol, count, pay))
    return total, wins


def raise_paddles(grid, digits, d1, d2, floor1, floor2, emit):
    """Every PADDLE on the board opens its reel's digit (or adds 1, max 9) and becomes WILD. Returns how many."""
    raised = []
    for reel in range(5):
        for row in range(4):
            if grid[reel][row] == P:
                grid[reel][row] = W
                if not digits[reel]:
                    digits[reel] = draw_digit(d1, floor1) if reel == 0 else draw_digit(d2, floor2)
                    kind = "open"
                else:
                    digits[reel] = min(9, digits[reel] + 1)
                    kind = "raise"
                raised.append({"reel": reel, "row": row, "digit": digits[reel], "kind": kind})
    if raised:
        emit("paddleRaise", paddles=raised, digits=list(digits))
    return len(raised)


def emit_wins(total, wins, running, emit):
    """winInfo (before the multiplier) and the running total of this spin or sale."""
    emit(
        "winInfo",
        totalWin=total * 10,
        wins=[
            {
                "symbol": NAMES[symbol],
                "kind": count,
                "win": pay * 10,
                "positions": [{"reel": reel, "row": PAYLINES[index][reel]} for reel in range(count)],
                "meta": {"lineIndex": index},
            }
            for index, symbol, count, pay in wins
        ],
    )
    emit("updateTumbleWin", amount=running * 10)


def push_row(grid, refill, emit, high_only=False):
    """The bottom row leaves, the rest moves down one, a new row enters at row 0 (paddles possible, no scatter)."""
    for reel in range(5):
        column = grid[reel]
        column[3], column[2], column[1] = column[2], column[1], column[0]
        column[0] = P if random.random() < refill[reel] else deal(column[1], high_only)
    emit("rowPush", newRow=[symbol_json(grid[reel][0]) for reel in range(5)])


def read_bid(digits):
    """(how many digits count, their value): read from reel 1 to the first closed bidder."""
    length, value = 0, 0
    while length < 5 and digits[length]:
        value = value * 10 + digits[length]
        length += 1
    return length, value


def symbol_json(cell):
    """{"name"} plus the SDK's flag for WILD and SCATTER."""
    if cell == S:
        return {"name": "S", "scatter": True}
    if cell == W:
        return {"name": "W", "wild": True}
    return {"name": NAMES[cell]}


def reveal_fields(grid, game_type, tease):
    """`reveal` payload."""
    return {"board": [[symbol_json(c) for c in column] for column in grid], "gameType": game_type, "anticipation": tease}


# --- one spin (base game, or one free spin of RISING RESERVE) ------------------------------------------------------
def play_spin(table, lowest, grid, emit, on_raise=None):
    """swan.cpp `spin`, from the dealt board on. Returns a dict; `win` is uncapped tenths."""
    digits, line, pushes, bids = [0] * 5, 0, 0, 0
    d1, d2 = table["d1"], table["d2"]
    while True:
        raised = raise_paddles(grid, digits, d1, d2, lowest, lowest, emit)
        if raised:
            bids += raised
            if on_raise:
                on_raise(raised)
        total, wins = line_wins(grid)
        if not total:
            break
        line += total
        pushes += 1
        emit_wins(total, wins, line, emit)
        push_row(grid, table["refill"], emit)
    asleep = woke = False
    if line and not digits[0] and any(digits):
        asleep = True
        woke = random.random() < table["wake"]
        if woke:
            digits[0] = draw_digit(d1, lowest)
        emit("swanCall", woke=woke, digit=digits[0], digits=list(digits))
    length, value = read_bid(digits)
    win = line * value if length else line
    if line and length:
        emit("bidRead", digits=list(digits), length=length, value=value, lineWin=line * 10, amount=win * 10)
    return {"win": win, "line": line, "length": length, "value": value, "digits": digits, "pushes": pushes,
            "bids": bids, "asleep": asleep, "woke": woke}


# --- WHITE GLOVE SALE ----------------------------------------------------------------------------------------------
def play_sale(table, start, emit, game_type):
    """swan.cpp `fb`: one continuous session. Returns a dict; `win` is uncapped tenths."""
    grid = [deal_column(high_only=True) for _ in range(5)]
    digits = [0] * 5
    d1, d2 = table["d1"], table["d2"]
    for reel in range(SALE_OPEN):
        digits[reel] = draw_digit(d1, start) if reel == 0 else draw_digit(d2, 1)
    emit("saleStart", target=SALE_TARGET, digits=list(digits), reserveStart=start)
    emit("reveal", **reveal_fields(grid, game_type, [0] * 5))
    line = count = pushes = bids = 0
    while True:
        bids += raise_paddles(grid, digits, d1, d2, start, 1, emit)
        total, wins = line_wins(grid)
        if total:
            line += total
            count += len(wins)
            emit_wins(total, wins, line, emit)
            emit("saleCount", count=count, target=SALE_TARGET, added=len(wins))
        if count >= SALE_TARGET or pushes >= SALE_MAX_STEPS:
            break
        pushes += 1
        push_row(grid, table["q"], emit, high_only=True)
    length, value = read_bid(digits)
    win = line * value
    if line:
        emit("bidRead", digits=list(digits), length=length, value=value, lineWin=line * 10, amount=win * 10)
    return {"win": win, "line": line, "length": length, "value": value, "digits": digits, "pushes": pushes,
            "bids": bids, "count": count}


# --- RISING RESERVE --------------------------------------------------------------------------------------------------
def play_reserve(table, start, emit, begin_spin, settle, watch=None):
    """swan.cpp `fa`. `begin_spin(total)` announces a spin; `settle(win)` books it and returns True once capped.
    The lowest number moves only between spins: a digit always uses the reserve the spin started with."""
    reserve, meter, total, played = start, [0], RESERVE_SPINS, 0

    def count_paddles(raised):
        if reserve < 9:
            meter[0] += raised
            emit("reserveCount", count=meter[0], target=RESERVE_TARGET)

    while played < total:
        begin_spin(total)
        played += 1
        grid, scatters = draw_board(table)
        emit("reveal", **reveal_fields(grid, "freegame", anticipation(scatters)))
        result = play_spin(table, reserve, grid, emit, on_raise=count_paddles)
        capped = settle(result["win"])
        if watch:
            watch(result, scatters, reserve)
        if capped:
            break
        if len(scatters) >= 2:
            total += RETRIGGER[len(scatters)]
            emit("freeSpinRetrigger", totalFs=total, positions=positions(scatters))
        while meter[0] >= RESERVE_TARGET and reserve < 9:
            reserve += 1
            meter[0] = meter[0] - RESERVE_TARGET if reserve < 9 else 0
            emit("reserveUp", reserve=reserve, count=meter[0], target=RESERVE_TARGET)
    return {"spins": played, "reserve": reserve}


def positions(cells):
    """Cells as event positions."""
    return [{"reel": reel, "row": row} for reel, row in cells]
