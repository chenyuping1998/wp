"""Tunnel Teller events.

Names and fields are the reference format (research/.../彩虹寶庫/stake/README.md
§3-§5, SPEC §6). Declare the custom ones to the event validator with:
    --allow-event coinReveal,potMultiplier,cloverKey,bonusRespins,bonusUnlock,
                  bonusDrop,bonusCollect,bonusCollector,bonusVault

Amounts are x100 integers. No padding rows: base `board[reel][row]` is 5x3,
the BONUS reveal is 6x5 with row 0 = the upper row and rows 1-4 = the lower grid.

Reference events (verbatim shapes)
    reveal          {board, paddingPositions: [], gameType, anticipation}
    coinReveal      {coins: [{reel, row, type: "wild"|"multiplier", multiplier?}]}
    potMultiplier   {pots: [{reel, row, multiplier}], coins}
    cloverKey       {reel, row, fromSymbol, toSymbol: "S"}
    winInfo         {totalWin, wins[]}  (line wins, one "C" coin-prize entry; BONUS: one entry per cell)
    setWin          {amount, winLevel 1-5}
    setTotalWin     {amount}
    freeSpinTrigger {totalFs: 3, positions, bonusType: "BONUS"}
    bonusRespins    {respins, totalMultiplier}
    bonusUnlock     {keys: [{reel, row: 0}], positions: [{reel, row}]}   one per key [OURS-3]
    bonusDrop       {coins: [{reel, row, multiplier, coin, fromReel}]}
    bonusCollect    {pot: {reel, row, fromReel}, collected: [{reel, row, multiplier}], multiplier}
    freeSpinEnd     {amount, winLevel}
    finalWin        {amount}

New events (our rules; the reference has no sample)
    bonusCollector  [OURS-1] the TELLER
        {action: "land", position: {reel, row}, fromReel, multiplier: 0}
            she dropped from upper cell `fromReel` into `position` this round
        {action: "collect", position: {reel, row}, collected: [{reel, row, multiplier}],
         added, multiplier, totalMultiplier}
            every round from the landing round on (also when `added` is 0):
            `collected` = every other lower cell with a value, column by column;
            `added` = their sum; `multiplier` = her new value; nothing is cleared.
    bonusVault      [OURS-2] the vault row (one vault per column, no cell in the reveal)
        {action: "open", vaults: [{reel}]}
            right after the bonusUnlock that unlocked a column's rows 3 and 4
        {action: "collect", vaults: [{reel, added, multiplier}], totalMultiplier}
            every round any vault is open, after bonusCollector: each open vault
            adds its column's four cells; `multiplier` = the vault's new value
    wincap          {amount}  [OURS-7] the cap was reached; nothing else is played
"""

from src.events.event_constants import EventConstants

COIN_REVEAL = "coinReveal"
POT_MULTIPLIER = "potMultiplier"
CLOVER_KEY = "cloverKey"
BONUS_RESPINS = "bonusRespins"
BONUS_UNLOCK = "bonusUnlock"
BONUS_DROP = "bonusDrop"
BONUS_COLLECT = "bonusCollect"
BONUS_COLLECTOR = "bonusCollector"
BONUS_VAULT = "bonusVault"
CUSTOM_EVENTS = (COIN_REVEAL, POT_MULTIPLIER, CLOVER_KEY, BONUS_RESPINS, BONUS_UNLOCK, BONUS_DROP,
                 BONUS_COLLECT, BONUS_COLLECTOR, BONUS_VAULT)


def add(gamestate, type_: str, **fields) -> None:
    gamestate.book.add_event({"index": len(gamestate.book.events), "type": type_, **fields})


def cell(reel: int, row: int) -> dict:
    return {"reel": int(reel), "row": int(row)}


def base_symbol(name: str) -> dict:
    if name == "POT":
        return {"name": "POT", "wild": True}
    if name == "S":
        return {"name": "S", "scatter": True}
    return {"name": name}


def base_reveal_event(gamestate) -> None:
    add(gamestate, EventConstants.REVEAL.value,
        board=[[base_symbol(s) for s in column] for column in gamestate.names],
        paddingPositions=[], gameType=gamestate.config.basegame_type, anticipation=list(gamestate.anticipation))


def coin_reveal_event(gamestate) -> None:
    coins = []
    for (reel, row), flip in sorted(gamestate.flips.items()):
        entry = {**cell(reel, row), "type": flip["type"]}
        if flip["type"] == "multiplier":
            entry["multiplier"] = int(flip["multiplier"])
        coins.append(entry)
    add(gamestate, COIN_REVEAL, coins=coins)


def pot_multiplier_event(gamestate) -> None:
    add(gamestate, POT_MULTIPLIER,
        pots=[{**cell(r, w), "multiplier": int(m)} for (r, w), m in sorted(gamestate.pots.items())],
        coins=len(gamestate.flips))


def clover_key_event(gamestate, reel: int, row: int, from_symbol: str) -> None:
    add(gamestate, CLOVER_KEY, reel=int(reel), row=int(row), fromSymbol=from_symbol, toSymbol="S")


def win_info_event(gamestate, wins: list, total: int) -> None:
    add(gamestate, EventConstants.WIN_DATA.value, totalWin=int(total), wins=wins)


def set_win_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.SET_WIN.value, amount=int(amount), winLevel=gamestate.win_level(amount))


def set_total_win_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.SET_TOTAL_WIN.value, amount=int(amount))


def wincap_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.WINCAP.value, amount=int(amount))


def bonus_trigger_event(gamestate, cells: list) -> None:
    add(gamestate, EventConstants.FREESPINTRIGGER.value, totalFs=int(gamestate.config.respins),
        positions=[cell(r, w) for r, w in sorted(cells)], bonusType="BONUS")


def bonus_reveal_event(gamestate, board: list) -> None:
    add(gamestate, EventConstants.REVEAL.value, board=board, paddingPositions=[],
        gameType=gamestate.config.freegame_type, anticipation=[0] * gamestate.config.bonus_reels)


def bonus_respins_event(gamestate, respins: int, total: int) -> None:
    add(gamestate, BONUS_RESPINS, respins=int(respins), totalMultiplier=int(total))


def bonus_unlock_event(gamestate, key_reel: int, unlocked: list) -> None:
    add(gamestate, BONUS_UNLOCK, keys=[cell(key_reel, 0)], positions=[cell(c, r + 1) for c, r in unlocked])


def bonus_drop_event(gamestate, coins: list) -> None:
    add(gamestate, BONUS_DROP, coins=coins)


def bonus_collect_event(gamestate, reel: int, row: int, collected: list, total: int) -> None:
    add(gamestate, BONUS_COLLECT, pot={**cell(reel, row + 1), "fromReel": int(reel)}, collected=collected,
        multiplier=int(total))


def collector_land_event(gamestate, reel: int, row: int) -> None:
    add(gamestate, BONUS_COLLECTOR, action="land", position=cell(reel, row + 1), fromReel=int(reel), multiplier=0)


def collector_collect_event(gamestate, reel: int, row: int, collected: list, added: int, value: int,
                            total: int) -> None:
    add(gamestate, BONUS_COLLECTOR, action="collect", position=cell(reel, row + 1), collected=collected,
        added=int(added), multiplier=int(value), totalMultiplier=int(total))


def vault_open_event(gamestate, reels: list) -> None:
    add(gamestate, BONUS_VAULT, action="open", vaults=[{"reel": int(c)} for c in reels])


def vault_collect_event(gamestate, vaults: list, total: int) -> None:
    add(gamestate, BONUS_VAULT, action="collect", vaults=vaults, totalMultiplier=int(total))


def free_spin_end_event(gamestate, amount: int) -> None:
    add(gamestate, EventConstants.FREE_SPIN_END.value, amount=int(amount), winLevel=gamestate.win_level(amount))
