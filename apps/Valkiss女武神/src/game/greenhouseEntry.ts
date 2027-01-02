import { clamp01 } from './introMotion.ts';

const DARK_AT = 280;
const COVER_AT = 330;
const OPEN_AT = 385;
const DONE_AT = 1450;

const smooth = (p: number) => p * p * (3 - 2 * p);
const easeBetween = (elapsed: number, from: number, to: number) => smooth(clamp01((elapsed - from) / (to - from)));

export function moonEntryPose(elapsed: number) {
	const shade = elapsed <= OPEN_AT
		? easeBetween(elapsed, 0, DARK_AT)
		: 1 - easeBetween(elapsed, OPEN_AT, 955);
	const moon = easeBetween(elapsed, OPEN_AT, 675) * (1 - easeBetween(elapsed, 795, DONE_AT));
	const hostess = easeBetween(elapsed, OPEN_AT + 20, 660) * (1 - easeBetween(elapsed, 720, 1160));
	return { shade, moon, hostess, drift: easeBetween(elapsed, 470, 1170) };
}

export function moonReelPose(elapsed: number, step: number) {
	const at = 553 + step * 83;
	return {
		intensity: easeBetween(elapsed, at, at + 168) * (1 - easeBetween(elapsed, at + 179, at + 462)),
		sweep: easeBetween(elapsed, at, at + 380),
	};
}

export function playGreenhouseEntry({
	onFrame, onCover, onOpen, onDone,
}: {
	onFrame: (elapsed: number) => void;
	onCover: () => void;
	onOpen: () => void;
	onDone: () => void;
}) {
	const start = performance.now();
	let frame = 0;
	let covered = false;
	const cover = () => {
		if (covered) return;
		covered = true;
		onCover();
	};
	const animate = (now: number) => {
		const elapsed = now - start;
		onFrame(Math.min(DONE_AT, elapsed));
		if (elapsed < DONE_AT) frame = requestAnimationFrame(animate);
	};

	// The visual layer can miss frames while the tab is hidden or Pixi is busy.
	// Mounting the game and removing the input cover each have their own deadline.
	const coverTimer = setTimeout(cover, COVER_AT);
	const soundTimer = setTimeout(onOpen, OPEN_AT);
	const endTimer = setTimeout(() => {
		cancelAnimationFrame(frame);
		cover();
		onDone();
	}, DONE_AT);
	frame = requestAnimationFrame(animate);
	return () => {
		clearTimeout(coverTimer);
		clearTimeout(soundTimer);
		clearTimeout(endTimer);
		cancelAnimationFrame(frame);
	};
}
