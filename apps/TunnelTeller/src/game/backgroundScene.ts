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
/** a small creature on a route (12-13: bat out of the tunnel, rat into it, moth round the vault lamp): two painted
 *  frames alternating `rate` times a second (wing beat / stride), `w` plate px wide at each route point (perspective),
 *  out for `dur` s of every `every` s (dur === every: always out, the route a closed loop). `turn`: the art is drawn
 *  head-up seen from above and turns to its heading; otherwise it is drawn facing right and mirrors when heading left. */
export type Flit = { kind: 'flit'; keys: [string, string]; path: { x: number; y: number; w: number }[]; aspect: number; every: number; dur: number; phase: number; rate: number; bob: number; turn?: boolean };
/** 12-24 (sixth review: "The background is too static"): large things that never stop. */
/** an aerial ropeway across the whole screen: loads `gap` plate px apart hang from a running cable at `y` and travel at
 *  `speed` plate px a second (negative: to the left). It passes behind the hanging sign, never behind the board or a figure. */
export type Ropeway = { kind: 'ropeway'; y: number; keys: string[]; w: number; aspect: number; gap: number; speed: number; cable: string; thick: number };
/** a wheel or gear turning steadily (`rate` rad/s) about its middle; `bracket`: the timber that holds it, bearing on the middle */
export type Spin = { kind: 'spin'; key: string; at: Pt; size: number; rate: number; turn?: number; bracket?: { key: string; w: number; aspect: number; bearing: number } };
/** steam rolling along a route: `n` puffs under way, each `life` s from end to end; it grows, rolls and thins to nothing */
export type Smoke = { kind: 'smoke'; keys: string[]; path: { x: number; y: number; w: number }[]; n: number; life: number; phase: number };
/** `or`: the same thing placed or sized for a screen where the first does not clear the board and the cast (16:9: the
 *  board stands nearer the top and the left than at 16:10); the first that fits is drawn */
export type Thing = (Hang | Wheel | Clock | Glints | Grit | Cart | Flit | Ropeway | Spin | Smoke) & { or?: Thing[] };

/** sprite aspects (h / w) of the cut parts (art/2026-12-04-polish/tools/extract.py) */
export const ASPECT = {
	ttBgLantern: 2.599,
	ttBgBankLamp: 1.804,
	ttBgCart: 1.149,
	ttBgBat: 0.692,
	ttBgRat: 0.392,
	ttBgMoth: 0.663,
	ttBgBucket: 1.717,
	ttBgTray: 1.597,
	ttBgBracket: 0.814,
	ttBgGoldCart: 1.097,
	ttBgSmoke1: 0.42, ttBgSmoke2: 0.477, ttBgSmoke3: 0.407, ttBgSmoke4: 0.44, ttBgSmoke5: 0.61, ttBgSmoke6: 0.607,
};

const SMOKE = ['ttBgSmoke1', 'ttBgSmoke3', 'ttBgSmoke2', 'ttBgSmoke6', 'ttBgSmoke4', 'ttBgSmoke5'];
/** the ropeway's loads run at 74 plate px a second; the wheel under the cable turns with it */
const RUN = 74;
const BASE: Thing[] = [
	{ kind: 'spin', key: 'ttBgSheave', at: { x: 1600, y: 146 }, size: 216, rate: -RUN / 108, bracket: { key: 'ttBgBracket', w: 250, aspect: ASPECT.ttBgBracket, bearing: 0.875 },
		or: [{ kind: 'spin', key: 'ttBgSheave', at: { x: 1590, y: 116 }, size: 154, rate: -RUN / 77, bracket: { key: 'ttBgBracket', w: 178, aspect: ASPECT.ttBgBracket, bearing: 0.875 } }] },
	{ kind: 'ropeway', y: 38, keys: ['ttBgBucket1', 'ttBgBucket2', 'ttBgBucket3'], w: 116, aspect: ASPECT.ttBgBucket, gap: 262, speed: -RUN, cable: 'ttBgCable', thick: 9 },
	// steam out of the tunnel's mouth, up along the wall
	{ kind: 'smoke', keys: SMOKE, n: 5, life: 6.5, phase: 0, path: [{ x: 128, y: 650, w: 30 }, { x: 170, y: 575, w: 110 }, { x: 236, y: 520, w: 170 }, { x: 318, y: 478, w: 200 }, { x: 372, y: 420, w: 180 }],
		or: [{ kind: 'smoke', keys: SMOKE, n: 5, life: 6.5, phase: 0, path: [{ x: 128, y: 650, w: 30 }, { x: 165, y: 575, w: 100 }, { x: 215, y: 520, w: 150 }, { x: 266, y: 470, w: 172 }, { x: 300, y: 420, w: 150 }] }] },
	// the front beam's underside is at y ≈ 106 from x 0 to 1450
	{ kind: 'hang', key: 'ttBgLantern', pivot: { x: 262, y: 104 }, len: 330, aspect: ASPECT.ttBgLantern, swing: 0.055, period: 3.4, phase: 0, halo: { key: 'ttBgHalo', at: 0.79, size: 250 } },
	{ kind: 'cart', key: 'ttBgCart', aspect: ASPECT.ttBgCart, every: 11.5, phase: 6,
		// the rails' centre line from the tunnel's far end (rails.jpg, 12-04) and the cart's width there
		path: [{ x: 112, y: 652, w: 38 }, { x: 150, y: 682, w: 70 }, { x: 196, y: 722, w: 112 }, { x: 236, y: 770, w: 158 }, { x: 250, y: 806, w: 188 }] },
	{ kind: 'grit', from: { x: 540, y: 108 }, len: 180, width: 44, every: 9.5, phase: 1.5 },
	{ kind: 'grit', from: { x: 1262, y: 108 }, len: 170, width: 42, every: 11, phase: 6.5 },
	// the left gold vein (plate pixels, extracted 12-04)
	// 12-13 more life where the plate has room: a bat flaps out of the tunnel's mouth and up past the lantern into the
	// headframe (it starts small at the tunnel's far end; kept right of x 105 so 16:10 and 4:3, which crop the plate's left
	// 96 / 240 px, still show it), a rat runs from the winch's foot along the rails into the tunnel
	{ kind: 'flit', keys: ['ttBgBat1', 'ttBgBat2'], aspect: ASPECT.ttBgBat, every: 17, dur: 2.8, phase: 9, rate: 8, bob: 6,
		path: [{ x: 118, y: 640, w: 16 }, { x: 196, y: 560, w: 44 }, { x: 300, y: 470, w: 80 }, { x: 380, y: 330, w: 108 }, { x: 408, y: 170, w: 124 }] },
	{ kind: 'flit', keys: ['ttBgRat1', 'ttBgRat2'], aspect: ASPECT.ttBgRat, every: 29, dur: 2.8, phase: 21, rate: 11, bob: 2,
		path: [{ x: 392, y: 806, w: 96 }, { x: 300, y: 780, w: 78 }, { x: 214, y: 726, w: 50 }, { x: 150, y: 678, w: 28 }, { x: 122, y: 656, w: 14 }] },
	{ kind: 'glints', path: [{ x: 627, y: 96 }, { x: 583, y: 135 }, { x: 554, y: 172 }, { x: 513, y: 186 }, { x: 470, y: 209 }, { x: 456, y: 253 }, { x: 430, y: 292 }, { x: 418, y: 348 }, { x: 389, y: 407 }], size: 54, every: 5.2, phase: 0.8 },
];
const BONUS: Thing[] = [
	// the vault's works over its door, and over the counter: two gears in mesh each (teeth 20 : 13)
	{ kind: 'spin', key: 'ttBgGearBig', at: { x: 442, y: 178 }, size: 232, rate: 0.42 },
	{ kind: 'spin', key: 'ttBgGearSmall', at: { x: 268, y: 116 }, size: 158, rate: (-0.42 * 20) / 13, turn: 0.1 },
	{ kind: 'spin', key: 'ttBgGearBig', at: { x: 1456, y: 112 }, size: 190, rate: -0.42, or: [{ kind: 'spin', key: 'ttBgGearBig', at: { x: 1440, y: 102 }, size: 168, rate: -0.42 }] },
	{ kind: 'spin', key: 'ttBgGearSmall', at: { x: 1596, y: 158 }, size: 129, rate: (0.42 * 20) / 13, turn: 0.05, or: [{ kind: 'spin', key: 'ttBgGearSmall', at: { x: 1572, y: 126 }, size: 114, rate: (0.42 * 20) / 13, turn: 0.05 }] },
	// where the board leaves the beam free (4:3) the vault's own ropeway runs instead
	{ kind: 'ropeway', y: 14, keys: ['ttBgTray1', 'ttBgTray2', 'ttBgTray3'], w: 84, aspect: ASPECT.ttBgTray, gap: 214, speed: -RUN, cable: 'ttBgCable', thick: 8 },
	// gold out of the vault, on the rails painted in its mouth
	{ kind: 'cart', key: 'ttBgGoldCart', aspect: ASPECT.ttBgGoldCart, every: 12, phase: 5, path: [{ x: 84, y: 682, w: 26 }, { x: 102, y: 706, w: 42 }, { x: 121, y: 733, w: 60 }, { x: 151, y: 779, w: 98 }, { x: 163, y: 797, w: 112 }] },
	{ kind: 'smoke', keys: SMOKE, n: 4, life: 6, phase: 1, path: [{ x: 128, y: 640, w: 24 }, { x: 150, y: 580, w: 80 }, { x: 196, y: 520, w: 120 }, { x: 226, y: 470, w: 110 }] },
	{ kind: 'hang', key: 'ttBgBankLamp', pivot: { x: 236, y: 98 }, len: 290, aspect: ASPECT.ttBgBankLamp, swing: 0.04, period: 4.1, phase: 1.1, halo: { key: 'ttBgHalo', at: 0.86, size: 230 } },
	// 12-13: a moth circling the lamp's light
	{ kind: 'flit', keys: ['ttBgMoth1', 'ttBgMoth2'], aspect: ASPECT.ttBgMoth, every: 6.5, dur: 6.5, phase: 0, rate: 14, bob: 5, turn: true,
		path: [{ x: 328, y: 338, w: 58 }, { x: 316, y: 364, w: 58 }, { x: 282, y: 383, w: 58 }, { x: 236, y: 390, w: 58 }, { x: 190, y: 383, w: 58 }, { x: 156, y: 364, w: 58 }, { x: 144, y: 338, w: 58 }, { x: 156, y: 312, w: 58 }, { x: 190, y: 293, w: 58 }, { x: 236, y: 286, w: 58 }, { x: 282, y: 293, w: 58 }, { x: 316, y: 312, w: 58 }, { x: 328, y: 338, w: 58 }] },
	{ kind: 'wheel', key: 'ttBgVaultWheel', at: { x: 434, y: 596 }, size: 150, squash: 0.52, tilt: -0.05 },
	{ kind: 'clock', at: { x: 1757, y: 281 }, size: 152 },
	// the door's riveted rim (ttBgBonus, 12-04)
	{ kind: 'glints', path: [{ x: 529, y: 343 }, { x: 579, y: 457 }, { x: 596, y: 590 }, { x: 581, y: 729 }, { x: 546, y: 843 }], size: 46, every: 6.1, phase: 4.4 },
	// the vault opening's gold arch
	{ kind: 'glints', path: [{ x: 180, y: 336 }, { x: 202, y: 353 }, { x: 260, y: 378 }, { x: 303, y: 411 }, { x: 328, y: 533 }, { x: 328, y: 595 }, { x: 328, y: 666 }, { x: 319, y: 743 }], size: 50, every: 4.6, phase: 2.1 },
];
const BASE_PORTRAIT: Thing[] = [
	{ kind: 'ropeway', y: 14, keys: ['ttBgBucket1', 'ttBgBucket2', 'ttBgBucket3'], w: 88, aspect: ASPECT.ttBgBucket, gap: 196, speed: -56, cable: 'ttBgCable', thick: 9 },
	{ kind: 'spin', key: 'ttBgSheave', at: { x: 196, y: 330 }, size: 176, rate: -0.65, bracket: { key: 'ttBgBracket', w: 190, aspect: ASPECT.ttBgBracket, bearing: 0.875 } },
	// dust rolling along the ground under the board
	{ kind: 'smoke', keys: SMOKE, n: 5, life: 9, phase: 0, path: [{ x: 1120, y: 1448, w: 60 }, { x: 860, y: 1450, w: 170 }, { x: 520, y: 1446, w: 180 }, { x: 240, y: 1450, w: 150 }, { x: 60, y: 1446, w: 60 }] },
	// the beam's underside at y ≈ 506; the miner's point reaches to about plate x 300 under it, so the lamp and the
	// grit keep to the left post (keep-out boxes, 390 x 844, 12-04)
	{ kind: 'hang', key: 'ttBgLantern', pivot: { x: 225, y: 504 }, len: 290, aspect: ASPECT.ttBgLantern, swing: 0.05, period: 3.4, phase: 0, halo: { key: 'ttBgHalo', at: 0.79, size: 130 } },
	{ kind: 'glints', path: [{ x: 497, y: 520 }, { x: 452, y: 561 }, { x: 422, y: 610 }, { x: 368, y: 633 }, { x: 322, y: 646 }, { x: 269, y: 678 }, { x: 249, y: 734 }, { x: 207, y: 779 }, { x: 140, y: 864 }], size: 52, every: 5.2, phase: 0.8 },
	{ kind: 'grit', from: { x: 122, y: 508 }, len: 200, width: 47, every: 9.5, phase: 3 },
];
const BONUS_PORTRAIT: Thing[] = [
	{ kind: 'spin', key: 'ttBgGearBig', at: { x: 154, y: 340 }, size: 104, rate: 0.5 },
	{ kind: 'spin', key: 'ttBgGearSmall', at: { x: 150, y: 422 }, size: 69, rate: (-0.5 * 20) / 13, turn: 0.1 },
	// the teller's collecting reach and the board leave only a ~50 px column at the left (390 x 844, 12-04)
	{ kind: 'hang', key: 'ttBgBankLamp', pivot: { x: 150, y: 498 }, len: 170, aspect: ASPECT.ttBgBankLamp, swing: 0.04, period: 4.1, phase: 1.1, halo: { key: 'ttBgHalo', at: 0.86, size: 90 } },
	{ kind: 'flit', keys: ['ttBgMoth1', 'ttBgMoth2'], aspect: ASPECT.ttBgMoth, every: 6.5, dur: 6.5, phase: 0, rate: 14, bob: 4, turn: true,
		path: [{ x: 208, y: 640, w: 46 }, { x: 200, y: 657, w: 46 }, { x: 179, y: 669, w: 46 }, { x: 150, y: 674, w: 46 }, { x: 121, y: 669, w: 46 }, { x: 100, y: 657, w: 46 }, { x: 92, y: 640, w: 46 }, { x: 100, y: 623, w: 46 }, { x: 121, y: 611, w: 46 }, { x: 150, y: 606, w: 46 }, { x: 179, y: 611, w: 46 }, { x: 200, y: 623, w: 46 }, { x: 208, y: 640, w: 46 }] },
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
		case 'ropeway': return { x0: 0, y0: t.y - t.w * 0.2, x1: 1920, y1: t.y + t.w * t.aspect };
		case 'spin': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'smoke': {
			const xs = t.path.map((p) => [p.x - p.w / 2, p.x + p.w / 2]).flat();
			const ys = t.path.map((p) => [p.y - p.w * 0.27, p.y + p.w * 0.27]).flat();
			return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
		}
		case 'wheel': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'clock': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'glints': {
			const xs = t.path.map((p) => p.x), ys = t.path.map((p) => p.y);
			return { x0: Math.min(...xs) - t.size, y0: Math.min(...ys) - t.size, x1: Math.max(...xs) + t.size, y1: Math.max(...ys) + t.size };
		}
		case 'grit': return { x0: t.from.x - t.width, y0: t.from.y, x1: t.from.x + t.width, y1: t.from.y + t.len * 1.05 };
		case 'flit': {
			const xs = t.path.map((p) => [p.x - p.w / 2, p.x + p.w / 2]).flat();
			const ys = t.path.map((p) => [p.y - p.w * t.aspect * 0.5 - t.bob, p.y + p.w * t.aspect * 0.5 + t.bob]).flat();
			return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
		}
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

/** where a flit is at time t (s): place, width, heading and which frame; null while it is away */
export const flitAt = (f: Flit, t: number) => {
	const local = (((t + f.phase) % f.every) + f.every) % f.every;
	if (local >= f.dur) return null;
	const u = local / f.dur;
	const p = along(f.path, u), q = along(f.path, Math.min(1, u + 0.02)), q0 = along(f.path, Math.max(0, u - 0.02));
	// width along the route: the same arc-length share as the point
	const seg = f.path.slice(1).map((a, i) => Math.hypot(a.x - f.path[i].x, a.y - f.path[i].y));
	let d = u * seg.reduce((a, b) => a + b, 0), w = f.path[f.path.length - 1].w;
	for (let i = 0; i < seg.length; i++) {
		if (d <= seg[i]) { w = f.path[i].w + (f.path[i + 1].w - f.path[i].w) * (seg[i] ? d / seg[i] : 0); break; }
		d -= seg[i];
	}
	const loop = f.dur >= f.every;
	const alpha = loop ? 1 : Math.min(1, u / 0.08, (1 - u) / 0.08);
	return { x: p.x, y: p.y + Math.sin(t * f.rate * 0.9) * f.bob, w, heading: Math.atan2(q.y - q0.y, q.x - q0.x), frame: Math.floor(t * f.rate) % 2, alpha };
};

/** the loads on the ropeway now, from the left: middle x (plate px), which load, its swing (rad); `span`: the plate's width */
export const loadsAt = (r: Ropeway, t: number, span: number) => {
	const run = Math.abs(r.speed) * t;
	const first = Math.floor((run - span - r.w) / r.gap);
	const out: { x: number; id: number; key: string; swing: number }[] = [];
	for (let i = first; i * r.gap <= run + r.w; i++) {
		const d = run - i * r.gap; // travelled since it came in at the edge
		if (d < -r.w || d > span + r.w) continue;
		const k = ((i % r.keys.length) + r.keys.length) % r.keys.length;
		// each load swings on its own beat, a little back against the run
		out.push({ x: r.speed < 0 ? span - d : d, id: i, key: r.keys[k], swing: Math.sin(t * 1.9 + i * 2.1) * 0.055 + Math.sin(t * 0.83 + i) * 0.025 - Math.sign(r.speed) * 0.02 });
	}
	return out;
};

/** the puffs under way now: place, width, roll and which drawing (each keeps its own for its whole life) */
export const puffsAt = (s: Smoke, t: number) => {
	const step = s.life / s.n;
	const now = t + s.phase;
	const out: { x: number; y: number; w: number; h: number; r: number; key: string; id: number }[] = [];
	const seg = s.path.length - 1;
	for (let i = Math.floor(now / step); i > now / step - s.n; i--) {
		const u = (now - i * step) / s.life;
		if (u <= 0 || u >= 1) continue;
		const f = Math.min(seg - 1e-6, u * seg);
		const k = Math.floor(f);
		const a = s.path[k];
		const b = s.path[k + 1];
		const q = f - k;
		// thins away over the last third instead of fading
		const thin = u > 0.66 ? Math.cos(((u - 0.66) / 0.34) * (Math.PI / 2)) : 1;
		const key = s.keys[((i % s.keys.length) + s.keys.length) % s.keys.length];
		const w = (a.w + (b.w - a.w) * q) * thin * (1 + 0.05 * Math.sin(now * 2.3 + i * 1.7));
		out.push({ x: a.x + (b.x - a.x) * q + Math.sin(now * 0.9 + i) * 6, y: a.y + (b.y - a.y) * q, w, h: w * (ASPECT as Record<string, number>)[key] * (1 + 0.06 * Math.sin(now * 1.9 + i)), r: Math.sin(now * 0.7 + i * 2) * 0.12, key, id: i });
	}
	return out;
};
