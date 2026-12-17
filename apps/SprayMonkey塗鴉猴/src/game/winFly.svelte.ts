/**
 * Line values fly into the WIN meter (2026-11-24, "飛字入表"). Until now the
 * bar's WIN field jumped to the spin's total at setTotalWin, after the lines had
 * been shown, so nothing tied the number on the board to the number on the bar.
 * Now each paying line's value leaves its plate as the plate shows its total,
 * arcs down into the meter, and the meter counts up by it on landing
 * (components/WinFlyLayer.svelte draws the flights).
 *
 * Armed once per round by winInfo (with the round's own win, so the meter can
 * never pass what the round pays), disarmed at setTotalWin, so the idle replay of
 * the same lines neither flies nor replays the line notes. Positions come from two
 * probes (components/FlyProbe.svelte): one inside the board's container, one at
 * the bar's WIN number; both are read as global (stage) points every frame.
 */
import { stateBet } from 'state-shared';

type Point = { x: number; y: number };
export type Flight = { id: number; from: Point; scale: number; amount: number; start: number; dur: number; final: boolean };

export const winFly = $state({
	armed: false,
	/** the meter may not count past this (book units) */
	cap: 0,
	/** bumped on every landing: the bar pops its number */
	arrivals: 0,
	flights: [] as Flight[],
});

export const flyProbes: {
	board: ((x: number, y: number) => { p: Point; scale: number }) | null;
	meter: (() => Point) | null;
} = { board: null, meter: null };

let nextId = 0;

export const armWinFly = (roundWin: number) => {
	winFly.armed = true;
	winFly.cap = stateBet.winBookEventAmount + roundWin;
};

export const disarmWinFly = () => {
	winFly.armed = false;
};

/** a line's value leaves its plate (board units) and reaches the meter after `dur` seconds */
export const launchWinFly = (boardX: number, boardY: number, amount: number, dur: number, final: boolean) => {
	if (!winFly.armed || !flyProbes.board || !flyProbes.meter || amount <= 0) return false;
	const { p, scale } = flyProbes.board(boardX, boardY);
	winFly.flights.push({ id: nextId++, from: p, scale, amount, start: performance.now(), dur: Math.max(0.2, dur), final });
	return true;
};

export const landWinFly = (id: number) => {
	const i = winFly.flights.findIndex((f) => f.id === id);
	if (i < 0) return;
	const [f] = winFly.flights.splice(i, 1);
	stateBet.winBookEventAmount = Math.min(winFly.cap, stateBet.winBookEventAmount + f.amount);
	winFly.arrivals += 1;
};

/** a new spin, a hide: whatever is still in the air is dropped (the meter is set by the round itself) */
export const clearWinFly = () => {
	winFly.flights = [];
};
