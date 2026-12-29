import type { Track } from './flowWarp';

/**
 * When each drawing of an act stands, per symbol: for a win at each speed and for a cell that acts while the board is idle. Of the
 * drawings 1 and 8 are the resting picture, 2 leans the other way, 5 is the
 * furthest it goes, 6 and 7 bring it back. A win stays at 5 until its cell leaves; the shortest one goes there from the end.
 */
export type ActTimeline = { win: Track; turbo: Track; superTurbo: Track; idle: Track };

const END = 8;
const TOP = 5;
/** the settling at the top, frames after it and how far off */
const rock = (frame: number, by: number): (readonly [number, number])[] => [[frame + 4, TOP - by], [frame + 9, TOP + by * 0.6], [frame + 14, TOP - by * 0.3]];
type Way = {
	/** win at normal speed: [frame, drawing] on the way up, and when it is there */
	win: readonly (readonly [number, number])[];
	/** the same in half the time */
	turbo: readonly (readonly [number, number])[];
	/** back from the top while the board is idle: [frames after the hold, drawing] */
	home: readonly (readonly [number, number])[];
	/** how long the idle act stays at the top, frames */
	hold: number;
	/** how hard it rocks at the top */
	by: number;
};
const act = ({ win, turbo, home, hold, by }: Way): ActTimeline => {
	const peak = win.at(-1)![0];
	const quick = turbo.at(-1)![0];
	const back = peak + hold;
	const frames = back + home.at(-1)![0];
	return {
		win: { frames: 42, peak, legs: [{ from: 1, to: TOP, keys: [[0, 1], ...win, ...rock(peak, by).filter(([frame]) => frame < 42), [42, TOP]] }] },
		turbo: { frames: 24, peak: quick, legs: [{ from: 1, to: TOP, keys: [[0, 1], ...turbo, [quick + 4, TOP - by], [quick + 7, TOP + by * 0.4], [24, TOP]] }] },
		superTurbo: { frames: 16, peak: 9, legs: [{ from: TOP, to: END, keys: [[0, END], [3, 6.35], [9, TOP - 0.03], [13, TOP + 0.02], [16, TOP]] }] },
		idle: {
			frames,
			peak,
			legs: [
				{ from: 1, to: TOP, keys: [[0, 1], ...win, [back, TOP]] },
				{ from: TOP, to: END, keys: [[back, TOP], ...home.map(([frame, p]) => [back + frame, p] as const)] },
			],
		},
	};
};

export const ACT_TIMELINE: Record<string, ActTimeline> = {
	// the handle: pulled up tight, its loop drops in two goes, and it springs back past its place
	h1: act({ win: [[5, 1.95], [9, 2.1], [15, 3.1], [18, 3.2], [24, 5.05]], turbo: [[4, 2.05], [8, 3.1], [14, 5.04]], hold: 10, by: 0.05, home: [[5, 6], [9, 6.2], [15, 7], [21, 7.3], [26, END]] }),
	// the hinge: slowly shut like a book, a moment, and flung open past flat
	h2: act({ win: [[7, 2], [13, 3], [19, 3.95], [21, 4.08], [27, 5.06]], turbo: [[4, 2.1], [10, 4], [15, 5.05]], hold: 8, by: 0.1, home: [[6, 6], [12, 6.4], [20, 7.1], [27, END]] }),
	// the key: its short arm comes round in front of us at one speed, as a hand would turn it, and goes on round behind
	h3: act({ win: [[6, 2], [12, 3], [18, 4], [25, 5.04]], turbo: [[4, 2.1], [9, 3.6], [14, 5.04]], hold: 6, by: 0.08, home: [[7, 6], [14, 7], [18, 7.3], [25, END]] }),
	// the bolt: it stretches, turns twice, each turn quicker than the last, is screwed home, and jumps
	h4: act({ win: [[6, 2], [12, 3], [17, 4], [23, 5.04]], turbo: [[4, 2], [9, 4], [15, 5.04]], hold: 9, by: 0.04, home: [[4, 6], [9, 6.15], [17, 7.1], [23, END]] }),
	// the dowels: pressed down, one goes, then the other, both hang there, and they come down on their feet
	h5: act({ win: [[6, 1.98], [10, 2.12], [14, 3.05], [19, 4], [25, 5.04]], turbo: [[4, 2.1], [8, 3.2], [15, 5.04]], hold: 5, by: 0.12, home: [[8, 6], [12, 6.2], [17, 7], [23, END]] }),
	// the part: corner after corner comes up, as wood does; it holds, and goes flat with a clap
	b: act({ win: [[7, 2], [13, 3], [19, 4], [25, 5.03]], turbo: [[4, 2.1], [9, 3.6], [14, 5.04]], hold: 12, by: 0.05, home: [[4, 6], [8, 6.2], [14, 7], [20, END]] }),
	// the instructions: pressed together, the cover swings wide open, stays to be read, and falls shut
	s: act({ win: [[6, 1.97], [9, 2.1], [15, 3.1], [20, 4], [26, 5.05]], turbo: [[4, 2.08], [9, 3.4], [15, 5.05]], hold: 16, by: 0.06, home: [[8, 6], [14, 7], [18, 7.2], [24, END]] }),
};

/**
 * The bag of screws on its way to its burst: pressed flat, it fills, is poked from inside on one side and the other, stands at its fullest,
 * leans over and is torn. [share of the swelling, drawing]; the eighth drawing is the burst, a picture of its own (components/JamSpray.svelte)
 */
const BAG: readonly (readonly [number, number])[] = [[0, 1], [0.13, 2], [0.31, 3.05], [0.45, 4], [0.64, 5.03], [0.7, 5], [0.86, 6], [1, 7]];
const bags = new Map<number, Track>();
/** one track for every length it is asked for: bags that swell together share it */
export const bagTrack = (seconds: number): Track => {
	const known = bags.get(seconds);
	if (known) return known;
	const frames = seconds * 60;
	const track: Track = { frames, peak: 0.64 * frames, legs: [{ from: 1, to: 7, keys: BAG.map(([u, p]) => [u * frames, p] as const) }] };
	bags.set(seconds, track);
	return track;
};
