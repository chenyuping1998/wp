// 2026-11-27: the same cell hit again. A cell on several paying lines plays its win act once
// (WinLines dedupes it — re-entering 'win' would hang the volley); every later line that runs
// through it used to pass with no answer from the symbol. Now each repeat hit gives the cell a
// short pop of its own — a small dip, a pop past rest, settle — so every line visibly lands on
// every cell it pays. ReelSymbol and Blocks read `pulseScale`; the clock runs only while live.

const PULSE_MS = 340;

export const symbolPulse = $state({ now: 0, hits: {} as Record<string, number> });

let raf = 0;
const tick = (t: number) => {
	symbolPulse.now = t;
	const live = Object.entries(symbolPulse.hits).filter(([, at]) => t - at < PULSE_MS);
	if (live.length !== Object.keys(symbolPulse.hits).length) symbolPulse.hits = Object.fromEntries(live);
	raf = live.length > 0 ? requestAnimationFrame(tick) : 0;
};

export const pulseCell = (reel: number, row: number) => {
	const at = performance.now();
	symbolPulse.hits = { ...symbolPulse.hits, [`${reel},${row}`]: at };
	symbolPulse.now = at;
	if (!raf) raf = requestAnimationFrame(tick);
};

// dip 0.96 by 50 ms, pop to 1.1 by 130 ms, a small undershoot, rest by 340 ms
const KEYS = [[0, 1], [0.05, 0.96], [0.13, 1.1], [0.24, 0.985], [0.34, 1]];
const curve = (s: number) => {
	if (s <= 0 || s >= KEYS[KEYS.length - 1][0]) return 1;
	for (let i = 1; i < KEYS.length; i++) {
		const [a, x] = KEYS[i - 1], [b, y] = KEYS[i];
		if (s <= b) { const v = (s - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
	}
	return 1;
};

/** scale of the cell at reel/row (1 at rest) */
export const pulseScale = (reel: number, row: number) => {
	const at = symbolPulse.hits[`${reel},${row}`];
	return at === undefined ? 1 : curve((symbolPulse.now - at) / 1000);
};

/** the strongest pulse over a block of `size` cells (top-left reel/row) */
export const pulseScaleBlock = (reel: number, row: number, size: number) => {
	let s = 1;
	for (let i = 0; i < size; i++)
		for (let j = 0; j < size; j++) {
			const v = pulseScale(reel + i, row + j);
			if (Math.abs(v - 1) > Math.abs(s - 1)) s = v;
		}
	// a big block pops as hard as a single card (user 11-27)
	return s;
};

export const pulseClear = () => {
	symbolPulse.hits = {};
};
