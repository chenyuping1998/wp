"""Bounty Blade mechanics: special-symbol layouts, VOLLEY and DUEL plans, lines.

Board
    A window from the paying-symbol strips, then the layout: one kind of special
    symbol per board, at most one per reel, in random cells. The layout comes
    from the mode's weights for the context (base / free / super), or is forced:
    the first board of a bought feature, a natural feature's trigger board, a
    SLASH SPIN (only KILL symbols, as many as the count asks for).

Plan
    What the special symbols will do, decided before anything is shown:
    every FIRE takes a multiplier and a throw count and picks that many cells
    outside the FIRE reels (never a cell already picked); every VS / KILL takes
    a multiplier. `self.plan = {"fires": [...], "duels": [...]}`, both left to
    right. A scripted board (regression) brings its own plan.

Resolve
    The thrown cells become WILD, every FIRE / VS / KILL reel becomes five WILD
    cells carrying its multiplier, and the lines are evaluated once with the
    multipliers on each winning run added together.
"""

import random

from game_calculations import GameCalculations
from game_events import (
    bounty_trigger_event,
    duel_progress_event,
    duel_reel_event,
    duel_spin_event,
    fire_reel_event,
    retrigger_event,
)
from src.calculations.lines import Lines
from src.calculations.statistics import get_random_outcome
from src.events.events import reveal_event, set_total_event, set_win_event, update_freespin_event, win_info_event


def parse_layout(layout: str):
    """"VS2" -> ("VS", 2); "none" -> (None, 0)."""
    if layout in (None, "none"):
        return None, 0
    name = layout.rstrip("0123456789")
    return name, int(layout[len(name):])


class GameExecutables(GameCalculations):
    """Executables for layouts, plans and the features."""

    # ------------------------------------------------------------------
    # Board
    # ------------------------------------------------------------------
    def draw_bounty_board(self, context: str, layout: str = None) -> None:
        """Build the next board and its plan. `context` is base / free / super
        / duel; `layout` forces the special symbols (else drawn by weight)."""
        if self.script is not None:
            self.load_scripted_board(self.script.pop(0))
        else:
            conditions = self.get_current_distribution_conditions()
            self.create_board_reelstrips()
            if layout is None:
                table = conditions["layouts"][context]
                if isinstance(table, list):          # super free game: one table per SLASH SPIN already unlocked
                    table = table[min(self.duels_done, len(table) - 1)]
                layout = get_random_outcome(table)
            name, count = parse_layout(layout)
            if count:
                for reel in sorted(random.sample(range(self.config.num_reels), count)):
                    row = random.randrange(self.config.num_rows[reel])
                    self.board[reel][row] = self.create_symbol(name)
            self.get_special_symbols_on_board()
            self.plan = self.draw_plan(context)
        self.anticipation = self.board_anticipation(duel=(context == "duel"))

    def draw_plan(self, context: str) -> dict:
        """Multipliers, throw counts and throw targets for the board just built."""
        conditions = self.get_current_distribution_conditions()
        mult_weights = conditions["mult_weights"][context]
        if context == "duel" and len(self.cells_named(self.config.kill)) >= 4:
            mult_weights = conditions["mult_weights"]["duel_hi"]
        throw_weights = conditions["throw_weights"].get(context, conditions["throw_weights"]["base"])
        config = self.config
        fire_reels = sorted({cell["reel"] for cell in self.cells_named(config.fire)})
        taken = set()
        fires = []
        for reel in fire_reels:
            throws = int(get_random_outcome(throw_weights))
            if self.first_board:
                throws = max(throws, int(conditions.get("min_throws", 1)))
            candidates = [
                (r, row)
                for r in range(config.num_reels)
                if r not in fire_reels
                for row in range(config.num_rows[r])
                if (r, row) not in taken and not self.board[r][row].is_special
            ]
            chosen = random.sample(candidates, min(throws, len(candidates)))
            taken.update(chosen)
            fires.append(
                {
                    "reel": reel,
                    "multiplier": int(get_random_outcome(mult_weights[config.fire])),
                    "wilds": [{"reel": r, "row": row} for r, row in chosen],
                }
            )
        duels = []
        for cell in sorted(self.cells_named(config.vs, config.kill), key=lambda c: c["reel"]):
            name = self.board[cell["reel"]][cell["row"]].name
            duels.append(
                {
                    "reel": cell["reel"],
                    "symbol": name,
                    "multiplier": int(get_random_outcome(mult_weights[name])),
                }
            )
        return {"fires": fires, "duels": duels}

    def load_scripted_board(self, forced: dict) -> None:
        """A board given cell by cell (reference replay): no strip, filler padding."""
        self.refresh_special_syms()
        self.board = [[self.create_symbol(name) for name in column] for column in forced["names"]]
        self.get_special_symbols_on_board()
        self.reel_positions = [0] * self.config.num_reels
        self.padding_position = [0] * self.config.num_reels
        if self.config.include_padding:
            self.top_symbols = [self.create_symbol("L4") for _ in range(self.config.num_reels)]
            self.bottom_symbols = [self.create_symbol("L4") for _ in range(self.config.num_reels)]
        self.plan = {
            "fires": [
                {"reel": f["reel"], "multiplier": f["multiplier"], "wilds": [dict(c) for c in f["wilds"]]}
                for f in forced.get("fires", [])
            ],
            "duels": [dict(d) for d in forced.get("duels", [])],
        }

    # ------------------------------------------------------------------
    # One board, start to finish
    # ------------------------------------------------------------------
    def play_board(self, context: str, layout: str = None) -> None:
        """reveal -> fireReel* -> duelReel* -> [winInfo -> setWin] -> setTotalWin."""
        self.draw_bounty_board(context, layout)
        self.first_board = False
        reveal_event(self)

        # Scatter cells as revealed: the features read them after the board has
        # been resolved (a VOLLEY never lands on one, so they do not move).
        self.revealed_scatters = self.scatter_cells()

        multiplier_by_reel = {}
        for fire in self.plan["fires"]:
            for cell in fire["wilds"]:
                self.board[cell["reel"]][cell["row"]] = self.create_symbol("W")
            multiplier_by_reel[fire["reel"]] = fire["multiplier"]
        for duel in self.plan["duels"]:
            multiplier_by_reel[duel["reel"]] = duel["multiplier"]
        for reel, multiplier in multiplier_by_reel.items():
            for row in range(self.config.num_rows[reel]):
                symbol = self.create_symbol("W")
                symbol.assign_attribute({"multiplier": multiplier})
                self.board[reel][row] = symbol

        self.win_data = Lines.get_lines(self.board, self.config, multiplier_method="symbol")
        for win in self.win_data["wins"]:
            kind = win["kind"]
            win["meta"]["reelMultipliers"] = [
                {"reel": reel, "multiplier": multiplier}
                for reel, multiplier in sorted(multiplier_by_reel.items())
                if reel < kind
            ]

        for fire in self.plan["fires"]:
            fire_reel_event(self, fire)
        for duel in self.plan["duels"]:
            expanded = any(win["kind"] > duel["reel"] for win in self.win_data["wins"])
            duel_reel_event(self, duel, expanded)

        if self.gametype == self.config.basegame_type:
            Lines.record_lines_wins(self)
        self.win_manager.update_spinwin(self.win_data["totalWin"])
        if self.win_data["totalWin"] > 0:
            win_info_event(self, include_padding_index=self.config.include_padding)
        if self.win_manager.spin_win > 0:
            self.evaluate_wincap()
            set_win_event(self)
        set_total_event(self)
        self.win_manager.update_gametype_wins(self.gametype)

    # ------------------------------------------------------------------
    # Features
    # ------------------------------------------------------------------
    def update_freespin(self) -> None:
        """Spin numbers are 1-based in the event, like the reference books."""
        self.fs += 1
        update_freespin_event(self)
        self.win_manager.reset_spin_win()
        self.win_data = {}

    def run_freespin_from_base(self, scatter_key: str = "scatter") -> None:
        """Record which feature this is (the optimizer finds the books by this key), then play it."""
        count = len(self.revealed_scatters)
        self.record({"kind": count, "symbol": "scatter_sfg" if count >= 4 else "scatter_fg", "gametype": self.gametype})
        self.update_freespin_amount()
        self.run_freespin()

    def update_freespin_amount(self, scatter_key: str = "scatter") -> None:
        """Ten spins for either feature; four scatters make it the super one."""
        self.super_feature = len(self.revealed_scatters) >= 4
        self.tot_fs = self.config.fs_start
        bounty_trigger_event(self, "SFG" if self.super_feature else "FG")

    def free_game_retrigger(self) -> None:
        """Free game: 2 scatters +2 spins, 3 scatters +4."""
        added = self.config.fg_retrigger.get(len(self.revealed_scatters), 0)
        if added:
            self.tot_fs += added
            retrigger_event(self, self.revealed_scatters)

    def super_game_progress(self) -> None:
        """Super free game: bank the WILDs this board's VOLLEYs landed; every
        six unlock a SLASH SPIN and three more spins. All the spins are added
        first, then the SLASH SPINs are played one after the other."""
        added = [cell for fire in self.plan["fires"] for cell in fire["wilds"]]
        if not added:
            return
        self.duel_points += len(added)
        duel_progress_event(self, added, self.duel_points)
        unlocked = min(self.duel_points // self.config.duel_step, self.config.max_duel_spins) - self.duels_done
        for _ in range(unlocked):
            self.tot_fs += self.config.duel_add_fs
            retrigger_event(self, [])
        for _ in range(unlocked):
            if self.wincap_triggered:
                break
            self.duels_done += 1
            kills = min(self.duels_done + 1, self.config.max_kills)
            if self.script is not None:
                # scripted: the board decides; report what it shows
                kills = sum(1 for column in self.script[0]["names"] for name in column if name == self.config.kill)
            duel_spin_event(self, self.duels_done, kills)
            self.win_manager.reset_spin_win()
            self.play_board("duel", layout=f"{self.config.kill}{kills}")
