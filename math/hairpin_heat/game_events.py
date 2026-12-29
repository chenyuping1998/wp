"""Hairpin Heat specific events.

Declare these to the event validator with:
    --allow-event carReel,duelReel,duelProgress,duelSpin

duelReel / duelProgress / duelSpin keep the source game's names and fields (new-games/hairpin-heat/SPEC.md §6).
Amounts are x100 integers. Row indices include the padding row when the config
runs with padding (row 1 == top visible row), like every SDK event.
"""

from src.events.event_constants import EventConstants

CAR_REEL = "carReel"
DUEL_REEL = "duelReel"
DUEL_PROGRESS = "duelProgress"
DUEL_SPIN = "duelSpin"


def _row_offset(gamestate) -> int:
    return 1 if gamestate.config.include_padding else 0


def _cells(gamestate, cells: list) -> list:
    offset = _row_offset(gamestate)
    return [{"reel": int(c["reel"]), "row": int(c["row"]) + offset} for c in cells]


def car_reel_event(gamestate, car: dict) -> None:
    """A car: it lands on `row`, drives down through `cells` (landing cell first,
    bottom cell last) and every one of them becomes WILD x `multiplier`."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": CAR_REEL,
            "reel": int(car["reel"]),
            "row": int(car["row"]) + _row_offset(gamestate),
            "multiplier": int(car["multiplier"]),
            "cells": _cells(gamestate, car["cells"]),
        }
    )


def duel_reel_event(gamestate, duel: dict, expanded: bool) -> None:
    """A HEAD TO HEAD (`VS`) or a `KILL` reel. `multiplier` is the winner's; the
    loser's is the client's own draw. `expanded` false: the symbol stays small
    and nothing is played (no winning line reaches the reel)."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": DUEL_REEL,
            "reel": int(duel["reel"]),
            "symbol": duel["symbol"],
            "multiplier": int(duel["multiplier"]),
            "expanded": bool(expanded),
        }
    )


def duel_progress_event(gamestate, added: list, points: int) -> None:
    """Super free game: cells this board's cars covered (the meter shows points % duel_step)."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": DUEL_PROGRESS,
            "added": len(added),
            "points": int(points),
            "positions": _cells(gamestate, added),
        }
    )


def duel_spin_event(gamestate, count: int, kills: int) -> None:
    """The next board is an extra board: no spin is used, only KILL symbols land."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": DUEL_SPIN,
            "count": int(count),
            "level": int(count),
            "kills": int(kills),
        }
    )


def bounty_trigger_event(gamestate, bonus_type: str) -> None:
    """freeSpinTrigger with the feature kind: "FG" (3 scatters) or "SFG" (4)."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": EventConstants.FREESPINTRIGGER.value,
            "totalFs": int(gamestate.tot_fs),
            "positions": _cells(gamestate, gamestate.scatter_cells()),
            "bonusType": bonus_type,
        }
    )


def retrigger_event(gamestate, positions: list) -> None:
    """More spins: from scatters in the free game (their cells), or from the
    meter in the super free game (no cells)."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": EventConstants.FREESPINRETRIGGER.value,
            "totalFs": int(gamestate.tot_fs),
            "positions": _cells(gamestate, positions),
        }
    )
