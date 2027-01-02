import type { HostessId } from './hostessPlay.svelte';

// The two gunslingers' skeletons as the page places them (design/scarlet/build_cast.py writes them). Canvas 1536 px
// tall, exported at 0.6. All points are canvas pixels.
export const EXPORT_SCALE = 0.6;
export const SKELETON_HEIGHT = 1536 * EXPORT_SCALE;

export type CastClip = 'idle' | 'flirt' | 'draw' | 'fire' | 'fire2' | 'aim' | 'holster' | 'duel' | 'win' | 'raise' | 'bigwin' | 'hold' | 'lower' | 'blow'
	// both hands stay where they rest, so these can cut in on the idle at any moment
	| 'watch' | 'nod' | 'ease' | 'glance' | 'toss' | 'cheer';

/** origin = where the skeleton stands, hat = the top of her hat, middle = the middle of her body, hit = her torso */
export const CAST = {
	scarlett: {
		key: 'scarlettHostess', origin: { x: 500, y: 1536 }, hat: 150, middle: 520, hand: { x: 240, y: 940 },
		hit: [440, 400, 620, 400, 600, 560, 680, 690, 700, 900, 390, 900, 410, 690, 470, 560],
	},
	delilah: {
		key: 'delilahHostess', origin: { x: 500, y: 1536 }, hat: 148, middle: 540, hand: { x: 740, y: 340 },
		hit: [430, 380, 660, 380, 640, 540, 700, 690, 710, 900, 370, 900, 390, 690, 470, 560],
	},
} as const;

const SHARED = { idle: 6000, draw: 460, fire: 560, fire2: 560, aim: 2000, duel: 1500, win: 3000, raise: 800, bigwin: 2400, hold: 2400, lower: 1250, watch: 2400, nod: 1500, ease: 1900, glance: 2800, toss: 2700, cheer: 1850 };
/** clip lengths (build_cast.py `dur`) */
export const CLIP_MS: Record<HostessId, Record<CastClip, number>> = {
	scarlett: { ...SHARED, flirt: 2900, holster: 760, blow: 2200 },
	delilah: { ...SHARED, flirt: 2800, holster: 960, blow: 2000 },
};

/** her column right of the board, in the main layout's coordinates; null when there is no room for her */
export const sideArea = (layout: { width: number; height: number }, board: { x: number; width: number; scale: number }) => {
	const left = board.x + (board.width * board.scale * 1.2) / 2, width = layout.width - left;
	return width < 230 ? null : { left, width, height: layout.height };
};

/** her spot in a column: hat just under the top edge, cut off at the thighs by the bar */
export const castPlacement = (rig: { hat: number; middle: number; origin: { x: number; y: number } }, area: { left: number; width: number; height: number }) => {
	const height = Math.min(area.height * 1.42, area.width * 3.1);
	const px = height / 1536;
	return {
		x: area.left + area.width * 0.52 + (rig.origin.x - rig.middle) * px,
		y: area.height * 0.05 + (rig.origin.y - rig.hat) * px,
		scale: height / SKELETON_HEIGHT,
	};
};
