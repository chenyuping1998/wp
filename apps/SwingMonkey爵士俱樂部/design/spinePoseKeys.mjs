import { motionSegments } from '../src/game/motionCurve.ts';

// Spine stores these two cubic handles in normalized coordinates. A linear
// time axis lets the matching handles either side of a key share its velocity.
export const smoothPoseKeys = (poses) => {
	const segments = motionSegments(poses, true);
	return poses.map(([time, value], i) => {
		const part = segments[i];
		if (!part || part.end[1] === value) return { time, value };
		const span = part.end[1] - value;
		return {
			time,
			value,
			curve: [1 / 3, (part.controls[0] - value) / span, 2 / 3, (part.controls[1] - value) / span],
		};
	});
};
