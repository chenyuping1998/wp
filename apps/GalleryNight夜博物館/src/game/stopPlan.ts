/**
 * The reels stop on the music (2026-12-25). Reel FX v1 lands reel i at 260 + 235·i ms whatever the BGM is doing,
 * so six clicks fell anywhere against it. Here the same table is QUANTISED onto the track that is playing:
 *
 *   - the last stop of the board is the anchor and lands on a beat (a beat or a half in Turbo 1, the finer grid
 *     under it in Turbo 2, where the six stops are one roll, so quick play stays quick);
 *   - the stops before it are evenly spaced pickups leading into it. The BGM is a waltz with triplet shakers, so
 *     the first choice is a third of a beat: 238 ms at 84 BPM, v1's own gap. When a whole triplet run would keep
 *     the reels waiting, the run is played in sixteenths instead; across the beat the total time after the result
 *     averages out to v1's;
 *   - a merged block that spins on to finish its merge (game/mergePath.ts) lands on a beat of its own, and
 *     `beats` lists the beats that pass while it does (WideReels pulses its frame and drums on them).
 *
 * Pure arithmetic, no imports: design/check_reel_rhythm.mjs runs it over every phase, tier and block layout.
 */

export type StopTier = 0 | 1 | 2;

export type StopEvent = {
	/** first reel of the single or block */
	reel: number;
	size: number;
	/** extra ms this block spins on for its merge (0 for a single, or a block that needs none) */
	mergeMs: number;
};

export type PlannedStop = {
	reel: number;
	size: number;
	/** ms after the slide starts at which this stop is HEARD */
	hit: number;
	/** where in the beat it falls */
	accent: 'beat' | 'half' | 'pickup';
	last: boolean;
	/** ms of the beats that pass while a merging block spins on, up to but not including its own landing */
	beats: number[];
};

type Fraction = number;
type Tier = {
	/** v1 as the engine really plays it (whole cells): first stop, gap */
	first: number;
	gap: number;
	/** the shortest slide the strip can make look like a slide, and the closest two stops may sound */
	minFirst: number;
	minGap: number;
	gaps: Fraction[];
	/** cost (ms) of anchoring the last stop on a beat / half / quarter; missing = not allowed */
	anchor: { step: Fraction; cost: number }[];
};

export const STOP_TIERS: Record<StopTier, Tier> = {
	0: { first: 272, gap: 238, minFirst: 200, minGap: 140, gaps: [1 / 2, 1 / 3, 1 / 4], anchor: [{ step: 1, cost: 0 }] },
	1: { first: 122, gap: 112, minFirst: 110, minGap: 80, gaps: [1 / 4, 1 / 6, 1 / 8], anchor: [{ step: 1, cost: 0 }, { step: 1 / 2, cost: 12 }] },
	2: { first: 104, gap: 74, minFirst: 100, minGap: 72, gaps: [1 / 6, 1 / 8, 1 / 9], anchor: [{ step: 1 / 2, cost: 0 }, { step: 1 / 4, cost: 8 }, { step: 1 / 8, cost: 40 }] },
};

const EPS = 1e-6;
const mod = (v: number, m: number) => ((v % m) + m) % m;

/** cost of a time on the grid, by the coarsest step it falls on; Infinity off the allowed grid */
const anchorCost = (t: number, phase: number, beat: number, steps: Tier['anchor']) => {
	for (const { step, cost } of steps) {
		const into = mod(t - phase, beat * step);
		if (into < 0.5 || beat * step - into < 0.5) return cost;
	}
	return Infinity;
};

/**
 * @param events the board's landings, left to right
 * @param beat   one beat of the music, ms
 * @param phase  ms from the slide's start to the next beat (0 … beat)
 * @param windUp ms the reels need before they are at speed: 0 when they are already spinning (the press started
 *               them), the cold start's share for a free spin
 */
export function planStops(events: StopEvent[], beat: number, phase: number, tier: StopTier, windUp = 0): PlannedStop[] {
	const base = STOP_TIERS[tier];
	const T: Tier = { ...base, first: Math.max(base.first, windUp + base.minFirst), minFirst: windUp + base.minFirst };
	const out: PlannedStop[] = [];
	const accentOf = (t: number): PlannedStop['accent'] => {
		const into = mod(t - phase, beat) / beat;
		if (into < 0.02 || into > 0.98) return 'beat';
		return Math.abs(into - 0.5) < 0.02 ? 'half' : 'pickup';
	};
	const push = (e: StopEvent, hit: number, last: boolean, beats: number[] = []) =>
		out.push({ reel: e.reel, size: e.size, hit, accent: accentOf(hit), last, beats });
	/** the previous landing, null at the start */
	let prev: number | null = null;

	let i = 0;
	while (i < events.length) {
		if (events[i].mergeMs > 0) {
			// a merging block: the beat nearest to where its merge would have ended, with at least one whole
			// beat (0.55 s) of spinning after the landing before it
			const e = events[i];
			const from: number = prev ?? 0;
			const wanted: number = from + (prev === null ? T.first : T.gap) + e.mergeMs;
			const step = beat * (tier === 0 ? 1 : 1 / 2);
			const floor = from + Math.max(T.minFirst, tier === 0 ? 550 : 260);
			let hit: number = phase + Math.round((wanted - phase) / step) * step;
			while (hit < floor - EPS) hit += step;
			const beats: number[] = [];
			for (let b = hit - beat; b > from + (prev === null ? 120 : 0.35 * beat); b -= beat) beats.unshift(b);
			push(e, hit, i === events.length - 1, beats);
			prev = hit;
			i += 1;
			continue;
		}
		// a run of ordinary landings: up to the next merging block, or the end of the board
		let j = i;
		while (j < events.length && events[j].mergeMs === 0) j += 1;
		const run = events.slice(i, j);
		const m = run.length;
		const final = j === events.length;
		let best: { cost: number; first: number; gap: number } | null = null;
		for (const fraction of T.gaps) {
			const gap = beat * fraction;
			if (gap < T.minGap) continue;
			// The run may end on any point of the finest anchor grid; one that only leads up to a merging block
			// may also end on its own pickup grid, at little cost (the block is the accent there).
			const steps = final ? T.anchor : [...T.anchor.map((a) => ({ step: a.step, cost: a.cost * 0.3 })), { step: fraction, cost: 60 }];
			const finest = Math.min(...steps.map((s) => s.step)) * beat;
			const nominal: number = prev === null ? T.first + (m - 1) * T.gap : prev + m * T.gap;
			const start = phase + Math.floor((nominal - 2 * beat - phase) / finest) * finest;
			for (let end = start; end <= nominal + 2 * beat; end += finest) {
				const first = end - (m - 1) * gap;
				const lead = prev === null ? first : first - prev;
				if (lead < (prev === null ? T.minFirst : T.minGap) - EPS) continue;
				const anchor = anchorCost(end, phase, beat, steps);
				if (anchor === Infinity) continue;
				// after a block the run keeps its own spacing from the block on
				const leadCost: number = prev === null ? 0.8 * Math.abs(first - T.first) : Math.abs(lead - T.gap) + 1.2 * Math.abs(lead - gap);
				const cost: number = leadCost + (m - 1) * Math.abs(gap - T.gap) + anchor;
				if (!best || cost < best.cost - EPS) best = { cost, first, gap };
			}
		}
		// nothing fits (a tempo this table was not made for): v1's own spacing
		const { first, gap }: { first: number; gap: number } = best ?? { first: prev === null ? T.first : prev + T.gap, gap: T.gap };
		run.forEach((e, k) => push(e, first + k * gap, final && k === m - 1));
		prev = first + (m - 1) * gap;
		i = j;
	}
	return out;
}
