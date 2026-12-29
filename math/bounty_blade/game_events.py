"""Bounty Blade specific events.

Declare these to the event validator with:
    --allow-event fireReel,duelReel,duelProgress,duelSpin

Names and fields are the reference format (new-games/bounty-blade/SPEC.md §6).
Amounts are x100 integers. Row indices include the padding row when the config
runs with padding (row 1 == top visible row), like every SDK event.
"""

from src.events.event_constants import EventConstants

FIRE_REEL = "fireReel"
DUEL_REEL = "duelReel"
DUEL_PROGRESS = "duelProgress"
DUEL_SPIN = "duelSpin"


def _row_offset(gamestate) -> int:
    return 1 if gamestate.config.include_padding else 0


def _cells(gamestate, cells: list) -> list:
    offset = _row_offset(gamestate)
    return [{"reel": int(c["reel"]), "row": int(c["row"]) + offset} for c in cells]


def fire_reel_event(gamestate, fire: dict) -> None:
    """A VOLLEY: the reel expands, shows its multiplier, then throws at `wilds`
    one by one in this order; each cell hit becomes WILD."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": FIRE_REEL,
            "reel": int(fire["reel"]),
            "multiplier": int(fire["multiplier"]),
            "wilds": _cells(gamestate, fire["wilds"]),
        }
    )


def duel_reel_event(gamestate, duel: dict, expanded: bool) -> None:
    """A DUEL (`VS`) or SLASH (`KILL`). `multiplier` is the winner's; the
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
    """Super free game: WILDs landed by this board's VOLLEYs (the meter shows points % 6)."""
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
    """The next board is a SLASH SPIN: no spin is used, only KILL symbols land."""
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
