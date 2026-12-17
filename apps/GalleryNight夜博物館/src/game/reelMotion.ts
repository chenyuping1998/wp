type Motion = 'spinning' | 'bouncing' | 'stopped';

// Measure strip velocity, rebasing when the engine exchanges padding strips.
export function createReelBlur(symbolSize: number) {
	let previous: { now: number; offset: number; key: unknown } | undefined;
	let amount = 0;
	return {
		sample({ now, offset, key, motion }: { now: number; offset: number; key: unknown; motion: Motion }) {
			const last = previous;
			previous = { now, offset, key };
			if (motion === 'stopped') return (amount = 0);
			if (!last || last.key !== key) return amount;
			const dt = now - last.now;
			if (dt <= 0 || dt > 80 || Math.abs(offset - last.offset) > symbolSize * 1.5) return amount;
			// Speed in CELLS per ms, so the smear is the same share of a cell on any
			// board. The coefficients are GoBanaNeon's (0.036 and 0.015 per px/ms on
			// its 140px cells): identical there, and on this 6x6 board's 96px cells
			// the full-speed blur is ~14% of a cell like Neon's, where the per-pixel
			// constants gave ~9% (user 2026-11-22: "blur like Neon").
			const cellsPerMs = Math.abs(offset - last.offset) / dt / symbolSize;
			const target = symbolSize * (motion === 'bouncing'
				? Math.min(0.018, cellsPerMs * 2.1)
				: Math.min(0.14, cellsPerMs * 5.04));
			// Sharpen faster than the blur builds, keeping the stop readable.
			amount += (target - amount) * (1 - Math.exp(-dt / (target < amount ? 24 : 45)));
			return amount;
		},
	};
}
