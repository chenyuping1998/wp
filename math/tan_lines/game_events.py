"""Tan Lines (Aurum Tower machine) specific events.

Declare these to the event validator with:
    --allow-event wildTransfer,rallyPoints

Monetary amounts follow the book convention of x100 integer scaling. Row
indices are NOT padded: the game runs without padding symbols, so the reveal
board is exactly the 6x6 window and positions index into it directly.
"""

from src.events.event_constants import EventConstants

WILD_TRANSFER = "wildTransfer"
RALLY_POINTS = "rallyPoints"


def _board_symbol(gamestate, symbol, reel: int, row: int) -> dict:
    out = {"name": symbol.name}
    for flag in gamestate.config.special_symbols:
        if symbol.check_attribute(flag):
            out[flag] = True
    if symbol.name == "W":
        origin = gamestate.wild_from.get((reel, row))
        if origin:
            out["from"] = origin
    return out


def _bar_symbol(gamestate, entry: dict) -> dict:
    out = {"name": entry["name"]}
    for flag, names in gamestate.config.special_symbols.items():
        if entry["name"] in names:
            out[flag] = True
    if entry.get("from"):
        out["from"] = entry["from"]
    return out


def reveal_event(gamestate) -> None:
    """The final board, both as 36 cells and as the wide-reel blocks that drew it.

    `board[reel][row]` is what positions and lines index into; every cell of a
    block repeats the block's symbol. `bars` is what the client draws: one entry
    per wide reel, `offset` rows of its first symbol cut off by the top edge.
    Both are post-conversion.
    """
    board = []
    for reel, column in enumerate(gamestate.board):
        board.append([_board_symbol(gamestate, column[row], reel, row) for row in range(len(column))])
    bars = []
    for bar in gamestate.bars:
        bars.append(
            {
                "reel": bar["reel"],
                "size": bar["size"],
                "offset": bar["offset"],
                "symbols": [_bar_symbol(gamestate, entry) for entry in bar["symbols"]],
            }
        )
    event = {
        "index": len(gamestate.book.events),
        "type": EventConstants.REVEAL.value,
        "board": board,
        "bars": bars,
        "paddingPositions": gamestate.reel_positions,
        "gameType": gamestate.gametype,
        "anticipation": gamestate.anticipation,
    }
    gamestate.book.add_event(event)


def wild_transfer_event(gamestate, positions: list) -> None:
    """Every person block the character tried to convert, with its outcome.

    `row` is the block's top row (negative when the block is cut by the top
    edge). In the base game this is only emitted when at least one block
    succeeded; in the free game on every spin that had a person on the board.
    """
    event = {
        "index": len(gamestate.book.events),
        "type": WILD_TRANSFER,
        "positions": [
            {
                "reel": p["reel"],
                "row": p["row"],
                "size": p["size"],
                "symbol": p["symbol"],
                "success": bool(p["success"]),
            }
            for p in positions
        ],
    }
    gamestate.book.add_event(event)


def rally_points_event(gamestate, added: int, points: int, positions: list) -> None:
    """Free game: WILD cells on this board become points (the vial shows points % 12)."""
    event = {
        "index": len(gamestate.book.events),
        "type": RALLY_POINTS,
        "added": int(added),
        "points": int(points),
        "positions": positions,
    }
    gamestate.book.add_event(event)


def fs_retrigger_points_event(gamestate) -> None:
    """+3 spins from a ladder step. Not scatter-driven, so positions is empty."""
    event = {
        "index": len(gamestate.book.events),
        "type": EventConstants.FREESPINRETRIGGER.value,
        "totalFs": int(gamestate.tot_fs),
        "positions": [],
    }
    gamestate.book.add_event(event)
