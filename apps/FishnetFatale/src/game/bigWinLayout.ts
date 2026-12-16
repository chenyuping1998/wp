import extents from './dragonCastExtents.json';
import type { DragonCastKind } from './dragonCastScene';

/**
 * Geometry of the full-screen big win (Stone 11-18: 「報獎也想像帥刀浪人一樣用全畫面的」), in
 * MainContainer units. The backdrop covers the whole canvas; this places what stands on it.
 *
 * Landscape: the caster stands in the right part of the screen (both are drawn facing screen-left,
 * so they look at the title), feet near the bottom, the raised staff / mirror (win_big reach from
 * dragonCastExtents.json) just inside the top and the right edge. Title, amount and the turning sun
 * stone share the rest, centred in it; nothing crosses the figure's reach.
 * Portrait: title and amount across the top, the figure below them, centred on its raised reach.
 *
 * `margin` is how far the canvas runs past the main area on each side (main units): a 21:9 screen
 * lets the figure stand nearer the real edge.
 */
type Box = { minX: number; maxX: number; minY: number; maxY: number };
const EXT = extents as unknown as Record<DragonCastKind, Record<string, Box>>;
/** the obsidian amount plate (dragonArt/ticker.webp) */
export const PLATE = { width: 652, height: 146 };

export type BigWinLayout = ReturnType<typeof bigWinLayout>;

export function bigWinLayout(
	main: { width: number; height: number },
	margin: { x: number; y: number },
	kind: DragonCastKind,
	bannerAspect: number,
) {
	const W = main.width, H = main.height;
	const portrait = W < H;
	const e = EXT[kind];
	// the held pose and the raise itself: the scene never cuts the staff / mirror
	const reach = ['win_big', 'win_big_loop', 'win_big_end'].map((n) => e[n]).reduce((a, b) => ({
		minX: Math.min(a.minX, b.minX), maxX: Math.max(a.maxX, b.maxX), minY: Math.min(a.minY, b.minY), maxY: Math.max(a.maxY, b.maxY),
	}));
	const mx = Math.max(0, Math.min(margin.x, W * 0.12));
	const my = Math.max(0, Math.min(margin.y, H * 0.08));

	if (!portrait) {
		const feetY = H + my - H * 0.025;
		const top = -my + H * 0.02;
		let k = (feetY - top) / -reach.minY;
		k = Math.min(k, (W * 0.44) / (reach.maxX - reach.minX));
		const right = W + mx - W * 0.012;
		const figX = right - reach.maxX * k;
		const figLeft = figX + reach.minX * k;
		const left = -mx + W * 0.025;
		const zoneRight = figLeft - W * 0.015;
		const cx = (left + zoneRight) / 2;
		const zoneW = zoneRight - left;
		const bw = Math.min(zoneW * 0.96, H * 1.04);
		const bh = bw * bannerAspect;
		const pw = bw * 0.82;
		const ph = (pw * PLATE.height) / PLATE.width;
		const titleY = H * 0.33;
		const amountY = titleY + bh * 0.5 + H * 0.04 + ph * 0.5;
		return {
			portrait, cx, bw, bh, pw, ph, titleY, amountY,
			wheelY: (titleY + amountY) / 2, wheel: Math.min(zoneW * 1.02, H * 0.9),
			pressX: cx, pressY: amountY + ph * 0.5 + H * 0.1,
			figX, figY: feetY, figScale: k, figTravel: W * 0.3,
		};
	}

	const cx = W / 2;
	const bw = W * 0.92;
	const bh = bw * bannerAspect;
	const pw = bw * 0.82;
	const ph = (pw * PLATE.height) / PLATE.width;
	const titleY = -my * 0.5 + H * 0.15;
	const amountY = titleY + bh * 0.5 + H * 0.025 + ph * 0.5;
	const pressY = amountY + ph * 0.5 + H * 0.05;
	const feetY = H + my - H * 0.012;
	const top = pressY + H * 0.03;
	let k = (feetY - top) / -reach.minY;
	k = Math.min(k, (W * 0.94) / (reach.maxX - reach.minX));
	return {
		portrait, cx, bw, bh, pw, ph, titleY, amountY,
		wheelY: (titleY + amountY) / 2, wheel: W * 0.98,
		pressX: cx, pressY,
		figX: cx - ((reach.minX + reach.maxX) / 2) * k, figY: feetY, figScale: k, figTravel: H * 0.18,
	};
}
