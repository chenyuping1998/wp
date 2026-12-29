"""Dragon Tide custom events (reference-game names)."""

BOARD_MULT_INFO = "boardMultiplierInfo"


def _cents(gamestate, amount: float) -> int:
    return int(round(min(amount, gamestate.config.wincap) * 100))


def board_mult_info_event(gamestate, pearls: list, eye_sum: int, board_mult: int, tumble_win: float, total_win: float):
    """Pearl settlement on a spin that had a tumble win.

    pearls: [{"reel", "row", "value"}] in reveal order (reel left->right, row top->bottom; row is padded).
    eye_sum: the pearls' sum. board_mult: base game -> eye_sum; free game -> TOTAL after this sum joined.
    """
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": BOARD_MULT_INFO,
            "multInfo": {
                "positions": [{"reel": p["reel"], "row": p["row"], "multiplier": p["value"]} for p in pearls],
            },
            "eyeSum": int(eye_sum),
            "winInfo": {
                "tumbleWin": _cents(gamestate, tumble_win),
                "boardMult": int(board_mult),
                "totalWin": _cents(gamestate, total_win),
            },
        }
    )
