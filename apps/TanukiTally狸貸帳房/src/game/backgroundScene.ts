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
 *   base (Tanuki Tally, 12-05: the Edo street) lantern glows, the moon, the willow strands swaying, two kasumi
 *          mist bands drifting past the moon and willow leaves let go in the gusts; all on the left of the board
 *   bonus (Tanuki Tally, 12-05: the counting house) the plate's own lanterns cut off and hung back, swinging a
 *          little and breathing their light, the moon in the right-hand window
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
export type Hang = { kind: 'hang'; key: string; pivot: Pt; len: number; aspect: number; swing: number; period: number; phase: number; halo?: { key: string; at: number; size: number }; gust?: number; cut?: boolean };
// cut: the sprite was cut off the plate itself (the plate is painted back under it), so it is ALWAYS drawn: hiding it would leave the patch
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
/** a light painted on the plate breathing: a soft warm halo over it (lanterns, the moon), 12-05 */
export type Glow = { kind: 'glow'; at: Pt; size: number; phase: number; strength: number; slow?: boolean };
/** a kasumi mist band (霞) drifting across the sky, x0 -> x1 (centre, plate px) over `period` s, then round again */
export type Drift = { kind: 'drift'; key: string; y: number; x0: number; x1: number; w: number; aspect: number; period: number; phase: number; alpha: number };
/** willow leaves let go in the gusts and see-sawing down, from a box under the strands */
export type Leaves = { kind: 'leaves'; from: Box; fall: number; count: number; size: number };
export type Thing = Hang | Wheel | Clock | Glints | Grit | Cart | Glow | Drift | Leaves;

/** the wind: mostly a breath, a gust every ~27 s that builds and dies over ~6 s (0..1) */
export const gust = (t: number) => {
	const u = (((t + 9) % 27) + 27) % 27;
	return u < 6 ? Math.sin((u / 6) * Math.PI) ** 2 : 0;
};

/** sprite aspects (h / w) of the cut parts (art/2026-12-04-polish/tools/extract.py) */
export const ASPECT = {
	ttBgLantern: 2.599,
	ttBgBankLamp: 1.804,
	ttBgCart: 1.149,
};

// The Edo night street (design/art-source-20261205/base-background.png, 12-05): the paper lanterns down the left-hand
// stalls and the moon breathe a little; nothing on the right (the fox stands there) and nothing in the middle (the board).
// Plate px of the 1920 x 1080 plate, measured on the lanterns' red.
const STREET: { at: Pt; size: number; strength: number }[] = [
	{ at: { x: 66, y: 490 }, size: 190, strength: 0.42 },
	{ at: { x: 142, y: 505 }, size: 180, strength: 0.4 },
	{ at: { x: 205, y: 515 }, size: 170, strength: 0.38 },
	{ at: { x: 235, y: 358 }, size: 120, strength: 0.32 },
	{ at: { x: 284, y: 384 }, size: 110, strength: 0.3 },
	{ at: { x: 321, y: 402 }, size: 100, strength: 0.28 },
	{ at: { x: 312, y: 503 }, size: 90, strength: 0.24 },
	{ at: { x: 410, y: 527 }, size: 70, strength: 0.22 },
];
const MOON = { at: { x: 276, y: 60 }, size: 240 };
// The willow's hanging strands (top-left), cut off the plate with the sky painted back under them
// (design/background_20261205/build_bg_motion.py, willow.json): they hang from the frame's top edge and sway, harder in a gust.
const WILLOW: Hang[] = [
	{ kind: 'hang', cut: true, key: 'tkWillowL', pivot: { x: 32.2, y: -6 }, len: 155, aspect: 2.3214 * (155 / 149.3), swing: 0.03, period: 4.6, phase: 0.4, gust: 0.07 },
	{ kind: 'hang', cut: true, key: 'tkWillowM', pivot: { x: 89, y: -6 }, len: 171, aspect: 2.6182 * (171 / 165.4), swing: 0.028, period: 5.1, phase: 1.9, gust: 0.06 },
	{ kind: 'hang', cut: true, key: 'tkWillowR', pivot: { x: 171.1, y: -6 }, len: 262, aspect: 2.23 * (262 / 256.1), swing: 0.024, period: 5.6, phase: 3.1, gust: 0.05 },
];
// The stall's chochin (the three big ones under the awning, three more on the eaves behind), cut off the plate with it painted
// back under them (design/background_20261205/build_lantern_motion.py, lanterns.json, 12-06, Stone: 「燈籠也可以做飄逸動態，
// 隨風擺盪」): each hangs from the top of its own ink, sways on its own period and swings out together in the gusts.
const LANTERNS: Hang[] = [
	{ kind: 'hang', cut: true, key: 'tkLantern1', pivot: { x: 67.8, y: 397.3 }, len: 168.8, aspect: 1.6333, swing: 0.022, period: 4.2, phase: 0.3, gust: 0.05 },
	{ kind: 'hang', cut: true, key: 'tkLantern2', pivot: { x: 133.2, y: 423.7 }, len: 151.6, aspect: 1.5349, swing: 0.024, period: 3.9, phase: 1.4, gust: 0.055 },
	{ kind: 'hang', cut: true, key: 'tkLantern3', pivot: { x: 196.4, y: 447.8 }, len: 135.5, aspect: 1.439, swing: 0.026, period: 3.7, phase: 2.5, gust: 0.06 },
	{ kind: 'hang', cut: true, key: 'tkLantern4', pivot: { x: 234.3, y: 325.0 }, len: 68.9, aspect: 1.4286, swing: 0.03, period: 3.3, phase: 0.9, gust: 0.06 },
	{ kind: 'hang', cut: true, key: 'tkLantern5', pivot: { x: 283.6, y: 353.7 }, len: 59.7, aspect: 1.4444, swing: 0.032, period: 3.1, phase: 2.0, gust: 0.065 },
	{ kind: 'hang', cut: true, key: 'tkLantern6', pivot: { x: 321.5, y: 373.2 }, len: 56.3, aspect: 1.6333, swing: 0.034, period: 2.9, phase: 3.0, gust: 0.07 },
];
const BASE: Thing[] = [
	...LANTERNS,
	...STREET.map((l, i): Glow => ({ kind: 'glow', ...l, phase: i * 1.37 })),
	{ kind: 'glow', ...MOON, phase: 0, strength: 0.26, slow: true },
	// (the two kasumi mist bands were taken out 12-05: Stone found them odd)
	...WILLOW,
	{ kind: 'leaves', from: { x0: 30, y0: 120, x1: 220, y1: 250 }, fall: 430, count: 4, size: 15 },
];
/** portrait: the plate scaled to 1920 high and cut from its left edge (design/symbols_20261205/build_background.py) */
const PORTRAIT_K = 1920 / 1080;
const pk = (p: Pt) => ({ x: p.x * PORTRAIT_K, y: p.y * PORTRAIT_K });
const BASE_PORTRAIT_GLOWS: Thing[] = BASE.map((g): Thing => {
	switch (g.kind) {
		case 'glow': return { ...g, at: pk(g.at), size: g.size * PORTRAIT_K };
		case 'hang': return { ...g, pivot: pk(g.pivot), len: g.len * PORTRAIT_K };
		case 'drift': return { ...g, y: g.y * PORTRAIT_K, x0: g.x0 * PORTRAIT_K, x1: g.x1 * PORTRAIT_K, w: g.w * PORTRAIT_K };
		case 'leaves': return { ...g, from: { x0: g.from.x0 * PORTRAIT_K, y0: g.from.y0 * PORTRAIT_K, x1: g.from.x1 * PORTRAIT_K, y1: g.from.y1 * PORTRAIT_K }, fall: g.fall * PORTRAIT_K, size: g.size * PORTRAIT_K };
		default: return g;
	}
});
// The counting house at night (tunnel-replace ttBgBonus, 12-05): the plate's own lanterns, cut off it and hung back where
// they were painted (design/background_20261205/build_bonus_motion.py, bonus_lanterns.json), swing a little (the plate is
// painted back under them, so the swing stays small enough that the patch never shows) and breathe their light; the moon in
// the right-hand window breathes slowly. Left: the big chochin over the ledgers; right: the andon by the noren.
const BONUS: Thing[] = [
	{ kind: 'hang', cut: true, key: 'tkBonusLanternL', pivot: { x: 301, y: 0 }, len: 288, aspect: 1.3846, swing: 0.016, period: 4.4, phase: 0.6, gust: 0.008 },
	{ kind: 'hang', cut: true, key: 'tkBonusLanternR', pivot: { x: 1740, y: 166 }, len: 127, aspect: 1.1339, swing: 0.028, period: 3.3, phase: 2.2 },
	{ kind: 'glow', at: { x: 303, y: 173 }, size: 360, phase: 0.4, strength: 0.34 },
	{ kind: 'glow', at: { x: 1741, y: 242 }, size: 170, phase: 2.9, strength: 0.3 },
	{ kind: 'glow', at: { x: 1818, y: 345 }, size: 140, phase: 0, strength: 0.22, slow: true },
];
const BASE_PORTRAIT: Thing[] = BASE_PORTRAIT_GLOWS;
const BONUS_PORTRAIT: Thing[] = [
	{ kind: 'hang', cut: true, key: 'tkBonusLanternP', pivot: { x: 161, y: 228 }, len: 405, aspect: 2.6299, swing: 0.014, period: 4.8, phase: 1.3, gust: 0.006 },
	{ kind: 'glow', at: { x: 157, y: 395 }, size: 280, phase: 1.1, strength: 0.3 },
	{ kind: 'glow', at: { x: 882, y: 420 }, size: 150, phase: 0, strength: 0.22, slow: true },
];

// The BONUS plate arrived 12-05 (tunnel-replace); the flag stays so Background.svelte keeps one code path.
export const BONUS_PLATE_READY = true;
export const sceneryFor = (bonus: boolean, portrait: boolean) =>
	portrait ? (bonus && BONUS_PLATE_READY ? BONUS_PORTRAIT : BASE_PORTRAIT) : bonus && BONUS_PLATE_READY ? BONUS : BASE;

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
		case 'glow': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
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
		case 'drift': {
			const h = t.w * t.aspect;
			return { x0: Math.min(t.x0, t.x1) - t.w / 2, y0: t.y - h / 2, x1: Math.max(t.x0, t.x1) + t.w / 2, y1: t.y + h / 2 };
		}
		case 'leaves': return { x0: t.from.x0 - 60, y0: t.from.y0, x1: t.from.x1 + 60, y1: t.from.y1 + t.fall };
	}
};

/** a drifting band's centre x and its fade (in at the start of its run, out at the end) at time t */
export const driftAt = (d: Drift, t: number) => {
	const u = ((((t + d.phase) % d.period) + d.period) % d.period) / d.period;
	return { x: d.x0 + (d.x1 - d.x0) * u, alpha: d.alpha * Math.min(1, u / 0.12, (1 - u) / 0.12) };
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
