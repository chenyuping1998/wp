import { keyed, easeOutCubic } from './clock.svelte';
import { stateGame } from './stateGame.svelte';

/**
 * The base-game symbol win (review 2026-12-02, front v7: "The symbol win animations could be improved").
 *
 * v7 pulsed every lit cell ±8 % on one sine, behind a code-drawn outline, with the losers faded toward the
 * paper: nine wins in ten read as "the board went pale". The passed sibling (Bounty Blade v16) hits each
 * winner, flashes it, lights the cells in line order and gives every symbol its own move. This keeps the
 * reference rhythm (each presentation is symbolAnim 1.0 s: lines and amount 0.7 s, frames 0.3 s) and fills it:
 *
 *   hit      dip, overshoot 1 + 0.3k, settle 1 + 0.12k, a slow breath while lit   (k: fewer when many cells light)
 *   flash    an additive copy of the card, peak at the overshoot
 *   burst    the painted ray burst (ttBurst) behind the card, opening and fading
 *   glints   four painted gold stars (ttFxSparkle) popping round the card
 *   frame    framed cards wear their own wooden frame gilded (ttWinFrame) while lit
 *   act      each symbol's own drawn eight: the highs and specials their existing act; the lows and the
 *            prize ore a win-only act (rock splits on a gold core, gear turns a tooth, coil springs,
 *            a glint runs round the prize ore's bezel). A cut-out-parts version was filmed beside it and
 *            Stone picked the drawn one (12-02).
 *
 * Cells light in reel order behind the spark that runs along each line (WinLines): reel r starts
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
	const base = keyed(
		[
			[0, 1],
			[70, 1 - 0.1 * k],
			[200, 1 + 0.3 * k],
			[420, 1 + 0.12 * k],
		],
		t,
	);
	return t > 420 ? base + 0.025 * k * Math.sin(((t - 420) / 1000) * Math.PI * 2 * 1.4) : base;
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

/** Two dynamite are down and reels still run: true once the reels before the first teasing reel have
 *  stopped (the dynamite are on show) and while a teasing reel still spins. Read in a derived. */
export const teaseLive = () => {
	const tease = stateGame.teaseReels;
	if (!tease.length) return false;
	for (let r = 0; r < tease[0]; r++) if (stateGame.board[r]?.reelState.motion !== 'stopped') return false;
	return tease.some((r) => stateGame.board[r]?.reelState.motion !== 'stopped');
};
