import type { Graphics } from 'pixi.js';
import type { SymbolName } from './types';
import { clamp01, ease } from './motion';
import { SYMBOL_SIZE } from './constants';

export type Point = { x: number; y: number };
type ShotLight = {
	from: Point;
	to: Point;
	age: number;
	footprint: number;
	color: number;
	wild: boolean;
};
type FlightLight = ShotLight & {
	stage: 'fire';
	material: SymbolName;
	symbol: Point;
	gather: number;
	burst: number;
	seatAge: number;
};
export type LaserFrame = (ShotLight & { stage: 'charge' }) | FlightLight;

const TAU = Math.PI * 2;
const ICE = 0xeaffff;
export const WILD_BEAM_COLOR = 0xffd31c;
export const WILD_BEAM_CORE = 0xffee58;
export const LASER_FLIGHT = 104;
export const LASER_CUT = 342;
export const LASER_END = 482;

export const hitMaterial = {
	H1: { color: 0x81fff0, spring: .78, drag: 1.09, particle: 'shard' },
	H2: { color: 0x66d8ff, spring: .92, drag: .96, particle: 'arc' },
	H3: { color: 0xffd370, spring: 1.2, drag: .74, particle: 'grain' },
	L1: { color: 0xa6ff81, spring: .65, drag: 1.04, particle: 'bubble' },
	L2: { color: 0xff8eb9, spring: 1.04, drag: .83, particle: 'grain' },
	E: { color: 0xd0a6ff, spring: 1.02, drag: 1, particle: 'arc' },
	S: { color: 0xffaa60, spring: 1.13, drag: .72, particle: 'grain' },
	W: { color: 0xffd679, spring: 1, drag: 1.12, particle: 'shard' },
} as const;

export function beamSpan(age: number) {
	return {
		head: clamp01(age / LASER_FLIGHT),
		tail: ease((age - LASER_CUT) / (LASER_END - LASER_CUT)),
		power: (1 - ease((age - LASER_FLIGHT - 20) / 106) * .73)
			* (1 - ease((age - LASER_CUT) / (LASER_END - LASER_CUT))),
	};
}

function stroke(g: Graphics, a: Point, b: Point, color: number, width: number, alpha: number) {
	g.moveTo(a.x, a.y).lineTo(b.x, b.y).stroke({ color, width, alpha, cap: 'round' });
}

function arc(g: Graphics, center: Point, radius: number, start: number, sweep: number, color: number, width: number, alpha: number) {
	g.moveTo(center.x + Math.cos(start) * radius, center.y + Math.sin(start) * radius)
		.arc(center.x, center.y, radius, start, start + sweep)
		.stroke({ color, width, alpha, cap: 'round' });
}

function drawEnergyFeed(g: Graphics, sources: Point[], muzzle: Point, age: number, unit: number) {
	const rays = Math.min(4, sources.length);
	const color = 0x9ed7ff;
	let intake = 0;
	for (const [index, source] of sources.entries()) {
		const stagger = Math.min(index, rays - 1) * .043;
		const wake = ease((age - stagger) / .16) * (1 - ease((age - .53 - stagger) / .29));
		g.ellipse(source.x, source.y, (9 + 18 * wake) * unit, (7 + 13 * wake) * unit)
			.fill({ color, alpha: .35 * wake });
		if (index >= rays) continue;
		const depart = .12 + stagger;
		const arrive = .72 + stagger;
		const clock = clamp01((age - depart) / (arrive - depart));
		intake = Math.max(intake, Math.sin(Math.PI * clamp01((age - arrive + .04) / .19)));
		if (clock <= 0 || clock >= 1) continue;
		const p = ease(clock);
		const control = {
			x: source.x * .5 + muzzle.x * .5,
			y: source.y * .5 + muzzle.y * .5 - (38 + 17 * index) * unit,
		};
		const point = (t: number) => ({
			x: (1 - t) ** 2 * source.x + 2 * (1 - t) * t * control.x + t ** 2 * muzzle.x,
			y: (1 - t) ** 2 * source.y + 2 * (1 - t) * t * control.y + t ** 2 * muzzle.y,
		});
		const head = point(p);
		const tail = point(Math.max(0, p - .24));
		const bend = point(Math.max(0, p - .108));
		const alpha = ease(clock / .21) * (1 - .20 * ease((clock - .87) / .13));
		g.moveTo(tail.x, tail.y).quadraticCurveTo(bend.x, bend.y, head.x, head.y)
			.stroke({ color, width: 10 * unit, alpha: alpha * .32, cap: 'round' });
		stroke(g, bend, head, 0xd5fcff, 2.8 * unit, alpha * .83);
		g.circle(head.x, head.y, 6.6 * unit).fill({ color, alpha: alpha * .49 });
		g.circle(head.x, head.y, 3.1 * unit).fill({ color: 0xf2ffff, alpha });
	}
	return intake;
}

function drawContact(g: Graphics, frame: FlightLight, angle: number, unit: number) {
	const { age, color, to, wild, symbol, gather, burst, seatAge, material } = frame;
	const hitAge = age - LASER_FLIGHT;
	if (hitAge < 0) return;
	const dust = hitMaterial[material];
	const core = wild ? WILD_BEAM_CORE : ICE;
	if (hitAge < 330) {
		const dim = 1 - ease(hitAge / 86);
		const shell = ease(hitAge / 265);
		const radius = (10 + 42 * shell) * unit;
		const center = { x: to.x + Math.cos(angle) * shell * 13 * unit, y: to.y + Math.sin(angle) * shell * 13 * unit };
		g.ellipse(to.x, to.y, 25 * unit, 16 * unit).fill({ color, alpha: dim * .30 });
		g.circle(to.x, to.y, (3 + 8 * dim) * unit).fill({ color: core, alpha: dim * .94 });
		// The water pressure spreads sideways from the point where the beam stops.
		for (const side of [-1, 1]) {
			const start = angle + side * 1.37 - .53;
			arc(g, center, radius, start, 1.06, color, (5.2 - 3 * shell) * unit, (1 - shell) * .92);
			arc(g, center, radius, start + .28, .45, core, 1.7 * unit, (1 - shell) ** 2 * .90);
		}
	}
	if (hitAge < 410) {
		// The harder materials throw straight fragments, energized metal arcs,
		// and the capsule sheds drifting bubbles.
		for (let i = 0; i < (wild ? 13 : 10); i++) {
			const p = clamp01((hitAge - (i % 3) * 13) / (270 + i % 4 * 41));
			if (p <= 0 || p >= 1) continue;
			const side = i % 2 ? -1 : 1;
			const direction = angle + side * (.38 + (i % 6) * .37);
			const r = (11 + (33 + 4 * (i % 4)) * (1 - (1 - p) ** 2) * dust.drag) * unit;
			const x = to.x + Math.cos(direction) * r;
			const y = to.y + Math.sin(direction) * r + (dust.particle === 'bubble' ? -20 * p : -9 * p + 25 * p * p) * unit;
			const fade = ease(p / .12) * (1 - p) ** 1.4;
			const ink = i % 3 === 0 ? core : wild ? color : dust.color;
			const length = (4 + i % 4 * 1.7) * (1 - p * .54) * unit;
			if (dust.particle === 'bubble') {
				g.circle(x, y, length * .48).stroke({ color: ink, alpha: fade, width: Math.max(1, 2 * unit) });
			} else if (dust.particle === 'arc') {
				g.moveTo(x, y).lineTo(x + Math.cos(direction) * length, y + Math.sin(direction) * length)
					.lineTo(x + Math.cos(direction + .55) * length * 1.82, y + Math.sin(direction + .55) * length * 1.82)
					.stroke({ color: ink, alpha: fade, width: 2.8 * unit });
			} else {
				const dx = Math.cos(direction) * length;
				const dy = Math.sin(direction) * length;
				const taper = dust.particle === 'shard' ? .37 : .16;
				g.poly([x + dx, y + dy, x - dy * taper, y + dx * taper, x - dx * .55, y - dy * .55, x + dy * taper, y - dx * taper])
					.fill({ color: ink, alpha: fade });
			}
		}
	}
	if (gather > 0) {
		const pull = ease(gather);
		for (let i = 0; i < 6; i++) {
			const phase = i * TAU / 6 + 1.15 * pull;
			const r = (60 - 43 * pull) * unit;
			const alpha = ease(gather / .26) * (.45 + .46 * pull);
			arc(g, symbol, r, phase, .32 + .43 * pull, i % 2 ? color : core, (3.4 - pull) * unit, alpha);
		}
	}
	if (wild && burst >= 0 && burst < 330) {
		// The new Wild flashes at its moving silhouette. The underslung arcs
		// leave the center clear as the W and the multiplier become readable.
		const bloom = ease(burst / 260);
		const r = (18 + 48 * bloom) * unit;
		for (const side of [-1, 1]) {
			arc(g, symbol, r, Math.PI * (side === 1 ? .13 : .60), .85, color, (4.6 - 2 * bloom) * unit, (1 - bloom) * .88);
		}
		if (burst >= 105) {
			const echo = ease((burst - 105) / 225);
			arc(g, symbol, (30 + 31 * echo) * unit, .34, Math.PI * .76, core, 2.2 * unit, (1 - echo) * .60);
		}
	}
	if (seatAge >= 0 && seatAge < 190) {
		const p = ease(seatAge / 190);
		const floor = to.y + frame.footprint * .41;
		g.ellipse(to.x, floor, (16 + 43 * p) * unit, (5 + 7 * p) * unit)
			.fill({ color: wild ? color : dust.color, alpha: (1 - p) * .28 });
		for (const side of [-1, 1]) {
			const reach = (12 + 29 * p) * unit * side;
			stroke(g, { x: to.x + reach * .7, y: floor }, { x: to.x + reach, y: floor - 1.6 * unit }, core, 2.8 * unit, (1 - p) * .76);
		}
	}
}

export function drawLaser(g: Graphics, frame: LaserFrame, sources: Point[]) {
	const { from, to, age, color, wild, stage, footprint } = frame;
	const dx = to.x - from.x;
	const dy = to.y - from.y;
	const distance = Math.hypot(dx, dy);
	const angle = Math.atan2(dy, dx);
	const unit = Math.max(.54, footprint / SYMBOL_SIZE);
	const core = wild ? WILD_BEAM_CORE : ICE;
	const along = (p: number, across = 0) => ({
		x: from.x + dx * p - Math.sin(angle) * across,
		y: from.y + dy * p + Math.cos(angle) * across,
	});
	if (stage === 'charge') {
		const intake = drawEnergyFeed(g, sources, from, age, unit);
		const p = ease((age - .17) / .83);
		if (!p) return;
		g.circle(from.x, from.y, (9 + 12 * p + 6 * intake) * unit).fill({ color, alpha: p * .37 + intake * .17 });
		g.circle(from.x, from.y, (3 + 6 * p + 3 * intake) * unit).fill({ color: core, alpha: p * .94 });
		for (let i = 0; i < 5; i++) {
			const start = angle + i * TAU / 5 + p * 3.3;
			arc(g, from, (39 - 24 * p) * unit, start, .33 + p * .35, color, (2.3 + p * .8) * unit, p * .91);
		}
		return;
	}

	const { head, tail, power } = beamSpan(age);
	if (head > tail && distance > 0) {
		const start = along(tail);
		const tip = along(head);
		const rail = wild ? 1.28 : 1;
		stroke(g, start, tip, color, 20 * unit * rail, power * .16);
		stroke(g, start, tip, color, 8 * unit * rail, power * .48);
		stroke(g, start, tip, core, (1.9 + 2.3 * power) * unit * rail, power * .86);
		// Refraction travels out behind the bolt and collapses into the hit cell.
		for (let i = 0; i < 6; i++) {
			const p = head - ((age / 235 + i / 6) % 1) * (head - tail);
			const ripple = Math.sin(p * TAU * 3.4 - age * .05) * (3 + 6 * power) * unit * (i % 2 ? -1 : 1);
			const span = Math.min((14 + i % 3 * 8) * unit / distance, (p - tail) * .85);
			stroke(g, along(p - span, ripple * .6), along(p, ripple), i % 3 ? color : core, (i % 3 ? 1.5 : 2.3) * unit, power * .76);
		}
		if (head < 1) {
			const shoulder = Math.max(tail, head - 14 * unit / distance);
			const back = Math.max(tail, head - 68 * unit / distance);
			const a = along(shoulder, 9 * unit * rail), b = along(shoulder, -9 * unit * rail);
			const wake = along(back);
			g.poly([tip.x, tip.y, a.x, a.y, wake.x, wake.y, b.x, b.y]).fill({ color, alpha: .83 });
			stroke(g, along(Math.max(tail, head - 37 * unit / distance)), tip, core, 5.2 * unit * rail, 1);
		}
	}

	if (age < 226) {
		const kick = 1 - ease(age / 109);
		const plume = ease(age / 72);
		// The ribbon follows the moving muzzle; the expelled particles fan out on
		// the firing axis and fall behind the brighter beam head.
		g.circle(from.x, from.y, (8 + 17 * kick) * unit).fill({ color, alpha: kick * .38 });
		g.circle(from.x, from.y, (4 + 7 * kick) * unit).fill({ color: core, alpha: kick * .94 });
		for (const side of [-1, 1]) {
			const radius = (13 + 39 * ease(age / 226)) * unit * (wild ? 1.20 : 1);
			arc(g, from, radius, angle + side * .88 - .34, .68, color, 3.6 * unit, (1 - age / 226) * .89);
		}
		if (distance > 0) for (let i = 0; i < (wild ? 11 : 8); i++) {
			const s = i % 2 ? -1 : 1;
			const side = s * ((9 + (i % 4) * 7) * plume) * unit;
			const reach = Math.min(head, (12 + (32 + (i % 5) * 13) * plume) * unit / distance);
			const trail = Math.min(reach, (9 + i % 3 * 6) * unit / distance);
			stroke(g, along(reach - trail, side * .75), along(reach, side), i % 3 ? color : core, 2.6 * unit, (1 - age / 226) ** 1.4);
		}
	}
	drawContact(g, frame, angle, unit);
}
