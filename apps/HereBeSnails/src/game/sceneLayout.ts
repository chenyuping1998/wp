import type { MargAssetKey } from './assets';
import type { PageLayout, Rect, Scene } from './marginLayout';

/**
 * What moves in the margins of the three pages. Every piece belongs to one of the empty places the page's layout leaves (over
 * the lead's head, the lower left corner beside a feature's short bar, both sides of the logo on an upright page) and is
 * sized from that place, so nothing ever crosses a plate, a figure, the board, the clock or the logo at any window shape.
 * design/check_scene_layout.mjs holds it to that. Upright pages keep only what their strips have room for.
 */
type Pose = {
	/** canvas px: the point `ax`, `ay` (shares of the picture) stands on */
	x: number;
	y: number;
	ax: number;
	ay: number;
	/** the drawn height, canvas px */
	h: number;
};
export type Actor = Pose &
	(
		/** `rest`: how it hangs while it is still, degrees; `tucked`: it grows from behind the board's frame */
		| { kind: 'swing'; keys: [MargAssetKey]; amp: number; period: number; rest?: number; phase?: number; tucked?: true }
		/** a long vine: a wave runs along it, `amp` px each way */
		| { kind: 'wave'; keys: [MargAssetKey]; amp: number; period: number; phase: number; tucked: true }
		| { kind: 'turn'; keys: [MargAssetKey]; period: number }
		| { kind: 'flicker'; keys: MargAssetKey[]; every: number }
		/** to and fro, `rx` px each way */
		| { kind: 'sway'; keys: [MargAssetKey]; rx: number; period: number; phase: number }
		/** flutters round its place on a lying eight */
		| { kind: 'hover'; keys: [MargAssetKey, MargAssetKey]; rx: number; ry: number; period: number }
		/** hangs at the tap, falls `drop` px, splashes */
		| { kind: 'drip'; keys: [MargAssetKey, MargAssetKey, MargAssetKey]; drop: number; period: number }
		/** breathes by `grow` of its size, and dims by `dim` */
		| { kind: 'glimmer'; keys: [MargAssetKey]; period: number; phase: number; dim: number; grow: number }
		| { kind: 'still'; keys: [MargAssetKey] }
	);

/** `motes`: specks of light. `petals`: what falls from the trees, on the wide page and on the upright one */
export const PAGE_ART: Record<Scene, { land: MargAssetKey; tall: MargAssetKey; motes: number; petals?: { land: number; tall: number } }> = {
	mg: { land: 'maScene_mg', tall: 'maScene_mg_tall', motes: 10, petals: { land: 32, tall: 15 } },
	headcount: { land: 'maScene_headcount', tall: 'maScene_headcount_tall', motes: 12 },
	gilt: { land: 'maScene_gilt', tall: 'maScene_gilt_tall', motes: 26 },
};

/** the branch painted across the top of the main game's upright page ends here, in its own px */
export const MG_TALL_VINE_END = 196;

/** width / height of each picture */
export const PIECE_ASPECT: Partial<Record<MargAssetKey, number>> = {
	maPiece_sun: 1, maPiece_moon: 1, maPiece_star1: 1, maPiece_star2: 1,
	maPiece_cloud1: 420 / 170, maPiece_cloud2: 340 / 140,
	maPiece_bee_up: 110 / 90, maPiece_bee_down: 110 / 90, maPiece_moth_up: 1, maPiece_moth_down: 1,
	maPiece_barrel: 240 / 320, maPiece_drip1: 60 / 90, maPiece_drip2: 60 / 90, maPiece_drip3: 60 / 90,
	maPiece_beans1: 210 / 380, maPiece_candle: 180 / 200, maPiece_paint: 200 / 180,
	maPiece_flame1: 70 / 110, maPiece_flame2: 70 / 110, maPiece_flame3: 70 / 110,
	maPiece_vine1: 160 / 420, maPiece_vine2: 160 / 420, maPiece_vine_row: 1043 / 107,
};
/** smaller than this a piece is a smudge: it stays away (px) */
const LEAST = 16;

type Input = { scene: Scene; page: PageLayout; canvas: { width: number; height: number }; /** the left end of the bar a feature has (it has no BUY plate), canvas px */ barLeft: number };

/** everything the margins may not touch, canvas px */
export const takenBy = (page: PageLayout): Record<string, Rect> => {
	const { font, bottom, name } = page.clock;
	const all: Record<string, Rect | null> = {
		clock: { x: 0, y: 0, width: font * (name ? 12.4 : 3.3), height: bottom },
		frame: page.frame, lead: page.lead, logo: page.logo, multiplier: page.multiplier, spins: page.spins, ladder: page.ladder, strip: page.strip, tally: page.tally,
		...Object.fromEntries(page.beasts.map((beast, slot) => [`beast ${slot}`, beast])),
	};
	return Object.fromEntries(Object.entries(all).filter((entry): entry is [string, Rect] => !!entry[1]));
};

/** the empty places of this page */
const places = ({ page, canvas, barLeft }: Input) => {
	const box = (x0: number, y0: number, x1: number, y1: number): Rect => ({ x: x0, y: y0, width: Math.max(0, x1 - x0), height: Math.max(0, y1 - y0) });
	const { frame, lead, clock } = page;
	const plates = [page.multiplier, page.spins].filter((plate): plate is Rect => !!plate);
	const under = clock.bottom + 3;
	const edge = 6;
	if (page.kind === 'spread') {
		const first = Math.min(...[...plates, ...(lead ? [lead] : [])].filter((rect) => rect.x < frame.x).map((rect) => rect.y));
		return {
			sky: box(edge, under, frame.x - edge, first - 4),
			corner: box(edge, frame.y + frame.height + edge, barLeft - edge, canvas.height - edge),
		};
	}
	const middle = page.logo ? [page.logo] : plates.filter((plate) => plate.y < page.margin.y);
	const x0 = Math.min(...middle.map((rect) => rect.x));
	const x1 = Math.max(...middle.map((rect) => rect.x + rect.width));
	const y0 = Math.min(...middle.map((rect) => rect.y));
	const floor = Math.min(page.margin.y, page.tally?.y ?? Infinity) - 3;
	return {
		left: box(edge, under, x0 - 4, Math.min(floor, lead?.y ?? Infinity)),
		right: box(x1 + 5, 0, canvas.width - 4, floor),
		over: box(clock.font * 3.6, 4, canvas.width - edge, y0 - 3),
		below: box(canvas.width * 0.42, Math.max(...middle.map((rect) => rect.y + rect.height)) + 2, canvas.width - edge, floor),
	};
};

const at = (place: Rect, u: number, v: number) => ({ x: place.x + place.width * u, y: place.y + place.height * v });
const fit = (key: MargAssetKey, w: number, h: number) => Math.min(h, w / (PIECE_ASPECT[key] ?? 1));
const MID = { ax: 0.5, ay: 0.5 };
const FOOT = { ax: 0.5, ay: 1 };

/** ivy from behind the board's frame, hanging into the margin beside it. `u`, `v`: where on the sky's right side, and how long */
const ivy = (sky: Rect, frame: Rect, key: 'maPiece_vine1' | 'maPiece_vine2', v: number, length: number, phase: number): Actor => {
	// it has its root behind the frame, so it never begins over the frame's top
	const top = Math.max(sky.y, frame.y + 6);
	const room = sky.y + sky.height - top;
	const h = room * length;
	return { kind: 'swing', keys: [key], x: frame.x + h * 0.05, y: top + room * v, ax: 0.5, ay: 0, h, rest: 9, amp: 5, period: 4.6, phase, tucked: true };
};
/** a bee at the flowers between the board and the bar, where there is room for one */
const visitor = ({ frame, barTop }: PageLayout, unit: number): Actor[] => {
	const strip = (barTop ?? 0) - frame.y - frame.height - 4;
	const h = Math.min(strip * 0.62, 52 * unit);
	return [{ kind: 'hover', keys: ['maPiece_bee_up', 'maPiece_bee_down'], x: frame.x + frame.width * 0.32, y: frame.y + frame.height + 2 + strip * 0.45, ...MID, h, rx: frame.width * 0.1, ry: strip * 0.08, period: 8 }];
};
/** the crowns of the trees painted in the main game's wide page begin here, in its own px */
const TREETOPS = 304;
/** `unit` = 1 on a 1080 px high window: nothing is drawn much larger than its picture on a very wide one */
/** `crowns`: canvas px, where the painted trees begin: the clouds stay in the sky over them */
const mainPage = (sky: Rect, frame: Rect, unit: number, crowns: number): Actor[] => {
	const { width: w, height: h } = sky;
	const vines = Math.min(1, (w * 1.1) / h);
	const bee = (u: number, v: number, rx: number, ry: number): Actor => ({ kind: 'hover', keys: ['maPiece_bee_up', 'maPiece_bee_down'], ...at(sky, u, v), ...MID, h: Math.min(w * 0.16, h * 0.28, 60 * unit), rx: w * rx, ry: h * ry, period: 7 });
	if (h < 130) {
		const cloud = Math.min(fit('maPiece_cloud1', w * 0.42, h * 0.36), 72 * unit);
		return [
			ivy(sky, frame, 'maPiece_vine2', 0, 0.96, 0),
			{ kind: 'turn', keys: ['maPiece_sun'], ...at(sky, 0.27, 0.5), ...MID, h: Math.min(fit('maPiece_sun', w * 0.5, h * 0.92), 190 * unit), period: 26 },
			{ kind: 'sway', keys: ['maPiece_cloud1'], ...at(sky, 0.58, 0.26), ...MID, h: cloud, rx: w * 0.12, period: 9, phase: 0 },
			bee(0.6, 0.72, 0.2, 0.08),
		];
	}
	const cloud = Math.min(fit('maPiece_cloud1', w * 0.52, h * 0.2), 84 * unit);
	const sun = at(sky, 0.36, 0.26);
	const disc = Math.min(fit('maPiece_sun', w * 0.66, h * 0.5), 235 * unit);
	return [
		ivy(sky, frame, 'maPiece_vine2', 0.02, 0.5 * vines, 0),
		ivy(sky, frame, 'maPiece_vine1', 0.5, 0.47 * vines, 0.3),
		{ kind: 'turn', keys: ['maPiece_sun'], ...sun, ...MID, h: disc, period: 26 },
		// one before the edge of the sun, one under it
		{ kind: 'sway', keys: ['maPiece_cloud2'], x: Math.min(sun.x + disc * 0.3, sky.x + w - cloud * 0.8 * 1.22 - w * 0.07), y: sun.y - disc * 0.24, ...MID, h: cloud * 0.8, rx: w * 0.07, period: 11, phase: 0.4 },
		{ kind: 'sway', keys: ['maPiece_cloud1'], x: sky.x + w * 0.4, y: Math.min(sky.y + h * 0.56, crowns - cloud * 0.62), ...MID, h: cloud, rx: w * 0.13, period: 9, phase: 0 },
		bee(0.42, 0.72, 0.28, 0.07),
	];
};
/** an upright page: one length of it under the board, from edge to edge */
const upright = ({ frame }: PageLayout, canvas: { width: number; height: number }): Actor => {
	const h = (canvas.width * 0.965) / PIECE_ASPECT.maPiece_vine_row!;
	return { kind: 'wave', keys: ['maPiece_vine_row'], x: canvas.width / 2, y: frame.y + frame.height + canvas.height * 0.016, ...MID, h, amp: h * 0.09, period: 2.8, phase: 0, tucked: true };
};
const garden = (corner: Rect, unit: number): Actor[] => {
	const { width: w, height: h } = corner;
	const tall = Math.min(fit('maPiece_barrel', w * 0.36, h * 0.92), 170 * unit);
	const stand = at(corner, 0, 1);
	const barrel = { x: stand.x + tall * 0.4, y: stand.y };
	return [
		{ kind: 'still', keys: ['maPiece_barrel'], ...barrel, ...FOOT, h: tall },
		// the tap's mouth is 94 px right of the barrel's middle and 23 px over its foot, of 320
		{ kind: 'drip', keys: ['maPiece_drip1', 'maPiece_drip2', 'maPiece_drip3'], x: barrel.x + (tall * 94) / 320, y: barrel.y - tall * 0.15, ax: 0.5, ay: 0, h: tall * 0.127, drop: tall * 0.022, period: 2.6 },
		{ kind: 'swing', keys: ['maPiece_beans1'], ...at(corner, 0.86, 1), ...FOOT, h: Math.min(fit('maPiece_beans1', w * 0.24, h * 0.94), 175 * unit), amp: 2.2, period: 3.8 },
		{ kind: 'hover', keys: ['maPiece_moth_up', 'maPiece_moth_down'], ...at(corner, 0.54, 0.24), ...MID, h: Math.min(w * 0.18, h * 0.36, 66 * unit), rx: w * 0.13, ry: h * 0.05, period: 6 },
	];
};
const night = (sky: Rect): Actor[] => [
	{ kind: 'swing', keys: ['maPiece_moon'], ...at(sky, 0.28, 0.5), ...MID, h: fit('maPiece_moon', sky.width * 0.4, sky.height * 0.86), amp: 7, period: 5.4 },
	{ kind: 'glimmer', keys: ['maPiece_star1'], ...at(sky, 0.6, 0.3), ...MID, h: fit('maPiece_star1', sky.width * 0.16, sky.height * 0.5), period: 2.3, phase: 0, dim: 0.6, grow: 0.24 },
	{ kind: 'glimmer', keys: ['maPiece_star2'], ...at(sky, 0.85, 0.62), ...MID, h: fit('maPiece_star2', sky.width * 0.18, sky.height * 0.55), period: 2.9, phase: 0.4, dim: 0.6, grow: 0.24 },
];
/** daylight over the kitchen garden's plates */
const morning = (sky: Rect, unit: number): Actor[] => {
	const { width: w, height: h } = sky;
	if (h < 44) return [];
	return [
		{ kind: 'turn', keys: ['maPiece_sun'], ...at(sky, 0.26, 0.5), ...MID, h: Math.min(fit('maPiece_sun', w * 0.46, h * 0.94), 190 * unit), period: 26 },
		{ kind: 'sway', keys: ['maPiece_cloud1'], ...at(sky, 0.64, 0.34), ...MID, h: Math.min(fit('maPiece_cloud1', w * 0.46, h * 0.42), 72 * unit), rx: w * 0.11, period: 9, phase: 0 },
		{ kind: 'sway', keys: ['maPiece_cloud2'], ...at(sky, 0.56, 0.78), ...MID, h: Math.min(fit('maPiece_cloud2', w * 0.36, h * 0.36), 60 * unit), rx: w * 0.15, period: 11, phase: 0.4 },
	];
};
const candle = (corner: Rect): Actor[] => {
	const { width: w, height: h } = corner;
	const wax = fit('maPiece_candle', w * 0.42, h * 0.58);
	const foot = { x: corner.x + wax * 0.5, y: corner.y + h };
	return [
		{ kind: 'still', keys: ['maPiece_candle'], ...foot, ...FOOT, h: wax },
		{ kind: 'flicker', keys: ['maPiece_flame1', 'maPiece_flame2', 'maPiece_flame3'], x: foot.x, y: foot.y - wax * 0.97, ...FOOT, h: wax * 0.55, every: 0.13 },
		{ kind: 'still', keys: ['maPiece_paint'], ...at(corner, 0.72, 1), ...FOOT, h: fit('maPiece_paint', w * 0.4, h * 0.5) },
	];
};

/** where one actor ever reaches, canvas px */
export const reachOf = (actor: Actor): Rect => {
	const h = actor.h;
	const w = h * (PIECE_ASPECT[actor.keys[0]] ?? 1);
	const far = actor.kind === 'swing' ? h * Math.sin((((actor.rest ?? 0) + actor.amp) * Math.PI) / 180) : 0;
	const rx = actor.kind === 'sway' || actor.kind === 'hover' ? actor.rx : far;
	const ry = actor.kind === 'hover' ? actor.ry : actor.kind === 'wave' ? actor.amp : 0;
	const grow = actor.kind === 'glimmer' ? actor.grow / 2 : 0;
	return {
		x: actor.x - w * (actor.ax + grow) - rx,
		y: actor.y - h * (actor.ay + grow) - ry,
		width: w * (1 + 2 * grow) + rx * 2,
		height: h * (1 + 2 * grow) + ry * 2 + (actor.kind === 'drip' ? actor.drop : 0),
	};
};

export const actorsOf = (input: Input): Actor[] => {
	const { scene, page, canvas } = input;
	const unit = input.canvas.height / 1080;
	const free: Partial<Record<'sky' | 'corner' | 'left' | 'right' | 'over' | 'below', Rect>> = places(input);
	// as Background.svelte fits it
	const crowns = canvas.height / 2 + (TREETOPS - 540) * Math.max(canvas.width / 1920, canvas.height / 1080);
	const pick = (): Actor[] => {
		if (page.kind === 'spread') {
			const { sky, corner } = free as { sky: Rect; corner: Rect };
			return scene === 'mg' ? [...mainPage(sky, page.frame, unit, crowns), ...visitor(page, unit)] : scene === 'headcount' ? [...morning(sky, unit), ...garden(corner, unit)] : [...night(sky), ...candle(corner)];
		}
		const { left, right, over, below } = free as Record<'left' | 'right' | 'over' | 'below', Rect>;
		if (scene === 'mg') {
			return [
				upright(page, canvas),
				{ kind: 'turn', keys: ['maPiece_sun'], ...at(left, 0.44, 0.42), ...MID, h: fit('maPiece_sun', left.width * 0.8, left.height * 0.82), period: 26 },
				{ kind: 'sway', keys: ['maPiece_cloud2'], ...at(left, 0.5, 0.8), ...MID, h: fit('maPiece_cloud2', left.width * 0.6, left.height * 0.34), rx: left.width * 0.19, period: 9, phase: 0 },
				{ kind: 'swing', keys: ['maPiece_vine2'], x: right.x + right.width * 0.74, y: 0, ax: 0.5, ay: 0, h: fit('maPiece_vine2', right.width * 0.44, right.height * 0.94), amp: 4, period: 4.6 },
				{ kind: 'hover', keys: ['maPiece_bee_up', 'maPiece_bee_down'], ...at(right, 0.27, 0.5), ...MID, h: Math.min(right.width * 0.28, right.height * 0.3), rx: right.width * 0.12, ry: right.height * 0.1, period: 6 },
			];
		}
		if (scene === 'headcount') {
			const room = (place: Rect) => Math.min(place.height * 2, place.width);
			const air = [over, right, below].reduce((best, place) => (room(place) > room(best) ? place : best));
			return [{ kind: 'hover', keys: ['maPiece_moth_up', 'maPiece_moth_down'], ...at(air, 0.5, 0.5), ...MID, h: Math.min(air.height * 0.72, air.width * 0.3, 46), rx: air.width * 0.3, ry: air.height * 0.08, period: 11 }];
		}
		return [
			{ kind: 'glimmer', keys: ['maPiece_moon'], ...at(right, 0.5, 0.42), ...MID, h: fit('maPiece_moon', right.width * 0.8, right.height * 0.6), period: 5, phase: 0, dim: 0, grow: 0.1 },
			{ kind: 'glimmer', keys: ['maPiece_star1'], ...at(left, 0.35, 0.28), ...MID, h: fit('maPiece_star1', left.width * 0.34, left.height * 0.4), period: 2.3, phase: 0, dim: 0.6, grow: 0.24 },
			{ kind: 'glimmer', keys: ['maPiece_star2'], ...at(left, 0.68, 0.7), ...MID, h: fit('maPiece_star2', left.width * 0.38, left.height * 0.42), period: 2.9, phase: 0.4, dim: 0.6, grow: 0.24 },
		];
	};
	return pick().filter((actor) => actor.h >= (actor.kind === 'drip' ? 3 : actor.kind === 'flicker' ? 12 : LEAST));
};
