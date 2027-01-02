import type { HeroId } from './featureRules';
import { cap, flightPoint, type Point, type pixelPen } from './heistFx';

/**
 * The three ways into a vault (2027-01-02), drawn in whole art px on the board. Each crew member strikes one cell and the
 * rest of the group follows in that person's own way:
 *   hacker      the packet lands, the intrusion runs along the board's wiring (right angles, in the seams), cells glitch
 *   locksmith   the thrown key strikes, glances off and goes from lock to lock; every lock turns and springs apart
 *   demolition  the bundle goes off, its loose sticks fly out and go off one after another
 */
type Pen = ReturnType<typeof pixelPen>;
const INK = 0x0f0212, WHITE = 0xfdfdfd, CYAN = 0x49e7fb, BLUE = 0x01a4f3, PINK = 0xe239f8, PURPLE = 0x9a32b6;
const GOLD = 0xfedd23, AMBER = 0xfdab05, CREAM = 0xfee9a6, RUST = 0x983e1c;
const RED = 0xfc1f1f, RED0 = 0xa10513, FIRE = 0xfd7c13;

const hash = (a: number, b: number) => {
	const n = Math.imul(a * 73 + 17, 2654435761) ^ Math.imul(b * 151 + 7, 1597334677);
	return ((n ^ (n >>> 15)) >>> 0) / 4294967296;
};

/** ms from the strike reaching a cell to its loot coming loose: a lock has to turn first */
export const LOOSE_MS: Record<HeroId, number> = { hacker: 90, locksmith: 210, demolition: 170 };

// ── when each cell is reached ─────────────────────────────────────────────
export type Leg = { from: Point; to: Point; /** ms after the first hit */ leave: number; arrive: number; seed: number };
/** the group's other cells, each with the leg that reaches it, all within half a second of the first hit */
export const planLegs = (hero: HeroId, lead: Point, others: Point[]): Leg[] => {
	const far = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);
	const near = [...others].sort((a, b) => far(lead, a) - far(lead, b));
	if (hero === 'locksmith') {
		// one key for every five locks, each going to the nearest lock left
		const keys = Math.ceil(near.length / 5);
		const at = Array.from({ length: keys }, () => ({ p: lead, t: 0 }));
		const step = Math.min(120, 500 / Math.ceil(near.length / Math.max(1, keys)));
		const left = [...near];
		const legs: Leg[] = [];
		while (left.length) {
			const key = at[legs.length % keys];
			left.sort((a, b) => far(key.p, a) - far(key.p, b));
			const to = left.shift()!;
			legs.push({ from: key.p, to, leave: key.t, arrive: key.t + step, seed: legs.length });
			key.p = to;
			key.t += step;
		}
		return legs;
	}
	if (hero === 'hacker') {
		const step = Math.min(60, 360 / Math.max(1, near.length));
		return near.map((to, i) => ({ from: lead, to, leave: i * step * 0.4, arrive: 110 + i * step, seed: i }));
	}
	return near.map((to, i) => ({ from: lead, to, leave: 30, arrive: Math.min(520, 190 + far(lead, to) * 0.9 + (i % 3) * 30), seed: i }));
};

// ── the throw ─────────────────────────────────────────────────────────────
/** a short burst where the tool leaves the hand, thrown towards `to` */
export function muzzle(box: Pen, hero: HeroId, at: Point, to: Point, u: number) {
	if (u < 0 || u >= 1) return;
	const aim = Math.atan2(to.y - at.y, to.x - at.x);
	const [a, b, c] = hero === 'hacker' ? [WHITE, CYAN, PINK] : hero === 'locksmith' ? [WHITE, CREAM, AMBER] : [CREAM, GOLD, FIRE];
	for (let i = 0; i < 12; i++) {
		const turn = aim + (hash(i, 3) - 0.5) * 1.5;
		const d = 5 + (18 + 20 * hash(i, 5)) * (1 - (1 - u) ** 2);
		const r = u < 0.35 ? 3 : u < 0.7 ? 2 : 1;
		if (hash(i, 9) < u - 0.25) continue;
		box(at.x + Math.cos(turn) * d, at.y + Math.sin(turn) * d, hero === 'hacker' ? r + 2 : r, hero === 'hacker' ? 1 : r, [a, b, c][i % 3]);
	}
	if (u < 0.3) {
		box(at.x - 4, at.y - 4, 9, 9, b);
		box(at.x - 3, at.y - 3, 7, 7, a);
	}
}

/** a bound bundle of three sticks, tumbling in quarter turns, the fuse spitting behind it */
function bundle(box: Pen, x: number, y: number, turn: number, k: 1 | 3) {
	const t = ((Math.floor(turn) % 4) + 4) % 4;
	const long = 7;
	const stick = (o: number, lit: number, dark: number) => {
		if (t === 0) box(x - long, y + o - 1, 2 * long, 3, dark), box(x - long, y + o - 1, 2 * long, 1, lit);
		else if (t === 2) box(x + o - 1, y - long, 3, 2 * long, dark), box(x + o - 1, y - long, 1, 2 * long, lit);
		else for (let i = -6; i < 6; i++) box(x + i - (t === 1 ? 0 : 1), y + (t === 1 ? i : -i) + o - 1, 3, 3, i % 5 === 0 ? lit : dark);
	};
	if (k === 3) {
		if (t === 0) box(x - long - 1, y - 6, 2 * long + 2, 12, INK);
		else if (t === 2) box(x - 6, y - long - 1, 12, 2 * long + 2, INK);
		else for (let i = -7; i < 7; i++) box(x + i - 1, y + (t === 1 ? i : -i) - 6, 4, 12, INK);
		stick(-4, CREAM, RED);
		stick(0, FIRE, RED);
		stick(4, RED, RED0);
		if (t === 0) box(x - 1, y - 5, 3, 10, AMBER);
		else if (t === 2) box(x - 5, y - 1, 10, 3, AMBER);
	} else {
		if (t === 0) box(x - 6, y - 2, 12, 5, INK), box(x - 5, y - 1, 10, 3, RED), box(x - 5, y - 1, 10, 1, CREAM);
		else if (t === 2) box(x - 2, y - 6, 5, 12, INK), box(x - 1, y - 5, 3, 10, RED), box(x - 1, y - 5, 1, 10, CREAM);
		else for (let i = -4; i < 5; i++) box(x + i - 2, y + (t === 1 ? i : -i) - 2, 4, 4, INK), box(x + i - 1, y + (t === 1 ? i : -i) - 1, 2, 2, i % 4 ? RED : CREAM);
	}
}
const sparksBehind = (box: Pen, pos: (k: number) => Point, u: number, n: number, gap: number) => {
	for (let i = n; i >= 1; i--) {
		const v = u - i * gap;
		if (v <= 0) continue;
		const p = pos(v);
		const s = i > n * 0.6 ? 1 : 2;
		const dx = (hash(i, Math.floor(u * 24)) - 0.5) * (2 + i * 0.7);
		box(p.x + dx, p.y + i * 0.25 - 1, s, s, [CREAM, GOLD, FIRE, RED0][Math.min(3, Math.floor((i / n) * 4))]);
	}
};

/** the key itself: `turn` quarter turns round its own middle */
function keyAt(box: Pen, x: number, y: number, turn: number, big: boolean) {
	const t = ((Math.floor(turn) % 4) + 4) % 4;
	const put = (a: number, b: number, w: number, h: number, c: number) =>
		t === 0 ? box(x + a, y + b, w, h, c) : t === 1 ? box(x - b - h, y + a, h, w, c) : t === 2 ? box(x - a - w, y - b - h, w, h, c) : box(x + b, y - a - w, h, w, c);
	const s = big ? 1 : 0;
	put(-9 - s, -4 - s, 9 + s, 9 + 2 * s, INK);
	put(-1, -2, 12 + s, 5, INK);
	put(4, 1, 7 + s, 6, INK);
	put(-8 - s, -3 - s, 7 + s, 7 + 2 * s, GOLD);
	put(-6 - s, -1 - s, 3 + s, 3 + 2 * s, INK);
	put(-1, -1, 11 + s, 3, GOLD);
	put(5, 2, 2, 3, AMBER);
	put(8 + s, 2, 2, 4, AMBER);
	put(-7 - s, -3 - s, 5, 1, WHITE);
	put(0, -1, 9, 1, CREAM);
}

/** the tool on its way from the hand to the first cell */
export function throwTool(box: Pen, hero: HeroId, from: Point, to: Point, u: number) {
	if (u < 0 || u > 1) return;
	if (hero === 'hacker') {
		const pos = (k: number) => flightPoint(from, to, 0, k);
		for (let i = 16; i >= 1; i--) {
			const v = u - i * 0.03;
			if (v < 0) continue;
			const p = pos(v);
			const side = (i % 3) - 1;
			box(p.x - 3, p.y + side * (2 + i * 0.35) - 1, 3 + (i % 4) * 2, i < 7 ? 2 : 1, [WHITE, CYAN, BLUE, PINK, PURPLE][Math.min(4, Math.floor(i / 3.4))]);
		}
		// a chip, its pins chattering
		const { x, y } = pos(u);
		const on = Math.floor(u * 14) % 2;
		for (let k = -1; k <= 1; k++) for (const side of [-1, 1]) {
			box(x + 4 * k - 1, y + side * 9 - 2, 2, 4, (k + on) % 2 ? WHITE : CYAN);
			box(x + side * 9 - 2, y + 4 * k - 1, 4, 2, (k + on) % 2 ? CYAN : WHITE);
		}
		box(x - 8, y - 8, 16, 16, INK);
		box(x - 7, y - 7, 14, 14, PURPLE);
		box(x - 7, y - 7, 14, 1, PINK);
		box(x - 4, y - 4, 8, 8, INK);
		box(x - 3, y - 3, 6, 6, on ? CYAN : WHITE);
		return;
	}
	const arc = hero === 'locksmith' ? 30 : 44;
	const pos = (k: number) => flightPoint(from, to, arc, k);
	const p = pos(u);
	if (hero === 'locksmith') {
		for (let i = 9; i >= 1; i--) {
			const v = u - i * 0.022;
			if (v < 0) continue;
			const q = pos(v);
			box(q.x - 3, q.y - 3, i < 4 ? 6 : 4, i < 4 ? 6 : 3, [CREAM, GOLD, AMBER, RUST][Math.min(3, Math.floor(i / 2.4))], i > 6 ? 0.6 : 1);
		}
		keyAt(box, p.x, p.y, u * 13, true);
	} else {
		sparksBehind(box, pos, u, 20, 0.017);
		bundle(box, p.x, p.y, u * 11, 3);
	}
}

// ── from the first cell to the rest ───────────────────────────────────────
/** the seams between the cells, 64 x 48 art px */
const wiring = (a: Point, b: Point): Point[] => {
	if (Math.abs(a.y - b.y) < 2 || Math.abs(a.x - b.x) < 2) return [a, b];
	const seam = a.y + (b.y > a.y ? 24 : -24);
	return [a, { x: a.x, y: seam }, { x: b.x, y: seam }, b];
};
/** ms since the first hit */
export function link(box: Pen, hero: HeroId, leg: Leg, t: number) {
	const { from, to, leave, arrive, seed } = leg;
	if (t < leave) return;
	const u = (t - leave) / (arrive - leave);
	if (hero === 'hacker') {
		if (t > arrive + 340) return;
		const path = wiring(from, to);
		const long = path.slice(1).reduce((n, p, i) => n + Math.abs(p.x - path[i].x) + Math.abs(p.y - path[i].y), 0);
		const head = cap(u) * long;
		const tail = cap((t - arrive - 120) / 220) * long;
		const draw = (grow: number, color: number, lo: number, hi: number) => {
			let d = 0;
			for (let i = 1; i < path.length; i++) {
				const [p, q] = [path[i - 1], path[i]];
				const n = Math.abs(q.x - p.x) + Math.abs(q.y - p.y);
				const s0 = cap((lo - d) / n), s1 = cap((hi - d) / n);
				if (s1 > s0) {
					const x0 = p.x + (q.x - p.x) * s0, x1 = p.x + (q.x - p.x) * s1, y0 = p.y + (q.y - p.y) * s0, y1 = p.y + (q.y - p.y) * s1;
					box(Math.min(x0, x1) - grow, Math.min(y0, y1) - grow, Math.abs(x1 - x0) + 2 * grow, Math.abs(y1 - y0) + 2 * grow, color);
				}
				d += n;
			}
		};
		draw(3, INK, tail, head);
		draw(2, seed % 3 === 1 ? PINK : BLUE, tail, head);
		draw(1, CYAN, tail, head);
		// what runs along it
		for (let k = 0; k < 3; k++) {
			const at = u < 1 ? head - k * 9 : (((t - arrive) / 130 + k / 3) % 1) * long;
			if (at > tail && at <= head) draw(k === 0 && u < 1 ? 3 : 2, WHITE, Math.max(tail, at - 5), at);
		}
		for (const p of path.slice(1, -1)) if (u > 0.6 && tail < long * 0.5) box(p.x - 3, p.y - 3, 6, 6, INK), box(p.x - 2, p.y - 2, 4, 4, WHITE);
		return;
	}
	if (u >= 1) return;
	const arc = hero === 'locksmith' ? (seed % 2 ? -14 : 16) : 26 + (seed % 3) * 9;
	const pos = (k: number) => flightPoint(from, to, arc, k);
	const p = pos(u);
	if (hero === 'locksmith') {
		for (let i = 7; i >= 1; i--) {
			const v = u - i * 0.07;
			if (v < 0) continue;
			const q = pos(v);
			box(q.x - 2, q.y - 2, 4, 4, [CREAM, GOLD, AMBER, RUST][Math.min(3, Math.floor(i / 2))], i > 5 ? 0.6 : 1);
		}
		keyAt(box, p.x, p.y, seed + u * 4, false);
	} else {
		sparksBehind(box, pos, u, 9, 0.035);
		bundle(box, p.x, p.y, seed + u * 7, 1);
	}
}
/** the key comes home: from the last lock back to the hand */
export function keyHome(box: Pen, from: Point, hand: Point, u: number) {
	if (u < 0 || u >= 1) return;
	const p = flightPoint(from, hand, 36, u * u * (3 - 2 * u));
	keyAt(box, p.x, p.y, u * 10, false);
}

// ── on the cell ───────────────────────────────────────────────────────────
/** `t` ms since this cell was reached */
export function mark(box: Pen, hero: HeroId, at: Point, t: number, seed: number) {
	if (t < 0) return;
	const { x, y } = at;
	if (hero === 'hacker') {
		const u = t / 420;
		if (u >= 1) return;
		const tick = Math.floor(t / 42);
		// the picture tears: bars of it in the wrong colour, a new tear every 42 ms
		for (let i = 0; i < 9; i++) {
			if (hash(i + seed * 11, tick) < u * 1.15) continue;
			const w = 12 + Math.floor(hash(i, tick + 5) * 34);
			const px = x - 28 + Math.floor(hash(i + 3, tick + seed) * (56 - w));
			const py = y - 21 + Math.floor(hash(i + 7, tick + seed * 3) * 38);
			box(px, py, w, 1 + (i % 3), [CYAN, PINK, WHITE, BLUE][(i + tick) % 4], 0.85);
			box(px + (i % 2 ? w + 1 : -4), py, 3, 1, WHITE);
		}
		// and its code runs out of the bottom
		for (let c = 0; c < 6; c++) {
			const drop = u * 74 - hash(c, seed) * 26;
			for (let k = 0; k < 4; k++) {
				const py = y - 20 + drop - k * 5;
				if (py < y - 21 || py > y + 20 + 8 * u) continue;
				box(x - 25 + c * 10, py, k % 2 ? 2 : 3, 3, k === 0 ? WHITE : k < 3 ? CYAN : BLUE);
			}
		}
		return;
	}
	if (hero === 'demolition') return;
	// locksmith: a lock plate on the card, the key goes in, turns, and the two halves spring apart
	// shut and turning until LOOSE_MS, then the halves are thrown clear of the loot coming out
	const u = t < LOOSE_MS.locksmith ? (t / LOOSE_MS.locksmith) * 0.5 : 0.5 + (t - LOOSE_MS.locksmith) / 440;
	if (u >= 1) return;
	const open = cap((u - 0.5) / 0.5);
	const up = Math.round(open * 26);
	for (const side of [-1, 1]) {
		if (open > 0.85) continue;
		const py = y - 2 + side * 5 + (side > 0 ? 0 : -4) - up + Math.round(open * open * 44);
		const px = x + side * Math.round(open * 34);
		box(px - 11, py - 5, 22, 10, INK);
		box(px - 10, py - 4, 20, 8, side < 0 ? GOLD : AMBER);
		box(px - 10, py - 4, 20, 1, side < 0 ? WHITE : CREAM);
		box(px - 2, py + (side < 0 ? 0 : -4), 4, 4, INK);
	}
	if (u < 0.5) {
		const turned = u > 0.24;
		box(x - 4, y - 6, 8, 8, INK);
		box(x - (turned ? 5 : 2), y - 2 - (turned ? 2 : 5), turned ? 10 : 4, turned ? 4 : 10, CREAM);
		box(x - (turned ? 5 : 1), y - 2 - (turned ? 1 : 5), turned ? 10 : 2, turned ? 1 : 10, WHITE);
	} else
		for (let i = 0; i < 8; i++) {
			const a = i * 0.785 + seed;
			const d = 6 + open * (16 + 12 * hash(i, seed));
			if (open < 0.9) box(x + Math.cos(a) * d, y - 2 + Math.sin(a) * d * 0.8 + open * open * 14, open < 0.5 ? 2 : 1, open < 0.5 ? 2 : 1, i % 2 ? GOLD : CREAM);
		}
}
