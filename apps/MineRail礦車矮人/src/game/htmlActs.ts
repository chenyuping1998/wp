/**
 * The game's drawn animations as the HTML panels play them (ui/PixelAnim.svelte): the symbols' acts (resting art,
 * hh<code>a01..a13, resting art, on the 70 px BIG canvas of symbolFrameAct.ts) and the figures' sheets by asset key.
 * 12-12: the opening card, the rules and the buy menu show the same drawings the reels and the cast play.
 */
import assets from './assets';
import { castIdle } from './castBigTimeline';

type Registry = Record<string, { src?: string } | undefined>;
export const assetSrc = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

// symbolFrameAct ACT_HOLDS, with the resting art (a00) either side
const ACT_HOLDS = [10, 3, 5, 2, 5, 2, 4, 2, 12, 3, 5, 2, 5, 3, 10];

/** a symbol's drawn act out of the one symbol-frame atlas (design/cels/pack_symbol_frames.py) */
export const symbolAct = (code: string) => {
	const n = (i: number) => `hh${code}a${String(i).padStart(2, '0')}`;
	return { atlas: assetSrc('hhSymFrames'), names: [n(0), ...Array.from({ length: 13 }, (_, i) => n(i + 1)), n(0)], holds: ACT_HOLDS };
};

/** a figure's idle (people/<who>_idle, 14 drawings): sequence and holds as the game plays it */
export const figureIdle = (who: 'driver' | 'rival') => {
	const table = castIdle(14);
	return { atlas: assetSrc(who === 'driver' ? 'lkKnightIdle' : 'lkBossIdle'), sequence: table.sequence, holds: table.holds };
};
