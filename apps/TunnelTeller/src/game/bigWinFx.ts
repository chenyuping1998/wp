import { stateBet } from 'state-shared';

import { presentationTiers, bigWinCountEnd, bigWinTime } from './winLevelMap';
import { TIMING } from './refTiming';
import { beatAt, beatPos, onBeat, jitterAt, drawnCycle, goldKey } from './drawnTime';

/**
 * The big-win screen's juice (polish 2026-12-04, after Delft Tulips / Bounty Blade / Sumo Monkey):
 * the painted ray burst turning behind the plate, a fountain of gold nuggets and coins that thickens
 * tier by tier, glints round the plate, a screen shake as each tier arrives, and a board scrim that
 * deepens per tier. Everything is a pure function of the screen's own clock (winLevelMap bigWinTime),
 * so the slowed QA clock and the player's skip both stay exact.
 *
 * 12-14 (hand-drawn pass): nothing here eases every frame any more. Each tier's arrival is counted in
 * drawings from the tier's own age (tierNow): the shake is a new offset per drawing, the scrim cuts in
 * behind the arrival's white frames, the gold changes drawing and place on twos, the glints are three
 * sizes held on fours, and the exit is a list of drawings (exitStep, EXIT_PLATE): the plate leaves by
 * dropping out of the picture, and only then is the rest cut.
 */

/** What the fountain throws: the six tumble drawings of the nugget and the six flip drawings of the vault coin
 *  (drawnTime goldKey; the transition out of the BONUS throws the same ones). 384 px drawings, the piece
 *  about two thirds of the frame. 12-14: replaces four still nuggets turned by code and a coin squashed by a cosine. */
export const PARTICLE_ART_W = 384;
/** the glints twinkling round the plate */
export const BIG_WIN_GLINTS = ['ttBgGlint1', 'ttBgGlint2'] as const;

/**
 * Per tier (level 2 BIG .. 5 EPIC), all in the plate's own units (the plate is 1000 x 360):
 *   rays      the burst's size; rays2 the painted light (ttBgHalo: open-centred woodcut rays) turning the other way (MEGA, EPIC;
 *             12-04: was a second solid burst, which at EPIC size read as a hard-rimmed disc over the bar)
 *   rayTint   the burst's tint (BIG a paper wash, EPIC hot); rays2Tint the outer one's, deeper so it reads behind
 *   spin      the burst's turn, rad/s
 *   rate      nuggets a second;  glints  how many twinkle round the plate
 *   shake     px at 1440 wide as the tier arrives;  scrim  the board's darkening
 */
export const TIER_FX: Record<number, { rays: number; rays2: number; rayTint: number; rays2Tint: number; spin: number; rate: number; glints: number; shake: number; scrim: number }> = {
	2: { rays: 520, rays2: 0, rayTint: 0xf3e4c6, rays2Tint: 0xffffff, spin: 0.22, rate: 9, glints: 4, shake: 6, scrim: 0.8 },
	3: { rays: 590, rays2: 0, rayTint: 0xffffff, rays2Tint: 0xffffff, spin: 0.3, rate: 16, glints: 6, shake: 9, scrim: 0.85 },
	4: { rays: 600, rays2: 940, rayTint: 0xffe39a, rays2Tint: 0xffffff, spin: 0.36, rate: 26, glints: 8, shake: 12, scrim: 0.89 },
	5: { rays: 640, rays2: 1080, rayTint: 0xffb46e, rays2Tint: 0xffd8a0, spin: 0.44, rate: 38, glints: 10, shake: 16, scrim: 0.92 },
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
	// a new offset per drawing (on twos), dying away; 12-16: eased between the drawings' offsets every frame
	const step = beatPos(age, 2);
	const held = onBeat(age, 2);
	const amp = tierFx(tier.level).shake * (Math.max(canvas.width, canvas.height) / 1440) * (stateBet.isTurbo ? 0.75 : 1) * (1 - held / SHAKE_S) ** 2;
	const x = jitterAt(step + tier.level * 17, 3) * amp;
	const y = jitterAt(step + tier.level * 17, 4) * amp * 0.8;
	return { x, y, k: Math.max((2 * Math.abs(x)) / canvas.width, (2 * Math.abs(y)) / canvas.height) };
};

/** the board scrim's strength now: each tier's own depth from the drawing it arrives on (the change is
 *  behind the arrival's white frames), cut away when the plate has left (EXIT_GONE) */
export const bigWinScrim = (win: Win | null, now: number) => {
	if (!win || exitStep(win, now) >= EXIT_GONE) return 0;
	return tierFx(tierNow(win, now).tier.level).scrim;
};

const hash = (n: number, k: number) => {
	const x = Math.sin(n * 127.1 + k * 311.7) * 43758.5453;
	return x - Math.floor(x);
};
/** one nugget's flight (plate units, from the fountain's mouth) */
export type Nugget = { id: number; key: string; x: number; y: number; rot: number; s: number };
const LIFE = 2.0;
const GRAVITY = 1900;

/**
 * The fountain at `now`, closed form: births run at each tier's rate through the count (in real time,
 * so a skip simply switches to the last tier's rate from the skip on), then a thinner spray through the
 * hold; none once the screen leaves. Each nugget is thrown up and out from behind the plate and falls
 * past it. Its tumble is the drawings (on twos); its place moves with the drawing; its tilt is fixed.
 */
export const fountain = (win: Win | null, now: number): Nugget[] => {
	if (!win) return [];
	// the whole fountain is one drawing held on twos: every piece changes drawing and place together
	const real = onBeat(Math.max(0, now - win.start) / 1000, 2);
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
	const out: Nugget[] = [];
	segments.forEach(([a, b, rate], si) => {
		const first = Math.max(0, Math.ceil((real - LIFE - a) * rate - 0.5));
		const lastBorn = Math.floor((Math.min(real, b) - a) * rate - 0.5);
		for (let j = first; j <= lastBorn; j++) {
			const born = a + (j + 0.5) / rate;
			const age = real - born;
			if (age < 0 || age >= LIFE || born >= b) continue;
			const id = si * 100000 + j;
			const coin = hash(id, 1) > 0.75;
			const vx = (hash(id, 2) - 0.5) * 2 * (180 + 340 * hash(id, 3));
			const vy = -(1050 + 520 * hash(id, 4));
			const size = ((coin ? 52 : 46) + 34 * hash(id, 5)) * 1.15;
			out.push({ id, key: goldKey(id, age, coin), x: vx * age, y: vy * age + 0.5 * GRAVITY * age * age, rot: (hash(id, 6) - 0.5) * 1.2, s: size / PARTICLE_ART_W });
		}
	});
	return out;
};

/** glints round the plate (plate units): `n` of them on an ellipse, each twinkling on its own beat as three
 *  sizes held on fours (small, full, small, gone): `s` 0 means not drawn */
const TWINKLE = [0, 0.55, 1, 0.55, 0, 0];
export const glints = (level: number, t: number) => {
	const n = tierFx(level).glints;
	// 12-16: the twinkle's sizes are read every frame between its drawings (drawnCycle), the turn too
	const drawing = beatPos(t, 4);
	return Array.from({ length: n }, (_, i) => {
		const a = (i / n) * Math.PI * 2 + 0.4 + hash(level * 31 + i, 8) * 0.5;
		const at = drawing + Math.floor(hash(i, 10) * TWINKLE.length) + (i % 2);
		const slot = at % TWINKLE.length;
		return { i, key: BIG_WIN_GLINTS[i % 2], x: Math.cos(a) * 590, y: Math.sin(a) * 250, s: drawnCycle(TWINKLE, (at * 4) / 24, 4), rot: slot * 0.26 };
	});
};

/** the screen's exit (TIMING.bigWin.end): 0 -> 1 */
export const exitProgress = (win: Win | null, now: number) => {
	if (!win) return 0;
	const t = bigWinTime(win, now) - bigWinCountEnd(win.level) - presentationTiers(win.level).at(-1)!.hold;
	return Math.min(1, Math.max(0, t / TIMING.bigWin.end));
};
/**
 * The exit as drawings (on twos; TIMING.bigWin.end is eight of them). -1 until it starts.
 *   0, 1  the plate winds up            4, 5  it drops, faster each drawing
 *   2     it punches small; the rays    6     it is past the bottom edge (the dark stays one more drawing:
 *         are pulled in behind it             on a tall portrait canvas drawing 5 still has the plate in view)
 *   3     the rays are behind the plate 7     the scrim, the dim and the gold still in the air are cut
 *         (cut on 4); the plate starts down   (EXIT_GONE)
 */
export const EXIT_GONE = 7;
export const EXIT_PLATE = [
	{ scale: 1.04, drop: 0 },
	{ scale: 1.08, drop: 0 },
	{ scale: 0.8, drop: 0 },
	{ scale: 0.62, drop: 0.05 },
	{ scale: 0.6, drop: 0.24 },
	{ scale: 0.58, drop: 0.58 },
	{ scale: 0.56, drop: 1 },
];
/** the rays and the wheel on each exit drawing (gone from the drawing after the list) */
export const EXIT_RAYS = [1, 1.05, 0.55, 0.2];
export const exitStep = (win: Win | null, now: number) => {
	if (!win) return -1;
	const t = bigWinTime(win, now) - bigWinCountEnd(win.level) - presentationTiers(win.level).at(-1)!.hold;
	return t < 0 ? -1 : beatAt(t, 2);
};
/** 12-16: the exit's drawing count as a continuous number, for the plate's size and drop and the rays' size to
 *  glide between EXIT_PLATE / EXIT_RAYS entries every frame; cuts still happen on whole drawings (exitStep) */
export const exitPos = (win: Win | null, now: number) => {
	if (!win) return -1;
	const t = bigWinTime(win, now) - bigWinCountEnd(win.level) - presentationTiers(win.level).at(-1)!.hold;
	return t < 0 ? -1 : beatPos(t, 2);
};
/** an exit table read at a continuous exit position (past its end: the last entry) */
export const exitRead = (table: readonly Record<string, number>[], pos: number, field: string): number => {
	const i = Math.max(0, Math.floor(pos));
	const last = table[table.length - 1][field];
	if (i >= table.length - 1) return i >= table.length ? last : table[i][field];
	return table[i][field] + (table[i + 1][field] - table[i][field]) * (pos - i);
};
