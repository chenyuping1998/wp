import type { pixelPen } from './heistFx';

type PixelPen = ReturnType<typeof pixelPen>;
type MetalEffect = 'lock' | 'heat' | 'charge' | 'release' | 'empty' | 'bag';
const WHITE = 0xfdfdfd;
const GOLD = 0xfedd23;
const ORANGE = 0xfd7c13;
const ICE = 0x49e7fb;
const STEEL = 0x7582a0;

// The lower section of the cell is reserved for its printed amount.
export function vaultMetal(pen: PixelPen, effect: MetalEffect, progress: number, seed = 0) {
	if (progress >= 1) return;
	const step = Math.floor(progress * 12);
	if (effect === 'bag') {
		for (let i = 0; i < 6; i++) {
			const dx = (i - 2.5) * (3 + step);
			const dy = -step * (1 + i % 3) + Math.round(step * step / 9);
			const size = step < 4 ? 3 : 2;
			pen(dx, dy, size + 1, size, i % 2 ? 0x78dc90 : GOLD);
			if (step < 7) pen(dx, dy, size, 1, WHITE);
		}
		return;
	}
	if (effect === 'empty') {
		// Dust clears inward around the rim and leaves the socket visible.
		for (const side of [-1, 1]) {
			const reach = 25 - step * 2;
			const y = -17 + step * 2;
			pen(side * reach - 3, y, 6, 2, STEEL);
			pen(side * (reach + 4), y - 4, 2, 2, 0xbdc2d9);
		}
		return;
	}
	const hot = effect === 'heat';
	const cyan = effect === 'charge' || effect === 'release';
	const light = cyan ? ICE : GOLD;
	const edge = cyan ? 0x1b7b8c : hot ? 0xa10513 : ORANGE;
	// Clamps on all four corners. Only the top rail carries a traveling shine.
	const claw = effect === 'charge' ? 6 + Math.round(progress * 12) : Math.max(3, 14 - step);
	for (const side of [-1, 1]) {
		const x = side < 0 ? -31 : 30;
		const towards = side < 0 ? 1 : -1;
		const arm = side < 0 ? x : x - claw + 1;
		pen(x, -21, 2, 10, edge);
		pen(arm, -22, claw, 2, light);
		pen(arm, 20, claw, 1, edge);
		pen(x, 16, 2, 5, light);
		if (step < 9) pen(x + towards, -20, 1, 5, WHITE);
		if ((hot || effect === 'release') && step > 1) {
			const dx = side * (14 + step + (seed % 3));
			const dy = -7 - (step % 8) * 2;
			pen(dx - 1, dy, 3, 2, light);
			pen(dx - 4 * side, dy + 3, 2, 1, edge);
		}
	}
	const sweep = Math.round((progress * 2 - 1) * 25);
	pen(sweep - 3, -22, 7, 2, light);
	pen(sweep - 1, -22, 3, 1, WHITE);
	if (hot && step < 7) {
		for (const side of [-1, 1]) {
			const x = side * (6 + step * 3);
			pen(x - 2, -15 + step, 4, 2, ORANGE);
			pen(x - 1, -17 + step, 2, 5, GOLD);
		}
	}
}

export function fracture(pen: PixelPen, progress: number, seed: number) {
	if (progress > 0.52) return;
	const n = Math.min(7, 2 + Math.floor(progress * 18));
	for (const side of [-1, 1]) {
		for (let i = 0; i < n; i++) {
			const zigzag = ((seed + i * 3) % 5) - 2;
			const x = side * (i * 4 + 2) - 2;
			const y = side * i * 2 + zigzag;
			pen(x, y, 5, 2, 0x0f0212);
			pen(x, y + 2, 4, 1, i > 3 ? ORANGE : GOLD);
		}
	}
}
