import config from './config';
import { BOARD_SIZES, SYMBOL_SIZE } from './constants';

/**
 * The FREE GAME strip over the board (YachtFx): "FREE GAMES n/N" on the left, the host ladder on the right — one
 * plate per level (config.levels: x1 / x2 / x3 / x10) with a dot for every host between two plates (4 / 4 / 4).
 * Board units, x from the board's left edge, y the strip's centre line. The ladder keeps its place; only the
 * dot pitch gives way (STRIP.pitch down to STRIP.minPitch) when a long translation needs the room, and the title
 * shrinks to what is left, never under STRIP.minText units. A title that would need to go smaller than that is
 * swapped for the language's short strip title (locale freeGamesStrip: the same words cut down, e.g. ru БЕСПЛ. ИГРЫ;
 * YachtFx picks it with stripFits, sized for the widest count N/N so it never flips mid-feature).
 *
 * 12-08 (review round 2): the title's first letter sat against the header's white inner rule. ypUiHeader's rule ends
 * 41-45 texture px in over the title's rows (cap rows 38-92 of 127; the cap is drawn at STRIP.height / 127 = 0.567
 * units a pixel), so about 25 units in; titleX 33 leaves 8 units clear, 4 px on a 425-wide phone and 3 px at 320.
 * minText 23.6 units is 8.5 px at 320 x 568 and 11.3 px at 425 x 812 (0.361 / 0.480 px a unit in portrait).
 */
export const STEPS = Object.entries(config.levels)
	.map(([wilds, mult]) => ({ wilds: Number(wilds), mult }))
	.sort((a, b) => a.wilds - b.wilds);
/** hosts between plate i and plate i + 1 */
const GROUPS = STEPS.slice(1).map((s, i) => s.wilds - STEPS[i].wilds);
export const DOTS = GROUPS.reduce((a, b) => a + b, 0);

export const STRIP = {
	y: -SYMBOL_SIZE * 0.36,
	height: 72,
	titleX: 33,
	titleSize: 26,
	minText: 23.6,
	plateW: 60,
	plateH: 44,
	dotR: 7,
	pitch: 19,
	/** a dot is drawn 14 units across (dotR 7): 17 keeps 3 units of navy between two (13 let them touch, 12-08 QA) */
	minPitch: 17,
	/** plate edge to the first / last dot's edge */
	groupPad: 9,
	rightPad: 14,
	/** room kept between the title and the ladder */
	gap: 12,
};

const ladderWidth = (pitch: number) =>
	STEPS.length * STRIP.plateW + GROUPS.reduce((w, n) => w + 2 * STRIP.groupPad + (n - 1) * pitch + 2 * STRIP.dotR, 0);

export type StripLayout = { titleScale: number; plateX: number[]; dotX: number[]; ladderLeft: number; fits: boolean };

/** lay the strip out for a title `titleW` units wide at STRIP.titleSize */
export const stripLayout = (titleW: number): StripLayout => {
	let pitch = STRIP.pitch;
	let k = 1;
	for (; pitch >= STRIP.minPitch; pitch--) {
		const room = BOARD_SIZES.width - STRIP.rightPad - ladderWidth(pitch) - STRIP.gap - STRIP.titleX;
		k = Math.min(1, room / Math.max(1, titleW));
		if (k * STRIP.titleSize >= STRIP.minText) break;
	}
	pitch = Math.max(STRIP.minPitch, pitch);
	/** the title fits at STRIP.minText or more (otherwise the caller takes the short title) */
	const fits = k * STRIP.titleSize >= STRIP.minText - 1e-6;
	k = Math.max(k, STRIP.minText / STRIP.titleSize);
	const plateX: number[] = [];
	const dotX: number[] = [];
	let x = BOARD_SIZES.width - STRIP.rightPad - ladderWidth(pitch);
	const ladderLeft = x;
	STEPS.forEach((_s, i) => {
		plateX.push(x + STRIP.plateW / 2);
		x += STRIP.plateW;
		if (i < GROUPS.length) {
			x += STRIP.groupPad + STRIP.dotR;
			for (let d = 0; d < GROUPS[i]; d++) dotX.push(x + d * pitch);
			x += (GROUPS[i] - 1) * pitch + STRIP.dotR + STRIP.groupPad;
		}
	});
	return { titleScale: k, plateX, dotX, ladderLeft, fits };
};

/** the layout on screen now (YachtFx writes it as the title is measured; popCork aims at its plates) */
export const stripNow: { layout: StripLayout } = { layout: stripLayout(230) };

/** the next host count on the ladder above `lit` (4 / 8 / 12), Infinity past the top */
export const nextThreshold = (lit: number) => STEPS.find((s) => s.wilds > lit)?.wilds ?? Infinity;
