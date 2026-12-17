/**
 * The drawn symbol acts (2026-12-05, "爵士那一款的背景跟獎圖也使用逐格做動態加強"),
 * Tunnel Teller's method: eight drawings, the shipped art at both ends and six
 * new ones between (design/逐格_20261205: build_order.py → process_symbols.py →
 * export_symbol_frames.py, which writes symbolFrames.json and the atlases in
 * static/assets/sprites/symbolFrames/). Played once, never looped:
 *
 *  - landing: twice as fast (LAND_ACT_SPEED), so it is over before the reel
 *    reports its stop;
 *  - idle (the idle director's pick, and the ripple after a stop): full length;
 *  - win: full length, held on the wind-up (drawing 3) until the phrase's first
 *    hit on the band (game/jazzBand.ts), then the big drawing lands on it.
 *
 * Drawings 1 and 8 are the resting sprite itself, so the swaps into and out of
 * the act do not move a pixel.
 */
import data from './symbolFrames.json';

export type PointFrame = { x: number; y: number; rot: number; sx: number; sy: number };
type Entry = { x: number; y: number; w: number; h: number; badge?: PointFrame[] };
export const SYMBOL_FRAMES = data as unknown as { space: number; cols: number; holds: number[]; symbols: Record<string, Entry> };

export const FRAME_HOLDS = SYMBOL_FRAMES.holds;
export const FRAME_ACT_MS = FRAME_HOLDS.reduce((sum, ms) => sum + ms, 0);
export const LAND_ACT_SPEED = 2;
export const LAND_ACT_MS = FRAME_ACT_MS / LAND_ACT_SPEED;
/** the win's big drawing (4) starts here: the beat */
export const WIN_HIT_MS = FRAME_HOLDS[0] + FRAME_HOLDS[1] + FRAME_HOLDS[2];
/** a win holds its board a little past the act so the last drawing reads */
export const WIN_ACT_MS = FRAME_ACT_MS + 160;

export const frameActKey = (name: string) => `symFrame${name}`;
export const hasFrameAct = (assets: Record<string, unknown> | undefined, name: string) =>
	name in SYMBOL_FRAMES.symbols && !!assets?.[frameActKey(name)];

/** the drawing (0..7) shown `ms` into the act, or -1 once it is over */
export const drawingAt = (ms: number): number => {
	if (ms < 0) return 0;
	let left = ms;
	for (let f = 0; f < FRAME_HOLDS.length; f++) {
		if (left < FRAME_HOLDS[f]) return f;
		left -= FRAME_HOLDS[f];
	}
	return -1;
};

const REST: PointFrame = { x: 128, y: 128, rot: 0, sx: 1, sy: 1 };
/** where the record's label is in drawing `d` (SackBadge's 256 canvas), so its value rides it */
export const badgeAt = (name: string, d: number): PointFrame => {
	const list = SYMBOL_FRAMES.symbols[name]?.badge;
	return list && d >= 1 && d <= 6 ? list[d - 1] : REST;
};
