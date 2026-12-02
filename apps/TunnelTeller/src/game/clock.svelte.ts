import { onMount } from 'svelte';

/**
 * One frame clock for the presentation. Components that draw a beat read
 * `clock.now` (a performance.now() timestamp) while they are mounted; it ticks
 * on requestAnimationFrame only while at least one of them is.
 */
export const clock = $state({ now: performance.now() });

let users = 0;
let raf = 0;
const tick = (t: number) => {
	clock.now = t;
	if (users > 0) raf = requestAnimationFrame(tick);
};

export const useClock = () => {
	onMount(() => {
		users += 1;
		if (users === 1) raf = requestAnimationFrame(tick);
		return () => {
			users -= 1;
			if (users === 0) cancelAnimationFrame(raf);
		};
	});
};

/** 0..1 progress of [start, end] at now */
export const progress = (now: number, start: number, end: number) =>
	end <= start ? (now >= end ? 1 : 0) : Math.min(1, Math.max(0, (now - start) / (end - start)));

export const easeOutCubic = (t: number) => 1 - (1 - t) ** 3;
export const easeInQuart = (t: number) => t ** 4;
export const easeOutQuart = (t: number) => 1 - (1 - t) ** 4;
export const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);

/** piecewise-linear keys [[t, v], ...] sampled at t */
export const keyed = (keys: [number, number][], t: number) => {
	if (t <= keys[0][0]) return keys[0][1];
	for (let i = 1; i < keys.length; i++) {
		if (t <= keys[i][0]) {
			const [t0, v0] = keys[i - 1];
			const [t1, v1] = keys[i];
			return v0 + ((v1 - v0) * (t - t0)) / (t1 - t0);
		}
	}
	return keys[keys.length - 1][1];
};
