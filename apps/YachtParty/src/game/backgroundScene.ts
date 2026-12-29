/**
 * The backdrops' moving things (house-rules C2), placed on the painted plates themselves.
 *
 * base   the harbour (art/2026-12-06-batch-b bg-mg-land-a; its things bg-mg-objects-a, cut by
 *        design/install_batch_b.py bg): two gulls soaring round the sky by the lighthouse and beating
 *        their wings now and then, the lighthouse's double flash, a small sail boat going along the
 *        shore and back, wave glints coming and going on the sea, pennants strung across the top
 *        swaying, two clouds drifting, the yacht's string lights lit in turn (only the bulbs clear of
 *        the board and the host are drawn)
 * fg     the FREE GAME's foredeck (bg-fg-land-b, Stone's pick 12-06): gulls over the island, a sail boat along
 *        its shore, a cloud drifting, wave glints on the open sea at the left of the board
 * bonus  the BONUS lounge (bg-bonus-land-c, Stone's pick 12-06): the lighthouse's double flash and a gull in the
 *        left window, glints on the sea there, glints running round the two brass portholes and the bar's rail,
 *        the three ceiling lamps and the bar canopy's downlights brightening in turn (their own glass, lit)
 * portrait run 2's own portrait plates (bg-*-portrait-a): gulls in the free sky left of the cast, the sea's glints
 *        under the board, the BONUS ceiling lamps and downlights lit in turn, each only where it comes clear
 *
 * Every thing is given in PLATE px (1920 x 1080 landscape, 1080 x 1920 portrait); the plate is
 * drawn `cover` (Background.svelte), so screen = cover.x + plate * s. Anything whose screen box
 * would touch the board housing, the cast's whole performing strip or the bet bar is not drawn
 * at that size (house-rules C2: nothing moves behind the board or the cast); anything less
 * than 60 % on screen is not drawn either. Glints, glimmers and bulbs are checked one by one.
 */

export type Pt = { x: number; y: number };
export type Box = { x0: number; y0: number; x1: number; y1: number };

/** pendulum: sprite hung by its top centre from `pivot`, `len` plate px long (chain + body) */
export type Hang = { kind: 'hang'; key: string; pivot: Pt; len: number; aspect: number; swing: number; period: number; phase: number; halo?: { key: string; at: number; size: number } };
/** glints running a painted gold line */
export type Glints = { kind: 'glints'; path: Pt[]; size: number; every: number; phase: number };
/** a gull soaring round an ellipse about `c` (`dir` 1 clockwise on screen), `size` its level wings' span */
export type Gull = { kind: 'gull'; c: Pt; rx: number; ry: number; period: number; size: number; phase: number; dir: 1 | -1 };
/** a cloud drifting to and fro by `travel` either side of `at` (its centre) */
export type Drift = { kind: 'drift'; key: 'ypBgCloud1' | 'ypBgCloud2'; at: Pt; width: number; travel: number; period: number; phase: number };
/** a small sail boat going from x0 to x1 along `y` (its keel) and back, turning at each end */
export type Sail = { kind: 'sail'; y: number; x0: number; x1: number; width: number; leg: number; phase: number };
/** the lighthouse's double flash */
export type Beacon = { kind: 'beacon'; at: Pt; size: number; every: number; phase: number; rides?: boolean };
/** string-light bulbs (the plate's own, measured) lit in turn by a run travelling along them */
export type Bulbs = { kind: 'bulbs'; at: Pt[]; size: number; every: number };
/** a group of the plate's own painted lamps (their glass cut and recoloured lit by design/cut_plate_lights.py,
 *  boxes in design/plate_lights.json) brightening in turn: a warm run travels along them every `every` s */
export type Lit = { kind: 'lit'; lamps: { key: string; box: Box }[]; every: number; phase: number };
export type Thing = Hang | Glints | Gull | Drift | Sail | Beacon | Bulbs | Lit;

/** sprite aspects (h / w) and registration points of the cut parts (design/bg_objects.json, written by
 *  design/install_batch_b.py bg) */
export const ASPECT = {
	ypBgGull1: 0.3986,
	ypBgGull2: 0.221,
	ypBgGull3: 0.2337,
	ypBgBunting: 0.1911,
	ypBgBulb: 1.5584,
	ypBgCloud1: 0.2299,
	ypBgCloud2: 0.2341,
	ypBgSail: 1.1212,
	ypBgFlash: 0.9924,
};
/** each wing beat hung by the gull's eye (its body sits differently in each drawing); widths in sheet px */
export const GULL_FRAMES = {
	ypBgGull1: { eye: { x: 0.4091, y: 0.7433 }, w: 281 },
	ypBgGull2: { eye: { x: 0.4253, y: 0.6667 }, w: 267 },
	ypBgGull3: { eye: { x: 0.4215, y: 0.6393 }, w: 261 },
};
/** the lit bulb's glass: centre (0..1 of the sprite) and diameter (share of its width) */
export const BULB_GLASS = { x: 0.4935, y: 0.6766, d: 0.8312 };

// the harbour plate (1920 x 1080): sun (293, 124) r 96, lighthouse lamp (304, 379), horizon y 512, the town and
// the lighthouse rocks at x 0..400 down to y 520, the yacht from x 1300, its bulbs on the rail (measured 12-06)
const YACHT_BULBS: Pt[] = [
	{ x: 1307, y: 430 }, { x: 1335, y: 421 }, { x: 1367, y: 391 }, { x: 1386, y: 400 }, { x: 1423, y: 418 }, { x: 1451, y: 420 },
	{ x: 1479, y: 419 }, { x: 1507, y: 428 }, { x: 1542, y: 436 }, { x: 1572, y: 433 }, { x: 1604, y: 431 }, { x: 1631, y: 439 },
	{ x: 1663, y: 448 }, { x: 1714, y: 445 }, { x: 1733, y: 451 }, { x: 1764, y: 462 }, { x: 1805, y: 460 }, { x: 1844, y: 474 },
	{ x: 1879, y: 474 },
];
const BASE: Thing[] = [
	// v23: larger and quicker, in the open band between the pennants and the board
	{ kind: 'drift', key: 'ypBgCloud1', at: { x: 1210, y: 152 }, width: 300, travel: 160, period: 49, phase: 0 },
	{ kind: 'drift', key: 'ypBgCloud2', at: { x: 640, y: 142 }, width: 210, travel: 130, period: 43, phase: 2.4 },
	{ kind: 'drift', key: 'ypBgCloud2', at: { x: 140, y: 300 }, width: 170, travel: 60, period: 37, phase: 2 },
	{ kind: 'gull', c: { x: 190, y: 265 }, rx: 128, ry: 52, period: 15, size: 92, phase: 0, dir: 1 },
	{ kind: 'gull', c: { x: 250, y: 200 }, rx: 88, ry: 36, period: 11.5, size: 68, phase: 2.6, dir: -1 },
	{ kind: 'beacon', at: { x: 304, y: 379 }, size: 92, every: 4.6, phase: 0.4 },
	{ kind: 'sail', y: 612, x0: 40, x1: 330, width: 50, leg: 34, phase: 5 },
	{ kind: 'bulbs', at: YACHT_BULBS, size: 17, every: 3.2 },
	// a 4:3 screen crops the plate to x 240..1680, losing the things above: a gull, a boat and glints between the
	// crop and the board (under the board's housing on a 16:9 screen, so not drawn there)
	{ kind: 'gull', c: { x: 420, y: 300 }, rx: 60, ry: 22, period: 13, size: 70, phase: 1.1, dir: -1 },
	{ kind: 'sail', y: 640, x0: 290, x1: 530, width: 46, leg: 30, phase: 11 },
];
// the FREE GAME plate (1920 x 1080, bg-fg-land-b): sun (293, 120) r 95, the island and its town x 0..790 down to the
// horizon y 490, open sea below it to the rail (y ~880 at the left), a painted sail boat at (1344, 447) behind the
// board, the mast and the champagne table at the right behind the captain (measured 12-06)
const FG: Thing[] = [
	// the board's housing starts at plate x ~390 on a 16:9 screen: everything here stays left of 370
	{ kind: 'drift', key: 'ypBgCloud2', at: { x: 220, y: 330 }, width: 190, travel: 60, period: 31, phase: 2 },
	{ kind: 'gull', c: { x: 220, y: 290 }, rx: 100, ry: 40, period: 14, size: 80, phase: 0, dir: 1 },
	{ kind: 'gull', c: { x: 260, y: 200 }, rx: 60, ry: 22, period: 10.5, size: 56, phase: 2.6, dir: -1 },
	{ kind: 'sail', y: 545, x0: 40, x1: 360, width: 50, leg: 30, phase: 3 },
	// 4:3 (the plate cropped to x 240..1680): a gull, a boat and glints between the crop and the board
	{ kind: 'gull', c: { x: 430, y: 250 }, rx: 60, ry: 22, period: 12, size: 60, phase: 1.1, dir: -1 },
	{ kind: 'sail', y: 548, x0: 300, x1: 530, width: 46, leg: 28, phase: 9 },
];
// the BONUS plate (1920 x 1080, bg-bonus-land-c): the left window x 133..690, y 287..627, its sun (360, 344), the
// lighthouse lamp (357, 437), sea y 520..613; brass portholes at (64, 413) and (1747, 451); the bar's brass rail
// (1560, 720)..(1693, 833) (measured 12-06)
const BONUS: Thing[] = [
	{ kind: 'beacon', at: { x: 357, y: 437 }, size: 70, every: 4.6, phase: 0.4, rides: true },
	{ kind: 'gull', c: { x: 470, y: 340 }, rx: 56, ry: 20, period: 9, size: 52, phase: 1.3, dir: 1 },
	{ kind: 'gull', c: { x: 490, y: 445 }, rx: 44, ry: 12, period: 11, size: 40, phase: 3.4, dir: -1 },
	{ kind: 'glints', path: [{ x: 64, y: 330 }, { x: 100, y: 350 }, { x: 115, y: 413 }, { x: 100, y: 476 }, { x: 64, y: 496 }], size: 40, every: 5.3, phase: 1.2 },
	{ kind: 'glints', path: [{ x: 1747, y: 391 }, { x: 1777, y: 410 }, { x: 1787, y: 451 }, { x: 1777, y: 492 }, { x: 1747, y: 511 }], size: 36, every: 6.2, phase: 3.1 },
	{ kind: 'glints', path: [{ x: 1560, y: 720 }, { x: 1600, y: 775 }, { x: 1650, y: 810 }, { x: 1693, y: 833 }], size: 38, every: 4.9, phase: 0.6 },
	{ kind: 'lit', lamps: [{ key: 'ypLitBonusL1', box: { x0: 357, y0: 111, x1: 518, y1: 158 } }, { key: 'ypLitBonusL2', box: { x0: 837, y0: 99, x1: 1083, y1: 169 } }, { key: 'ypLitBonusL3', box: { x0: 1407, y0: 111, x1: 1567, y1: 158 } }], every: 7.5, phase: 0 },
	{ kind: 'lit', lamps: [{ key: 'ypLitBonusD1', box: { x0: 1689, y0: 332, x1: 1728, y1: 339 } }, { key: 'ypLitBonusD2', box: { x0: 1746, y0: 301, x1: 1788, y1: 310 } }, { key: 'ypLitBonusD3', box: { x0: 1848, y0: 281, x1: 1891, y1: 290 } }], every: 5.1, phase: 2.2 },
];
// the portrait plates are run 2's own (art/2026-12-06-batch-b-run2, picks a/a/a, 1080 x 1920; installed by
// design/install_batch_b.py portraits). On a 390 x 844 phone the plate is drawn at s 0.44 from x 96 to 984, and the
// free sky is the strip left of the cast (plate x < ~270 base, < ~450 FREE GAME, the window left of the captain in
// the BONUS) under the clock: the gulls keep to it. Things that land behind the cast on a phone (the lighthouse) are
// still listed: they are drawn on screens where they come clear (the keep-out test in Background.svelte).
// base: sun (165, 212) r 128, lighthouse lantern (310, 705), the sea from y 860; under the board the sea shows between
// y 1420 and the bar (1517) (measured 12-06)
const BASE_PORTRAIT: Thing[] = [
	{ kind: 'gull', c: { x: 185, y: 205 }, rx: 42, ry: 16, period: 9.5, size: 52, phase: 0, dir: 1 },
	{ kind: 'gull', c: { x: 175, y: 470 }, rx: 46, ry: 20, period: 12, size: 60, phase: 2.6, dir: -1 },
	// on a tablet (768 x 1024) the sky left of the host reaches x ~510: a third gull there (behind the host's reach
	// on a phone, so not drawn there)
	{ kind: 'gull', c: { x: 380, y: 560 }, rx: 50, ry: 20, period: 13, size: 60, phase: 4.1, dir: 1 },
	{ kind: 'beacon', at: { x: 310, y: 705 }, size: 80, every: 4.6, phase: 0.4 },
	// a tablet's strip between the board and the bar is plate y ~1325..1380 (on a phone that is under the board)
];
// FREE GAME: sun (193, 186) r 107 (the logo stands over it: portrait FREE GAME / BONUS put the logo at the upper
// left), the island and its town x 50..380 from y 690 down to the horizon (809), the sea and the rail all under the
// board on a phone (measured 12-06)
const FG_PORTRAIT: Thing[] = [
	{ kind: 'gull', c: { x: 200, y: 330 }, rx: 60, ry: 20, period: 10.5, size: 56, phase: 0, dir: 1 },
	{ kind: 'gull', c: { x: 300, y: 500 }, rx: 90, ry: 30, period: 14, size: 68, phase: 2.6, dir: -1 },
	{ kind: 'drift', key: 'ypBgCloud1', at: { x: 270, y: 610 }, width: 250, travel: 55, period: 25, phase: 2 },
	// a tablet shows sky up to x ~580 left of the captain (on a phone that is behind her)
	{ kind: 'gull', c: { x: 480, y: 430 }, rx: 50, ry: 18, period: 12.5, size: 56, phase: 4.1, dir: 1 },
];
// BONUS: the ceiling lamps across the top (their glass cut lit by design/cut_plate_lights.py), the window x 96..1060,
// y 410..910 with its sun (252, 503), the lighthouse lantern (286, 695) and the sea from y 762; the porthole (55, 580)
// at the left edge, the bar canopy's downlights at the right (measured 12-06)
const BONUS_PORTRAIT: Thing[] = [
	{ kind: 'gull', c: { x: 300, y: 470 }, rx: 60, ry: 18, period: 11, size: 44, phase: 0.7, dir: 1 },
	{ kind: 'beacon', at: { x: 286, y: 695 }, size: 60, every: 4.6, phase: 0.4, rides: true },
	{ kind: 'glints', path: [{ x: 55, y: 492 }, { x: 88, y: 520 }, { x: 100, y: 580 }, { x: 88, y: 640 }, { x: 55, y: 668 }], size: 40, every: 5.3, phase: 1.2 },
	{ kind: 'lit', lamps: [{ key: 'ypLitBonusPL1', box: { x0: 65, y0: 107, x1: 216, y1: 158 } }, { key: 'ypLitBonusPL2', box: { x0: 428, y0: 96, x1: 653, y1: 171 } }, { key: 'ypLitBonusPL3', box: { x0: 864, y0: 107, x1: 1015, y1: 158 } }], every: 7.5, phase: 0 },
	{ kind: 'lit', lamps: [{ key: 'ypLitBonusPD1', box: { x0: 823, y0: 1155, x1: 866, y1: 1165 } }, { key: 'ypLitBonusPD2', box: { x0: 886, y0: 1119, x1: 936, y1: 1130 } }, { key: 'ypLitBonusPD3', box: { x0: 1001, y0: 1097, x1: 1054, y1: 1109 } }], every: 5.1, phase: 2.2 },
];

export type Scene = 'base' | 'fg' | 'bonus';

/** v23 (2026-12-26): a patch of rolling sea (components/SeaSwell.svelte), plate px.
 *  `side` says which edge of the patch the board cuts back: the patch is what is left beside or below it. */
export type Swell = Box & { id: string; side: 'left' | 'below'; horizon: number; near: number; count: number; period: number; size?: number; tints: [number, number, number] };
/** trough, swell, crest: the plate's sea a step darker, a step lighter, and its cream */
const SEA: [number, number, number] = [0x0f7c83, 0x46b3ad, 0xfaeed6];
const SWELLS: Record<Scene, [Swell[], Swell[]]> = {
	base: [
		[{ id: 'sea', side: 'left', x0: 0, y0: 534, x1: 1200, y1: 1080, horizon: 505, near: 1080, count: 20, period: 17, tints: SEA }],
		// up to the mooring rope: the yacht's hull and her own painted ripples are right of it
		[{ id: 'sea', side: 'below', x0: 0, y0: 1300, x1: 556, y1: 1570, horizon: 860, near: 1700, count: 7, period: 9, tints: SEA }],
	],
	fg: [
		[{ id: 'sea', side: 'left', x0: 0, y0: 500, x1: 1200, y1: 856, horizon: 480, near: 960, count: 18, period: 15, tints: SEA }],
		// the sea between the rail's posts, under the board
		[
			{ id: 'rail1', side: 'below', x0: 322, y0: 1430, x1: 538, y1: 1496, horizon: 1390, near: 1540, size: 0.6, count: 4, period: 6.5, tints: SEA },
			{ id: 'rail2', side: 'below', x0: 570, y0: 1427, x1: 800, y1: 1494, horizon: 1390, near: 1540, size: 0.6, count: 4, period: 7.1, tints: SEA },
			{ id: 'rail3', side: 'below', x0: 832, y0: 1427, x1: 1080, y1: 1494, horizon: 1390, near: 1540, size: 0.6, count: 4, period: 6.1, tints: SEA },
		],
	],
	bonus: [
		[
			{ id: 'window', side: 'left', x0: 140, y0: 560, x1: 600, y1: 616, horizon: 540, near: 660, size: 0.62, count: 9, period: 9, tints: SEA },
		],
		[],
	],
};

/** v23: the lounge's window, plate px: its slanted left edge, how far the picture's shift takes to die out at the top
 *  and bottom, how far the far side rides (components/WindowView.svelte) */
export type Pane = { w: number; h: number; top: number; bottom: number; topLeft: number; bottomLeft: number; right: number; easeTop: number; easeBottom: number; rise: number };
export const PANES: [Pane, Pane] = [
	{ w: 1920, h: 1080, top: 290, bottom: 624, topLeft: 204, bottomLeft: 125, right: 600, easeTop: 60, easeBottom: 60, rise: 11 },
	{ w: 1080, h: 1920, top: 416, bottom: 900, topLeft: 168, bottomLeft: 72, right: 1040, easeTop: 60, easeBottom: 90, rise: 18 },
];
/** how far down the view stands at plate x: all of `rise` at the window's far side, nothing at `still` */
export const rock = (t: number, x: number, pane: Pane, still: number) =>
	pane.rise * Math.max(0, Math.min(1, (still - x) / (still - pane.bottomLeft))) * (0.78 * Math.sin((t / 5.6) * Math.PI * 2) + 0.3 * Math.sin((t / 3.7) * Math.PI * 2 + 1));
export const swellsFor = (scene: Scene, portrait: boolean) => SWELLS[scene][portrait ? 1 : 0];
/** where a plate lies on the screen: its corner and its scale */
export type Lay = { x: number; y: number; s: number };
/** a patch on a screen that shows the plate laid so, up to plate x `xMax` (SeaSwell's props) */
export const swellOn = (p: Swell, at: Lay, xMax = Infinity) => ({
	box: { x0: Math.max(0, at.x + p.x0 * at.s), y0: at.y + p.y0 * at.s, x1: at.x + Math.min(p.x1, xMax) * at.s, y1: at.y + p.y1 * at.s },
	horizon: at.y + p.horizon * at.s,
	near: at.y + p.near * at.s,
	scale: at.s * (p.size ?? 1),
	count: p.count,
	period: p.period,
	tints: p.tints,
});
const SCENERY: Record<Scene, [Thing[], Thing[]]> = { base: [BASE, BASE_PORTRAIT], fg: [FG, FG_PORTRAIT], bonus: [BONUS, BONUS_PORTRAIT] };
export const sceneryFor = (scene: Scene, portrait: boolean) => SCENERY[scene][portrait ? 1 : 0];

/** the screen box a thing can reach (plate px; widened by its swing / travel) */
export const reachBox = (t: Thing): Box => {
	switch (t.kind) {
		case 'hang': {
			const w = t.len / t.aspect;
			const sway = Math.sin(t.swing) * t.len + w / 2;
			const halo = t.halo ? t.halo.size / 2 : 0;
			return { x0: t.pivot.x - Math.max(sway, halo), y0: t.pivot.y, x1: t.pivot.x + Math.max(sway, halo), y1: t.pivot.y + Math.max(t.len, t.len * (t.halo?.at ?? 0) + halo) };
		}
		case 'glints': {
			const xs = t.path.map((p) => p.x), ys = t.path.map((p) => p.y);
			return { x0: Math.min(...xs) - t.size, y0: Math.min(...ys) - t.size, x1: Math.max(...xs) + t.size, y1: Math.max(...ys) + t.size };
		}
		case 'gull': return { x0: t.c.x - t.rx - t.size * 0.6, y0: t.c.y - t.ry - t.size * 0.45, x1: t.c.x + t.rx + t.size * 0.6, y1: t.c.y + t.ry + t.size * 0.3 };
		case 'drift': {
			const h = t.width * ASPECT[t.key];
			return { x0: t.at.x - t.travel - t.width / 2, y0: t.at.y - h / 2 - 4, x1: t.at.x + t.travel + t.width / 2, y1: t.at.y + h / 2 + 4 };
		}
		case 'sail': return { x0: t.x0 - t.width / 2, y0: t.y - t.width * ASPECT.ypBgSail - 3, x1: t.x1 + t.width / 2, y1: t.y + 3 };
		case 'bulbs': {
			const xs = t.at.map((p) => p.x), ys = t.at.map((p) => p.y);
			const r = t.size;
			return { x0: Math.min(...xs) - r, y0: Math.min(...ys) - r, x1: Math.max(...xs) + r, y1: Math.max(...ys) + r };
		}
		case 'beacon': return { x0: t.at.x - t.size / 2, y0: t.at.y - t.size / 2, x1: t.at.x + t.size / 2, y1: t.at.y + t.size / 2 };
		case 'lit': return { x0: Math.min(...t.lamps.map((l) => l.box.x0)), y0: Math.min(...t.lamps.map((l) => l.box.y0)), x1: Math.max(...t.lamps.map((l) => l.box.x1)), y1: Math.max(...t.lamps.map((l) => l.box.y1)) };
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

/** a gull on its ellipse at time t (s): centre, which wing beat, which way it faces (-1..1, the drawings face
 *  left: 1 = as drawn), its bank and its depth scale */
export const gullAt = (g: Gull, t: number) => {
	const th = g.dir * ((t / g.period) * Math.PI * 2) + g.phase;
	const x = g.c.x + g.rx * Math.cos(th);
	const y = g.c.y + g.ry * Math.sin(th) + Math.sin(t * 1.7 + g.phase) * 3;
	// x' = -rx sin(th) * dir: moving left (x' < 0) it faces as drawn; the turn at each end is seen edge-on
	const vx = -g.dir * Math.sin(th);
	const face = Math.max(-1, Math.min(1, -vx * 2.6));
	// a few wing beats every 3.4 s, gliding (wings level) between them
	const beat = (((t + g.phase * 1.3) % 3.4) + 3.4) % 3.4;
	const key = beat < 1.0 ? (['ypBgGull1', 'ypBgGull2', 'ypBgGull3', 'ypBgGull2'] as const)[Math.floor(beat / 0.125) % 4] : ('ypBgGull2' as const);
	return { x, y, key, face: Math.sign(face || 1) * Math.max(0.12, Math.abs(face)), tilt: 0.1 * Math.cos(th) * g.dir, depth: 1 + 0.07 * Math.sin(th) };
};

/** the boat along its run at time t (s): out (leg s), turn (3 s), back (leg s), turn */
export const sailAt = (b: Sail, t: number) => {
	const TURN = 3;
	const P = 2 * (b.leg + TURN);
	const local = (((t + b.phase) % P) + P) % P;
	const ease = (u: number) => u * u * (3 - 2 * u);
	let u: number, face: number;
	if (local < b.leg) [u, face] = [ease(local / b.leg), 1];
	else if (local < b.leg + TURN) [u, face] = [1, Math.cos(((local - b.leg) / TURN) * Math.PI)];
	else if (local < 2 * b.leg + TURN) [u, face] = [1 - ease((local - b.leg - TURN) / b.leg), -1];
	else [u, face] = [0, -Math.cos(((local - 2 * b.leg - TURN) / TURN) * Math.PI)];
	return { x: b.x0 + (b.x1 - b.x0) * u, y: b.y + Math.sin(t * 1.4) * 1.5, rock: Math.sin(t * 1.1) * 0.035, face: Math.sign(face || 1) * Math.max(0.15, Math.abs(face)) };
};
