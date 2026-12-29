import { debugging } from './debug';

/**
 * One clock for everything that is drawn by time (the lake, the slips over a win, what moves behind the board): seconds since the page was
 * opened. It runs only while somebody asks for it.
 */
export const showTime = $state({ t: 0 });
/** for design/qa_tools, ?lakedebug=1: it stands still at that second, so that two pictures of the same page are the same picture. `null`: it goes on */
let held: number | null = null;
export const holdTime = (at: number | null) => {
	if (debugging) held = at;
	return nowTime();
};
let users = 0;
let raf = 0;
const tick = (now: number) => {
	showTime.t = (debugging ? held : null) ?? now / 1000;
	raf = requestAnimationFrame(tick);
};
/** for an effect or onMount: gives back what ends it */
export const useShowTime = () => {
	if (users++ === 0) raf = requestAnimationFrame(tick);
	return () => {
		if (--users === 0) cancelAnimationFrame(raf);
	};
};
/** the same clock, read now and not at the last frame: when something begins */
export const nowTime = () => (debugging ? held : null) ?? performance.now() / 1000;
/** 0 to 1 */
export const progress = (at: number | null, seconds: number) => (at === null ? 0 : Math.min(1, Math.max(0, showTime.t - at) / Math.max(1e-3, seconds)));
