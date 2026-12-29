/**
 * The end of the way to MAX WIN: the pages of the instructions go by, faster and faster, and stop dead with the amount. They are heard doing it (the
 * file `max_win`), and in there they stop after PAGES_STOP seconds; the blow and the band come after that. So the file begins that
 * long before the end, or in the middle of itself where less than that is left. A tap moves the end: then the file goes on from where it would be by now.
 * Plain node loads this file (design/check_sounds.mjs).
 */
export const PAGES_STOP = 1;
/** seconds by which the end may be told differently from one frame to the next */
const JITTER = 0.05;

/** `play`: from so many seconds into the file, whatever is sounding of it; `now`: seconds */
export const createPagesSound = (play: (skip: number) => void, now: () => number) => {
	let stops = Infinity;
	return {
		/** before a banner */
		reset: () => void (stops = Infinity),
		/** `left`: seconds until the pages stop on the screen; may be told in every frame */
		runOut: (left: number) => {
			const end = now() + left;
			if (left > PAGES_STOP || Math.abs(end - stops) < JITTER) return;
			stops = end;
			play(PAGES_STOP - left);
		},
	};
};
