"""Yacht Party events (new-games/yacht-party/EVENTS.md is the contract).

Declare the custom ones to the event validator with:
    --allow-event scatterRespin,cardHook,balloonPick,levelUp,reelIn,spotlight,fireworks,
                  wildCollect,bonusRespins,seatDrop,champagneTower,boothCollect

Amounts are x100 integers. No padding rows (`paddingPositions: []`). Base and
FREE GAME boards are 5x3 `board[reel][row]`; the BONUS reveal is 5x4 with rows
0-2 = seats and row 3 = the booth.

Base game
    reveal          {board, paddingPositions: [], gameType: "basegame", anticipation[5]}
    winInfo         {totalWin, wins[]}   line wins of that board
    scatterRespin   {respin (1..), moves: [{reel, row, toRow, symbol}]}   the scatters
                    moving down this respin only (the ones that stay are not listed)
    cardHook        {reel, row, fromSymbol, toSymbol: "S1"|"S2"}   after the last board
    setWin          {amount, winLevel 1-5}
    setTotalWin     {amount}
    freeSpinTrigger {totalFs, positions, bonusType: "FREE"|"BONUS"}
FREE GAME
    balloonPick     {prizes: [... "end"]}
    freeSpinRetrigger {totalFs}
    levelUp         {wilds, multiplier}
    updateFreeSpin  {amount, total}
    reveal          {board (F with multiplier, W wild), gameType: "freegame", anticipation 0s}
    reelIn          {reel, fromSymbols[3], toSymbols[3]}
    spotlight       {cells: [{reel, row, fromSymbol, multiplier}]}
    fireworks       {cells: [{reel, row, fromSymbol, multiplier}]}
    wildCollect     {wilds: [{reel, row}], guests: [{reel, row, multiplier}], levelMultiplier, win}
    winInfo         line wins, then one collect entry (symbol "W", meta.wildCollect)
BONUS
    reveal          5x4 board at the start of the round
    bonusRespins    {respins}
    seatDrop        {guests: [{reel, row, multiplier}]}
    champagneTower  {reel, success, guests: [{reel, row, multiplier}] (doubled), booth? (doubled)}
    boothCollect    {reel, guests: [3 seats], booth}
    winInfo         one entry per booth with a value (symbol "BOOTH", row 3)
End
    setWin -> setTotalWin -> freeSpinEnd {amount, winLevel} -> finalWin {amount}
    wincap {amount}  the cap was reached; nothing else is played
"""

from src.events.event_constants import EventConstants

SCATTER_RESPIN = "scatterRespin"
CARD_HOOK = "cardHook"
BALLOON_PICK = "balloonPick"
LEVEL_UP = "levelUp"
REEL_IN = "reelIn"
SPOTLIGHT = "spotlight"
FIREWORKS = "fireworks"
WILD_COLLECT = "wildCollect"
BONUS_RESPINS = "bonusRespins"
SEAT_DROP = "seatDrop"
CHAMPAGNE_TOWER = "champagneTower"
BOOTH_COLLECT = "boothCollect"
CUSTOM_EVENTS = (SCATTER_RESPIN, CARD_HOOK, BALLOON_PICK, LEVEL_UP, REEL_IN, SPOTLIGHT, FIREWORKS,
                 WILD_COLLECT, BONUS_RESPINS, SEAT_DROP, CHAMPAGNE_TOWER, BOOTH_COLLECT)


def add(gamestate, type_: str, **fields) -> None:
    gamestate.book.add_event({"index": len(gamestate.book.events), "type": type_, **fields})


def cell(reel: int, row: int) -> dict:
    return {"reel": int(reel), "row": int(row)}


def symbol(gamestate, name: str, multiplier=None) -> dict:
    out = {"name": name}
    if name in gamestate.config.scatters:
        out["scatter"] = True
    elif name == gamestate.config.wild_name:
        out["wild"] = True
    if multiplier is not None:
        out["multiplier"] = int(multiplier)
    return out


# --------------------------------------------------------------------------- base
def base_reveal_event(gamestate, board: list) -> None:
    add(gamestate, EventConstants.REVEAL.value,
        board=[[symbol(gamestate, s) for s in column] for column in board],
        paddingPositions=[], gameType=gamestate.config.basegame_type,
        anticipation=gamestate.board_anticipation(board))


def scatter_respin_event(gamestate, respin: int, moved: list) -> None:
    """moved: [(reel, row, kind)] in reel order."""
    add(gamestate, SCATTER_RESPIN, respin=int(respin),
        moves=[{"reel": int(r), "row": int(w), "toRow": int(w) + 1, "symbol": k} for r, w, k in moved])


def card_hook_event(gamestate, reel: int, row: int, from_symbol: str, to_symbol: str) -> None:
    add(gamestate, CARD_HOOK, reel=int(reel), row=int(row), fromSymbol=from_symbol, toSymbol=to_symbol)


def win_info_event(gamestate, wins: list, total: int) -> None:
    add(gamestate, EventConstants.WIN_DATA.value, totalWin=int(total), wins=wins)


def set_win_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.SET_WIN.value, amount=int(amount), winLevel=gamestate.win_level(amount))


def set_total_win_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.SET_TOTAL_WIN.value, amount=int(amount))


def wincap_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.WINCAP.value, amount=int(amount))


def trigger_event(gamestate, total: int, cells: list, bonus_type: str) -> None:
    add(gamestate, EventConstants.FREESPINTRIGGER.value, totalFs=int(total),
        positions=[cell(r, w) for r, w in cells], bonusType=bonus_type)


def free_spin_end_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.FREE_SPIN_END.value, amount=int(amount), winLevel=gamestate.win_level(amount))


# --------------------------------------------------------------------------- FREE GAME
def balloon_pick_event(gamestate, prizes: list) -> None:
    add(gamestate, BALLOON_PICK, prizes=list(prizes))


def retrigger_event(gamestate, total: int) -> None:
    add(gamestate, EventConstants.FREESPINRETRIGGER.value, totalFs=int(total))


def level_up_event(gamestate, wilds: int, multiplier: int) -> None:
    add(gamestate, LEVEL_UP, wilds=int(wilds), multiplier=int(multiplier))


def update_free_spin_event(gamestate, amount: int, total: int) -> None:
    add(gamestate, EventConstants.UPDATE_FS.value, amount=int(amount), total=int(total))


def fg_reveal_event(gamestate, board: list, mults: dict) -> None:
    add(gamestate, EventConstants.REVEAL.value,
        board=[[symbol(gamestate, s, mults.get((r, w))) for w, s in enumerate(column)] for r, column in enumerate(board)],
        paddingPositions=[], gameType=gamestate.config.freegame_type, anticipation=[0] * gamestate.config.num_reels)


def reel_in_event(gamestate, reel: int, from_symbols: list, to_symbols: list) -> None:
    add(gamestate, REEL_IN, reel=int(reel), fromSymbols=list(from_symbols), toSymbols=list(to_symbols))


def fg_cells_event(gamestate, kind: str, cells: list) -> None:
    """spotlight / fireworks; cells: [(reel, row, fromSymbol, multiplier)] in reel order."""
    add(gamestate, kind, cells=[{"reel": int(r), "row": int(w), "fromSymbol": s, "multiplier": int(m)}
                                for r, w, s, m in cells])


def wild_collect_event(gamestate, wilds: list, guests: list, level: int, win: int) -> None:
    add(gamestate, WILD_COLLECT, wilds=[cell(r, w) for r, w in wilds], guests=guests,
        levelMultiplier=int(level), win=int(win))


# --------------------------------------------------------------------------- BONUS
def bonus_reveal_event(gamestate, board: list) -> None:
    add(gamestate, EventConstants.REVEAL.value, board=board, paddingPositions=[],
        gameType=gamestate.config.freegame_type, anticipation=[0] * gamestate.config.num_reels)


def bonus_respins_event(gamestate, respins: int) -> None:
    add(gamestate, BONUS_RESPINS, respins=int(respins))


def seat_drop_event(gamestate, guests: list) -> None:
    add(gamestate, SEAT_DROP, guests=guests)


def champagne_tower_event(gamestate, reel: int, success: bool, guests: list, booth=None) -> None:
    extra = {"booth": int(booth)} if booth is not None else {}
    add(gamestate, CHAMPAGNE_TOWER, reel=int(reel), success=bool(success), guests=guests, **extra)


def booth_collect_event(gamestate, reel: int, guests: list, booth: int) -> None:
    add(gamestate, BOOTH_COLLECT, reel=int(reel), guests=guests, booth=int(booth))
