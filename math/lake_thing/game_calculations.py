"""Pure rules of the lake (internal: lake_thing) on integer cells. No SDK state, no random numbers in here: a spin is a
function of its opening board and of the cells that are dealt into the holes, so the same code replays a prototype dump,
checks itself and writes the books.

grid[reel][row], 6 x 4, row 0 = top. Cells: 0-9 a paying symbol (H1..H5, L1..L5), SCATTER, BREAD + v, JAM + n.
Money is in tenths of the bet, uncapped. `emit(type, **fields)` receives the EVENTS.md events; pass `mute` to play
without them. `refill(reel, count, kind)` returns `count` new cells listed from the top down, kind "tumble" or "stir".

How SPEC.md section 4 was read (written before the prototype was opened):
 R1  ways: from reel 1, the longest run of reels that hold the symbol; 3 or more pay. One payment per symbol: pay x the
     product of its counts. BREAD, JAM and SCATTER hold a place and match nothing. There is no WILD.
 R2  a step pays every winning symbol, then ALL cells of those symbols leave, on every reel, paying or not. What is left
     falls, the holes are filled on top, and the board is read again.
 R3  a reel is open when it holds BREAD now, or (HOLD STILL) when an earlier spin or the feature's start opened it.
 R4  the lake stirs at most once a spin, only when nothing pays: every closed reel whose two neighbours are open (so
     reels 2-5 only) loses all its paying symbols at the same time; JAM and SCATTER stay and fall. Then back to R2.
     A gap that appears later is left alone. A gap reel has no BREAD by definition.
 R5  JAM bursts once, after everything has settled: every JAM adds its n to each BREAD in its 3x3, diagonals included,
     cut at the edges. Bursts add up. JAM neither pays nor leaves.
 R6  a reel's number is the sum of its BREAD. In HOLD STILL an open reel without BREAD this spin counts 1.
 R7  neighbouring open reels are one segment. One reel long: number x 0.1. Two or more: the product. HOLD STILL: a
     segment without any BREAD this spin pays nothing; a segment of two reels with one BREAD pays v x 1, not v x 0.1.
     Segments are added.
 R8  THIS BIG: six numbers start at 1 and are always open, so nothing stirs. After the board has settled and the JAM has
     burst, every BREAD adds 1 to its reel and 1 more for each JAM that touched it (BREAD is worth 1 there and every JAM
     adds 1, whatever is written on it). The ways win of each spin is paid as usual; the product is paid once, at the end.
 R9  HOLD STILL: reels opened during a spin are open for the gap test of that same spin and of all later ones.
 R10 the triggering spin is played out (R2-R7) and paid first; the number of SCATTERs is the one on the opening board.
 R11 the 25,000x limit is tested when a spin is settled, never inside a chain. THIS BIG: its product can only grow, so the
     feature ends as soon as what the round has won plus the product reaches the limit. (SPEC does not say; the payout is
     the same as playing on.)
"""

from game_config import BREAD, JAM, NAMES, PAY10, REELS, ROWS, SCATTER, WINCAP

CAP10 = WINCAP * 10
CLOSED = (False,) * REELS
# Event fragments are shared, never edited after they are emitted: books stay small in memory.
SYM = {code: {"name": name} for code, name in enumerate(NAMES)}
SYM[SCATTER] = {"name": "S", "scatter": True}
POS = [[{"reel": reel, "row": row} for row in range(ROWS)] for reel in range(REELS)]


def mute(_type, **_fields):
    """Event sink that drops everything."""


# --- reading a board -----------------------------------------------------------------------------------------------
def is_plain(cell):
    return cell < SCATTER


def is_bread(cell):
    return BREAD < cell < JAM


def is_jam(cell):
    return cell > JAM


def ways(grid):
    """[(symbol, kind, ways, tenths)] in paytable order."""
    found = []
    for symbol in {c for c in grid[0] if is_plain(c)}:
        kind, count = 0, 1
        for column in grid:
            here = column.count(symbol)
            if not here:
                break
            kind += 1
            count *= here
        if kind >= 3:
            found.append((symbol, kind, count, PAY10[symbol][kind] * count))
    return sorted(found)


def bread(grid):
    """The sum of the BREAD on every reel (0 = none)."""
    return [sum(c - BREAD for c in column if is_bread(c)) for column in grid]


def gaps(grid, opened=CLOSED):
    """Closed reels between two open ones."""
    now = [opened[r] or any(map(is_bread, grid[r])) for r in range(REELS)]
    return [r for r in range(1, REELS - 1) if not now[r] and now[r - 1] and now[r + 1]]


def burst(grid):
    """Every JAM bursts, reel by reel, top to bottom. Changes the BREAD in place; returns the event's `jars`."""
    jars = []
    for reel in range(REELS):
        for row in range(ROWS):
            if not is_jam(grid[reel][row]):
                continue
            add, hits = grid[reel][row] - JAM, []
            for r in range(max(0, reel - 1), min(REELS, reel + 2)):
                for w in range(max(0, row - 1), min(ROWS, row + 2)):
                    if is_bread(grid[r][w]):
                        grid[r][w] += add
                        assert grid[r][w] < JAM, "BREAD value does not fit its code"
                        hits.append({"reel": r, "row": w, "value": grid[r][w] - BREAD})
            jars.append({"reel": reel, "row": row, "value": add, "hits": hits})
    return jars


def segments(numbers, has_bread):
    """[(first reel, last reel, values, product, tenths)] of the runs of open reels (number > 0)."""
    out, start = [], None
    for reel in range(REELS + 1):
        if reel < REELS and numbers[reel]:
            start = reel if start is None else start
        elif start is not None:
            values, product = list(numbers[start:reel]), 1
            for value in values:
                product *= value
            tenths = 0
            if any(has_bread[start:reel]):
                tenths = product if len(values) == 1 else product * 10
            out.append((start, reel - 1, values, product, tenths))
            start = None
    return out


# --- events --------------------------------------------------------------------------------------------------------
def cell_json(cell):
    if cell in SYM:
        return SYM[cell]
    SYM[cell] = {"name": "B", "value": cell - BREAD} if is_bread(cell) else {"name": "J", "value": cell - JAM}
    return SYM[cell]


def board_json(grid):
    return [[cell_json(c) for c in column] for column in grid]


# --- one spin ------------------------------------------------------------------------------------------------------
class Spin:
    """What one spin did. Money in tenths, uncapped."""

    __slots__ = ("ways", "lake", "steps", "stirred", "filled", "jars", "empty", "numbers", "opened", "segments", "grid",
                 "best", "raised")

    def __init__(self, grid):
        self.grid = grid
        self.ways = self.lake = self.steps = self.jars = self.empty = self.best = self.raised = 0
        self.stirred, self.filled, self.numbers, self.opened, self.segments = [], [], [0] * REELS, [False] * REELS, []

    @property
    def win(self):
        return self.ways + self.lake


def play_spin(grid, refill, emit=mute, game_type="basegame", opened=CLOSED, backs=None, room=1 << 60, anticipation=None):
    """One spin from its opening board on. Changes `grid` in place.

    opened: HOLD STILL, reels opened before this spin. backs: THIS BIG, the six numbers so far (raised in place; the spin
    itself then pays its ways only). room: what is left below the cap, for the running total on screen."""
    out, held = Spin(grid), (True,) * REELS if backs is not None else opened

    def lake():
        """The number over every reel right now: 0 = nothing there, 1 in HOLD STILL = open but no BREAD this spin."""
        now = bread(grid)
        if backs is not None:
            return [a + b for a, b in zip(backs, now)]
        return [value or int(was) for value, was in zip(now, opened)]

    def drop(leaving, kind):
        """`leaving(cell)` cells go, the rest fall, new cells enter on top. Returns the event fields."""
        gone, new = [], []
        for reel in range(REELS):
            column = grid[reel]
            rows = [row for row in range(ROWS) if leaving(reel, column[row])]
            fresh = list(refill(reel, len(rows), kind)) if rows else []
            assert len(fresh) == len(rows) and SCATTER not in fresh, (kind, reel, rows, fresh)
            gone += [POS[reel][row] for row in rows]
            new.append([cell_json(c) for c in fresh])
            grid[reel] = fresh + [column[row] for row in range(ROWS) if row not in rows]
        return {"explodingSymbols": gone, "newSymbols": new, "lake": lake()}

    if emit is not mute:
        emit("reveal", board=board_json(grid), gameType=game_type, anticipation=anticipation or [0] * REELS, lake=lake())
    while True:
        found = ways(grid)
        if found:
            step, paid = sum(w[3] for w in found), {w[0] for w in found}
            out.ways += step
            out.steps += 1
            out.best = max(out.best, step)
            if emit is not mute:
                emit("winInfo", totalWin=step * 10, wins=[
                    {"symbol": NAMES[symbol], "kind": kind, "ways": count, "win": pay * 10,
                     "positions": [POS[r][w] for r in range(kind) for w in range(ROWS) if grid[r][w] == symbol]}
                    for symbol, kind, count, pay in found
                ])
                emit("updateTumbleWin", amount=min(out.ways, room) * 10)
            fields = drop(lambda _reel, cell: cell in paid, "tumble")
            emit("tumbleBoard", **fields)
            continue
        holes = [] if out.stirred else gaps(grid, held)
        if not holes:
            break
        out.stirred = holes
        fields = drop(lambda reel, cell: reel in holes and is_plain(cell), "stir")
        out.filled = [r for r in holes if any(map(is_bread, grid[r]))]
        emit("lakeStir", reels=holes, **fields)

    jars = burst(grid)
    now = bread(grid)
    if jars:
        out.jars, out.empty = len(jars), sum(not jar["hits"] for jar in jars)
        emit("jamBurst", jars=jars, lake=lake())
    if backs is not None:
        out.raised = sum(now)
        for reel, value in enumerate(now):
            backs[reel] += value
        out.numbers, out.opened = list(backs), [True] * REELS
        emit("backsGrow", added=now, lake=list(backs), product=product_of(backs))
        return out
    out.numbers = lake()
    out.opened = [n > 0 for n in out.numbers]
    out.segments = segments(out.numbers, now)
    out.lake = sum(s[4] for s in out.segments)
    if out.lake:
        emit_lake_pay(out.segments, emit)
        emit("updateTumbleWin", amount=min(out.win, room) * 10)
    return out


def product_of(numbers):
    out = 1
    for n in numbers:
        out *= n
    return out


def emit_lake_pay(found, emit):
    emit("lakePay", amount=sum(s[4] for s in found) * 10, segments=[
        {"from": first, "to": last, "values": values, "product": product, "amount": tenths * 10}
        for first, last, values, product, tenths in found
    ])


# --- features ------------------------------------------------------------------------------------------------------
def play_hold_still(spins, opened, board, refill, emit, begin, settle, watch=None):
    """FG A. `board(opened)` deals an opening board, `refill` as in play_spin, `begin(number, total)` opens a spin and
    returns the room below the cap, `settle(tenths)` books it and returns True once the round is capped."""
    opened = list(opened)
    for number in range(1, spins + 1):
        room = begin(number, spins)
        spin = play_spin(board(), refill, emit, "freegame", opened=opened, room=room)
        opened = spin.opened
        if watch:
            watch(spin)
        if settle(spin.win):
            break
    return opened


def play_this_big(spins, start, board, refill, emit, begin, settle, watch=None):
    """FG B. As above; the product of the six numbers is settled once, after the last spin (or when it reaches the cap)."""
    backs = [start] * REELS
    for number in range(1, spins + 1):
        room = begin(number, spins)
        spin = play_spin(board(), refill, emit, "freegame", backs=backs, room=room)
        if watch:
            watch(spin)
        if settle(spin.ways):
            return backs
        if product_of(backs) * 10 >= room - spin.ways:
            break
    emit_lake_pay(segments(backs, backs), emit)
    settle(product_of(backs) * 10)
    return backs
