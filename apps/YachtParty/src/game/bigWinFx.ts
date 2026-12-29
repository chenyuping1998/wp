import { stateBet } from 'state-shared';

import { presentationTiers, bigWinCountEnd, bigWinTime } from './winLevelMap';
import { TIMING } from './refTiming';

/**
 * The big-win screen's juice (polish 2026-12-04, after Delft Tulips / Bounty Blade / Sumo Monkey):
 * the painted ray burst turning behind the plate, a fountain of painted coins, roses, stars, coupes and ribbons that thickens
 * tier by tier, glints round the plate, a screen shake as each tier arrives, and a board scrim that
 * deepens per tier. Everything is a pure function of the screen's own clock (winLevelMap bigWinTime),
 * so the slowed QA clock and the player's skip both stay exact.
 */

/** What the fountain throws: gold anchor coins (face and edge, flipping), roses, stars, a champagne coupe and
 *  ribbons (art batch B celebration-sheet a). Every drawing is a 128 px square; `weight` is its share of the
 *  throw. Swap art here and nowhere else. */
export const BIG_WIN_PARTICLES = [
	{ key: 'ypCoinFace', weight: 3, coin: true },
	{ key: 'ypCoinEdge', weight: 2, coin: true },
	{ key: 'ypRose', weight: 2, coin: false },
	{ key: 'ypStar', weight: 2, coin: false },
	{ key: 'ypCoupe', weight: 1, coin: false },
	{ key: 'ypRibbon', weight: 1, coin: false },
] as const;
/** the drawings' own width (all of them) */
export const PARTICLE_ART_W = 128;
/** the glints twinkling round the plate */
export const BIG_WIN_GLINTS = ['ypSparkle', 'ypSparkle'] as const;

/**
 * Per tier (level 2 BIG .. 5 EPIC), all in the plate's own units (the plate is 1000 x 360):
 *   rays      the burst's size (ypBurst); rays2 the painted ring of light (ypRing: open-centred dashes) turning the other
 *             way (MEGA, EPIC). Batch B's drawings are inked: a fifth smaller than the grey placeholders were, or each
 *             ray reads as a plank
 *   rayTint   the burst's tint, rays2Tint the ring's (white: the batch B drawings carry their own colours)
 *   spin      the burst's turn, rad/s
 *   rate      pieces a second;  glints  how many twinkle round the plate
 *   shake     px at 1440 wide as the tier arrives;  scrim  the board's darkening
 */
export const TIER_FX: Record<number, { rays: number; rays2: number; rayTint: number; rays2Tint: number; spin: number; rate: number; glints: number; shake: number; scrim: number }> = {
	2: { rays: 430, rays2: 0, rayTint: 0xffffff, rays2Tint: 0xffffff, spin: 0.22, rate: 9, glints: 4, shake: 6, scrim: 0.8 },
	3: { rays: 470, rays2: 0, rayTint: 0xffffff, rays2Tint: 0xffffff, spin: 0.3, rate: 16, glints: 6, shake: 9, scrim: 0.85 },
	4: { rays: 480, rays2: 760, rayTint: 0xffffff, rays2Tint: 0xffffff, spin: 0.36, rate: 26, glints: 8, shake: 12, scrim: 0.89 },
	5: { rays: 520, rays2: 860, rayTint: 0xffffff, rays2Tint: 0xffffff, spin: 0.44, rate: 38, glints: 10, shake: 16, scrim: 0.92 },
};
export const tierFx = (level: number) => TIER_FX[level] ?? TIER_FX[2];

type Win = { amount: number; level: number; start: number; skippedAt?: number; fromFlash?: boolean };

/** the tier on show and how long it has been on show (its arrival: the punch, the flash, the shake) */
export const tierNow = (win: Win, now: number) => {
	const tiers = presentationTiers(win.level);
	const t = bigWinTime(win, now);
	let at = 0;
	for (let i = 0; i < tiers.length; i++) {
		if (t < at + tiers[i].run) return { index: i, tier: tiers[i], age: t - at };
		at += tiers[i].run;
	}
	const last = tiers.length - 1;
	// after a skip the last plate arrives again at the skip (the count jumped there)
	const age = win.skippedAt !== undefined ? Math.max(0, now - win.skippedAt) / 1000 : t - at + tiers[last].run;
	return { index: last, tier: tiers[last], age };
};

/**
 * The screen shake as a tier arrives: px offsets for the whole scene (Game.svelte) and the big-win layer.
 * Scaled to the canvas (6/9/12/16 px at 1440); turbo keeps 0.75 (house rule A7). `k` is the over-scale
 * that keeps the shaken background's edges off the screen.
 */
export const SHAKE_S = 0.45;
export const bigWinShake = (win: Win | null, now: number, canvas: { width: number; height: number }) => {
	if (!win) return { x: 0, y: 0, k: 0 };
	const { tier, age } = tierNow(win, now);
	const end = bigWinTime(win, now) - bigWinCountEnd(win.level) - tier.hold;
	if (age >= SHAKE_S || end > 0) return { x: 0, y: 0, k: 0 };
	const amp = tierFx(tier.level).shake * (Math.max(canvas.width, canvas.height) / 1440) * (stateBet.isTurbo ? 0.75 : 1) * (1 - age / SHAKE_S) ** 2;
	const x = Math.sin(age * 97) * amp;
	const y = Math.cos(age * 83) * amp * 0.8;
	return { x, y, k: Math.max((2 * Math.abs(x)) / canvas.width, (2 * Math.abs(y)) / canvas.height) };
};

/** the x10 level stamp's shake (fx.shake), px at 1440 wide: between the big win's MEGA and EPIC arrivals */
export const LEVEL_SHAKE_PX = 14;

/**
 * What shakes the stage now (Game.svelte): the big win's tier arrivals, else an fx.shake (the x10 level stamp),
 * the same curve as a tier's (fading over its seconds, turbo 0.75).
 */
export const stageShake = (win: Win | null, shake: { start: number; seconds: number; px: number } | null, now: number, canvas: { width: number; height: number }) => {
	const big = bigWinShake(win, now, canvas);
	if (big.x || big.y || !shake) return big;
	const age = (now - shake.start) / 1000;
	if (age < 0 || age >= shake.seconds) return { x: 0, y: 0, k: 0 };
	const amp = shake.px * (Math.max(canvas.width, canvas.height) / 1440) * (stateBet.isTurbo ? 0.75 : 1) * (1 - age / shake.seconds) ** 2;
	const x = Math.sin(age * 97) * amp;
	const y = Math.cos(age * 83) * amp * 0.8;
	return { x, y, k: Math.max((2 * Math.abs(x)) / canvas.width, (2 * Math.abs(y)) / canvas.height) };
};

/** the board scrim's strength now: it deepens at each tier's arrival and lifts with the screen */
export const bigWinScrim = (win: Win | null, now: number) => {
	if (!win) return 0;
	const tiers = presentationTiers(win.level);
	const { index, age } = tierNow(win, now);
	const from = index > 0 ? tierFx(tiers[index - 1].level).scrim : 0.5;
	const to = tierFx(tiers[index].level).scrim;
	return from + (to - from) * Math.min(1, age / 0.25);
};

const hash = (n: number, k: number) => {
	const x = Math.sin(n * 127.1 + k * 311.7) * 43758.5453;
	return x - Math.floor(x);
};
const WEIGHT = BIG_WIN_PARTICLES.reduce((s, p) => s + p.weight, 0);
const pick = (u: number) => {
	let acc = 0;
	for (const p of BIG_WIN_PARTICLES) {
		acc += p.weight / WEIGHT;
		if (u < acc) return p;
	}
	return BIG_WIN_PARTICLES[0];
};

/** one piece's flight (plate units, from the fountain's mouth) */
export type Piece = { id: number; key: string; x: number; y: number; rot: number; sx: number; sy: number };
const LIFE = 2.0;
const GRAVITY = 1900;

/**
 * The fountain at `now`, closed form: births run at each tier's rate through the count (in real time,
 * so a skip simply switches to the last tier's rate from the skip on), then a thinner spray through the
 * hold; none once the screen leaves. Each piece is thrown up and out from behind the plate and falls
 * past it, turning (coins tumble).
 */
export const fountain = (win: Win | null, now: number): Piece[] => {
	if (!win) return [];
	const real = Math.max(0, now - win.start) / 1000;
	const tiers = presentationTiers(win.level);
	const countEnd = bigWinCountEnd(win.level);
	const last = tiers[tiers.length - 1];
	const skip = win.skippedAt !== undefined ? (win.skippedAt - win.start) / 1000 : Infinity;
	// [from, to, rate] in real seconds since the screen opened
	const segments: [number, number, number][] = [];
	let at = 0;
	for (const tier of tiers) {
		const a = at;
		const b = Math.min(at + tier.run, skip);
		if (b > a) segments.push([a, b, tierFx(tier.level).rate]);
		at += tier.run;
	}
	const holdFrom = Math.min(countEnd, skip);
	segments.push([holdFrom, holdFrom + last.hold, tierFx(last.level).rate * 0.6]);
	const out: Piece[] = [];
	segments.forEach(([a, b, rate], si) => {
		const first = Math.max(0, Math.ceil((real - LIFE - a) * rate - 0.5));
		const lastBorn = Math.floor((Math.min(real, b) - a) * rate - 0.5);
		for (let j = first; j <= lastBorn; j++) {
			const born = a + (j + 0.5) / rate;
			const age = real - born;
			if (age < 0 || age >= LIFE || born >= b) continue;
			const id = si * 100000 + j;
			const art = pick(hash(id, 1));
			const vx = (hash(id, 2) - 0.5) * 2 * (180 + 340 * hash(id, 3));
			const vy = -(1050 + 520 * hash(id, 4));
			const size = (art.coin ? 52 : 46) + 34 * hash(id, 5);
			const spin = (hash(id, 6) - 0.5) * 12;
			const x = vx * age;
			const y = vy * age + 0.5 * GRAVITY * age * age;
			const s = size / PARTICLE_ART_W;
			const flip = art.coin ? Math.cos(age * (7 + 6 * hash(id, 7))) : 1;
			out.push({ id, key: art.key, x, y, rot: art.coin ? spin * 0.15 * age : spin * age, sx: s * (Math.abs(flip) < 0.12 ? 0.12 * Math.sign(flip || 1) : flip), sy: s });
		}
	});
	return out;
};

/** glints round the plate (plate units): `n` of them on an ellipse, each twinkling on its own beat */
export const glints = (level: number, t: number) => {
	const n = tierFx(level).glints;
	return Array.from({ length: n }, (_, i) => {
		const a = (i / n) * Math.PI * 2 + 0.4 + hash(level * 31 + i, 8) * 0.5;
		const phase = (t * (0.9 + 0.5 * hash(i, 9)) + hash(i, 10)) % 1;
		const s = Math.sin(Math.PI * phase) ** 2;
		return { i, key: BIG_WIN_GLINTS[i % 2], x: Math.cos(a) * 590, y: Math.sin(a) * 250, s, rot: phase * 1.2 };
	});
};

/** the screen's exit (TIMING.bigWin.end): 0 -> 1 */
export const exitProgress = (win: Win | null, now: number) => {
	if (!win) return 0;
	const t = bigWinTime(win, now) - bigWinCountEnd(win.level) - presentationTiers(win.level).at(-1)!.hold;
	return Math.min(1, Math.max(0, t / TIMING.bigWin.end));
};
