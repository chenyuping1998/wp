"""Tan Lines (Aurum Tower machine) mechanics: block boards, WILD conversion, the free-game ladder.

Board
    A layout (bar widths left to right, e.g. "1,1,1,2,1") is drawn from the
    config's weights. Width-1 bars take a window of six from their own 1x1
    strip; a width-s bar takes ceil((6 + offset) / s) symbols of s x s from the
    block strip of its family and size, with `offset` rows of the first symbol
    cut off by the top edge. Every cell of a block holds its own Symbol so the
    SDK's line and scatter logic needs no changes.

Conversion
    Every free spin, and on `transfer_chance` of base spins, each person block
    succeeds with the size's probability and becomes WILD (all its visible
    cells; `wild_from` remembers the person for the client's card art). A base
    spin where every block failed is treated as no conversion at all.

Ladder
    Free game only: WILD cells on the final board are points; each 12 points
    step the multiplier ladder and add 3 spins; the step reached after this
    spin's points multiplies this spin's lines.
"""

import math
import random

from game_calculations import GameCalculations
from game_events import rally_points_event, fs_retrigger_points_event
from src.calculations.statistics import get_random_outcome
from src.events.events import fs_trigger_event, update_freespin_event, update_global_mult_event


class GameExecutables(GameCalculations):
    """Executables for blocks, conversions and the ladder."""

    # ------------------------------------------------------------------
    # Board
    # ------------------------------------------------------------------
    def build_board(self) -> None:
        """Draw one board: a block layout, then a strip window per bar."""
        conditions = self.get_current_distribution_conditions()
        gametype = self.gametype
        rows = self.config.num_rows[0]
        reels = self.config.num_reels

        self.refresh_special_syms()
        self.reelstrip_id = get_random_outcome(conditions["reel_weights"][gametype])
        strips = self.config.reels[self.reelstrip_id]
        family = self.config.bar_family[self.reelstrip_id]
        layout = get_random_outcome(self.config.bar_layouts[gametype])
        sizes = [int(part) for part in str(layout).split(",")]
        assert sum(sizes) == reels, layout

        board = [[None] * rows for _ in range(reels)]
        bars = []
        reel_positions = [0] * reels
        reel = 0
        for size in sizes:
            if size == 1:
                strip = strips[reel]
                stop = random.randrange(len(strip))
                names = [strip[(stop + row) % len(strip)] for row in range(rows)]
                for row, name in enumerate(names):
                    board[reel][row] = self.create_symbol(name)
                bars.append({"reel": reel, "size": 1, "offset": 0, "symbols": [{"name": n} for n in names]})
                reel_positions[reel] = stop
            else:
                strip = self.config.reels[f"{family}{size}"][0]
                offset = random.randrange(size)
                count = math.ceil((rows + offset) / size)
                stop = random.randrange(len(strip))
                names = [strip[(stop + k) % len(strip)] for k in range(count)]
                for k, name in enumerate(names):
                    top = k * size - offset
                    for dr in range(size):
                        for dy in range(size):
                            row = top + dy
                            if 0 <= row < rows:
                                board[reel + dr][row] = self.create_symbol(name)
                bars.append(
                    {"reel": reel, "size": size, "offset": offset, "symbols": [{"name": n} for n in names]}
                )
                for dr in range(size):
                    reel_positions[reel + dr] = stop
            reel += size

        self.board = board
        self.bars = bars
        self.wild_from = {}
        self.reel_positions = reel_positions
        self.padding_position = list(reel_positions)
        self.anticipation = [0] * reels
        self.get_special_symbols_on_board()

    def draw_board(self, emit_event: bool = False, trigger_symbol: str = "scatter") -> None:
        """Draw a board that fits the distribution: an exact castle count for a
        forced feature, fewer than the trigger count otherwise."""
        conditions = self.get_current_distribution_conditions()
        if self.gametype == self.config.basegame_type:
            if conditions["force_freegame"]:
                target = int(get_random_outcome(conditions["scatter_triggers"]))
                attempts = 0
                while True:
                    self.build_board()
                    attempts += 1
                    count = self.count_special_symbols(trigger_symbol)
                    if count == target and (not conditions.get("force_cast") or self.person_units()):
                        break
                    if attempts > 20000 and count >= self.config.fs_trigger_cells:
                        break
            else:
                self.build_board()
                while self.count_special_symbols(trigger_symbol) >= self.config.fs_trigger_cells or (
                    conditions.get("force_cast") and not self.person_units()
                ):
                    self.build_board()
        else:
            self.build_board()
        assert not emit_event, "the round logic emits the reveal after the conversion"

    # ------------------------------------------------------------------
    # Conversion
    # ------------------------------------------------------------------
    def wild_transfer(self):
        """Try to convert every person block. Returns the event positions, or
        None when nothing is to be shown."""
        conditions = self.get_current_distribution_conditions()
        gametype = self.gametype
        units = self.person_units()
        if not units:
            return None
        if gametype == self.config.basegame_type:
            chance = conditions.get("transfer_chance", {}).get(gametype, 0.0)
            if random.random() >= chance:
                return None
        success_by_size = conditions["transfer_success"][gametype]

        outcomes = [random.random() < success_by_size.get(unit["size"], 0.0) for unit in units]
        # POWER SERVE (6x ante, Stone 12-16): every paid spin spikes and at least one person card turns WILD. When the
        # draw gave no success, one person unit is picked uniformly and succeeds; the rest keep their own draws.
        if gametype == self.config.basegame_type and conditions.get("force_cast") and not any(outcomes):
            outcomes[random.randrange(len(units))] = True

        positions = []
        any_success = False
        for unit, success in zip(units, outcomes):
            if success:
                any_success = True
                self.apply_wild(unit)
            positions.append({**unit, "success": success})

        if gametype == self.config.basegame_type and not any_success:
            return None
        self.get_special_symbols_on_board()
        return positions

    def apply_wild(self, unit: dict) -> None:
        """Turn one person block into WILD, on the board and in its bar."""
        rows = self.config.num_rows[0]
        for dr in range(unit["size"]):
            for dy in range(unit["size"]):
                row = unit["row"] + dy
                if 0 <= row < rows:
                    self.board[unit["reel"] + dr][row] = self.create_symbol("W")
                    self.wild_from[(unit["reel"] + dr, row)] = unit["symbol"]
        self.bars[unit["bar"]]["symbols"][unit["index"]] = {"name": "W", "from": unit["symbol"]}

    # ------------------------------------------------------------------
    # Free game
    # ------------------------------------------------------------------
    def collect_points(self) -> None:
        """WILD cells on this free-spin board become points; step the ladder."""
        positions = self.wild_positions()
        if not positions:
            return
        self.points += len(positions)
        rally_points_event(self, len(positions), self.points, positions)
        target_step = self.points // self.config.points_per_step
        while self.ladder_step < target_step:
            self.ladder_step += 1
            self.tot_fs += self.config.fs_per_step
            if self.ladder_step < len(self.config.ladder):
                self.global_multiplier = self.config.ladder[self.ladder_step]
                update_global_mult_event(self)
            fs_retrigger_points_event(self)

    def update_freespin(self) -> None:
        """Spin numbers are 1-based in the event, like the reference books."""
        self.fs += 1
        update_freespin_event(self)
        self.win_manager.reset_spin_win()
        self.win_data = {}

    def feature_start_step(self) -> int:
        """Ladder step the feature opens on (0 normally, 1 for SUPER FREE GAME)."""
        return int(self.get_current_distribution_conditions().get("fs_start_step", 0))

    def update_freespin_amount(self, scatter_key: str = "scatter") -> None:
        """Six spins regardless of castle count, plus 3 per banked ladder step;
        positions are not padded."""
        self.tot_fs = self.config.fs_start + self.config.fs_per_step * self.feature_start_step()
        if self.betmode == "draw":
            # DRAW (12-16): the optimizer only knows a book's fence through force keys (a fence without a search
            # condition takes every remaining book), so each drawn step is recorded; game_optimization.draw_mode
            # selects draw<k> by {"draw_step": k}.
            self.record({"draw_step": self.feature_start_step()})
        fs_trigger_event(self, include_padding_index=False, basegame_trigger=True, freegame_trigger=False)
