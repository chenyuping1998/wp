// Times here are on the painted rig in ms. Neither speed nor the number of
// throws changes the time of first release on that rig.
export const CAST_RELEASE_MS = 460;
const OPEN_MS = 200;
const END_MS = 1250;
export type ThrowPlan = { at: number; speed: number; volleyMs: number };

export const driverMix: Record<string, number> = {
	idle: .3, idle2: .3, win: .26, cast: .19, bigIn: .25, bigwin: .2, bigOut: .2,
};

export function throwDuration(plan: ThrowPlan) {
	return END_MS / plan.speed + Math.max(0, plan.volleyMs - OPEN_MS/plan.speed);
}

// Integrate a smoothstep velocity ramp on each side of the open palm.
// The constant middle speed is solved for the exact 200 ms of travel.
// Even a long chain stays in motion, without restarting or reversing.
export function throwPose(elapsedMs: number, plan: ThrowPlan) {
	const t = Math.max(0, elapsedMs)*plan.speed;
	const span = plan.volleyMs*plan.speed;
	const u = t - CAST_RELEASE_MS;
	if (u <= 0 || span <= OPEN_MS) return t;
	if (u >= span) return t - (span - OPEN_MS);
	const ramp = Math.min(88, span*.28);
	const slow = (OPEN_MS-ramp)/(span-ramp);
	const travel = (x: number) => {
		if (x >= ramp) return x*slow + ramp*(1-slow)/2;
		const p = x/ramp;
		return x*(1-(1-slow)*p*p*(1-.5*p));
	};
	return CAST_RELEASE_MS + (u < span/2 ? travel(u) : OPEN_MS-travel(span-u));
}

type Entry = {
	animation: { name: string } | null;
	mixTime: number; mixDuration: number; mixingFrom: unknown;
	timeScale: number; trackTime: number;
};

// Spine advances mixTime in wall seconds, independently of timeScale.
// Vary the denominator to ease the blend without seeking the outgoing
// clip. Restore the actual duration by the end of the handover.
export function prepareDriverFrame(track: Entry, delta: number, now: number, plan?: ThrowPlan) {
	const name = track.animation?.name;
	if (!name || delta <= 0) return;
	const throwing = name === 'cast' && plan;
	if (throwing) {
		const target = throwPose(now-throwing.at, throwing)/1000;
		track.timeScale = Math.max(0, (target-track.trackTime)/delta);
	}
	if (!track.mixingFrom) return;
	const span = driverMix[name]/(throwing ? Math.sqrt(throwing.speed) : 1);
	const t = (track.mixTime + delta)/span;
	track.mixDuration = t >= 1 ? span : span/(t*(3-2*t));
}
