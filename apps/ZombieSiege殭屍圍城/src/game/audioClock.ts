/**
 * When a sample is heard. A browser plays what it is given some 20 to 60 ms later (Bluetooth: more), so a sound started
 * "now" comes after the picture it belongs to. Everything in the game is timed by performance.now() moments that mean
 * "seen and heard then"; this gives the AudioContext time that makes it so, and the same lag for the music's clock.
 *
 * getOutputTimestamp() pairs the two clocks at the speaker and does not move in jumps the way currentTime does (one
 * step is 10 ms on Windows). A browser without a usable one gets currentTime, followed slowly, and the latency it states.
 */
/** more than this is not made up for: an unplanned sound would be that much behind the music */
const MAX_LAG_MS = 200;

let context: AudioContext | null = null;
/** performance.now() - currentTime, ms, smoothed */
let raw = Number.NaN;
/** performance.now() at which the sample of context time 0 is heard */
let heard = Number.NaN;

const follow = (was: number, now: number, rate: number) => (Math.abs(now - was) < 40 ? was + (now - was) * rate : now);

const read = (ctx: AudioContext) => {
	if (ctx !== context) {
		context = ctx;
		raw = heard = Number.NaN;
	}
	const now = performance.now();
	raw = follow(raw, now - ctx.currentTime * 1000, 0.1);
	const stamp = ctx.getOutputTimestamp?.();
	const at = stamp?.performanceTime ?? 0;
	const paired = stamp?.contextTime && at > 0 && Math.abs(now - at) < 1000 ? at - stamp.contextTime * 1000 - raw : Number.NaN;
	const stated = ((ctx.outputLatency || 0) + (ctx.baseLatency || 0)) * 1000;
	// a pair that makes no sense (negative, or seconds away) is a browser that does not fill it in
	const lag = paired > -12 && paired < 1000 ? paired : stated;
	heard = follow(heard, raw + Math.min(MAX_LAG_MS, Math.max(0, lag)), 0.2);
};

/** the context time to start a sample at for it to be heard at a performance.now() moment; never in the past */
export const ctxTimeFor = (ctx: AudioContext, at: number) => {
	read(ctx);
	return Math.max(ctx.currentTime, (at - heard) / 1000);
};
/** performance.now() at which a sample started at this context time is heard */
export const heardAt = (ctx: AudioContext, time: number) => {
	read(ctx);
	return time * 1000 + heard;
};
/** ms from starting a sample to hearing it */
export const outputLagMs = () => {
	if (context?.state === 'running') read(context);
	return Number.isFinite(heard) ? heard - raw : 0;
};
