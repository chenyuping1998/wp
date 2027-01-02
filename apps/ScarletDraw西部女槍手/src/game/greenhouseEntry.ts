import { clamp01 } from './introMotion.ts';

// From the loading screen into the game (components/SaloonEntry.svelte): the saloon comes up in the evening light, we
// walk up to it, its doors are thrown open, and the room's light gives way to the street with the reels.
/** the whole house is seen for a moment; then the walk begins (saloonPose) */
/** the saloon fully hides the loading screen; the game is mounted behind it while the camera has hardly moved */
const SHOWN_AT = 300;
const COVER_AT = 340;
/** the doors are thrown open: their sound starts here */
export const OPEN_AT = 1700;
/** the saloon begins to give way to the game */
const GAME_AT = 2200;
const DONE_AT = 3100;
/** a click hurries the rest along */
const HURRY = 3;

const smooth = (p: number) => p * p * (3 - 2 * p);
const easeBetween = (elapsed: number, from: number, to: number) => smooth(clamp01((elapsed - from) / (to - from)));

/** metres from the street to where the walk ends, just inside the doorway (the wall stands 15 m from the start) */
const WALK = 12.7;

export function saloonPose(elapsed: number) {
	const u = (elapsed - OPEN_AT) / 360;
	return {
		alpha: easeBetween(elapsed, 0, SHOWN_AT) * (1 - easeBetween(elapsed, GAME_AT, GAME_AT + 480)),
		walk: WALK * easeBetween(elapsed, 400, 2680),
		/** both leaves, in radians: thrown wide, back a little, and quiet */
		swing: u <= 0 ? 0 : u < 1 ? 1.34 * (1 - (1 - u) ** 2.6) : 1.2 + 0.14 * Math.cos((u - 1) * 4.2) * Math.exp(-(u - 1) * 1.6),
		light: easeBetween(elapsed, OPEN_AT, OPEN_AT + 420),
		puff: (elapsed - OPEN_AT - 20) / 900,
	};
}

export function moonEntryPose(elapsed: number) {
	const moon = easeBetween(elapsed, GAME_AT, GAME_AT + 290) * (1 - easeBetween(elapsed, GAME_AT + 400, DONE_AT));
	const hostess = easeBetween(elapsed, GAME_AT + 20, GAME_AT + 280) * (1 - easeBetween(elapsed, GAME_AT + 330, DONE_AT - 60));
	return { moon, hostess, drift: easeBetween(elapsed, GAME_AT + 80, GAME_AT + 780) };
}

export function moonReelPose(elapsed: number, step: number) {
	const at = GAME_AT + 130 + step * 83;
	return { intensity: easeBetween(elapsed, at, at + 168) * (1 - easeBetween(elapsed, at + 179, at + 420)) };
}

export function playGreenhouseEntry({
	onFrame, onCover, onOpen, onDone,
}: {
	onFrame: (elapsed: number) => void;
	onCover: () => void;
	onOpen: () => void;
	onDone: () => void;
}) {
	// elapsed = base + (now - since) * rate, so a click can change the rate without a jump
	let base = 0, since = performance.now(), rate = 1;
	let frame = 0, timers: ReturnType<typeof setTimeout>[] = [];
	const at = () => base + (performance.now() - since) * rate;
	const once = (run: () => void) => { let ran = false; return () => { if (!ran) { ran = true; run(); } }; };
	const cover = once(onCover), open = once(onOpen), done = once(onDone);
	const animate = () => {
		const elapsed = at();
		onFrame(Math.min(DONE_AT, elapsed));
		if (elapsed < DONE_AT) frame = requestAnimationFrame(animate);
	};
	const stop = () => {
		timers.forEach(clearTimeout);
		timers = [];
		cancelAnimationFrame(frame);
	};
	// The visual layer can miss frames while the tab is hidden or Pixi is busy.
	// Mounting the game, the doors' sound and removing the input cover each have their own deadline.
	const arrange = () => {
		timers.forEach(clearTimeout);
		const due = (when: number) => Math.max(0, (when - at()) / rate);
		timers = [
			setTimeout(cover, due(COVER_AT)),
			setTimeout(open, due(OPEN_AT)),
			setTimeout(() => { stop(); cover(); open(); done(); }, due(DONE_AT)),
		];
	};
	arrange();
	frame = requestAnimationFrame(animate);
	return {
		stop,
		hurry: () => {
			if (rate !== 1 || at() < SHOWN_AT) return;
			base = at(); since = performance.now(); rate = HURRY;
			arrange();
		},
	};
}
