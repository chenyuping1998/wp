import { stateGame } from './stateGame.svelte';
import { drawnTable } from './drawnTime';

/**
 * The base-game symbol win.
 *
 * 12-24 (sixth review: "The symbol win animations could be improved"): each winner's own object acts - taken apart
 * into its parts and moved every frame (game/symbolRig.ts) - on its flat cell, whose rim turns gold (ttCellLit).
 * The additive flash, the four glints and the ray burst are gone: they covered the act, and the flash turned the
 * brass lantern fluorescent yellow. The reference rhythm stays (each presentation is symbolAnim 1.0 s: lines and
 * amount 0.7 s, frames 0.3 s).
 *
 * Cells light in reel order behind the spark that runs along each line (WinLines): reel r starts
 * WIN_LEAD_MS + r * WIN_STAGGER_MS after the presentation, so the fifth reel's 0.8 s act still ends inside 1.0 s.
 */
export const WIN_LEAD_MS = 30;
export const WIN_STAGGER_MS = 40;
/** easing a lit cell back to rest when its presentation ends */
export const WIN_RELEASE_MS = 160;

export const winStartFor = (litAt: number, reel: number) => litAt + WIN_LEAD_MS + reel * WIN_STAGGER_MS;

/** fewer, larger pops: a board with many lit cells pops less so the winners do not heap */
export const winAmp = (lit: number) => (lit <= 5 ? 1 : lit <= 8 ? 0.8 : 0.65);

/** the cell's own hit, one value each 72 ms: a dip, up, the top about 0.15 s in, settled; times k. A winner stays
 *  inside its cell (at most 1.08, 12-11: the 1.3 overshoot heaped the winners on each other); its act carries the hit */
const POP = [0, -0.03, 0.05, 0.08, 0.06, 0.04];
export const winPop = (t: number, k: number) => {
	if (t < 0) return 1;
	const p = Math.min(POP.length - 1, t / 72);
	const i = Math.min(POP.length - 2, Math.floor(p));
	return 1 + k * (POP[i] + (POP[i + 1] - POP[i]) * (p - i));
};

/** easing a lit cell back to rest when its presentation ends, on twos: two drawings, then at rest */
const RELEASE_DRAWN = [1, 0.35];
export const winRelease = (ms: number) => drawnTable(RELEASE_DRAWN, Math.max(0, ms) / 1000, 2, 0);

/** the lit rim: on with the hit (a cut), held while lit */
export const winFrameAlpha = (t: number) => (t < 0 ? 0 : 1);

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
