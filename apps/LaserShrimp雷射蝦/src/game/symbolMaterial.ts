import type { Graphics } from 'pixi.js';
import type { SymbolName } from './types';
import { clamp01, ease, lerp } from './motion';

// Local coordinates follow the artwork from its .5 / .64 pivot.
export function drawSymbolMaterial(g: Graphics, name: SymbolName, size: number, phase: number, strength: number) {
	const u = (n: number) => n * size;
	const alpha = strength * Math.sin(Math.PI * clamp01(phase));
	if (alpha < .015) return;
	const streak = (points: number[], color: number, width = .018, opacity = 1) =>
		g.poly(points.map(u), false).stroke({ color, width: u(width), alpha: alpha * opacity, cap: 'round', join: 'round' });
	const light = (x: number, y: number, r: number, color: number, opacity = 1) =>
		g.circle(u(x), u(y), u(r)).fill({ color, alpha: alpha * opacity });

	switch (name) {
		case 'H1': {
			const sweep = ease(phase);
			const x = lerp(.26, -.07, sweep);
			const y = lerp(-.46, .12, sweep);
			streak([x - .12, y + .058, x, y, x + .032, y - .075], 0xacfff4, .045, .23);
			streak([x - .12, y + .058, x, y, x + .032, y - .075], 0xe7fff8, .014);
			light(x, y, .025, 0xffffff);
			break;
		}
		case 'H2': {
			const theta = -Math.PI * .65 + phase * Math.PI * 2;
			const radius = .073 + .123 * ease(phase);
			g.ellipse(u(.165), u(-.133), u(radius * .78), u(radius))
				.stroke({ color: 0x4dffff, width: u(.021), alpha: alpha * .85 });
			streak([.165, -.133, .165 + Math.cos(theta) * .126, -.133 + Math.sin(theta) * .177], 0xb5fff5, .018, .74);
			break;
		}
		case 'H3': {
			light(.027, .19, .054, 0xffe5ab, .50);
			light(.027, .19, .025, 0xfffbdf);
			const sweep = ease(phase);
			for (const tip of [-.25, -.09, .18]) {
				const x = lerp(.027, tip, sweep);
				const y = lerp(.12, -.40, sweep);
				streak([x, y, x + (tip - .027) * .10, y - .072], 0xffffbc, .018, .86);
			}
			break;
		}
		case 'L1':
			for (let i = 0; i < 3; i++) {
				const rise = (phase * .75 + i * .23) % 1;
				const x = lerp(-.128, .12, rise);
				const y = lerp(.088, -.273, rise);
				const r = .019 + (i % 2) * .010;
				g.circle(u(x), u(y), u(r)).stroke({ color: 0xdaff9d, alpha: alpha * .74, width: u(.010) });
				light(x - r * .28, y - r * .28, r * .24, 0xfbffe2);
			}
			break;
		case 'L2':
			for (const [x, y, offset] of [[-.29, -.27, .03], [-.082, -.455, .17], [.30, -.29, .32]]) {
				const ripple = Math.sin(Math.PI * clamp01((phase - offset) / .57));
				light(x, y, .038 + .014 * ripple, 0xff6ec3, .4 * ripple);
				light(x, y, .016, 0xffdbed, ripple);
			}
			break;
		case 'E':
			streak([.07, -.32, -.032, -.16, .058, -.15, -.059, .052], 0xffef9a, .039, .82);
			streak([.263, -.30, .312, -.206, .274, -.135], 0xf0adff, .025, .92);
			break;
		case 'S': {
			const y = lerp(.026, -.335, ease(phase));
			streak([-.11, y + .018, 0, y + .009, .12, y + .024], 0xff983c, .078, .36);
			streak([-.074, y, .074, y], 0xffceaa, .017, .75);
			break;
		}
		case 'W':
			for (const side of [-1, 1]) {
				streak([side * .25, -.36, side * .335, -.28, side * .39, -.175], 0xffe6a8, .018, .76);
				streak([side * .36, -.037, side * .33, .053, side * .24, .123], 0x9affec, .022, .85);
			}
			break;
	}
}
