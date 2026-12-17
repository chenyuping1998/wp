type Key = readonly [time: number, value: number];

export type MotionSegment = {
	start: Key;
	end: Key;
	controls: [number, number];
};

/**
 * Cubic segments with a shared velocity at each key. The harmonic mean
 * carries velocity through poses in the same direction and stops at a hold
 * or reversal. Each tangent is bounded by twice its neighboring secant, so
 * neither the pose nor the performance clock can overshoot an anchor.
 */
export const motionSegments = (keys: readonly Key[], restAtEnds = false): MotionSegment[] => {
	const rates = keys.slice(1).map(([time, value], i) =>
		(value - keys[i][1]) / (time - keys[i][0]),
	);
	const tangents = keys.map((_, i) => {
		const before = rates[i - 1];
		const after = rates[i];
		if (before === undefined || after === undefined)
			return restAtEnds ? 0 : (before ?? after);
		return before * after > 0 ? (2 * before * after) / (before + after) : 0;
	});
	return rates.map((_, i) => {
		const start = keys[i];
		const end = keys[i + 1];
		const third = (end[0] - start[0]) / 3;
		return {
			start,
			end,
			controls: [start[1] + tangents[i] * third, end[1] - tangents[i + 1] * third],
		};
	});
};

export const sampleMotion = (segments: readonly MotionSegment[], time: number) => {
	const segment = segments.find(({ end }) => time <= end[0]);
	if (!segment) return segments[segments.length - 1].end[1];
	const { start, end, controls: [a, b] } = segment;
	if (time <= start[0]) return start[1];
	const t = (time - start[0]) / (end[0] - start[0]);
	const u = 1 - t;
	return u * u * (u * start[1] + 3 * t * a) + t * t * (3 * u * b + t * end[1]);
};
