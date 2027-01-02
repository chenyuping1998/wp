/**
 * Timetables on the music (2027-01-02). Pure sums, no game state, so design/check_beat_plan.mjs can hold them to what they
 * say: every table is worked out from ONE starting moment, the thing the player waits for falls on a beat, and the run
 * that leads to it is in even sixteenths. `beat` is the quarter note in ms, `grid(beats, from)` the next multiple of
 * `beats` at or after `from` (musicClock.nextAt), all moments are performance.now().
 *
 * Without music `beat` is null: the same tables in their old fixed times. Turbo passes null as well and its own factor.
 */
export type Grid = (beats: number, from: number) => number;

// ---- reels ------------------------------------------------------------------------------------------------------------
/** the strip needs this long to have something to slide through before the first reel stands */
export const FIRST_STOP_MS = 180;
/** reels stopped off the music: first stop, then the gap (ms) */
export type StopTable = { firstMs: number; gapMs: number };
/** a teased reel turns this many beats longer than the one before it; the last one of the spin a whole bar */
export const TEASE_BEATS = 3;
export const TEASE_LAST_BEATS = 4;
const TEASE_MS = 1750;

/**
 * When each of a spin's reels stands, in the order they stop. Untouched reels: the fifth on a beat and the others on the
 * sixteenths before it, so the first stands on the beat too. Teased reels: each on a beat of its own.
 */
export function reelStops({ now, teased, beat, grid, table }: { now: number; teased: boolean[]; beat: number | null; grid: Grid; table: StopTable }) {
	const stops: number[] = [];
	const plain = teased.includes(true) ? teased.indexOf(true) : teased.length;
	if (beat === null) {
		for (let i = 0; i < plain; i++) stops.push(now + table.firstMs + table.gapMs * i);
		for (let i = plain; i < teased.length; i++) stops.push((stops[i - 1] ?? now) + TEASE_MS);
		return stops;
	}
	const step = beat / 4;
	if (plain > 0) {
		const last = grid(1, now + FIRST_STOP_MS + step * (plain - 1));
		for (let i = 0; i < plain; i++) stops.push(last - step * (plain - 1 - i));
	}
	for (let i = plain; i < teased.length; i++) {
		const beats = i === teased.length - 1 ? TEASE_LAST_BEATS : TEASE_BEATS;
		stops.push(i === 0 ? grid(1, now + 2 * beat) : grid(1, stops[i - 1] + (beats - 0.5) * beat));
	}
	return stops;
}

// ---- shots --------------------------------------------------------------------------------------------------------------
/** the gap between two shots of a volley: sixteenths, thirty-seconds once there are more than six */
export const shotGap = (count: number, beat: number) => (count > 6 ? beat / 8 : beat / 4);
/**
 * A volley's own rhythm, in beats from its first shot: a horse at the gallop (long, short-short), which is also how the
 * guitars of the free spins are strummed. It is longer than a plain run of sixteenths, so it is ridden only when what
 * comes after (`next`, from the last shot's moment) falls on the same beat either way. More than six run in thirty-seconds.
 */
export const volley = (count: number, first: number, beat: number, next: (last: number) => number) => {
	const shots = (at: (i: number) => number) => Array.from({ length: count }, (_, i) => first + at(i) * beat);
	const run = shots((i) => i * (count > 6 ? 1 / 8 : 1 / 4));
	if (count < 2 || count > 6) return run;
	const gallop = shots((i) => (count === 2 ? i / 2 : Math.floor(i / 3) + [0, 0.5, 0.75][i % 3]));
	return next(gallop[count - 1]) <= next(run[count - 1]) + 1 ? gallop : run;
};
/** `ms` as a whole number of sixteenths, one at least */
export const sixteenths = (ms: number, beat: number) => Math.max(1, Math.round(ms / (beat / 4))) * (beat / 4);
/** the tally's multiplications, in beats from the first: an even pair, then the last one after a held breath */
export const tallyBeats = (count: number) => (count <= 1 ? [0].slice(0, count) : count === 2 ? [0, 1] : [0, 0.5, 1.5]);

// ---- the big win ------------------------------------------------------------------------------------------------------------
export type ClimbStage = { tier: string; at: number; until: number; from: number; to: number };
const TIERS = ['big', 'superwin', 'mega', 'epic'];
/** the maths' standard win levels: × the bet */
export const TIER_FLOOR: Record<string, number> = { big: 15, superwin: 30, mega: 50, epic: 100 };
/** beats the plaque stays on a tier it is going to leave / on the one it ends on */
export const CLIMB_BEATS = 4;
export const CLIMB_LAST_BEATS = 8;

/**
 * A big win in stages: the plaque lands on BIG at `hit`, and the count reaches each tier's floor exactly on the bar where
 * the next plaque comes down. `x` is the win in bets. MAX WIN has a stage of its own that the count is already full for.
 */
export function winClimb({ x, alias, hit, beat }: { x: number; alias: string; hit: number; beat: number }): ClimbStage[] {
	const top = alias === 'max' ? TIERS.length - 1 : Math.max(0, TIERS.indexOf(alias));
	const stages: ClimbStage[] = [];
	let at = hit, from = 0;
	for (let i = 0; i <= top; i++) {
		const last = i === top;
		const to = last ? x : Math.min(x, TIER_FLOOR[TIERS[i + 1]]);
		const until = at + (last ? CLIMB_LAST_BEATS : CLIMB_BEATS) * beat;
		stages.push({ tier: TIERS[i], at, until, from, to });
		at = until;
		from = to;
	}
	if (alias === 'max') stages.push({ tier: 'max', at, until: at + CLIMB_BEATS * beat, from: x, to: x });
	return stages;
}
/** how much of the win shows at `now`: each stage gathers pace into its bar, the last one slows into the final figure */
export function climbValue(stages: ClimbStage[], now: number) {
	const i = Math.max(0, stages.findLastIndex((s) => now >= s.at));
	const s = stages[i];
	const u = Math.max(0, Math.min(1, (now - s.at) / Math.max(1, s.until - s.at)));
	const counts = stages.filter((k) => k.to > k.from).length;
	return s.from + (s.to - s.from) * (i >= counts - 1 ? 1 - (1 - u) ** 2.4 : u ** 1.35);
}

// ---- the board's own moves ------------------------------------------------------------------------------------------------
/** old fixed lengths (ms, before the speed factor k) and the shortest a wind-up may be */
export type ShotMoves = { windMs: number; staggerMs: number; flightMs: number; stepMs: number; holdMs: number; count: number; k: number };

/** A bounty collect: the first shot on a half beat, the volley at a gallop, every catch on a sixteenth, the last stamp on a beat. */
/** `first`: she is already drawing (bookEventHandlerMap leadIn), her first shot breaks then */
export function collectPlan({ now, factors, moves, beat, grid, first: drawn }: { now: number; factors: number; moves: ShotMoves; beat: number | null; grid: Grid; first?: number }) {
	const { k, count } = moves;
	const many = Array.from({ length: count }, (_, i) => i);
	if (beat === null) {
		const first = now + moves.windMs * k, flight = moves.flightMs * k;
		const hits = many.map((i) => first + i * moves.staggerMs * k);
		const lands = hits.map((t) => t + flight);
		const steps = Array.from({ length: factors }, (_, i) => lands[count - 1] + (140 + moves.stepMs * (i + 1)) * k);
		const sealAt = steps[factors - 1] ?? lands[count - 1] + 140 * k;
		return { hits, lands, steps, sealAt, endAt: sealAt + moves.holdMs * k };
	}
	const flight = sixteenths(moves.flightMs * k, beat);
	const first = drawn ?? grid(0.5, now + moves.windMs * k * 0.88);
	const stampAfter = (last: number) => grid(1, last + flight + 0.3 * beat);
	const hits = volley(count, first, beat, stampAfter);
	const lands = hits.map((t) => t + flight);
	const from = stampAfter(hits[count - 1]);
	const steps = tallyBeats(factors).map((b) => from + b * beat);
	const sealAt = steps[factors - 1] ?? from;
	return { hits, lands, steps, sealAt, endAt: sealAt + (factors > 1 ? 1.5 : 1) * beat };
}

/** The Hired Gun's posters: shot up at a gallop, each nailed a whole number of them later; she lands on the next beat. */
export function nailPlan({ now, moves, arriveMs, beat, grid, first: drawn }: { now: number; moves: ShotMoves; arriveMs: number; beat: number | null; grid: Grid; first?: number }) {
	const { k, count } = moves;
	const many = Array.from({ length: count }, (_, i) => i);
	const drop = beat === null ? moves.flightMs * k : sixteenths(moves.flightMs * k, beat);
	const first = drawn ?? (beat === null ? now + moves.windMs * k : grid(0.5, now + moves.windMs * k * 0.88));
	const shots = beat === null ? many.map((i) => first + i * moves.staggerMs * k) : volley(count, first, beat, (last) => grid(1, last + drop + (60 + arriveMs) * k));
	const lands = shots.map((t) => t + drop);
	const ready = (lands[count - 1] ?? first) + (60 + arriveMs) * k;
	const arriveAt = beat === null ? ready + 60 * k : grid(1, ready);
	return { shots, lands, drop, arriveAt, endAt: arriveAt + (beat === null ? moves.holdMs * k : beat / 2) };
}

/** Win lines: the bullet passes a reel every 1/8 beat (1/16 when quick) and reaches the last one on the beat. */
export function linePlan({ now, last, quick, beat, grid, big = false }: { now: number; last: number; quick: boolean; beat: number | null; grid: Grid; /** a plaque follows: the last cell on a whole beat */ big?: boolean }) {
	const gap = beat === null ? (quick ? 40 : 90) : beat / 8;
	const end = beat === null ? now + gap * last : grid(big ? 1 : 0.5, now + gap * last);
	return { gap, hits: Array.from({ length: last + 1 }, (_, i) => end - (last - i) * gap) };
}

/**
 * From a big win's last line to its plaque: one bar, whatever the tempo. The lines hold until the plaque's own pick-up
 * (three quarters of a beat, and what the speakers take) has to start.
 */
export const BUILD_BEATS = 4;
export const buildPlan = (lineAt: number, beat: number) => ({ plaqueAt: lineAt + BUILD_BEATS * beat, holdMs: (BUILD_BEATS - 0.75) * beat - 130 });

/**
 * She starts to draw while the last reel is still settling (its bounce takes `settleMs`), so the first shot breaks on the
 * first half beat the board can take one.
 */
export const leadInPlan = ({ lastStopAt, settleMs, drawMs, grid }: { lastStopAt: number; settleMs: number; drawMs: number; grid: Grid }) => {
	const shotAt = grid(0.5, lastStopAt + Math.max(settleMs, drawMs * 0.8));
	return { shotAt, drawAt: shotAt - Math.min(drawMs * 1.25, shotAt - lastStopAt) };
};

/** Amounts that leave the board for the WIN land there in sixteenths, the last on a half beat; `flight` ms each. */
export const PAY_FLIGHT_MS = 400;
export function payPlan({ now, count, beat, grid, k }: { now: number; count: number; beat: number | null; grid: Grid; k: number }) {
	const flight = PAY_FLIGHT_MS * k, gap = beat === null ? 80 * k : beat / 4, soonest = now + flight + gap * (count - 1);
	const last = beat === null ? soonest : grid(0.5, soonest);
	return { flight, lands: Array.from({ length: count }, (_, i) => last - (count - 1 - i) * gap) };
}

/** a full cylinder is shut and spun this long before the new figure is stamped on it (the pick-up of cylinder_up_*) */
export const LEVEL_WIND_MS = 330;
/** a round's way from the tally plate into its chamber */
export const ROUND_FLIGHT_MS = 300;
/** The cylinder takes its bullets in sixteenths (thirty-seconds past six); a full one is spun and stamped on a half beat and rests one. */
export function loadPlan({ now, count, fillsAfter, beat, grid, k }: { now: number; count: number; fillsAfter: (i: number) => boolean; beat: number | null; grid: Grid; k: number }) {
	const gap = beat === null ? 95 * k : shotGap(count, beat);
	const loads: number[] = [], levels: (number | null)[] = [];
	const wind = LEVEL_WIND_MS * (beat === null ? k : 1);
	let at = beat === null ? now + ROUND_FLIGHT_MS * k : grid(0.25, now + ROUND_FLIGHT_MS);
	for (let i = 0; i < count; i++) {
		loads.push(at);
		at += gap;
		if (fillsAfter(i)) {
			const level = beat === null ? at - gap + wind : grid(0.5, at - gap + wind);
			levels.push(level);
			at = level + (beat === null ? 520 * k : beat);
		} else levels.push(null);
	}
	return { loads, levels, endAt: at };
}
