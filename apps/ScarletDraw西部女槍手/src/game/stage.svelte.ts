/**
 * The picture leaning in (2027-01-02, user: more in the animation and the rhythm). Between two events the game used to
 * stand still: a last reel turned over a flat town, a bar went by between the win lines and the plaque, the bell rang and
 * nobody moved. A RISE fills such a wait: from one moment to another the camera comes closer and the town goes darker, one
 * step on every beat, and when the thing that was waited for happens it all lets go.
 *
 *   tease    a reel is still turning over the third Scatter; the camera also leans to its side
 *   build    the bar between a big win's last line and its plaque
 *   standoff from the bell to her first bullet into the free spins; black bars close in like an old picture
 *
 * Read by Game.svelte (camera), WestScene (the light: the plate darkens, the lanterns do not) and Standoff.svelte (bars).
 * The clock runs only while there is a rise. Half as strong in turbo, nothing with reduced motion.
 */
import { stateBet } from 'state-shared';

type Rise = { from: number; to: number; beat: number; push: number; dim: number; side: number; fall: number; bars: boolean; reel: number };
let rises: Rise[] = [];
let raf = 0;

/** push: how much larger the picture is (0..~.06); side -1..1: toward which side; dim, bars 0..1; near: how far along (0..1) */
export const stage = $state({ push: 0, side: 0, dim: 0, bars: 0 });

const calm = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const out = (t: number) => 1 - (1 - Math.max(0, Math.min(1, t))) ** 3;

/** 0..1, one step a beat, each step taken in the first half of its beat; then it lets go */
export const riseLevel = (r: Pick<Rise, 'from' | 'to' | 'beat' | 'fall'>, t: number) => {
	if (t <= r.from) return 0;
	const steps = Math.max(1, Math.round((r.to - r.from) / r.beat)), length = (r.to - r.from) / steps;
	const u = Math.min(steps - 1e-6, (t - r.from) / length), n = Math.floor(u);
	// every step a little longer than the one before
	const at = (k: number) => (k / steps) ** 1.25;
	const level = at(n) + (at(n + 1) - at(n)) * out((u - n) / 0.5);
	return t <= r.to ? level : Math.exp(-(t - r.to) / r.fall);
};

const tick = () => {
	const now = performance.now();
	rises = rises.filter((r) => now < r.to + r.fall * 6);
	let push = 0, side = 0, dim = 0, bars = 0;
	for (const r of rises) {
		const level = riseLevel(r, now);
		if (level * r.push > push) { push = level * r.push; side = r.side; }
		dim = Math.max(dim, level * r.dim);
		// the bars close in one go over the first beat and open as soon as the shot is out
		if (r.bars) bars = Math.max(bars, now < r.to ? out((now - r.from) / r.beat) : 1 - out((now - r.to) / 260));
	}
	stage.push = push; stage.side = side; stage.dim = dim; stage.bars = bars;
	raf = rises.length ? requestAnimationFrame(tick) : 0;
};

const rise = (r: Partial<Rise> & { from: number; to: number }) => {
	if (calm() || r.to - r.from < 120) return;
	const k = stateBet.isTurbo ? 0.5 : 1;
	rises.push({ beat: 300, side: 0, fall: 190, bars: false, reel: -1, ...r, push: (r.push ?? 0.04) * k, dim: (r.dim ?? 0.8) * k });
	if (!raf) raf = requestAnimationFrame(tick);
};

/** the reel that keeps everyone waiting: it turns from `from` to `to`; the last one of the spin weighs more */
export const teaseRise = (reel: number, reels: number, from: number, to: number, beat: number | null, last: boolean) =>
	rise({ from, to, beat: beat ?? 300, push: last ? 0.05 : 0.032, dim: last ? 1 : 0.7, side: (reel / (reels - 1)) * 2 - 1, reel });
/** a reel stands: what was leaning on it lets go, also when the player cut the spin short */
export const teaseDone = (reel: number) => {
	const now = performance.now();
	for (const r of rises) if (r.reel === reel && r.to > now) { if (r.from >= now) r.from = now - 1; r.to = now; r.push *= 0.5; }
};
/** ms until the reel stands, or null when nothing leans on it */
export const teaseLeft = (reel: number) => {
	const now = performance.now(), r = rises.find((k) => k.reel === reel && k.to > now);
	return r ? r.to - now : null;
};
/** the bar before the plaque */
export const buildRise = (from: number, to: number, beat: number | null) => rise({ from, to, beat: beat ?? 300, push: 0.045, dim: 1, fall: 420 });
/** the bell to the first bullet */
export const standoffRise = (from: number, to: number, beat: number | null) => rise({ from, to, beat: beat ?? 300, push: 0.055, dim: 1, bars: true });
export const clearStage = () => { const now = performance.now(); for (const r of rises) if (r.to > now) { if (r.from >= now) r.from = now - 1; r.to = now; r.fall = 120; } };

/** the big win's plaque lands here (performance.now()); worked out by WinLines when it has led up to it */
export const plaqueCue = { at: 0 };
