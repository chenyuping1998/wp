/**
 * The BONUS champagne tower's drawn acts (house-rules C1b; Stone 12-06: the tower pours and topples in drawings,
 * the spotlight, fireworks and tease frame stay painted parts moved by code). Made by
 * new-games/yacht-party/art/2026-12-06-tower-frames (make_refs.py, process_tower.py); boxes from design/towerFrames.json.
 *
 * pour:  drawing 1 is the stack the code builds (ten ypCoupe at BonusBoard's GLASSES), 2-8 are ypTowerF2..8: the
 *        bottle swoops in, the champagne cascades down tier by tier, the bottle lifts away. Drawing 8 holds.
 * spill: drawing 1 is ypCoupe, 2-8 are ypSpillF2..8: the glass upright, only the champagne sloshes up its right
 *        side, spills over the right rim and leaves it empty. The code tips the glass clockwise and drops it (the
 *        left-hand glasses mirrored), so the champagne leaves over its lower rim.
 */
/** a drawing's box in units of its rest art's square (the stack's TW, a coupe's glass size), from its top-left */
export type FrameBox = { x: number; y: number; w: number; h: number };
export const POUR_BOX: FrameBox = { x: 0.07708, y: -0.03125, w: 0.91875, h: 1.02917 };
export const SPILL_BOX: FrameBox = { x: 0.02, y: -0.06, w: 1.62333, h: 1.06333 };

/** ms each drawing 1..7 holds; drawing 8 stays (the act is 700 ms, then 8 holds until the tower clears) */
export const POUR_HOLDS = [60, 110, 110, 100, 100, 100, 120] as const;
export const SPILL_HOLDS = [70, 90, 100, 110, 110, 110, 110] as const;
export const actLength = (holds: readonly number[]) => holds.reduce((s, ms) => s + ms, 0);

/** the drawing (1..8) at `ms` into an act; 0 before it starts */
export const drawingAt = (holds: readonly number[], ms: number): number => {
	if (ms < 0) return 0;
	let left = ms;
	for (let i = 0; i < holds.length; i++) {
		if (left < holds[i]) return i + 1;
		left -= holds[i];
	}
	return holds.length + 1;
};

export const pourKey = (n: number) => `ypTowerF${n}`;
export const spillKey = (n: number) => (n <= 1 ? 'ypCoupe' : `ypSpillF${n}`);

/** a sprite placed so its rest art's square (size `unit`, centred at 0,0) sits where the rest art sits */
export const boxPlace = (box: FrameBox, unit: number) => ({
	x: (box.x - 0.5) * unit,
	y: (box.y - 0.5) * unit,
	width: box.w * unit,
	height: box.h * unit,
});
/** the anchor that keeps the rest art's centre on the sprite's position (for a sprite that turns about it) */
export const boxAnchor = (box: FrameBox) => ({ x: (0.5 - box.x) / box.w, y: (0.5 - box.y) / box.h });
