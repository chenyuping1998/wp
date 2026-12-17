export type DuelWinner = 'top' | 'bottom';

export const DUEL_TIME = {
	expand: 0.22,
	plates: 0.40,
	plateStagger: 0.08,
	light: 0.70,
	flash: 1.20,
	dud: 1.25,
	blast: 1.40,
	soot: 1.51,
	result: 3.30,
	wild: 3.58,
	end: 5.43,
	turboEnd: 3.25,
} as const;

export const DUEL_HOLDS = {
	// The fuse lights as drawing 8 gives way to the hop.
	light: [6, 4, 4, 4, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2],
	wait: [4, 4, 5, 4, 5, 4, 5, 4],
	soot: [6, 5, 5, 5, 5, 4, 5, 4, 4, 4, 5, 5, 5, 5, 18],
} as const;

export const duelDrawingAt = (holds: readonly number[], seconds: number, count: number, loop = false) => {
	if (count <= 1) return 0;
	const length = holds.reduce((sum, hold) => sum + hold, 0);
	let frame = Math.max(0, seconds * 60);
	if (loop) frame %= length;
	for (let i = 0; i < holds.length; i++) {
		if (frame < holds[i]) return Math.round((i / (holds.length - 1)) * (count - 1));
		frame -= holds[i];
	}
	return count - 1;
};
