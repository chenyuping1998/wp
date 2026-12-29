import { setTier, showTier, waitSeconds } from './showClock';
import type { Beat } from './timing/beat';

/**
 * The right margin's clock: the time its pictures run on, and what a long spin does to its beats.
 *
 * Falls, the quill, rewards, the shell and the bosses take their whole beat at the set speed, however long the chain is.
 * Only when a spin has shown LONG seconds of beats does the next clearing or reward go one column down, and never inside
 * one. What is counted is the beats, never a watch: a replay runs the same, and a quick beat never means "nothing more".
 */
const LONG = [5, 8] as const;
let played = 0;
let column: 0 | 1 | 2 = 0;

/** a new board */
export const startSpin = () => {
	played = 0;
	column = 0;
};
/** seconds the round has waited in a beat of its own */
export const countBeat = (seconds: number) => (played += seconds);
/** a clearing, a reward or a boss's prize begins */
export const nextBeat = () => (column = played >= LONG[1] ? 2 : played >= LONG[0] ? 1 : 0);

/** the column in force; read again at every beat, so a press of stop takes the next one */
const tier = () => {
	const set = setTier();
	const pressed = showTier() > set ? 1 : 0;
	return Math.min(2, Math.max(set, column) + pressed) as 0 | 1 | 2;
};
export const lasts = (beat: Beat) => beat[tier()];
export const play = (beat: Beat) => {
	const seconds = lasts(beat);
	countBeat(seconds);
	return waitSeconds(seconds);
};

/** Seconds, for pictures only: an act that began at `at` is `marginTime.t - at` old. It stands still while it is held */
export const marginTime = $state({ t: 0 });
let holds = 0;
/** everything in the margin stops; two that overlap both have to let go */
export const holdMargin = () => {
	holds += 1;
	let held = true;
	return () => {
		if (held) holds -= 1;
		held = false;
	};
};
export const marginHeld = () => holds > 0;

let users = 0;
let raf = 0;
/** runs the clock while a component that draws from it is there: `onMount(useMarginTime)` */
export const useMarginTime = () => {
	users += 1;
	if (users === 1) {
		let last = performance.now();
		raf = requestAnimationFrame(function tick(now) {
			if (!holds) marginTime.t += Math.max(0, now - last) / 1000;
			last = now;
			raf = requestAnimationFrame(tick);
		});
	}
	return () => {
		users -= 1;
		if (users === 0) cancelAnimationFrame(raf);
	};
};
/** 0 to 1 over `seconds` from `at` */
export const progress = (at: number, seconds: number) => Math.min(1, Math.max(0, (marginTime.t - at) / Math.max(1e-3, seconds)));
