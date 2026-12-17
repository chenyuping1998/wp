import type { Graphics } from 'pixi.js';
import type { AmmoKind } from './typesBookEvent';
import type { Point } from './laserFx';
import { clamp01, ease, lerp } from './motion';

export const AMMO = {
	standard: { title: 'STANDARD', color: 0x6cffdc },
	echo: { title: 'ECHO', color: 0xffc75b },
	pierce: { title: 'PIERCE', color: 0x74deff },
	split: { title: 'SPLIT', color: 0xff85c8 },
	arc: { title: 'ARC', color: 0xb99bff },
	sonar: { title: 'SONAR', color: 0x8effab },
	magnet: { title: 'MAGNET', color: 0x71d3ff },
	overload: { title: 'OVERLOAD', color: 0xff8464 },
};

export function ammoTrace(g: Graphics, kind: AmmoKind, from: Point, to: Point, size: number, head: number, alpha: number) {
	const { color } = AMMO[kind];
	const dx = to.x - from.x, dy = to.y - from.y;
	const reach = Math.hypot(dx, dy) || 1;
	const nx = -dy / reach, ny = dx / reach;
	const start = Math.max(0, head - .36);
	const at = (p: number, offset: number) => ({
		x: lerp(from.x, to.x, p) + nx * offset * size, y: lerp(from.y, to.y, p) + ny * offset * size,
	});
	const tracks = kind === 'pierce' ? [-.05, .05] : kind === 'split' ? [-.10, .10] : [0];
	for (const offset of tracks) {
		const a = at(start, offset);
		g.moveTo(a.x, a.y);
		for (let i = 1; i <= 8; i++) {
			const p = lerp(start, head, i / 8);
			const bend = kind === 'arc' ? (i % 2 ? -.10 : .07) : kind === 'echo' ? Math.sin(p * 28) * .073
				: kind === 'sonar' ? Math.sin(p * 16) * .08 : kind === 'magnet' ? .12 * Math.sin(p * Math.PI) : 0;
			const end = at(p, offset + bend * Math.sin(i * Math.PI / 8));
			g.lineTo(end.x, end.y);
		}
		g.stroke({ color, width: Math.max(1.3, size * (kind === 'overload' ? .068 : .033)), alpha, cap: 'round' });
	}
}

export function ammoImpact(g: Graphics, kind: AmmoKind, at: Point, size: number, age: number) {
	const p = clamp01(age);
	const opacity = (1 - p) * .85;
	const { color } = AMMO[kind];
	const radius = size * (.14 + .38 * ease(p));
	const width = Math.max(1.5, .034 * size);
	if (kind === 'echo' || kind === 'sonar' || kind === 'standard') {
		const count = kind === 'sonar' ? 3 : kind === 'echo' ? 2 : 1;
		for (let i = 0; i < count; i++) {
			const ring = radius * (1 - i * .22);
			g.ellipse(at.x, at.y, ring, ring * (kind === 'sonar' ? .70 : 1))
				.stroke({ color, width, alpha: opacity * (1 - .18 * i) });
		}
		return;
	}
	const sides = kind === 'split' ? 3 : kind === 'magnet' ? 4 : kind === 'overload' ? 8 : 6;
	const points = Array.from({ length: sides }, (_, i) => {
		const a = i * 2 * Math.PI / sides + (kind === 'magnet' ? Math.PI / 4 : p * .28);
		const r = kind === 'arc' && i % 2 ? .70 * radius : radius;
		return [at.x + Math.cos(a) * r * (kind === 'pierce' ? 1.30 : 1), at.y + Math.sin(a) * r];
	}).flat();
	g.poly(points).stroke({ color, width, alpha: opacity });
	if (kind === 'overload' || kind === 'magnet') g.circle(at.x, at.y, radius * .54).stroke({ color, width, alpha: opacity * .63 });
}

export function echoReturn(g: Graphics, at: Point, size: number, progress: number) {
	const travel = progress;
	const angle = -Math.PI * (1.13 + travel * 1.56);
	const opacity = ease(progress / .19);
	for (const side of [-1, 1]) {
		const path = (t: number) => {
			const radius = size * (.53 * (1 - t) + .024);
			const turn = angle + (side === 1 ? Math.PI : 0) + (travel - t) * 4;
			return { x: at.x + Math.cos(turn) * radius, y: at.y + Math.sin(turn) * radius * .77 };
		};
		const tail = path(Math.max(0, travel - .31));
		const bend = path(Math.max(0, travel - .18));
		const head = path(travel);
		g.moveTo(tail.x, tail.y).quadraticCurveTo(bend.x, bend.y, head.x, head.y)
			.stroke({ color: AMMO.echo.color, width: size * .072, alpha: opacity * .45, cap: 'round' });
		g.moveTo(bend.x, bend.y).lineTo(head.x, head.y)
			.stroke({ color: 0xffefa9, width: size * .026, alpha: opacity * .97, cap: 'round' });
	}
}
