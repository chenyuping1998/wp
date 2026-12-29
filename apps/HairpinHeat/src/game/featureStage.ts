import { onMount } from 'svelte';
import * as PIXI from 'pixi.js';
import { getContextApp, getContextParent } from 'pixi-svelte';

import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from './fonts';
import { SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, reelCenterX, rowCenterY } from './constants';
import { UI_COLORS, GOLD_DARK, GOLD_LIGHT } from './palette';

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
 * sound). Vermilion is reserved for the payoff beats; the top grade turns gold.
 */
export const multiplierGrade = (multiplier: number) => (multiplier >= 200 ? 3 : multiplier >= 50 ? 2 : multiplier >= 10 ? 1 : 0);

/** the multiplier lettering everywhere (1123C): one style, plateNumberStyle below */
export const multiplierStyle = (multiplier: number, fontSize: number) => plateNumberStyle(multiplier, fontSize);

export const multiplierText = (multiplier: number, fontSize: number) => {
	const text = new PIXI.Text({ text: `×${multiplier}`, style: multiplierStyle(multiplier, fontSize) });
	text.anchor.set(0.5);
	return text;
};

/**
 * The number on a multiplier plate (hud/multiplier_plate_*): racing red with an ink edge on the plate's
 * cream face (brief 1123C: red is reserved for multipliers, WILD, the car, the SCATTER ribbon, Spin).
 * Grades only grow the type and, from 50x, add a warm halo; never another hue.
 */
export const plateNumberStyle = (multiplier: number, fontSize: number) => {
	const grade = multiplierGrade(multiplier);
	return new PIXI.TextStyle({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: fontSize * (1 + grade * 0.08),
		fill: UI_COLORS.vermilion,
		stroke: { color: UI_COLORS.ink, width: Math.max(4, fontSize / 9), join: 'round' },
		dropShadow: grade >= 2 ? { color: UI_COLORS.gold, alpha: 0.6, blur: 8, distance: 0, angle: 0 } : undefined,
		align: 'center',
	});
};

/**
 * A racing kerb round a rect (Hairpin Heat's warning frame: the car's omen in racing red + cream; the
 * scatter tease, the score preview and the SLASH line in old gold + cream via flameFrame.ts, 1123D).
 * Blocks alternate `colour` and cream along the edge with an ink line either side; the blocks crawl round the frame with `t`. `strength` thickens it. Normal blend
 * (it is paint, not light).
 */
export const drawKerbFrame = (
	g: PIXI.Graphics,
	rect: { x: number; y: number; width: number; height: number },
	t: number,
	alpha: number,
	strength = 1,
	/** the kerb's coloured blocks: racing red only for the car's own omen; every other warning frame
	 *  (scatter tease, score preview, the extra-spin line) is old gold + cream (brief 1123D §4) */
	colour: number = UI_COLORS.vermilion,
) => {
	g.clear();
	if (alpha <= 0.01) return;
	const w = 7 * strength;
	const block = 18 * Math.max(0.8, strength);
	const crawl = (t * 40) % (block * 2);
	// ink bed under the blocks
	g.rect(rect.x - w / 2 - 2, rect.y - w / 2 - 2, rect.width + w + 4, rect.height + w + 4).stroke({ width: w + 4, color: UI_COLORS.ink, alpha });
	// walk the perimeter (clockwise from the top-left) in blocks
	const W = rect.width;
	const H = rect.height;
	const P = 2 * (W + H);
	const at = (d: number): [number, number] => {
		d = ((d % P) + P) % P;
		if (d < W) return [rect.x + d, rect.y];
		if (d < W + H) return [rect.x + W, rect.y + (d - W)];
		if (d < 2 * W + H) return [rect.x + W - (d - W - H), rect.y + H];
		return [rect.x, rect.y + H - (d - 2 * W - H)];
	};
	const corners = [W, W + H, 2 * W + H, P];
	let i = 0;
	for (let d = -crawl; d < P; d += block, i++) {
		const d0 = Math.max(0, d);
		let d1 = Math.min(P, d + block);
		if (d1 <= d0) continue;
		const blockColour = i % 2 === 0 ? colour : UI_COLORS.paper;
		// split a block at a corner so it turns with the frame
		let from = d0;
		for (const c of corners) {
			if (c > from && c < d1) {
				const [ax, ay] = at(from);
				const [bx, by] = at(c);
				g.moveTo(ax, ay).lineTo(bx, by).stroke({ width: w, color: blockColour, alpha, cap: 'square' });
				from = c;
			}
		}
		const [ax, ay] = at(from);
		const [bx, by] = at(d1 - 0.001);
		g.moveTo(ax, ay).lineTo(bx, by).stroke({ width: w, color: blockColour, alpha, cap: 'butt' });
		d1 = 0;
	}
};

/**
 * 12-09 B2: the SUPER-chance tease frame (superChance.svelte.ts), the gold chequered-flag kerb — richer than
 * drawKerbFrame's gold-and-cream blocks: a pulsing old-gold halo outside, an ink bed, two old-gold rails and between
 * them two lanes of ink-and-cream chequers (offset by one square: a real chequered flag) crawling round clockwise,
 * and a gold corner block with an ink edge where the sides meet. Only strokes and the band: nothing is laid over the
 * reel's middle. `strength` scales it. Normal blend.
 */
/** board units at strength 1 (a reel is 224 wide; ~0.67 px a unit at 1440x900): chequer square, rail, halo rings */
export const CHEQUER_KERB = { square: 8, rail: 4.5, halo: [22, 14, 7] as const, haloAlpha: [0.14, 0.24, 0.4] as const, haloHz: 1.6 } as const;
export const drawCheckerKerbFrame = (
	g: PIXI.Graphics,
	rect: { x: number; y: number; width: number; height: number },
	t: number,
	alpha: number,
	strength = 1,
) => {
	g.clear();
	if (alpha <= 0.01) return;
	const C = CHEQUER_KERB;
	const q = C.square * strength;
	const rail = C.rail * strength;
	const half = q + rail;
	const { x, y, width: W, height: H } = rect;
	const pulse = 0.5 + 0.5 * Math.sin(t * Math.PI * 2 * C.haloHz);
	// halo: soft gold rings outside the frame, breathing
	C.halo.forEach((extra, i) => {
		const e = half + extra / 2;
		g.rect(x - e, y - e, W + 2 * e, H + 2 * e).stroke({ width: extra, color: GOLD_LIGHT, alpha: alpha * C.haloAlpha[i] * (0.55 + 0.45 * pulse) });
	});
	// ink bed, the gold rails, the cream chequer band (all centred on the edge line)
	g.rect(x, y, W, H).stroke({ width: 2 * half + 4, color: UI_COLORS.ink, alpha });
	g.rect(x, y, W, H).stroke({ width: 2 * half, color: UI_COLORS.gold, alpha });
	g.rect(x, y, W, H).stroke({ width: 2 * q, color: UI_COLORS.paper, alpha });
	// the ink chequers: each side runs clockwise from its start corner; square k is inked in the outer lane when k is
	// even and in the inner lane when it is odd (the cream band shows through the other)
	const crawl = (t * 40) % (2 * q);
	const side = (len: number, square: (d0: number, d1: number, outer: boolean) => void) => {
		for (let k = 0, d = crawl - 2 * q; d < len; k++, d += q) {
			const d0 = Math.max(0, d);
			const d1 = Math.min(len, d + q);
			if (d1 > d0) square(d0, d1, k % 2 === 0);
		}
	};
	side(W, (d0, d1, outer) => g.rect(x + d0, outer ? y - q : y, d1 - d0, q));
	side(H, (d0, d1, outer) => g.rect(outer ? x + W : x + W - q, y + d0, q, d1 - d0));
	side(W, (d0, d1, outer) => g.rect(x + W - d1, outer ? y + H : y + H - q, d1 - d0, q));
	side(H, (d0, d1, outer) => g.rect(outer ? x - q : x, y + H - d1, q, d1 - d0));
	g.fill({ color: UI_COLORS.ink, alpha });
	// thin ink lines between the rails and the band
	g.rect(x - q, y - q, W + 2 * q, H + 2 * q).stroke({ width: 1.2 * strength, color: UI_COLORS.ink, alpha });
	g.rect(x + q, y + q, W - 2 * q, H - 2 * q).stroke({ width: 1.2 * strength, color: UI_COLORS.ink, alpha });
	// gold corner blocks with an ink edge and a light highlight
	for (const [cx, cy] of [[x, y], [x + W, y], [x + W, y + H], [x, y + H]]) {
		g.rect(cx - half - 1, cy - half - 1, 2 * half + 2, 2 * half + 2).fill({ color: UI_COLORS.gold, alpha }).stroke({ width: 2 * strength, color: UI_COLORS.ink, alpha });
		g.rect(cx - half + 2 * strength, cy - half + 2 * strength, 2 * half - 4 * strength, 2 * half - 4 * strength).stroke({ width: 1.4 * strength, color: GOLD_LIGHT, alpha: alpha * 0.9 });
		g.circle(cx, cy, 1.6 * strength).fill({ color: GOLD_DARK, alpha });
	}
};

/**
 * A multiplier plate (hud/multiplier_plate_0/1/2) sized for a reel (brief 1123D §4): `height` board units
 * tall at the art's aspect, but never wider than PLATE_MAX_CELL of the cell width (the 50x / 200x plates
 * are longer banners); the number is fitted to the plain face between the laurels and shrinks with it.
 * Used by CarRun, DuelReel and SlashReel so every road wears the same plate.
 */
export const PLATE_MAX_CELL = 0.96;
/** the plain face between the laurels, as a share of the plate */
export const PLATE_FACE = { w: 0.62, h: 0.72 };
export const fitPlate = (back: PIXI.Sprite, num: PIXI.Text, height: number, maxWidth: number) => {
	const tw = Math.max(1, back.texture.width);
	const th = Math.max(1, back.texture.height);
	const h = Math.min(height, (maxWidth * th) / tw);
	back.height = h;
	back.scale.x = back.scale.y;
	const w = back.width;
	// the display face's caps measure ~0.43 of its text box (stroke, line gap, padding)
	num.scale.set(1);
	const fit = Math.min(2, (w * PLATE_FACE.w) / Math.max(1, num.width), (h * PLATE_FACE.h) / Math.max(1, num.height * 0.43));
	num.scale.set(fit);
	return { width: w, height: h };
};

/**
 * WILD lettering and plate on one road strip (brief 1123D §4): where the plate shares a cell with the
 * lettering, the lettering goes to the cell's upper part and the plate to its lower third, so both read.
 * `d` = plate centre - cell centre (board units); returns the lettering's centre offset in the cell.
 */
export const WILD_WORD = { width: 0.6, upY: -0.25 } as const;
export const PLATE_SINGLE_Y = 0.25;
export const wildWordOffset = (d: number, cellH: number, plateH: number) =>
	Math.abs(d) >= cellH / 2 + plateH / 2 - 4 ? 0 : cellH * WILD_WORD.upY * (d >= 0 ? 1 : -1);
