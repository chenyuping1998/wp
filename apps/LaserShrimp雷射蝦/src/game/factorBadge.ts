import type { Graphics, TextStyleOptions } from 'pixi.js';
import { CELL_W, SYMBOL_SCALE, SYMBOL_SIZE } from './constants';
import { GAME_FONT } from './fonts';

const colors = {
	2: { ink: 0x82f7f2, edge: 0x38dcea, enamel: 0x103440, shine: 0xcefefe, power: .46 },
	4: { ink: 0xffd465, edge: 0xffb928, enamel: 0x3b2b16, shine: 0xffefac, power: .64 },
	8: { ink: 0xff86a5, edge: 0xff426f, enamel: 0x44192d, shine: 0xffc0ce, power: .82 },
	16: { ink: 0xdcb1ff, edge: 0xb674ff, enamel: 0x291847, shine: 0xf3e4ff, power: 1 },
} as const;

// Relative to the Wild sprite's anchor, centred on its upper brass lug.
export const WILD_BADGE_Y = -SYMBOL_SIZE * SYMBOL_SCALE.W * .435;

export const factorBadge = (factor: number) => ({
	x: factor >= 4 ? CELL_W / 2 : CELL_W * .82,
	y: factor >= 4 ? SYMBOL_SIZE * (.5 + SYMBOL_SCALE.W * .14) + WILD_BADGE_Y : SYMBOL_SIZE * .20,
	width: factor >= 10 ? 67 : factor >= 4 ? 55 : 51,
	fontSize: factor >= 4 ? 29 : 28,
	...(colors[factor as keyof typeof colors] ?? colors[16]),
});

export function factorTextStyle(factor: number): TextStyleOptions {
	const { fontSize, ink, edge, power } = factorBadge(factor);
	return {
		fontFamily: GAME_FONT, fontSize, fill: ink,
		stroke: { color: 0x0b1321, width: 3.6 },
		dropShadow: { color: edge, alpha: power * .52, blur: 1 + 4.5 * power, distance: 0 },
	};
}

export function drawFactorPlate(g: Graphics, factor: number, opacity = 1) {
	const { width, edge, enamel, shine, power } = factorBadge(factor);
	if (factor >= 4) {
		const x = width / 2;
		g.poly([-x + 9, -14, x - 9, -14, x, -7, x - 3, 9, x - 10, 15, -x + 10, 15, -x + 3, 9, -x, -7])
			.fill({ color: 0x442711, alpha: opacity }).stroke({ color: 0x27190c, width: 3.5, alpha: opacity });
		g.poly([-x + 10, -12, x - 10, -12, x - 3, -6, x - 7, 8, -x + 7, 8, -x + 3, -6])
			.fill({ color: enamel, alpha: opacity }).stroke({ color: 0xe7a43c, width: 2.4, alpha: opacity });
		g.moveTo(-x + 12, -11).lineTo(x - 12, -11)
			.stroke({ color: shine, width: 1.5, alpha: opacity * .86 });
		g.moveTo(-x + 12, 12).lineTo(x - 12, 12)
			.stroke({ color: edge, width: 1.3 + power, alpha: opacity * (.55 + .36 * power) });
		return;
	}
	g.roundRect(-width / 2, -15, width, 30, 8)
		.fill({ color: enamel, alpha: .94 * opacity })
		.stroke({ color: edge, width: 2, alpha: opacity });
	g.moveTo(-width / 2 + 7, 9).lineTo(width / 2 - 7, 9)
		.stroke({ color: edge, width: 1.4, alpha: .23 * opacity, cap: 'round' });
}
