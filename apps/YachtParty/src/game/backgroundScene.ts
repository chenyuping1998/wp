/**
 * The backdrops' moving things (house-rules C2), placed on the painted plates themselves
 * (Tunnel Teller 2026-12-04, Stone: 「瘋狂優化…達到專業遊戲大廠的水準」).
 *
 * Before: three ≤45 px sticker icons (lantern, wheel, cart) parked top-left and twelve code
 * dots; the reviewers' "background too static" (Static Shift, Sumo Monkey) was the risk.
 * Now each plate has its own things, drawn in the plates' own woodcut line
 * (art/2026-12-04-polish), standing where the plate has room for them:
 *   base   a lantern hung from the front beam with its painted light, a cart that rolls out
 *          of the tunnel on the painted rails and back, grit trickling from the beam,
 *          glints running the gold vein; the logo hangs from the beam over the board
 *   bonus  a bank lamp swinging from the beam, the vault door's handwheel, a clock in the
 *          plate's empty ring (right), glints running the vault's gold arch
 *   portrait (own plates, own spots) the same families where they fit.
 *
 * Every thing is given in PLATE px (1920 x 1080 landscape, 1080 x 1920 portrait); the plate is
 * drawn `cover` (Background.svelte), so screen = cover.x + plate * s. Anything whose screen box
 * would touch the board housing, the cast's whole performing strip or the bet bar is not drawn
 * at that size (house-rules C2: nothing moves behind the board or the cast); anything less
 * than 60 % on screen is not drawn either.
 */

export type Pt = { x: number; y: number };
export type Box = { x0: number; y0: number; x1: number; y1: number };

/** pendulum: sprite hung by its top centre from `pivot`, `len` plate px long (chain + body) */
export type Hang = { kind: 'hang'; key: string; pivot: Pt; len: number; aspect: number; swing: number; period: number; phase: number; halo?: { key: string; at: number; size: number } };
/** the vault door's handwheel on its hub, squashed to the door's foreshortening */
export type Wheel = { kind: 'wheel'; key: string; at: Pt; size: number; squash: number; tilt: number };
/** clock: face + two hands in a ring of the plate */
export type Clock = { kind: 'clock'; at: Pt; size: number };
/** glints running a painted gold line */
export type Glints = { kind: 'glints'; path: Pt[]; size: number; every: number; phase: number };
/** grit trickling from a beam */
export type Grit = { kind: 'grit'; from: Pt; len: number; width: number; every: number; phase: number };
/** a cart rolling out of the tunnel on the painted rails, stopping, rolling back */
export type Cart = { kind: 'cart'; key: string; path: { x: number; y: number; w: number }[]; aspect: number; every: number; phase: number };
export type Thing = Hang | Wheel | Clock | Glints | Grit | Cart;

/** sprite aspects (h / w) of the cut parts (art/2026-12-04-polish/tools/extract.py) */
export const ASPECT = {
	ttBgLantern: 2.599,
	ttBgBankLamp: 1.804,
	ttBgCart: 1.149,
};

const BASE: Thing[] = [
	// the front beam's underside is at y ≈ 106 from x 0 to 1450
	{ kind: 'hang', key: 'ttBgLantern', pivot: { x: 262, y: 104 }, len: 330, aspect: ASPECT.ttBgLantern, swing: 0.055, period: 3.4, phase: 0, halo: { key: 'ttBgHalo', at: 0.79, size: 250 } },
	{ kind: 'cart', key: 'ttBgCart', aspect: ASPECT.ttBgCart, every: 23, phase: 6,
		// the rails' centre line from the tunnel's far end (rails.jpg, 12-04) and the cart's width there
		path: [{ x: 112, y: 652, w: 38 }, { x: 150, y: 682, w: 70 }, { x: 196, y: 722, w: 112 }, { x: 236, y: 770, w: 158 }, { x: 250, y: 806, w: 188 }] },
	{ kind: 'grit', from: { x: 540, y: 108 }, len: 180, width: 44, every: 9.5, phase: 1.5 },
	{ kind: 'grit', from: { x: 1262, y: 108 }, len: 170, width: 42, every: 11, phase: 6.5 },
	// the left gold vein (plate pixels, extracted 12-04)
	{ kind: 'glints', path: [{ x: 627, y: 96 }, { x: 583, y: 135 }, { x: 554, y: 172 }, { x: 513, y: 186 }, { x: 470, y: 209 }, { x: 456, y: 253 }, { x: 430, y: 292 }, { x: 418, y: 348 }, { x: 389, y: 407 }], size: 54, every: 5.2, phase: 0.8 },
];
const BONUS: Thing[] = [
	{ kind: 'hang', key: 'ttBgBankLamp', pivot: { x: 236, y: 98 }, len: 290, aspect: ASPECT.ttBgBankLamp, swing: 0.04, period: 4.1, phase: 1.1, halo: { key: 'ttBgHalo', at: 0.86, size: 230 } },
	{ kind: 'wheel', key: 'ttBgVaultWheel', at: { x: 434, y: 596 }, size: 150, squash: 0.52, tilt: -0.05 },
	{ kind: 'clock', at: { x: 1757, y: 281 }, size: 152 },
	// a second, smaller lamp nearer the board: it only fits where the board stands narrower (4:3) and the first lamp is off the edge
	{ kind: 'hang', key: 'ttBgBankLamp', pivot: { x: 520, y: 100 }, len: 200, aspect: ASPECT.ttBgBankLamp, swing: 0.045, period: 3.6, phase: 2.6, halo: { key: 'ttBgHalo', at: 0.86, size: 150 } },
	// the door's riveted rim (ttBgBonus, 12-04)
	{ kind: 'glints', path: [{ x: 529, y: 343 }, { x: 579, y: 457 }, { x: 596, y: 590 }, { x: 581, y: 729 }, { x: 546, y: 843 }], size: 46, every: 6.1, phase: 4.4 },
	// the vault opening's gold arch
	{ kind: 'glints', path: [{ x: 180, y: 336 }, { x: 202, y: 353 }, { x: 260, y: 378 }, { x: 303, y: 411 }, { x: 328, y: 533 }, { x: 328, y: 595 }, { x: 328, y: 666 }, { x: 319, y: 743 }], size: 50, every: 4.6, phase: 2.1 },
];
const BASE_PORTRAIT: Thing[] = [
	// the beam's underside at y ≈ 506; the miner's point reaches to about plate x 300 under it, so the lamp and the
	// grit keep to the left post (keep-out boxes, 390 x 844, 12-04)
	{ kind: 'hang', key: 'ttBgLantern', pivot: { x: 225, y: 504 }, len: 290, aspect: ASPECT.ttBgLantern, swing: 0.05, period: 3.4, phase: 0, halo: { key: 'ttBgHalo', at: 0.79, size: 130 } },
	{ kind: 'glints', path: [{ x: 497, y: 520 }, { x: 452, y: 561 }, { x: 422, y: 610 }, { x: 368, y: 633 }, { x: 322, y: 646 }, { x: 269, y: 678 }, { x: 249, y: 734 }, { x: 207, y: 779 }, { x: 140, y: 864 }], size: 52, every: 5.2, phase: 0.8 },
	{ kind: 'grit', from: { x: 122, y: 508 }, len: 200, width: 47, every: 9.5, phase: 3 },
];
const BONUS_PORTRAIT: Thing[] = [
	// the teller's collecting reach and the board leave only a ~50 px column at the left (390 x 844, 12-04)
	{ kind: 'hang', key: 'ttBgBankLamp', pivot: { x: 150, y: 498 }, len: 170, aspect: ASPECT.ttBgBankLamp, swing: 0.04, period: 4.1, phase: 1.1, halo: { key: 'ttBgHalo', at: 0.86, size: 90 } },
	{ kind: 'clock', at: { x: 930, y: 718 }, size: 178 },
	{ kind: 'glints', path: [{ x: 95, y: 931 }, { x: 117, y: 951 }, { x: 163, y: 973 }, { x: 202, y: 1014 }, { x: 200, y: 1043 }], size: 46, every: 4.6, phase: 2.1 },
];

export const sceneryFor = (bonus: boolean, portrait: boolean) => (portrait ? (bonus ? BONUS_PORTRAIT : BASE_PORTRAIT) : bonus ? BONUS : BASE);

/** the screen box a thing can reach (plate px; widened by its swing / travel) */
export const reachBox = (t: Thing): Box => {
	switch (t.kind) {
		case 'hang': {
			const w = t.len / t.aspect;
			const sway = Math.sin(t.swing) * t.len + w / 2;
			const halo = t.halo ? t.halo.size / 2 : 0;
			return { x0: t.pivot.x - Math.max(sway, halo), y0: t.pivot.y, x1: t.pivot.x + Math.max(sway, halo), y1: t.pivot.y + Math.max(t.len, t.len * (t.halo?.at ?? 0) + halo) };
		}
		case 'wheel': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'clock': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'glints': {
			const xs = t.path.map((p) => p.x), ys = t.path.map((p) => p.y);
			return { x0: Math.min(...xs) - t.size, y0: Math.min(...ys) - t.size, x1: Math.max(...xs) + t.size, y1: Math.max(...ys) + t.size };
		}
		case 'grit': return { x0: t.from.x - t.width, y0: t.from.y, x1: t.from.x + t.width, y1: t.from.y + t.len * 1.05 };
		case 'cart': {
			const xs = t.path.map((p) => [p.x - p.w / 2, p.x + p.w / 2]).flat();
			const ys = t.path.map((p) => [p.y - p.w * t.aspect, p.y]).flat();
			return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
		}
	}
};

export const overlaps = (a: Box, b: Box) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
export const onScreenShare = (a: Box, w: number, h: number) => {
	const area = Math.max(1, (a.x1 - a.x0) * (a.y1 - a.y0));
	const ix = Math.max(0, Math.min(a.x1, w) - Math.max(a.x0, 0));
	const iy = Math.max(0, Math.min(a.y1, h) - Math.max(a.y0, 0));
	return (ix * iy) / area;
};

/** a point along a polyline at 0..1 of its length */
export const along = (path: Pt[], u: number): Pt => {
	const seg = path.slice(1).map((p, i) => Math.hypot(p.x - path[i].x, p.y - path[i].y));
	const total = seg.reduce((a, b) => a + b, 0);
	let d = Math.min(1, Math.max(0, u)) * total;
	for (let i = 0; i < seg.length; i++) {
		if (d <= seg[i] || i === seg.length - 1) {
			const k = seg[i] ? Math.min(1, d / seg[i]) : 0;
			return { x: path[i].x + (path[i + 1].x - path[i].x) * k, y: path[i].y + (path[i + 1].y - path[i].y) * k };
		}
		d -= seg[i];
	}
	return path[path.length - 1];
};

/** the cart's place on its path at time t (s): out of the tunnel (2.4 s), stands (3.0 s), back in (2.6 s), gone */
export const cartAt = (c: Cart, t: number) => {
	const local = (((t + c.phase) % c.every) + c.every) % c.every;
	const OUT = 2.4, STAND = 3.0, BACK = 2.6;
	let u: number;
	if (local < OUT) u = 1 - (1 - local / OUT) ** 2; // rolls out, slowing to a stop
	else if (local < OUT + STAND) u = 1;
	else if (local < OUT + STAND + BACK) u = 1 - ((local - OUT - STAND) / BACK) ** 2; // pushed back, gathering speed
	else return null;
	const n = c.path.length - 1;
	const f = u * n, i = Math.min(n - 1, Math.floor(f)), k = f - i;
	const a = c.path[i], b = c.path[i + 1];
	const standing = local >= OUT && local < OUT + STAND;
	return {
		x: a.x + (b.x - a.x) * k,
		y: a.y + (b.y - a.y) * k,
		w: a.w + (b.w - a.w) * k,
		// a little rock as it stops and sets off; it rumbles while rolling
		rock: standing ? Math.sin((local - OUT) * 9) * 0.02 * Math.max(0, 1 - (local - OUT) * 1.4) : Math.sin(t * 31) * 0.006,
		// the far end of the tunnel is dark: fade in / out there
		alpha: Math.min(1, u * 5),
		stopAt: local - OUT,
	};
};
