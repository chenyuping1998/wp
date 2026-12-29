"""Yacht Party mechanics: base round (respins, card hook), FREE GAME, BONUS.

See game_config's docstring for the rules. Every random draw goes through one
method so a scripted round can replace it:

    self.script = {
        "base":  {"boards": [board, ...], "hook": (reel, row) or None},
        "fg":    {"total": base spin count, "prizes": [...],
                  "spins": [{"board": names, "mults": {(r, w): m}, "reel_in": {...} or None}, ...]} or None,
        "bonus": [{"drops": [(reel, row, mult), ...], "tower": reel or None}, ...] or None,
    }

design/regress_reference.py replays the reference rounds this way. Everything
the rules decide (respin or not, which scatters move, trigger and positions,
anticipation, lines, collect, levels, RESPINS, tower success, booth collects,
the settlement, every amount) is still computed here, and a script that does
not fit the rules raises ScriptError.
"""

import random

from game_calculations import GameCalculations
from game_events import (
    FIREWORKS,
    SPOTLIGHT,
    balloon_pick_event,
    base_reveal_event,
    booth_collect_event,
    bonus_respins_event,
    bonus_reveal_event,
    card_hook_event,
    champagne_tower_event,
    fg_cells_event,
    fg_reveal_event,
    free_spin_end_event,
    level_up_event,
    reel_in_event,
    retrigger_event,
    scatter_respin_event,
    seat_drop_event,
    set_total_win_event,
    set_win_event,
    trigger_event,
    update_free_spin_event,
    wild_collect_event,
    win_info_event,
    wincap_event,
)
from src.calculations.statistics import get_random_outcome


class ScriptError(RuntimeError):
    """The scripted (reference) round and the game's own rules disagree."""


def clamp_in_order(wins: list, allowed: int) -> None:
    """At the win cap: trim win entries in listing order so they sum to `allowed`."""
    left = allowed
    for win in wins:
        if win["win"] > left:
            win["win"] = left
            win["meta"]["capped"] = True
        left -= win["win"]


class GameExecutables(GameCalculations):
    """Base round, FREE GAME and BONUS."""

    # ------------------------------------------------------------------
    # base boards
    # ------------------------------------------------------------------
    def window(self, strips: list, reel: int) -> list:
        strip = strips[reel]
        stop = random.randrange(len(strip))
        return [strip[(stop + row) % len(strip)] for row in range(self.config.num_rows[reel])]

    def base_strips(self) -> list:
        conditions = self.get_current_distribution_conditions()
        return self.config.reels[get_random_outcome(conditions["reel_weights"][self.config.basegame_type])]

    @staticmethod
    def count_table(table: dict) -> dict:
        """A count table with the zero row filled in (weights given for 1..5 sum below 1)."""
        out = {int(n): w for n, w in table.items()}
        out[0] = max(0.0, 1.0 - sum(out.values()))
        return out

    def draw_first_board(self, trigger=None) -> list:
        """The stopped board: strip window, then the scatters (count per kind, one per
        reel, row by weight). `trigger` = "S1"/"S2": exactly `trigger_count` (default three)
        of that kind; the other kind at most two and never more than the free reels."""
        if self.script is not None:
            boards = self.script["base"]["boards"]
            if not boards:
                raise ScriptError("no reference board")
            return [list(column) for column in boards.pop(0)]
        config = self.config
        scatter = self.get_current_distribution_conditions()["scatter"]
        strips = self.base_strips()
        board = [self.window(strips, reel) for reel in range(config.num_reels)]
        if trigger is None:
            while True:
                counts = {kind: int(get_random_outcome(self.count_table(scatter["count"][kind]))) for kind in config.scatters}
                if sum(counts.values()) <= config.num_reels:
                    break
        else:
            # 2026-12-06: buy_fg shows four S1 (15 spins), buy_fg_deluxe five (20 spins). With three
            # (base/ante wincap, buy_bonus) the draws are exactly the earlier ones.
            n_trigger = int(self.get_current_distribution_conditions().get("trigger_count", 3))
            other = next(k for k in config.scatters if k != trigger)
            table = {n: w for n, w in self.count_table(scatter["count"][other]).items()
                     if n <= min(2, config.num_reels - n_trigger)}
            counts = {trigger: n_trigger, other: int(get_random_outcome(table))}
        kinds = [k for k in config.scatters for _ in range(counts[k])]
        for reel, kind in zip(random.sample(range(config.num_reels), len(kinds)), kinds):
            board[reel][int(get_random_outcome(scatter["rows"]))] = kind
        return board

    def draw_respin_board(self, board: list, paired: list) -> tuple:
        """Paired scatters move down one row, every other scatter stays, every other
        cell is redrawn; a reel without a scatter may show a new one."""
        config = self.config
        moved = [(r, w, board[r][w]) for (r, w) in self.cells_of(board, paired)]
        stays = [(r, w, board[r][w]) for (r, w) in self.cells_of(board, config.scatters) if board[r][w] not in paired]
        if self.script is not None:
            boards = self.script["base"]["boards"]
            if not boards:
                raise ScriptError("the game respins, the reference has no board left")
            new = [list(column) for column in boards.pop(0)]
            for r, w, k in moved:
                if new[r][w + 1] != k:
                    raise ScriptError(f"{k} at {(r, w)} should be at row {w + 1} after the respin")
            for r, w, k in stays:
                if new[r][w] != k:
                    raise ScriptError(f"{k} at {(r, w)} should stay")
            return new, moved
        scatter = self.get_current_distribution_conditions()["scatter"]
        strips = self.base_strips()
        new = [self.window(strips, reel) for reel in range(config.num_reels)]
        for r, w, k in moved:
            new[r][w + 1] = k
        for r, w, k in stays:
            new[r][w] = k
        held = {r for r, _, _ in moved + stays}
        p_new = scatter["respin_new"]
        for reel in range(config.num_reels):
            if reel in held:
                continue
            u = random.random()
            for kind in config.scatters:
                if u < p_new[kind]:
                    new[reel][int(get_random_outcome(scatter["rows"]))] = kind
                    break
                u -= p_new[kind]
        return new, moved

    def decide_card_hook(self, board: list):
        """(reel, row, kind) or None. The card hook turns an ordinary cell on a reel with
        no scatter into a kind that already shows two or more."""
        config = self.config
        counts = self.scatter_counts(board)
        free_reels = [r for r in range(config.num_reels) if not any(s in config.scatters for s in board[r])]
        free = [(r, w) for r in free_reels for w in range(config.num_rows[r])]
        if self.script is not None:
            hook = self.script["base"]["hook"]
            if hook is None:
                return None
            reel, row = hook
            kinds = [k for k in config.scatters if counts[k] >= 2]
            if (reel, row) not in free or len(kinds) != 1:
                raise ScriptError(f"reference card hook at {hook} breaks the card-hook rule (counts {counts})")
            return reel, row, kinds[0]
        hook_p = self.get_current_distribution_conditions()["scatter"]["card_hook"]
        cands = []
        for kind in config.scatters:
            n = counts[kind]
            others = [counts[k] for k in config.scatters if k != kind]
            if n < 2 or (n + 1 >= 3 and max(others) >= 3):
                continue
            p = hook_p.get(f"{kind}_{n}", 0.0)
            if p > 0:
                cands.append((kind, p))
        if not cands or not free or random.random() >= max(p for _, p in cands):
            return None
        kind = random.choices([k for k, _ in cands], weights=[p for _, p in cands])[0]
        reel, row = random.choice(free)
        return reel, row, kind

    # ------------------------------------------------------------------
    # base round
    # ------------------------------------------------------------------
    def board_wins(self, board: list) -> int:
        wins = self.line_wins(board)
        if not wins:
            return 0
        total = sum(w["win"] for w in wins)
        win_info_event(self, wins, total)
        return total

    def play_base(self, trigger=None) -> None:
        config = self.config
        board = self.draw_first_board(trigger)
        base_reveal_event(self, board)
        total = self.board_wins(board)
        respin = 0
        while True:
            paired = self.needs_respin(board)
            if not paired:
                break
            respin += 1
            board, moved = self.draw_respin_board(board, paired)
            scatter_respin_event(self, respin, moved)
            base_reveal_event(self, board)
            total += self.board_wins(board)
        if self.script is not None and self.script["base"]["boards"]:
            raise ScriptError(f"the game stopped with {len(self.script['base']['boards'])} reference boards left")
        self.respins = respin
        hook = None if trigger is not None else self.decide_card_hook(board)
        if hook is not None:
            reel, row, kind = hook
            card_hook_event(self, reel, row, board[reel][row], kind)
            board[reel][row] = kind
            self.record({"symbol": "cardHook", "toSymbol": kind})
        # At most 5 boards (two kinds x two moves + the first) of at most 2,000x each:
        # the base game cannot reach the 20,000x cap on its own.
        assert total < int(round(config.wincap * 100)), "base game reached the cap"
        if total:
            set_win_event(self, total)
        self.base_x100 = total
        self.total_x100 = total
        self.win_manager.update_spinwin(total / 100)
        set_total_win_event(self, total)
        self.win_manager.update_gametype_wins(self.gametype)
        if respin:
            self.record({"symbol": "respin", "count": respin})
        counts = self.scatter_counts(board)
        self.feature = None
        for kind in config.scatters:
            if counts[kind] >= 3:
                self.feature = config.feature_of[kind]
                self.trigger_cells = self.cells_of(board, kind)
                self.record({"kind": counts[kind], "symbol": kind, "gametype": config.basegame_type,
                             "feature": self.feature})

    # ------------------------------------------------------------------
    # FREE GAME
    # ------------------------------------------------------------------
    def draw_balloons(self, fg: dict) -> list:
        if self.script is not None:
            return list(self.script["fg"]["prizes"])
        count = int(get_random_outcome(fg["balloon_count"]))
        pool = dict(fg["balloon_weights"])
        # 2026-12-06: a buy may guarantee prizes ("balloon_fixed"); they are taken out of the pool,
        # `count` more are drawn as usual, and each fixed prize is popped at a random place before END.
        # Without fixed prizes the draws are exactly the earlier ones.
        fixed = list(fg.get("balloon_fixed", ()))
        for prize in fixed:
            pool.pop(prize, None)
        prizes = []
        for _ in range(min(count, len(pool))):
            prize = random.choices(list(pool), weights=list(pool.values()))[0]
            prizes.append(prize)
            del pool[prize]
        for prize in fixed:
            prizes.insert(random.randrange(len(prizes) + 1), prize)
        return prizes + ["end"]

    def draw_fg_board(self, strips: list, fg: dict, guest_plus: bool) -> tuple:
        config = self.config
        if self.script is not None:
            spins = self.script["fg"]["spins"]
            if not spins:
                raise ScriptError("the game wants another FREE GAME spin, the reference has none left")
            self.scripted_spin = spins.pop(0)
            board = [list(column) for column in self.scripted_spin["board"]]
            mults = dict(self.scripted_spin["mults"])
            if set(mults) != set(self.cells_of(board, config.guest_name)):
                raise ScriptError("reference F multipliers do not match the F cells")
            return board, mults
        board = [self.window(strips, reel) for reel in range(config.num_reels)]
        if guest_plus:
            ordinary = [(r, w) for r, column in enumerate(board) for w, s in enumerate(column)
                        if s not in (config.wild_name, config.guest_name)]
            if ordinary:
                r, w = random.choice(ordinary)
                board[r][w] = config.guest_name
        mults = {cell: int(get_random_outcome(fg["mults"])) for cell in self.cells_of(board, config.guest_name)}
        return board, mults

    def reel_in_column(self, strips: list, reel: int) -> list:
        """Three cells for a reelIn: one W, two ordinary symbols from that reel's strip."""
        config = self.config
        strip = strips[reel]
        column = []
        for _ in range(config.num_rows[reel]):
            while True:
                s = strip[random.randrange(len(strip))]
                if s not in (config.wild_name, config.guest_name):
                    break
            column.append(s)
        column[random.randrange(len(column))] = config.wild_name
        return column

    def fg_special(self, board: list, mults: dict, strips: list, fg: dict, reel_in_p: float):
        """At most one special per spin; applied to board/mults in place. Returns its name."""
        config = self.config
        wild, guest = config.wild_name, config.guest_name
        has_w = any(wild in column for column in board)
        has_f = any(guest in column for column in board)
        if self.script is not None:
            scripted = self.scripted_spin.get("reel_in")
            if scripted is None:
                return None
            reel, to = scripted["reel"], list(scripted["to"])
            if not has_f or has_w or guest in board[reel] or to.count(wild) != 1 or guest in to:
                raise ScriptError(f"reference reelIn on reel {reel} breaks the reelIn rule")
            reel_in_event(self, reel, board[reel], to)
            board[reel] = to
            return "reelIn"
        if has_w:
            u = random.random()
            if u < fg["fireworks_p"]:
                kind, count_table, table = FIREWORKS, fg["fireworks_cells"], fg["fireworks_mults"]
            elif u < fg["fireworks_p"] + fg["spotlight_p"]:
                kind, count_table, table = SPOTLIGHT, fg["spotlight_cells"], fg["mults"]
            else:
                return None
            cands = [(r, w) for r, column in enumerate(board) for w, s in enumerate(column) if s not in (wild, guest)]
            if not cands:
                return None
            cells = sorted(random.sample(cands, min(int(get_random_outcome(count_table)), len(cands))))
            out = []
            for r, w in cells:
                m = int(get_random_outcome(table))
                out.append((r, w, board[r][w], m))
                board[r][w] = guest
                mults[(r, w)] = m
            fg_cells_event(self, kind, out)
            return kind
        if has_f and random.random() < reel_in_p:
            reels = [r for r in range(config.num_reels) if guest not in board[r]]
            if not reels:
                return None
            reel = random.choice(reels)
            to = self.reel_in_column(strips, reel)
            reel_in_event(self, reel, board[reel], to)
            board[reel] = to
            return "reelIn"
        return None

    def run_fg(self) -> None:
        config = self.config
        fg = self.get_current_distribution_conditions()["fg"]
        cap = int(round(config.wincap * 100))
        self.reset_fs_spin()
        base_total = self.script["fg"]["total"] if self.script is not None else \
            config.fg_spins[min(len(self.trigger_cells), 5)]
        trigger_event(self, base_total, self.trigger_cells, "FREE")
        prizes = self.draw_balloons(fg)
        balloon_pick_event(self, prizes)
        total = base_total + 2 * prizes.count("freeSpinsPlus2")
        if total != base_total:
            retrigger_event(self, total)
        wilds = 4 if "level2" in prizes else 0
        if wilds:
            level_up_event(self, wilds, self.level_of(wilds))
        strips = config.reels[fg["strips_plus"] if "wildPlus" in prizes else fg["strips"]]
        reel_in_p = fg["reel_in_p_plus"] if "reelIn" in prizes else fg["reel_in_p"]
        guest_plus = "guestPlus" in prizes
        fg_x100 = 0
        capped = False
        for spin in range(total):
            self.fg_spins_played += 1
            update_free_spin_event(self, spin + 1, total)
            board, mults = self.draw_fg_board(strips, fg, guest_plus)
            fg_reveal_event(self, board, mults)
            special = self.fg_special(board, mults, strips, fg, reel_in_p)
            if special:
                self.record({"symbol": special})
            wins = self.line_wins(board)
            wild_cells = self.cells_of(board, config.wild_name)
            guest_cells = self.cells_of(board, config.guest_name)
            level = self.level_of(wilds)
            if wild_cells and guest_cells:
                guests = [{"reel": r, "row": w, "multiplier": mults[(r, w)]} for r, w in guest_cells]
                n = len(wild_cells)
                collect = sum(g["multiplier"] for g in guests) * 100 * level * n
                wild_collect_event(self, wild_cells, guests, level, collect)
                wins.append({
                    "symbol": config.wild_name, "kind": n, "win": collect,
                    "positions": [{"reel": r, "row": w} for r, w in wild_cells + guest_cells],
                    "meta": {"wildCollect": True, "multiplier": level * n,
                             "winWithoutMult": sum(g["multiplier"] for g in guests) * 100, "globalMult": 1,
                             "levelMultiplier": level, "wilds": n, "guestMultipliers": guests},
                })
            win = sum(w["win"] for w in wins)
            if self.base_x100 + fg_x100 + win >= cap:
                capped = True
                win = cap - self.base_x100 - fg_x100
                clamp_in_order(wins, win)
            if wins:
                win_info_event(self, wins, win)
            fg_x100 += win
            set_total_win_event(self, self.base_x100 + fg_x100)
            if capped:
                self.wincap_triggered = True
                wincap_event(self, cap)
                break
            if wild_cells:
                before = self.level_of(wilds)
                wilds += len(wild_cells)
                after = self.level_of(wilds)
                if after != before:
                    level_up_event(self, wilds, after)
                    self.record({"symbol": "level", "multiplier": after})
        if self.script is not None and self.script["fg"]["spins"]:
            raise ScriptError(f"the FREE GAME ended with {len(self.script['fg']['spins'])} reference spins left")
        self.fg_win_x100 = fg_x100
        self.finish_feature(fg_x100)

    def finish_feature(self, amount: int) -> None:
        self.win_manager.update_spinwin(amount / 100)
        set_win_event(self, amount)
        self.total_x100 = self.base_x100 + amount
        set_total_win_event(self, self.total_x100)
        free_spin_end_event(self, amount)
        self.win_manager.update_gametype_wins(self.gametype)

    # ------------------------------------------------------------------
    # BONUS
    # ------------------------------------------------------------------
    def bonus_board(self, seats: dict, booths: dict) -> list:
        config = self.config
        board = []
        for reel in range(config.num_reels):
            column = [{"name": config.guest_name, "multiplier": seats[(reel, row)]} if (reel, row) in seats
                      else {"name": "EMPTY"} for row in range(config.num_rows[reel])]
            column.append({"name": "BOOTH", "multiplier": booths[reel]} if reel in booths else {"name": "EMPTY"})
            board.append(column)
        return board

    def draw_bonus_round(self, seats: dict, bonus: dict) -> tuple:
        """(drops [(reel, row, mult)], champagne-tower reel or None) for this round."""
        config = self.config
        empty = [(r, w) for r in range(config.num_reels) for w in range(config.num_rows[r]) if (r, w) not in seats]
        if self.script is not None:
            rounds = self.script["bonus"]
            if not rounds:
                raise ScriptError("the game wants another BONUS round, the reference has none left")
            scripted = rounds.pop(0)
            drops = [tuple(d) for d in scripted["drops"]]
            if any((r, w) not in empty for r, w, _ in drops):
                raise ScriptError(f"reference drop into an occupied seat: {drops}")
            if (scripted["tower"] is not None) != bool(drops):
                raise ScriptError("reference tower without a drop (or a drop without a tower)")
            return drops, scripted["tower"]
        # 2026-12-06: a buy may seat guests in each of its first `sure_drops` rounds; from then on (and
        # always without the key) a round drops with drop_p, with exactly the earlier draws.
        if self.bonus_rounds > bonus.get("sure_drops", 0) and random.random() >= bonus["drop_p"]:
            return [], None
        cells = sorted(random.sample(empty, min(int(get_random_outcome(bonus["drop_count"])), len(empty))))
        drops = [(r, w, int(get_random_outcome(bonus["mults"]))) for r, w in cells]
        return drops, random.randrange(config.num_reels)

    def run_bonus(self) -> None:
        config = self.config
        bonus = self.get_current_distribution_conditions()["bonus"]
        cap = int(round(config.wincap * 100))
        self.reset_fs_spin()
        trigger_event(self, config.bonus_respins, self.trigger_cells, "BONUS")
        seats, booths = {}, {}
        respins = config.bonus_respins
        self.bonus_rounds = 0
        capped = False
        while True:
            self.bonus_rounds += 1
            bonus_reveal_event(self, self.bonus_board(seats, booths))
            respins -= 1
            bonus_respins_event(self, respins)
            drops, tower = self.draw_bonus_round(seats, bonus)
            if drops:
                seat_drop_event(self, [{"reel": r, "row": w, "multiplier": m} for r, w, m in drops])
                for r, w, m in drops:
                    seats[(r, w)] = m
            if tower is not None:
                hit = sorted(p for p in seats if p[0] == tower)
                success = bool(hit) or tower in booths
                for p in hit:
                    seats[p] *= 2
                if tower in booths:
                    booths[tower] *= 2
                champagne_tower_event(self, tower, success,
                                      [{"reel": r, "row": w, "multiplier": seats[(r, w)]} for r, w in hit],
                                      booths.get(tower))
            for reel in range(config.num_reels):
                rows = range(config.num_rows[reel])
                if all((reel, w) in seats for w in rows):
                    taken = [{"reel": reel, "row": w, "multiplier": seats.pop((reel, w))} for w in rows]
                    booths[reel] = booths.get(reel, 0) + sum(g["multiplier"] for g in taken)
                    booth_collect_event(self, reel, taken, booths[reel])
            if drops:
                respins = config.bonus_respins
                bonus_respins_event(self, respins)
            if self.base_x100 + 100 * sum(booths.values()) >= cap:
                capped = True
                self.wincap_triggered = True
                wincap_event(self, cap)
                break
            if respins == 0:
                break
        if self.script is not None and self.script["bonus"]:
            raise ScriptError(f"the game ended the BONUS with {len(self.script['bonus'])} reference rounds left")
        wins = [{"symbol": "BOOTH", "kind": 1, "win": v * 100, "positions": [{"reel": r, "row": config.num_rows[r]}],
                 "meta": {"multiplier": v, "winWithoutMult": 100, "globalMult": 1, "bonusCell": True}}
                for r, v in sorted(booths.items())]
        amount = 100 * sum(booths.values())
        if capped:
            amount = cap - self.base_x100
            clamp_in_order(wins, amount)
        if wins:
            win_info_event(self, wins, amount)
        self.bonus_win_x100 = amount
        self.finish_feature(amount)
