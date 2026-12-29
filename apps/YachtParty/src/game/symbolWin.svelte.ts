import { keyed, easeOutCubic, clock } from './clock.svelte';
import { stateGame } from './stateGame.svelte';
import { fx } from './stateFx.svelte';

/**
 * The base-game symbol win, carried over from the source app's reviewed version (its "symbol win animations
 * could be improved" fix): each winner is hit, flashed and acts on its own, in line order, inside the reference
 * rhythm (each presentation is symbolAnim 1.0 s: lines and amount 0.7 s, frames 0.3 s):
 *
 *   hit      dip, overshoot 1 + 0.3k, settle 1 + 0.12k, a slow breath while lit   (k: fewer when many cells light)
 *   flash    an additive copy of the card, peak at the overshoot
 *   burst    the painted ray burst (ypBurst) behind the card, opening and fading
 *   glints   four painted stars (ypSparkle) popping round the card
 *   act      the premiums, guests, WILD and scatters play their own drawn eight (symbolFrameAct.ts, C1b); the
 *            royals keep their painted sparkle running along the letter (SymbolIdle.svelte)
 *
 * Cells light in reel order behind the star that runs along each line (WinLines): reel r starts
 * WIN_LEAD_MS + r * WIN_STAGGER_MS after the presentation, so the last reel's move still ends inside 1.0 s.
 */
export const WIN_LEAD_MS = 30;
export const WIN_STAGGER_MS = 60;
/** the spark's run from the board's left edge to the fifth reel's centre */
export const WIN_SPARK_MS = 300;
/** a drawn act at a win plays a little faster so the fifth reel's ends inside the 1.0 s presentation */
export const WIN_ACT_SPEED = 1.25;
/** easing a lit cell back to rest when its presentation ends */
export const WIN_RELEASE_MS = 160;

export const winStartFor = (litAt: number, reel: number) => litAt + WIN_LEAD_MS + reel * WIN_STAGGER_MS;

/** fewer, larger pops: a board with many lit cells pops less so the winners do not heap */
export const winAmp = (lit: number) => (lit <= 5 ? 1 : lit <= 8 ? 0.8 : 0.65);

export const winPop = (t: number, k: number) => {
	if (t < 0) return 1;
	// 12-13 (v12 rejected, Poor animations; Tunnel Teller's 12-11 fix for the same tag): the 1.3 overshoot heaped the
	// winners on each other and over the housing; a winner now stays inside its own cell (at most 1.08) and its frame,
	// burst and drawn act carry the hit
	const base = keyed(
		[
			[0, 1],
			[70, 1 - 0.03 * k],
			[200, 1 + 0.08 * k],
			[420, 1 + 0.04 * k],
		],
		t,
	);
	return t > 420 ? base + 0.01 * k * Math.sin(((t - 420) / 1000) * Math.PI * 2 * 1.4) : base;
};

export const winFlash = (t: number) => (t < 0 ? 0 : t < 160 ? 0.5 * (t / 160) : Math.max(0, 0.5 * (1 - (t - 160) / 260)));

export const winBurst = (t: number) => {
	if (t < 0 || t > 600) return { scale: 0, alpha: 0, rotation: 0 };
	return {
		scale: 0.6 + 0.8 * easeOutCubic(Math.min(1, t / 420)),
		alpha: t < 180 ? 0.9 : Math.max(0, 0.9 * (1 - (t - 180) / 420)),
		rotation: t / 1500,
	};
};

/** four glints on a ring round the card; each pops on its own beat */
const GLINTS = [
	{ a: -2.25, d: 40 },
	{ a: -0.55, d: 120 },
	{ a: 0.75, d: 200 },
	{ a: 2.4, d: 90 },
];
export const winGlints = (t: number, size: number) =>
	GLINTS.map((g) => {
		const u = (t - g.d) / 420;
		const on = u >= 0 && u <= 1;
		const s = on ? Math.sin(Math.PI * u) : 0;
		const r = size * (0.5 + 0.1 * u);
		return { x: Math.cos(g.a) * r, y: Math.sin(g.a) * r, scale: s, rotation: u * 1.2, visible: on };
	});

/** the gilded frame: in with the hit, held while lit */
export const winFrameAlpha = (t: number) => (t < 0 ? 0 : Math.min(1, t / 120));

// ── the idle replay ─────────────────────────────────────────────────────────
/**
 * While the board sits idle after a win, the round's winning cells light again on a loop (utils.ts
 * runWinLineReplay). An idle act may start only if it can finish before the next show and did not start
 * during the last one (a show dims the cells and would cut it).
 */
export const winReplay = $state({ active: false, nextShowAt: Infinity, lastShowEnd: -Infinity });
export const idleActAllowed = (start: number, duration: number) =>
	start >= winReplay.lastShowEnd && start + duration + 34 <= winReplay.nextShowAt;

/** lit cells' win start times by cell key: the ray bursts are drawn from here in their own layer, under
 *  every winning card (a burst drawn inside its own cell lay over the previous reel's winner) */
export const winCells = $state<Record<string, number>>({});

/**
 * A reel still running. On a respin board the reel engine stands still and the cells spin on their own clock
 * (fx.respin, RespinCells.svelte): a reel runs while any of its cells has not reached its stop. Otherwise the reel
 * engine's motion: `impact` counts a reel as run once it hits (its bounce no longer counts), as the music's lowpass
 * wants it. Reads clock.now on a respin board, so a derived that calls it follows the stops frame by frame.
 */
export const reelRunning = (reel: number, impact = false) => {
	const r = fx.respin;
	if (r && Object.keys(r.stops).length) {
		const now = clock.now;
		return r.cells.some((k) => Number(k.slice(0, k.indexOf(','))) === reel && now < (r.stops[k] ?? Infinity));
	}
	const motion = stateGame.board[reel]?.reelState.motion;
	return impact ? motion === 'spinning' : motion !== 'stopped';
};

/** The reels teasing now: two scatters of a kind are down (the reels before the first teasing reel have
 *  stopped) and these teasing reels still run. Base spin and respin board alike (2026-12-07: a respin's tease
 *  showed no frame, no dim and no lowpass, all keyed on the reel engine). Read in a derived. */
export const teaseLiveReels = (impact = false) => {
	const tease = stateGame.teaseReels;
	if (!tease.length) return [];
	for (let r = 0; r < tease[0]; r++) if (reelRunning(r, impact)) return [];
	return tease.filter((r) => reelRunning(r, impact));
};
export const teaseLive = (impact = false) => teaseLiveReels(impact).length > 0;
