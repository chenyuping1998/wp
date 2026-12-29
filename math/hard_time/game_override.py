"""State overrides for Hard Time."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    """Extend the universal state with searchlight bookkeeping."""

    def reset_book(self):
        """Reset searchlight state at the start of every simulation."""
        super().reset_book()
        self.lit = {}
        self.bonus_tier = None
        self.guaranteed_light = False
        self.base_lights = []
        self.light_pinned = False

    def assign_special_sym_function(self):
        """No per-symbol constructors are needed.

        The searchlight is handled by substitution after the deal rather than by
        a symbol function, because lighting it replaces the cells below it as
        well as itself — and because the multiplier it writes depends on what was
        already lit on that reel, which a per-symbol constructor cannot see.
        """
        self.special_symbol_functions = {}

    def check_repeat(self) -> None:
        """Reject simulations that failed their distribution criteria."""
        if self.repeat is False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True

            if self.get_current_distribution_conditions()["force_freegame"] and not self.triggered_freegame:
                self.repeat = True

            inmate = self.get_current_distribution_conditions().get("inmate_hand")
            if inmate is not None:
                if not self.inmate_hand_ok(inmate):
                    self.repeat = True
            elif self.win_manager.running_bet_win == 0.0 and self.criteria != "0":
                self.repeat = True

    def inmate_hand_ok(self, want: dict) -> bool:
        """Whether this hand belongs to the cell of the partition it was dealt for.

        The digger's and the bruiser's own books are the natural game cut into
        cells by how many searchlights landed; design/solve_weights.py then gives
        every cell its probability. `want` names the cell:

            lights    exactly how many searchlights landed (the strips deal some
                      on their own, so forcing n is not the same as getting n)
            min_top   the best multiplier among them is at least this
            win       (low, high): low <= payout < high

        A payout of `high` or more is redealt: the base game of these two stays
        under design/solve_weights.py's ceiling, and the 12,000x cap is only ever
        reached inside the feature, exactly like the boss.
        """
        lights = self.base_lights
        low, high = want["win"]
        return (
            len(lights) in want["lights"]
            and not self.light_pinned
            and max((light["mult"] for light in lights), default=0) >= want.get("min_top", 0)
            and low <= self.final_win < high
        )
