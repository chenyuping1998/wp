export const reelFallOut = (t: number) => t * (.24 + .76 * t);
export const reelFallIn = (t: number) => t ** 2.35 * (1 + 2.35 * (1 - t));

// The plate passes its seat, rebounds once, then returns to the slot center.
// Values are relative to the distance between contact and the center.
export function reelSeat(t: number) {
	if (t < .28) {
		const impact = t / .28;
		return 1.50 * (1 - (1 - impact) ** 2);
	}
	if (t < .67) {
		const recoil = (t - .28) / .39;
		return 1.50 - .68 * recoil ** 2 * (3 - 2 * recoil);
	}
	const settle = (t - .67) / .33;
	return .82 + .18 * settle ** 2 * (3 - 2 * settle);
}

export function createReelContactSchedule(columns: number) {
	const slots = Array.from({ length: columns }, () => {
		let setTime!: (time: number) => void;
		const time = new Promise<number>((resolve) => { setTime = resolve; });
		return { time, setTime };
	});

	return async (column: number, isBottom: boolean, gap: number, approachMs: number) => {
		// Delay a column that reaches its approach early, including when a slow frame
		// pushed several independent reel tweens past their landing thresholds.
		const minimum = isBottom
			? (column > 0 ? (await slots[column - 1].time) + gap : -Infinity)
			: (await slots[column].time) + 8;
		const at = Math.max(performance.now() + approachMs, minimum);
		if (isBottom) slots[column].setTime(at);
		return at;
	};
}

/**
 * Per-column motion blur for the tumbling board (2026-10-31, user: 套用霓虹的轉輪效果) — GoBananeon's reel blur
 * (createReelBlur) measured the cascading way. A tumbling column has no single strip: the survivors drop a few rows
 * and the refills fall in from above, each on its own tween, so the column's speed is its FASTEST symbol's this
 * frame. The rest is Neon's: the blur builds toward that speed slowly and sharpens fast, so a landing reads.
 */
export function createColumnBlur(symbolSize: number) {
	let last: { now: number; ys: Map<object, number> } | undefined;
	let amount = 0;
	return {
		/** `symbols`: each symbol object (stable while it lives) and its current y, px */
		sample({ now, symbols }: { now: number; symbols: { key: object; y: number }[] }) {
			const ys = new Map(symbols.map((s) => [s.key, s.y]));
			const prev = last;
			last = { now, ys };
			if (!prev) return amount;
			const dt = now - prev.now;
			if (dt <= 0) return amount;
			if (dt > 80) {
				amount = 0;
				return 0;
			}
			let fastest = 0;
			for (const [key, y] of ys) {
				const before = prev.ys.get(key);
				// a symbol re-seated from the top of the column jumps rather than moves
				if (before === undefined || Math.abs(y - before) > symbolSize * 1.5) continue;
				fastest = Math.max(fastest, Math.abs(y - before) / dt);
			}
			const target = symbolSize * Math.min(0.14, fastest * 0.036);
			// sharpen faster than the blur builds, keeping the landing readable
			amount += (target - amount) * (1 - Math.exp(-dt / (target < amount ? 15 : 45)));
			if (amount < 0.05) amount = 0;
			return amount;
		},
	};
}
