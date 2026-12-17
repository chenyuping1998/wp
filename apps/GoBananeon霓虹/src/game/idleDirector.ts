/**
 * THE IDLE DIRECTOR: who on a settled board does a little something, and when
 * (the acts are game/meshWin/idles.ts).
 *
 * Every cell that is standing still and has an idle act REGISTERS itself here
 * (SymbolSprite) and unregisters the moment it spins, lands or acts. So the
 * register is, by construction, the settled board — nothing has to ask the
 * reels what they are doing.
 *
 * The director waits for the board to have been quiet for QUIET_MS — nothing
 * joining or leaving the register, no win presentation running — then every
 * GAP_MS (randomised) picks one cell, weighted toward the specials, never the
 * same cell twice running; and now and then a nearby cell answers, so the
 * motion travels across the board instead of appearing at unrelated spots.
 */
type Cell = { name: string; reel: number; row: number; play: () => boolean };

// RESTRAINT (review 2026-10-31: "poor animations"). At 1.9-4.2s with a 35%
// echo the board was never still: something twitched every couple of seconds,
// which reads as a loop running, not as a character acting. One act, then a
// long rest, and no answering cell.
const QUIET_MS = 2500;
const GAP_MS: [number, number] = [6500, 11000];
const ECHO_CHANCE = 0;
const ECHO_MS: [number, number] = [260, 520];

const cells = new Set<Cell>();
let changedAt = 0;
let presenting = false;
let last: Cell | null = null;

const now = () => performance.now();
const between = ([a, b]: [number, number]) => a + Math.random() * (b - a);

export const idleCells = {
	/** a settled cell that can act; returns its unregister */
	add(cell: Cell) {
		cells.add(cell);
		changedAt = now();
		return () => {
			cells.delete(cell);
			changedAt = now();
		};
	},
	/** a win presentation is on the board: nobody idles under it */
	/** is a win presentation on the board? (the Scatter's own waiting acts hold off under it) */
	isPresenting: () => presenting,
	setPresenting(on: boolean) {
		presenting = on;
		changedAt = now();
	},
};

const pick = (weights: Record<string, number>, not: Cell | null, neighbourOf?: Cell) => {
	const pool = [...cells].filter((c) => {
		if (c === not || (weights[c.name] ?? 0) <= 0) return false;
		if (!neighbourOf) return true;
		const distance = Math.abs(c.reel - neighbourOf.reel) + Math.abs(c.row - neighbourOf.row);
		return distance > 0 && distance <= 2;
	});
	let total = 0;
	const weightOf = (c: Cell) => {
		const distance = neighbourOf ? Math.abs(c.reel - neighbourOf.reel) + Math.abs(c.row - neighbourOf.row) : 0;
		return weights[c.name] / (distance || 1);
	};
	for (const c of pool) total += weightOf(c);
	let r = Math.random() * total;
	for (const c of pool) {
		r -= weightOf(c);
		if (r <= 0) return c;
	}
	return pool[pool.length - 1] ?? null;
};

/** runs until the returned stop is called */
export const startIdleDirector = (weights: Record<string, number>) => {
	let timer: ReturnType<typeof setTimeout> | undefined;
	let stopped = false;
	const play = (not: Cell | null, neighbourOf?: Cell) => {
		const cell = pick(weights, not, neighbourOf);
		if (cell && cell.play()) last = cell;
		return cell;
	};
	const tick = () => {
		if (stopped) return;
		const quiet = !presenting && now() - changedAt > QUIET_MS && cells.size > 0;
		if (quiet) {
			const first = play(last);
			if (first && Math.random() < ECHO_CHANCE) {
				setTimeout(() => {
					if (!stopped && !presenting && now() - changedAt > QUIET_MS) play(first, first);
				}, between(ECHO_MS));
			}
		}
		// re-check soon while the board is not quiet yet, at the gap once it is
		timer = setTimeout(tick, quiet ? between(GAP_MS) : 400);
	};
	timer = setTimeout(tick, between(GAP_MS));
	return () => {
		stopped = true;
		clearTimeout(timer);
	};
};
