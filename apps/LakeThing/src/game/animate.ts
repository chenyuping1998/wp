import { waitForTimeout } from 'utils-shared/wait';

/**
 * Small clock for the shows that run in game code (what flies, what counts): `animate` runs a 0..1 step on animation frames,
 * `hold` waits. Both end at once while the beat is being skipped, and a skipped `animate` still gets its last step, so a
 * tap can never leave a flight halfway.
 *
 *   const beat = createBeat();
 *   await beat.animate(300, (u) => (flight.u = u));
 *   await beat.hold(500);         // beat.skip() ends this one and everything up to...
 *   beat.settle();                // ...here: from now on the beat takes its time again (the number has to be read)
 *
 * A background tab gets no frames: every step also has a timer behind it.
 */
export type Ease = (u: number) => number;
export const linear: Ease = (u) => u;
export const easeOut: Ease = (u) => 1 - (1 - u) ** 3;
export const easeIn: Ease = (u) => u ** 3;
export const easeInOut: Ease = (u) => u * u * (3 - 2 * u);
/** goes `amount` past the end and comes back */
export const overshoot = (amount = 1.7): Ease => (u) => 1 + (amount + 1) * (u - 1) ** 3 + amount * (u - 1) ** 2;

/** to the end, past it and back again, less every time: a thing that stands on two uneven legs */
export const rock: Ease = (u) => (u >= 1 ? 1 : 1 - Math.exp(-4.2 * u) * Math.cos(9.5 * u));
/** ... twice there and back, for everybody to see: nothing has come */
export const rockLong: Ease = (u) => (u >= 1 ? 1 : 1 - (1 - u) * Math.exp(-1.6 * u) * Math.cos(11.9 * u));

/** the value of a track at `t` seconds: `[[time, value], ...]`, eased from key to key */
export const keyframes = (t: number, keys: readonly (readonly [number, number])[], ease: Ease = easeOut) => {
	const next = keys.findIndex(([at]) => t < at);
	if (next < 0) return keys[keys.length - 1][1];
	if (next === 0) return keys[0][1];
	const [from, a] = keys[next - 1];
	const [to, b] = keys[next];
	return a + (b - a) * ease((t - from) / (to - from));
};

export const createBeat = () => {
	let skipping = false;
	const pending = new Set<() => void>();

	const until = (start: (done: () => void) => () => void) =>
		new Promise<void>((resolve) => {
			let stop = () => {};
			const done = () => {
				if (!pending.delete(done)) return;
				stop();
				resolve();
			};
			pending.add(done);
			stop = start(done);
		});

	const hold = async (ms: number) => {
		if (skipping || ms <= 0) return;
		await until((done) => {
			const timer = setTimeout(done, ms);
			return () => clearTimeout(timer);
		});
	};

	const animate = async (ms: number, step: (u: number) => void, ease: Ease = linear) => {
		if (!skipping && ms > 0) {
			await until((done) => {
				const started = performance.now();
				let raf = requestAnimationFrame(function tick(now) {
					const u = Math.max(0, Math.min(1, (now - started) / ms));
					step(ease(u));
					if (u >= 1) done();
					else raf = requestAnimationFrame(tick);
				});
				const timer = setTimeout(done, ms + 300);
				return () => {
					cancelAnimationFrame(raf);
					clearTimeout(timer);
				};
			});
		}
		step(ease(1));
	};

	return {
		hold,
		animate,
		skip: () => {
			skipping = true;
			[...pending].forEach((done) => done());
		},
		settle: () => (skipping = false),
		get skipping() {
			return skipping;
		},
	};
};
export type BeatClock = ReturnType<typeof createBeat>;

export { waitForTimeout };
