/**
 * The game's drawn animations as the HTML panels play them (ui/PixelAnim.svelte): the symbols' win acts (the resting art
 * before and after, on the 72 px canvas of symbolFrameAct.ts) and the figures' sheets by asset key.
 * 12-12: the opening card, the rules and the buy menu show the same drawings the reels and the cast play.
 */
import assets from './assets';
import { castIdle } from './castBigTimeline';
import { PANEL_ACTS, restDrawing } from './symbolFrameAct';

type Registry = Record<string, { src?: string } | undefined>;
export const assetSrc = (key: string) => (assets as unknown as Registry)[key]?.src ?? '';

/** a symbol's drawn act out of the one symbol-frame atlas (design/cels/pack_symbol_frames.py) */
export const symbolAct = (code: string) => {
	const { keys, holds } = PANEL_ACTS[code];
	const rest = restDrawing(code).key;
	return { atlas: assetSrc('hhSymFrames'), names: [rest, ...keys, rest], holds: [10, ...holds, 10] };
};

/** a figure's idle (people/<who>_idle, 27 drawings): sequence and holds as the game plays it */
export const figureIdle = (who: 'driver' | 'rival') => {
	const table = castIdle(27);
	return { atlas: assetSrc(who === 'driver' ? 'lkKnightIdle' : 'lkBossIdle'), sequence: table.sequence, holds: table.holds };
};
