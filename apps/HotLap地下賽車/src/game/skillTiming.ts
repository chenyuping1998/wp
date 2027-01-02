export const POTION_STAGGER_MS = 190;
export const POTION_FALL_MS = 360;
export const IMPACT_MS = 410;
export const impactDuration = (scale: number) => IMPACT_MS * (.48 + .52 * scale);

// Seconds on the 1.7 s Spine clip vs seconds into each recorded sound.
export const accents: Record<string, [number, number]> = {
	H1: [.42, .27], H2: [1.12, .41], H3: [1.1, .34], H4: [1, .42],
	L1: [.32, .01], L2: [.36, .01], L3: [.42, .01], L4: [.40, .01], L5: [.32, .01],
	W: [.36, .02],
};
// First return of the moving part. The number 10 completes the sweep
// of its second digit a fraction later than the other low symbols.
export const seatTime: Record<string, number> = {
	L1: 1, L2: 1.04, L3: 1.04, L4: 1.1, L5: 1.15,
	H1: 1.29, H2: 1.30, H3: 1.27, H4: 1.26, W: 1.2,
};
// Keep both short horn chirps within one video frame of the lamp pulses.
export const accentRate = (name: string, speed: number) => Math.min(name === 'H1' ? 1.75 : 1.4, speed);
export function accentDelay(name: string, speed: number, rate: number) {
	const pair = accents[name];
	return pair ? Math.max(0, pair[0] / speed - pair[1] / rate) : 0;
}

// All events use the release as time zero. Sorting keeps the launch of
// the next bottle independent of the landing of the previous one.
export function bottleBeats(count: number, k: number) {
	return Array.from({ length: count }, (_, i) => {
		const start = i * POTION_STAGGER_MS;
		return [
			{ i, ms: start * k, launch: true },
			{ i, ms: (start + POTION_FALL_MS) * k, launch: false },
		];
	}).flat().sort((a, b) => a.ms - b.ms);
}

const smooth = (p: number) => {
	const t = Math.max(0, Math.min(1, p));
	return t * t * (3 - 2 * t);
};

// The first compression holds the foot of the art in place. The WILD
// lifts out of the fire, while a bottle kicks the existing symbol aside.
export function impactPose(t: number, nitro: boolean, top: boolean) {
	const press = smooth(t / .1) - smooth((t - .155) / .16);
	const lift = smooth((t - .155) / .16) - smooth((t - .36) / .29);
	const settle = smooth((t - .62) / .13) - smooth((t - .75) / .25);
	const expand = (nitro ? .112 : .175) * lift;
	return {
		sx: 1 + .09 * press + expand + .04 * settle,
		sy: 1 - .195 * press + expand - .05 * settle,
		x: nitro ? -.08 * lift : 0,
		y: .066 * press - (top ? .018 : .079) * lift + .019 * settle,
		angle: (nitro ? -.105 : .078) * (lift - .5 * settle),
	};
}
