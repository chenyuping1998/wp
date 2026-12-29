"""Tunnel Teller mechanics: the base board, the spark, lines, the BONUS.

Base board
    A 5x3 window from the strips (H1-L3, C, POT), then the scatter count from
    the scatter-count table (or forced: a BONUS trigger board), each scatter on a
    random H1-L3 cell. Every coin's flip is drawn with the board, as is the spark
    decision when exactly two scatters show. A scripted board (regression)
    brings all of that with it.

Base round
    reveal -> coinReveal -> potMultiplier -> cloverKey -> [winInfo -> setWin]
    -> setTotalWin; three scatters (or two plus the spark) -> BONUS.

BONUS round (see game_config docstring for the rules and the [OURS-n] labels)
    reveal 6x5 -> bonusRespins(-1) -> bonusUnlock* (+ bonusVault open) -> bonusDrop
    -> bonusCollect* -> bonusCollector (land, collect) -> bonusVault (collect)
    -> [bonusRespins(3)] ; end at 0 respins, a full grid, or the win cap.
    Settlement: winInfo (one entry per lower cell, then per vault) -> setWin
    -> setTotalWin -> freeSpinEnd; then finalWin.

The script hook: `self.script` = {"base": {...}, "bonus": [round, ...] or None}
replaces every random draw (design/regress_reference.py). Everything the rules
decide (pot cells, what is collected, respins, the end) is still computed here.
"""

import random

from game_calculations import GameCalculations
from game_events import (
    base_reveal_event,
    bonus_collect_event,
    bonus_drop_event,
    bonus_respins_event,
    bonus_reveal_event,
    bonus_trigger_event,
    bonus_unlock_event,
    clover_key_event,
    coin_reveal_event,
    collector_collect_event,
    collector_land_event,
    free_spin_end_event,
    pot_multiplier_event,
    set_total_win_event,
    set_win_event,
    vault_collect_event,
    vault_open_event,
    win_info_event,
    wincap_event,
)
from src.calculations.statistics import get_random_outcome

PILES = ("COINS", "GOLDS", "BULLION")
COIN_OF_PILE = {"COINS": "bronze", "GOLDS": "silver", "BULLION": "gold"}


class ScriptError(RuntimeError):
    """The scripted (reference) round and the game's own rules disagree."""


def clamp_in_order(wins: list, allowed: int) -> None:
    """[OURS-7] Trim win entries in listing order so they sum to `allowed`."""
    left = allowed
    for win in wins:
        if win["win"] > left:
            win["win"] = left
            win["meta"]["capped"] = True
        left -= win["win"]


class GameExecutables(GameCalculations):
    """Base board, base round and the BONUS."""

    # ------------------------------------------------------------------
    # Base board
    # ------------------------------------------------------------------
    def draw_base_board(self, trigger=None) -> bool:
        """Fill self.names / self.flips / self.spark_cell. False = this board is
        not allowed (a forced spark with no cell for it, or a buy_coin board with
        no prize coin); the caller redraws it before anything is shown."""
        if self.script is not None:
            self.load_scripted_base(self.script["base"])
            return True
        config = self.config
        conditions = self.get_current_distribution_conditions()
        strips = config.reels[get_random_outcome(conditions["reel_weights"][config.basegame_type])]
        names = []
        for reel in range(config.num_reels):
            strip = strips[reel]
            stop = random.randrange(len(strip))
            names.append([strip[(stop + row) % len(strip)] for row in range(config.num_rows[reel])])
        self.names = names

        if trigger is None:
            count, spark = get_random_outcome(config.scatter_count), None
        else:
            kind = get_random_outcome(trigger)
            count, spark = (3, False) if kind == "S3" else (2, True)
        ordinary = [(r, w) for r, col in enumerate(names) for w, s in enumerate(col) if s in config.paying]
        for reel, row in random.sample(ordinary, count):
            names[reel][row] = config.scatter_name

        self.flips = {}
        wild_p, mults = conditions["coin_wild_p"], conditions["coin_mults"]
        for reel, row in self.cells_named(config.coin_name):
            if random.random() < wild_p[reel]:
                self.flips[(reel, row)] = {"type": "wild"}
            else:
                self.flips[(reel, row)] = {"type": "multiplier", "multiplier": int(get_random_outcome(mults))}
        if sum(1 for f in self.flips.values() if f["type"] == "multiplier") < conditions["min_prize_coins"]:
            return False        # buy_coin: no prize coin on this board -> redraw it

        self.spark_cell = None
        scatters = self.cells_named(config.scatter_name)
        if len(scatters) == 2:
            if spark is None:
                spark = random.random() < config.spark_p
            if spark:
                with_scatter = {r for r, _ in scatters}
                candidates = [(r, w) for r, w in ordinary if r not in with_scatter and names[r][w] in config.paying]
                if not candidates:
                    return False
                self.spark_cell = random.choice(candidates)
        return True

    def load_scripted_base(self, forced: dict) -> None:
        self.names = [list(column) for column in forced["names"]]
        coins = self.cells_named(self.config.coin_name)
        given = {(c["reel"], c["row"]): c for c in forced["coins"]}
        if set(given) != set(coins):
            raise ScriptError(f"coinReveal cells {sorted(given)} != coins on the board {coins}")
        self.flips = {}
        for cell in coins:
            c = given[cell]
            self.flips[cell] = ({"type": "wild"} if c["type"] == "wild"
                                else {"type": "multiplier", "multiplier": int(c["multiplier"])})
        self.spark_cell = tuple(forced["clover"]) if forced.get("clover") else None

    # ------------------------------------------------------------------
    # Base round
    # ------------------------------------------------------------------
    def play_base(self, trigger=None) -> bool:
        """One base board, start to finish. False = rebuild (forced board impossible)."""
        config = self.config
        if not self.draw_base_board(trigger):
            return False
        self.anticipation = self.board_anticipation()
        base_reveal_event(self)
        if self.flips:
            coin_reveal_event(self)
        self.pots = {cell: 1 + len(self.flips) for cell in self.cells_named(config.pot_name)}
        if self.pots:
            pot_multiplier_event(self)

        scatters = self.cells_named(config.scatter_name)
        if self.spark_cell is not None:
            reel, row = self.spark_cell
            if len(scatters) != 2 or self.names[reel][row] not in config.paying or \
                    any(r == reel for r, _ in scatters):
                raise ScriptError(f"spark on {self.spark_cell} with scatters {scatters}")
            clover_key_event(self, reel, row, self.names[reel][row])
            self.names[reel][row] = config.scatter_name
            self.sparked = True
            scatters = self.cells_named(config.scatter_name)

        wins = self.line_wins()
        prize = self.coin_prize()
        if prize is not None:
            wins.append(prize)
        win = sum(w["win"] for w in wins)
        cap = int(round(config.wincap * 100))
        capped = win >= cap
        if win > cap:
            clamp_in_order(wins, cap)
            win = cap
        if wins:
            win_info_event(self, wins, win)
        if win:
            set_win_event(self, win)
        self.base_x100 = win
        self.total_x100 = win
        self.win_manager.update_spinwin(win / 100)
        set_total_win_event(self, self.total_x100)
        self.win_manager.update_gametype_wins(self.gametype)
        if capped:
            self.wincap_triggered = True
            wincap_event(self, cap)
        self.trigger_cells = scatters if len(scatters) >= 3 else None
        return True

    # ------------------------------------------------------------------
    # BONUS helpers
    # ------------------------------------------------------------------
    def grid_total(self) -> int:
        return sum(v["mult"] for v in self.grid.values()) + sum(self.vaults.values())

    def free_cells(self, reel: int) -> list:
        return [(reel, r) for r in range(self.config.bonus_rows) if (reel, r) in self.unlocked and (reel, r) not in self.grid]

    def bonus_board(self, upper: list) -> list:
        """The 6x5 reveal: row 0 = this round's upper row, rows 1-4 = the lower grid as it stands."""
        board = []
        for c, (name, mult, _) in enumerate(upper):
            column = [{"name": name, "multiplier": mult} if mult is not None else {"name": name}]
            for r in range(self.config.bonus_rows):
                if (c, r) not in self.unlocked:
                    column.append({"name": "LOCKED"})
                elif (c, r) not in self.grid:
                    column.append({"name": "EMPTY"})
                else:
                    v = self.grid[(c, r)]
                    column.append({"name": v["name"], "multiplier": v["mult"]})
            board.append(column)
        return board

    def draw_upper(self) -> list:
        """Six (name, multiplier, unlock count) cells for this round. [OURS-5]"""
        if self.script is not None:
            if not self.script["bonus"]:
                raise ScriptError("the game wants another BONUS round, the reference has none left")
            self.scripted_round = self.script["bonus"].pop(0)
            return [(u["name"], u.get("multiplier"), None) for u in self.scripted_round["upper"]]
        config = self.config
        conditions = self.get_current_distribution_conditions()
        weights, unlock = conditions["upper"], conditions["unlock"]
        locked_left = config.bonus_reels * config.bonus_rows - len(self.unlocked)
        teller_in_row = self.teller is not None
        row = []
        for c in range(config.bonus_reels):
            free = bool(self.free_cells(c))
            while True:
                name = get_random_outcome(weights)
                if name in ("POT", "TELLER") and not free:
                    continue
                if name == "TELLER" and teller_in_row:
                    continue
                if name == "KEY" and locked_left <= 0:
                    continue
                break
            mult, count = None, None
            if name == "COINS":
                mult = int(get_random_outcome(config.coins_mults))
            elif name == "GOLDS":
                mult = int(get_random_outcome(config.golds_mults))
            elif name == "BULLION":
                mult = config.bullion_mult
            elif name == "KEY":
                count = min(int(get_random_outcome(unlock)), locked_left)
                locked_left -= count
            elif name == "TELLER":
                teller_in_row = True
            row.append((name, mult, count))
        return row

    def unlock_cells(self, key_index: int, count) -> list:
        """[OURS-3] `count` cells: each the top-most locked cell of a random column
        that still has one. Scripted: the reference cells of this key."""
        if self.script is not None:
            return [(p["reel"], p["row"] - 1) for p in self.scripted_round["unlocks"][key_index]]
        rows, reels, rule = self.config.bonus_rows, self.config.bonus_reels, self.config.unlock_rule
        out = []
        for _ in range(count):
            locked = [(c, r) for c in range(reels) for r in range(rows) if (c, r) not in self.unlocked]
            if not locked:
                break
            if rule == "column":        # top-most locked cell of a random column
                c = random.choice(sorted({c for c, _ in locked}))
                cell = min(p for p in locked if p[0] == c)
            elif rule == "row":         # a random locked cell of the top-most locked row
                top = min(r for _, r in locked)
                cell = random.choice([p for p in locked if p[1] == top])
            else:                       # "cell": any locked cell
                cell = random.choice(locked)
            self.unlocked.add(cell)
            out.append(cell)
        return out

    def draw_drops(self, upper: list) -> list:
        """[OURS-4] (reel, row) of every coin that drops this round, column by column."""
        if self.script is not None:
            cells = [(p["reel"], p["row"] - 1) for p in self.scripted_round["drops"]]
            for c, r in cells:
                if upper[c][0] not in PILES or (c, r) not in self.unlocked or (c, r) in self.grid:
                    raise ScriptError(f"reference drop at {(c, r)} under {upper[c][0]}: not an empty open cell under a pile")
            return cells
        drop = self.get_current_distribution_conditions()["drop"]
        out = []
        for c, (name, _, _) in enumerate(upper):
            if name in PILES:
                p = drop[name]
                for cell in self.free_cells(c):
                    if random.random() < p:
                        out.append(cell)
        return out

    # ------------------------------------------------------------------
    # BONUS
    # ------------------------------------------------------------------
    def run_bonus(self) -> None:
        config = self.config
        self.reset_fs_spin()
        bonus_trigger_event(self, self.trigger_cells)
        self.record({"kind": len(self.trigger_cells), "symbol": "scatter", "gametype": config.basegame_type,
                     "trigger": "spark" if self.sparked else "natural"})

        self.unlocked = {(c, r) for c in range(config.bonus_reels) for r in range(config.open_rows)}
        self.grid = {}          # insertion order = landing order (a pot collects in this order)
        self.vaults = {}        # reel -> value, open vaults only
        self.teller = None
        cap = int(round(config.wincap * 100))
        respins = config.respins
        self.bonus_rounds = 0
        capped = False
        while True:
            self.bonus_rounds += 1
            upper = self.draw_upper()
            bonus_reveal_event(self, self.bonus_board(upper))
            respins -= 1
            bonus_respins_event(self, respins, self.grid_total())

            # keys, left to right; a vault opens as soon as its column's rows 3 and 4 are open
            keys = [c for c, u in enumerate(upper) if u[0] == "KEY"]
            for i, c in enumerate(keys):
                cells = self.unlock_cells(i, upper[c][2])
                self.unlocked.update(cells)
                bonus_unlock_event(self, c, cells)
                opened = [col for col in range(config.bonus_reels)
                          if col not in self.vaults and all((col, r) in self.unlocked
                                                            for r in range(config.open_rows, config.bonus_rows))]
                if opened:
                    for col in opened:
                        self.vaults[col] = 0
                    vault_open_event(self, opened)
                    self.record({"symbol": "vault", "gametype": config.freegame_type})
            if self.script is not None and len(keys) != len(self.scripted_round["unlocks"]):
                raise ScriptError("reference unlocks do not match the keys in the upper row")

            # coins
            drops = self.draw_drops(upper)
            coins = []
            for c, r in drops:
                name, mult, _ = upper[c]
                self.grid[(c, r)] = {"name": COIN_OF_PILE[name].upper(), "kind": "coin", "mult": mult}
                coins.append({"reel": c, "row": r + 1, "multiplier": mult, "coin": COIN_OF_PILE[name], "fromReel": c})
            if coins:
                bonus_drop_event(self, coins)

            # pots: land in the first empty open cell (counted before collecting), take every coin
            pot_landed = False
            for c, u in enumerate(upper):
                if u[0] != "POT":
                    continue
                free = self.free_cells(c)
                taken = [p for p, v in self.grid.items() if v["kind"] == "coin"]
                total = sum(self.grid[p]["mult"] for p in taken)
                collected = [{"reel": p[0], "row": p[1] + 1, "multiplier": self.grid[p]["mult"]} for p in taken]
                if not free:
                    raise ScriptError(f"pot over column {c} with no empty open cell")
                for p in taken:
                    del self.grid[p]
                self.grid[free[0]] = {"name": "POT", "kind": "pot", "mult": total}
                bonus_collect_event(self, c, free[0][1], collected, total)
                pot_landed = True

            # [OURS-1] the TELLER: lands once, then collects every round
            teller_landed = False
            for c, u in enumerate(upper):
                if u[0] == "TELLER" and self.teller is None:
                    free = self.free_cells(c)
                    if not free:
                        raise ScriptError(f"teller over column {c} with no empty open cell")
                    self.teller = free[0]
                    self.grid[self.teller] = {"name": "TELLER", "kind": "teller", "mult": 0}
                    collector_land_event(self, c, self.teller[1])
                    self.record({"symbol": "teller", "gametype": config.freegame_type})
                    teller_landed = True
            if self.teller is not None:
                sources = [(p, v["mult"]) for p, v in sorted(self.grid.items()) if p != self.teller and v["mult"]]
                added = sum(m for _, m in sources)
                self.grid[self.teller]["mult"] += added
                collector_collect_event(self, self.teller[0], self.teller[1],
                                        [{"reel": p[0], "row": p[1] + 1, "multiplier": m} for p, m in sources],
                                        added, self.grid[self.teller]["mult"], self.grid_total())

            # [OURS-2] vaults: each adds its column's four cells
            if self.vaults:
                entries = []
                for col in sorted(self.vaults):
                    added = sum(v["mult"] for (c, _), v in self.grid.items()
                                if c == col and (config.vault_counts_teller or v["kind"] != "teller"))
                    self.vaults[col] += added
                    entries.append({"reel": col, "added": added, "multiplier": self.vaults[col]})
                vault_collect_event(self, entries, self.grid_total())

            if coins or pot_landed or teller_landed:
                respins = config.respins
                bonus_respins_event(self, respins, self.grid_total())

            if self.base_x100 + 100 * self.grid_total() >= cap:
                capped = True
                self.wincap_triggered = True
                wincap_event(self, cap)
                break
            if respins == 0 or all(p in self.grid for p in self.unlocked):
                break

        if self.script is not None and self.script["bonus"]:
            raise ScriptError(f"the game ended the BONUS with {len(self.script['bonus'])} reference rounds left")

        # settlement: every lower cell column by column, then every open vault
        wins = [{"symbol": v["name"], "kind": 1, "win": v["mult"] * 100, "positions": [{"reel": c, "row": r + 1}],
                 "meta": {"multiplier": v["mult"], "winWithoutMult": 100, "globalMult": 1, "bonusCell": True}}
                for (c, r), v in sorted(self.grid.items())]
        wins += [{"symbol": "VAULT", "kind": 1, "win": m * 100, "positions": [],
                  "meta": {"multiplier": m, "winWithoutMult": 100, "globalMult": 1, "bonusCell": True, "vaultReel": c}}
                 for c, m in sorted(self.vaults.items())]
        bonus_win = 100 * self.grid_total()
        if capped:
            bonus_win = cap - self.base_x100
            clamp_in_order(wins, bonus_win)
        win_info_event(self, wins, bonus_win)
        set_win_event(self, bonus_win)
        self.total_x100 += bonus_win
        self.win_manager.update_spinwin(bonus_win / 100)
        set_total_win_event(self, self.total_x100)
        free_spin_end_event(self, bonus_win)
        self.win_manager.update_gametype_wins(self.gametype)
        self.bonus_win_x100 = bonus_win
