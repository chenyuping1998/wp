import { onMount } from 'svelte';
import * as PIXI from 'pixi.js';
import { getContextApp, getContextParent } from 'pixi-svelte';

import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from './fonts';
import { SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, reelCenterX, rowCenterY } from './constants';
import { UI_COLORS } from './palette';

/**
 * Shared plumbing for the expanded-reel presentations (VolleyReel, DuelReel,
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
		const tick = () => onFrame((performance.now() - start) / 1000);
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
 * sound). Vermilion is reserved for the payoff beats; the top grade turns gold.
 */
export const multiplierGrade = (multiplier: number) => (multiplier >= 200 ? 3 : multiplier >= 50 ? 2 : multiplier >= 10 ? 1 : 0);

export const multiplierStyle = (multiplier: number, fontSize: number) => {
	const grade = multiplierGrade(multiplier);
	const fill = [UI_COLORS.vermilion, 0xf08a24, 0xffc93a, 0xfff2b0][grade];
	return new PIXI.TextStyle({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: fontSize * (1 + grade * 0.08),
		fill,
		stroke: { color: grade >= 2 ? UI_COLORS.ink : UI_COLORS.paper, width: Math.max(4, fontSize / 9), join: 'round' },
		dropShadow: grade >= 1 ? { color: grade >= 2 ? 0xffe9a0 : 0x000000, alpha: 0.55, blur: grade >= 2 ? 10 : 4, distance: 0, angle: 0 } : undefined,
		align: 'center',
	});
};

export const multiplierText = (multiplier: number, fontSize: number) => {
	const text = new PIXI.Text({ text: `×${multiplier}`, style: multiplierStyle(multiplier, fontSize) });
	text.anchor.set(0.5);
	return text;
};

/** A flickering flame frame round a rect (the interim fire border: code-drawn, no art yet). */
export const drawFlameFrame = (
	g: PIXI.Graphics,
	rect: { x: number; y: number; width: number; height: number },
	t: number,
	alpha: number,
	strength = 1,
) => {
	g.clear();
	if (alpha <= 0.01) return;
	const flick = 0.8 + 0.2 * Math.sin(t * 23) * Math.sin(t * 7.3);
	const w = 6 * strength;
	g.roundRect(rect.x - w, rect.y - w, rect.width + 2 * w, rect.height + 2 * w, 10);
	g.stroke({ width: w * 2.4, color: 0xff7a1a, alpha: 0.28 * alpha * flick });
	g.roundRect(rect.x - w * 0.5, rect.y - w * 0.5, rect.width + w, rect.height + w, 8);
	g.stroke({ width: w, color: UI_COLORS.vermilion, alpha: 0.95 * alpha });
	g.roundRect(rect.x + 2, rect.y + 2, rect.width - 4, rect.height - 4, 6);
	g.stroke({ width: 2, color: 0xffd27a, alpha: 0.8 * alpha * flick });
	// tongues along the edges
	const tongues = Math.round((rect.width + rect.height) / 26);
	for (let i = 0; i < tongues; i++) {
		const u = (i + 0.5) / tongues;
		const h = (8 + 10 * Math.abs(Math.sin(t * 9 + i * 1.7))) * strength;
		const top = i % 2 === 0;
		if (u < rect.width / (rect.width + rect.height)) {
			const x = rect.x + (u * (rect.width + rect.height) / rect.width) * rect.width;
			const y = top ? rect.y - w : rect.y + rect.height + w;
			g.moveTo(x - 5, y).lineTo(x, y + (top ? -h : h)).lineTo(x + 5, y).fill({ color: 0xff9a2a, alpha: 0.75 * alpha });
		} else {
			const v = (u - rect.width / (rect.width + rect.height)) / (rect.height / (rect.width + rect.height));
			const y = rect.y + v * rect.height;
			const x = top ? rect.x - w : rect.x + rect.width + w;
			g.moveTo(x, y - 5).lineTo(x + (top ? -h : h), y).lineTo(x, y + 5).fill({ color: 0xff9a2a, alpha: 0.75 * alpha });
		}
	}
};
