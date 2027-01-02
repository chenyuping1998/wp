import { onMount } from 'svelte';
import * as PIXI from 'pixi.js';
import { getContextApp, getContextParent } from 'pixi-svelte';

import { BOARD_ART_DOT, SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, reelCenterX, rowCenterY } from './constants';
import { BONE, GOLD_LIGHT, UI_COLORS } from './palette';
import { dotsWide, pixelPlate, pixelText } from './pixelText';

/**
 * Shared plumbing for the expanded-reel presentations (CarRun, DuelReel,
 * SlashReel): a raw pixi container added to the board, a frame callback with
 * the seconds since mount, and the multiplier lettering.
 *
 * Must be called while the component initialises (it registers onMount).
 */
export const createStage = (onFrame: (t: number) => void) => {
	const parent = getContextParent();
	const app = getContextApp();
	const root = new PIXI.Container();
	parent.addToParent(root);
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const start = performance.now();
		// QA (opt-in, brief 1123D): `window.__HM_STAGE_CLOCK__ = () => seconds` drives every stage from a
		// clock the capture script steps, so a contact sheet has no dropped frames. Off unless set. A stage
		// already running on wall time when the clock is switched on carries on from where it was (it does
		// not restart from 0 and replay).
		const qa = (typeof window !== 'undefined' ? window : {}) as { __HM_STAGE_CLOCK__?: () => number };
		let clock0: number | undefined;
		const now = () => {
			if (qa.__HM_STAGE_CLOCK__) {
				const c = qa.__HM_STAGE_CLOCK__();
				clock0 ??= c - (performance.now() - start) / 1000;
				return c - clock0;
			}
			return (performance.now() - start) / 1000;
		};
		const tick = () => onFrame(now());
		tick();
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
	return root;
};

/** One reel's rectangle in board units, and the cell a symbol landed in. */
export const reelRect = (reel: number) => ({
	x: reelCenterX(reel) - SYMBOL_WIDTH / 2,
	y: 0,
	width: SYMBOL_WIDTH,
	height: BOARD_SIZES.height,
});
export const cellRect = (reel: number, row: number) => ({
	x: reelCenterX(reel) - SYMBOL_WIDTH / 2,
	y: rowCenterY(row) - SYMBOL_HEIGHT / 2,
	width: SYMBOL_WIDTH,
	height: SYMBOL_HEIGHT,
});

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const smooth = (x: number) => {
	const v = clamp01(x);
	return v * v * (3 - 2 * v);
};
/** Scale of a number that slams in: big -> overshoot small -> 1 (the duel render's curve). */
export const punch = (t: number, duration = 0.22) => {
	const x = t / duration;
	if (x <= 0) return 0;
	if (x >= 1) return 1;
	return 1 + 0.9 * (1 - x) ** 2 * Math.cos(x * 3.2);
};

/** The rect of a cell growing into its whole reel, p = 0..1. */
export const growRect = (reel: number, row: number, p: number) => {
	const from = cellRect(reel, row);
	const to = reelRect(reel);
	const k = smooth(p);
	return {
		x: to.x,
		y: from.y + (to.y - from.y) * k,
		width: to.width,
		height: from.height + (to.height - from.height) * k,
	};
};

/**
 * Multiplier grades (SPEC §0: >= 10, >= 50, 200 graded by colour, shake and
 * sound).
 */
export const multiplierGrade = (multiplier: number) => (multiplier >= 200 ? 3 : multiplier >= 50 ? 2 : multiplier >= 10 ? 1 : 0);

/**
 * A multiplier's plate (hud/multiplier_plate_0/1/2: green, blue from 10x, red and gold from 50x), the same on every road
 * and in every duel. The figures are twice the board's dot and the plate is cut to their length: ×5 to ×200 all fit one
 * cell. (12-25: they were set in the grade's own dark colour, made for a cream plate, at half this size.)
 */
const PLATE = { dot: 2, pad: 7, height: 28 } as const;
export const makeMultiplierPlate = (multiplier: number, plates: readonly PIXI.Texture[]) => {
	const grade = Math.min(2, multiplierGrade(multiplier));
	const text = `×${multiplier}`;
	const across = Math.ceil((dotsWide(text) * PLATE.dot) / 2 + PLATE.pad) * 2;
	const figures = pixelText(text, BOARD_ART_DOT, PLATE.dot, grade === 2 ? GOLD_LIGHT : BONE);
	// (a dot up: the shadow hangs two below)
	figures.y -= BOARD_ART_DOT;
	const plate = new PIXI.Container();
	plate.addChild(pixelPlate(plates[grade], across, PLATE.height, BOARD_ART_DOT), figures);
	plate.visible = false;
	return { plate, width: across * BOARD_ART_DOT, height: PLATE.height * BOARD_ART_DOT };
};
/** onto the board's dots, so that a plate's pixels lie on the symbols' */
export const onDot = (at: number) => Math.round(at / BOARD_ART_DOT) * BOARD_ART_DOT;

/**
 * WILD lettering and plate on one road strip (brief 1123D §4): where the plate shares a cell with the
 * lettering, the lettering goes to the cell's upper part and the plate to its lower third, so both read.
 * `d` = plate centre - cell centre (board units); returns the lettering's centre offset in the cell.
 */
export const WILD_WORD = { width: 0.6, upY: -0.25 } as const;
export const PLATE_SINGLE_Y = 0.25;
export const wildWordOffset = (d: number, cellH: number, plateH: number) =>
	Math.abs(d) >= cellH / 2 + plateH / 2 - 4 ? 0 : cellH * WILD_WORD.upY * (d >= 0 ? 1 : -1);
