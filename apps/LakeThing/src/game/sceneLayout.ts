import { TALL } from './cabinet';
import type { PageLayout, Rect, Scene } from './pageLayout';
import { CURTAIN_SIDES } from './curtainSides';
import { DAWN_DOOR, PANE, SCENE_ART, type PieceName } from './sceneArt';

/**
 * What moves by itself behind the board (house rule C2), in canvas px: where each thing is on this page, and where it has got to at any
 * moment. The page's picture is an empty room; everything here lies on it. One pure function each, plain node loads this file
 * (design/check_scene_layout.mjs counts what of it can be seen at every shape of window).
 *
 * A wide page has the places of art/ORDERS.md 3 (shares of the 1920 x 1080 picture, that fills the page and is cut at the sides): `wide`. Where
 * the margin beside the board is narrower than that the things come closer together, and what has no room is not there. An upright one
 * has its room over the wall, beside the bar, or in the strip of floor between the board and the bar.
 */
type Size = { width: number; height: number };
export type SceneThing =
	| PieceName
	/** drawn by the program: flat patches. The sun on the floor, the sky in the window at night */
	| 'patch_day'
	| 'patch_night'
	/** the picture of components/WinPieces.svelte: one more dowel than there should be */
	| 'dowel';
export type Actor = {
	id: string;
	thing: SceneThing;
	/** canvas px of the point `ax`, `ay` of its picture */
	x: number;
	y: number;
	w: number;
	h: number;
	ax: number;
	ay: number;
	/** what it is one with, for whoever counts: a house rule asks for things that move, not for pictures */
	as: string;
	/** `always`: it can be seen moving whenever one looks. `now`: now and then, or when something happens */
	moves: 'always' | 'now' | 'never';
	how: How;
	/** an upright page of a tall phone: it lies on the low wall's floor, in front of it */
	front?: boolean;
	/** seen in here only: the hole of a window */
	clip?: Rect;
	/** hangs from the ceiling, and comes down with it (components/Background.svelte): so many px at the most, or it would be behind the plate or the lead */
	hangs?: number;
	/** light on the wall: gone as soon as the ceiling that comes down gets to it */
	onWall?: boolean;
	/** in the sky over the open roof */
	sky?: boolean;
	tint?: number;
};
/** the way it moves; `n`: which one of several it is, 0 to 1; `span`: how far it goes, px */
export type How =
	| { kind: 'still' }
	| { kind: 'lamp'; by: number; seconds: number; round?: number }
	| { kind: 'picture' }
	| { kind: 'curtain' }
	| { kind: 'daylight' }
	| { kind: 'leaves' }
	| { kind: 'standlamp' }
	| { kind: 'roll'; span: number; seconds: number; every: number }
	| { kind: 'drift'; span: number; seconds: number; n: number }
	| { kind: 'moonlight'; seconds: number; n: number }
	| { kind: 'fall'; span: number; seconds: number; n: number }
	/** `fades`: light does, a cloud does not */
	| { kind: 'creep'; span: number; seconds: number; fades?: boolean }
	| { kind: 'glow' };

/** what has happened on the page: seconds since the last knock on the wall and how hard it was, since the last spin began */
export type Signals = { knock: number; hard: number; spun: number };
export const CALM: Signals = { knock: Infinity, hard: 0, spun: Infinity };
export type Pose = { dx: number; dy: number; rotation: number; sx: number; sy: number; alpha: number; /** the curtain: 0 to 2, which of its drawings */ bend: number };

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = (u: number) => u * u * (3 - 2 * u);
const mod = (v: number, m: number) => ((v % m) + m) % m;
/** one gust: the curtain fills slowly, hangs in the air and falls back quicker. 0 to 1 */
const GUST = 8;
const gust = (t: number) => {
	const u = mod(t, GUST) / GUST;
	return u < 0.55 ? smooth(u / 0.55) : 1 - smooth((u - 0.55) / 0.45);
};
/** how much of the moon is free, 0 to 1: `u` is where the large cloud is on its way */
const open = (u: number) => clamp(Math.abs(u - 0.5) * 2.3 - 0.1);

export const poseOf = (how: How, t: number, { knock, hard, spun }: Signals = CALM): Pose => {
	const pose: Pose = { dx: 0, dy: 0, rotation: 0, sx: 1, sy: 1, alpha: 1, bend: 0 };
	switch (how.kind) {
		case 'lamp': {
			const after = knock < 6 ? hard * 4.5 * Math.exp(-0.9 * knock) * Math.sin((TAU * knock) / 1.5) : 0;
			pose.rotation = (how.by * Math.sin((TAU * t) / how.seconds) + after) * DEG;
			// at dawn it goes round: nearer, away, on a small circle
			if (how.round) pose.sy = 1 + how.round * Math.cos((TAU * t) / how.seconds);
			break;
		}
		case 'picture': {
			// put straight for every spin, and two seconds later it slips again
			const HANGS = 7;
			const u = clamp((spun - 2) / 0.45);
			pose.rotation = HANGS * DEG * (spun < 0.12 ? 1 - spun / 0.12 : spun < 2 ? 0 : u < 1 ? 1.12 * smooth(u) : 1);
			break;
		}
		case 'curtain':
			pose.bend = 2 * gust(t);
			break;
		case 'daylight':
			// the further the curtain is out of the way, the more sun there is on the floor
			pose.sx = 0.72 + 0.28 * gust(t - 0.2);
			pose.alpha = 0.55 + 0.45 * gust(t - 0.2);
			break;
		case 'leaves':
			pose.rotation = (3 - 6 * gust(t - 0.35) + 0.7 * Math.sin((TAU * t) / 1.9)) * DEG;
			break;
		case 'standlamp': {
			// over slowly, and up with a snap: never twice after the same time
			const [a, b, c] = [6, 9, 7.5];
			const at = mod(t, a + b + c);
			const [begun, long] = at < a ? [0, a] : at < a + b ? [a, b] : [a + b, c];
			const [since, left] = [at - begun, begun + long - at];
			const up = 0.14;
			const over = clamp((since - 0.6) / (long - 0.6 - up)) ** 1.5;
			pose.rotation = 4 * DEG * (left < up ? smooth(left / up) : over) - (since < 0.6 ? 1.3 * DEG * Math.exp(-7 * since) * Math.sin(since * 24) : 0);
			break;
		}
		case 'roll': {
			// there and back when it has the whole strip, else through once and gone
			const u = mod(t, how.every) / how.seconds;
			const way = how.every > how.seconds * 2 ? clamp(u) : u < 1 ? smooth(u) : 1 - smooth(clamp(u - 1));
			pose.dx = way * how.span;
			pose.rotation = way * 7 * Math.PI * Math.sign(how.span);
			pose.alpha = how.every > how.seconds * 2 && u >= 1 ? 0 : 1;
			break;
		}
		case 'drift':
			pose.dx = (mod(t / how.seconds + how.n, 1) - 0.5) * how.span;
			break;
		case 'moonlight': {
			const free = open(mod(t / how.seconds + how.n, 1));
			pose.sx = 0.5 + 0.5 * free;
			pose.alpha = 0.3 + 0.7 * free;
			break;
		}
		case 'fall': {
			const u = mod(t / how.seconds + how.n, 1);
			pose.dy = u * how.span;
			pose.dx = Math.sin(TAU * (t / 4.3 + how.n * 3)) * how.span * 0.035;
			pose.rotation = TAU * (t / (7 + 5 * how.n)) * (how.n > 0.5 ? 1 : -1);
			pose.alpha = clamp(u * 8) * clamp((1 - u) * 5);
			break;
		}
		case 'creep':
			pose.dx = how.span * Math.sin((TAU * t) / how.seconds);
			if (how.fades) pose.alpha = 0.75 + 0.25 * Math.cos((TAU * t) / how.seconds);
			break;
		case 'glow':
			pose.sx = pose.sy = 1 + 0.025 * Math.sin((TAU * t) / 5);
			break;
	}
	return pose;
};

const box = (x: number, y: number, width: number, height: number): Rect => ({ x, y, width, height });
/** the same colour at night and at dawn for what is painted by day */
export const TINT = { hold: 0x8f9aa6, big: 0xc4c0c2 } as const;

/** where the painted floor begins in the wide pictures, share of their height: under the skirting, which is the lowest of the three rooms' */
const GROUND = 0.812;
/** ... and how far over it a figure's feet stand, heights of the figure */
const STANDS = 0.04;
/**
 * The pictures cover the page. A window wider than they are cuts them above and below, and more of it below than the bar hides: the lead would stand on
 * the wall. So much the whole room is moved up, px, until the floor is under the lead's feet, or the picture's lower edge is the page's.
 */
export const roomUp = ({ lead, behind }: Pick<PageLayout, 'lead' | 'behind'>, { width, height }: Size) => {
	const cut = (width * 9) / 16 - height;
	if (cut <= 0 || !lead || behind) return 0;
	const ground = height / 2 + (GROUND - 0.5) * (height + cut);
	return Math.max(0, Math.min(cut / 2, ground + STANDS * lead.height - (lead.y + lead.height)));
};
/** TALLER THAN THE DOOR: px its wall has come down, `at` heights of the picture (game/tallWall.ts). What the room was moved up is made good on the way, or
 *  the ceiling would come into sight two steps later than elsewhere */
export const wallDown = (at: number, height: number, up: number) => at * height + Math.min(up, at * height);

export type On = { scene: Scene; page: PageLayout; canvas: Size; /** every piece of the bar (components/ui/mummyBarGeometry.ts barOn) */ bar: readonly Rect[] };
export const actorsOf = ({ scene, page, canvas, bar }: On): Actor[] => {
	const { width: W, height: H } = canvas;
	const { frame, lake, cell, logo, spins, clock } = page;
	const tall = H > W;
	const k = tall ? Math.max(W / 1080, H / 1920) : Math.max(W / 1920, H / 1080);
	const X = (share: number) => W / 2 + (share - 0.5) * 1920 * k;
	const Y = (share: number) => H / 2 + (share - 0.5) * 1080 * k - roomUp(page, canvas);
	const out: Actor[] = [];
	const add = (id: string, thing: SceneThing, x: number, y: number, size: { w: number; h: number; ax: number; ay: number }, scale: number, rest: Pick<Actor, 'as' | 'moves' | 'how'> & Partial<Actor>) =>
		out.push({ id, thing, x, y, w: size.w * scale, h: size.h * scale, ax: size.ax, ay: size.ay, ...rest });
	const art = (name: PieceName) => SCENE_ART[name];
	/** a lamp by its cord, its shade `foot` px down the page at the lowest */
	const lamp = (x: number, foot: number, scale: number) => {
		const h = art('day_lamp').h * scale;
		const how: How = scene === 'mg' ? { kind: 'lamp', by: 2, seconds: 5.2 } : scene === 'hold' ? { kind: 'lamp', by: 1.5, seconds: 3.4 } : { kind: 'lamp', by: 1.6, seconds: 7, round: 0.02 };
		const y = Math.min(0, foot - h * 1.02);
		add('lamp', 'day_lamp', x, y, art('day_lamp'), scale, { as: 'lamp', moves: 'always', how, hangs: Math.max(0, foot - h * 1.02 - y), tint: scene === 'mg' ? undefined : TINT[scene] });
	};
	/** the window with the curtain on its left side; `x`: its middle */
	const dayWindow = (x: number, y: number, scale: number) => {
		add('window', 'day_window', x, y, art('day_window'), scale, { as: 'window', moves: 'never', how: { kind: 'still' } });
		add('curtain', 'day_curtain1', x - art('day_window').w * 0.2 * scale, y + 6 * scale, art('day_curtain1'), scale, { as: 'curtain', moves: 'always', how: { kind: 'curtain' } });
	};
	/** the window with the night in it */
	const nightWindow = (x: number, y: number, scale: number) => {
		const hole = art('night_window');
		const [w, h] = [hole.w * scale, hole.h * scale];
		const clip = box(x - w / 2 + w * PANE.x, y + h * PANE.y, w * PANE.width, h * PANE.height);
		const inside = { clip, as: 'the night outside' } as const;
		const still = { ...inside, moves: 'never', how: { kind: 'still' } } as const;
		// the openings are holes: without a sky the room's own wall would be seen through them
		out.push({ id: 'night', thing: 'patch_night', x: clip.x, y: clip.y, w: clip.width, h: clip.height, ax: 0, ay: 0, ...still });
		// a cloud over a small window is never a thread
		const [far, near] = [Math.max(scale, THICK / art('night_cloud1').h), Math.max(scale, THICK / art('night_cloud2').h)];
		add('moon', 'night_moon', x + w * 0.2, y + h * 0.24, art('night_moon'), scale, still);
		add('cloud1', 'night_cloud1', x, y + h * 0.26, art('night_cloud1'), far, { ...inside, moves: 'always', how: { kind: 'drift', span: w + art('night_cloud1').w * far, seconds: CLOUD, n: 0.2 } });
		add('cloud2', 'night_cloud2', x, y + h * 0.13, art('night_cloud2'), near, { ...inside, moves: 'always', how: { kind: 'drift', span: -(w + art('night_cloud2').w * near), seconds: 31, n: 0.6 } });
		const block = art('night_block');
		// the house across the way comes up from under the sill; its lit windows are put on it by components/SceneLife.svelte
		add('block', 'night_block', x - w * 0.02, y + h * 0.42, block, scale * 1.02, still);
		add('window', 'night_window', x, y, hole, scale, { as: 'window', moves: 'never', how: { kind: 'still' } });
	};
	/** a flat patch of light, as wide as `w` at its widest */
	const patch = (thing: 'patch_day' | 'night_light' | 'dawn_light', area: Rect, front = false, onWall = false) => {
		const how: How = thing === 'patch_day' ? { kind: 'daylight' } : thing === 'night_light' ? { kind: 'moonlight', seconds: CLOUD, n: 0.2 } : { kind: 'creep', span: area.width * 0.12, seconds: 20, fades: true };
		const size = thing === 'dawn_light' ? area.width * 0.76 : area.width;
		out.push({ id: 'light', thing, x: area.x + area.width / 2, y: area.y, w: size, h: area.height, ax: 0.5, ay: 0, as: 'light', moves: 'always', how, front, onWall });
	};
	const chips = (areas: readonly Rect[]) =>
		([1, 2, 3, 4] as const).forEach((n) => {
			const area = areas[n % areas.length];
			const name = `dawn_chip${n}` as const;
			const scale = Math.min(k * (0.62 + 0.1 * n), area.width / (art(name).w * 1.5));
			const span = area.height;
			add(`chip${n}`, name, area.x + area.width * [0.68, 0.3, 0.32, 0.72][n - 1], area.y, art(name), scale, { as: 'plaster', moves: 'always', how: { kind: 'fall', span, seconds: 15 + 3 * n, n: [0.12, 0.62, 0.37, 0.87][n - 1] } });
		});
	const sky = (cloud1: { x: number; y: number }, cloud2: { x: number; y: number }, sun: { x: number; y: number }, scale: number) => {
		const above = { sky: true } as const;
		add('sun', 'dawn_sun', sun.x, sun.y, art('dawn_sun'), scale, { ...above, as: 'sun', moves: 'always', how: { kind: 'glow' } });
		add('cloud1', 'dawn_cloud1', cloud1.x, cloud1.y, art('dawn_cloud1'), scale, { ...above, as: 'clouds', moves: 'always', how: { kind: 'creep', span: 34 * k, seconds: 26 } });
		add('cloud2', 'dawn_cloud2', cloud2.x, cloud2.y, art('dawn_cloud2'), scale, { ...above, as: 'clouds', moves: 'always', how: { kind: 'creep', span: -44 * k, seconds: 19 } });
	};

	const plate = spins ?? logo;
	/** px between two things, and between a thing and the page's edge */
	const gap = 5 + 4 * k;
	if (!tall) {
		// ── landscape: the two margins ───────────────────────────────────────────────────────────────────────────
		const right = frame.x + frame.width;
		const margin = W - right;
		const floor = (page.barTop ?? H) - 4;
		const head = page.lead ? page.lead.y : floor;
		const wideLamp = art('day_lamp').w;
		// beside the clock, not through it, where the margin is so narrow that the lamp is no longer where the picture has it; and on a page as
		// high as 4:3, which cuts an eighth off either side of the picture, further in than the 16 % where it would be cut through
		const lampScale = Math.min(k, (frame.x - gap * 2) / (wideLamp * 1.12), (head - 4) / (art('day_lamp').h * 0.56));
		const lampX = clamp(X(0.125), Math.max(gap + wideLamp * lampScale * 0.56, clock.name ? 0 : 20 + clock.font * 2.4 + gap * 1.8, W / H < 1.5 ? X(0.165) : 0), frame.x - gap - wideLamp * lampScale * 0.56);
		if (lampScale > 0.18) lamp(lampX, head - 6, lampScale);
		if (scene === 'mg') {
			const nail = art('day_picture');
			const y = Math.max(clock.bottom + 5, Y(0.045));
			// beside the cord; in a low window, where the lamp hangs as high as the picture, beside its shade. Its corner swings towards the cord as it slips
			const lampFoot = Math.min(0, head - 6 - art('day_lamp').h * lampScale * 1.02) + art('day_lamp').h * lampScale;
			const placed = (scale: number) => {
				const beside = y + nail.h * scale > lampFoot - art('day_lamp').h * lampScale * 0.42 ? wideLamp * lampScale * 0.5 : 0;
				const reach = (nail.w / 2 + nail.h * 0.14) * scale;
				return { from: lampX + beside + gap * 1.4 + reach, reach };
			};
			const whole = Math.min(k, 1);
			const room = frame.x - gap - placed(0).from;
			const scale = Math.min(whole, Math.max(whole * 0.7, room / (nail.w + nail.h * 0.28)));
			const { from, reach } = placed(scale);
			const x = Math.max(from, X(0.175));
			if (x + reach < frame.x - gap + 1 && Y(0.04) + nail.h * scale < head) add('picture', 'day_picture', x, y, nail, scale, { as: 'picture', moves: 'now', how: { kind: 'picture' } });
		}
		const top = Math.max(plate ? plate.y + plate.height + gap : clock.bottom + gap, Y(scene === 'mg' ? 0.24 : 0.46));
		const high = floor - top;
		if (scene === 'mg') {
			const [stand, pane, pot, leaves] = [art('day_standlamp'), art('day_window'), art('day_pot'), art('day_leaves')];
			/** as far as it reaches to a side when it leans, leaning leaves with their 2 % beside it, and those to the other side */
			const [LEANS, BESIDE, BEFORE] = [102, 84, 108];
			/** the lamp on its head and the rest, side by side; else without it */
			const both = Math.min(k, (margin - gap * 2) / (LEANS * 2 + BESIDE + BEFORE), high / (pane.h + leaves.h + pot.h + 6));
			const withStand = both > k * 0.72;
			const s = withStand ? both : Math.min(k, (margin - gap * 2) / (pane.w * 1.06), high / (pane.h + leaves.h + pot.h + 6));
			if (s > 0.16) {
				const standX = Math.min(X(0.91), W - gap - LEANS * s);
				const x = withStand ? clamp(X(0.82), right + gap + (pane.w * s) / 2, standX - (LEANS + BESIDE) * s) : right + margin / 2;
				dayWindow(x, top, s);
				const foot = floor;
				const potX = withStand ? clamp(X(0.805), right + gap + BEFORE * s, standX - (LEANS + BESIDE) * s) : x + 4 * s;
				add('leaves', 'day_leaves', potX + 6 * s, foot - pot.h * s * 0.94, leaves, s, { as: 'leaves', moves: 'always', how: { kind: 'leaves' } });
				add('pot', 'day_pot', potX, foot, pot, s, { as: 'pot', moves: 'never', how: { kind: 'still' } });
				if (withStand) add('standlamp', 'day_standlamp', standX, foot, stand, Math.min(s, high / stand.h), { as: 'stand lamp', moves: 'always', how: { kind: 'standlamp' } });
			}
			// one dowel too many goes past on the floor
			const size = 60 * k;
			out.push({ id: 'dowel', thing: 'dowel', x: W + size, y: floor - size * 0.4, w: size, h: size, ax: 0.5, ay: 0.5, as: 'dowel', moves: 'now', how: { kind: 'roll', span: -(margin + size * 2), seconds: 3.4, every: 10 } });
		} else if (scene === 'hold') {
			const pane = art('night_window');
			const light = art('night_light');
			const s = Math.min(k, (margin - gap * 2) / (pane.w * 1.1), high / (pane.h + light.h * 0.55));
			if (s > 0.16) {
				const x = clamp(X(0.82), right + gap + (pane.w * s) / 2, W - gap - (pane.w * s) / 2);
				nightWindow(x, top, s);
				const from = top + pane.h * s + gap;
				const w = Math.min(light.w * s, margin - gap * 2);
				patch('night_light', box(clamp(x - w / 2, right + gap, W - gap - w), from, w, Math.min(light.h * s, floor - from)));
			}
		} else {
			// they come down on both sides, from the ceiling to the lead's head and as far as the plate leaves room
			chips([box(gap, 0, frame.x - gap * 2, Math.max(head, H * 0.3)), box(right + gap, plate ? plate.y + plate.height : 0, margin - gap * 2, H * 0.62 - (plate ? plate.y + plate.height : 0))]);
			// the morning comes in at a window nobody sees, and lies on one thing: on the floor, or, in a low window, on the wall on the wider side of the door
			const light = art('dawn_light');
			const ground = Y(DAWN_DOOR.floor) + 3;
			const [before, behind] = [box(right + gap, top, X(DAWN_DOOR.from) - right - gap * 2, ground - top), box(X(DAWN_DOOR.to) + gap, top, W - X(DAWN_DOOR.to) - gap * 2, ground - top)];
			if (floor - ground >= 22) {
				const h = Math.min(light.h * k * 0.6, floor - ground);
				const w = Math.min(light.w * k * 1.3, margin - gap * 2, h * 5);
				patch('dawn_light', box(clamp(X(0.86) - w / 2, right + gap, W - gap - w), ground, w, h));
			} else {
				const side = before.width > behind.width ? before : behind;
				const w = Math.min(light.w * k, side.width);
				const h = Math.min(light.h * k, w * 1.1, side.height * 0.7);
				if (w >= 26) patch('dawn_light', box(side.x + (side.width - w) / 2, ground - h - 8 * k, w, h), false, true);
			}
			const s = Math.min(k, margin / 330);
			const gone = logo ? logo.y + logo.height : 0;
			// the sun over the neighbour's shoulder, the small cloud between the logo and the plate
			sky({ x: frame.x * 0.42, y: H * 0.085 }, { x: right + margin * 0.55, y: (gone + (spins?.y ?? gone + H * 0.2)) / 2 }, { x: frame.x - gap - 85 * s, y: Math.max(H * 0.2, head * 0.62) }, s);
		}
		return out;
	}

	// ── upright ──────────────────────────────────────────────────────────────────────────────────────────────────
	const column = page.kind === 'column';
	/** what is free over the wall: right of the lead and over the logo or the plate; on a short page, on either side of that and down to the
	 *  outlines, or in TALLER THAN THE DOOR down to the cabinet */
	const down = column ? (plate ? plate.y - gap : lake.y) : lake.y + lake.height - (scene === 'big' ? TALL.height + TALL.full + 0.03 : 1.06) * cell;
	const from = column && page.behind ? page.behind.shown.x + page.behind.shown.width + gap : clock.font * 2.8 + gap;
	const split = column || !plate ? from + (W - from) * 0.46 : plate.x - gap;
	const left = box(from, 0, split - from, down);
	const after = column || !plate ? split + gap : plate.x + plate.width + gap;
	const over = box(after, 0, W - gap - after, down);
	const lampScale = Math.min(k, over.width / (art('day_lamp').w * 1.12), down / (art('day_lamp').h * 0.62));
	/** beside the bar, from the board to the foot of the page */
	const [x0, x1] = [Math.min(...bar.map(({ x }) => x)), Math.max(...bar.map(({ x, width }) => x + width))];
	const under = frame.y + frame.height + gap;
	const [near, far] = [box(gap, under, x0 - gap * 2, H - gap - under), box(x1 + gap, under, W - x1 - gap * 2, H - gap - under)];
	const beside = Math.min(near.width, far.width) >= 52 && near.height > 90;
	/** the strip of floor between the board and the bar */
	const strip = box(gap, under, W - gap * 2, Math.min(...bar.map(({ y }) => y)) - under - 2);
	const floors = strip.height >= 14;
	// a short phone has neither: there the light falls on the wall over the board, beside the lamp
	const short = !beside && !floors;
	const onWall = box(over.x, 0, over.width * 0.46, down);
	// LEAVE IT UP on such a page: over its plate the night would be a stamp. The window hangs beside the plate, down to the low wall, the lamp
	// where the window is by day, and the light falls between the two
	const aside = short && scene === 'hold' && plate ? box(plate.x + plate.width + gap, 5, W - plate.x - plate.width - gap * 2, (page.behind?.rail.y ?? lake.y) - 10) : null;
	const lampX = aside ? left.x + left.width * 0.45 : over.x + over.width * (short ? 0.77 : column ? 0.55 : 0.6);
	if (lampScale > 0.12) lamp(lampX, down, lampScale);

	if (scene === 'mg') {
		const nail = art('day_picture');
		const scale = Math.min(k, (left.width * 0.7) / nail.w, (down * 0.6) / nail.h);
		if (short) {
			// ... and the window takes the place of the picture
			const pane = art('day_window');
			dayWindow(left.x + left.width * 0.46, 4, Math.min(k, left.width / (pane.w * 1.3), (down - 8) / (pane.h * 1.06)));
		} else if (scale > 0.2) add('picture', 'day_picture', left.x + left.width * 0.5, Math.max(5, down * 0.22), nail, scale, { as: 'picture', moves: 'now', how: { kind: 'picture' } });
		if (beside) {
			const stand = art('day_standlamp');
			const s = Math.min(k, (far.width * 0.86) / stand.w, far.height / stand.h);
			add('standlamp', 'day_standlamp', far.x + far.width / 2, far.y + far.height, stand, s, { as: 'stand lamp', moves: 'always', how: { kind: 'standlamp' } });
			const [pot, leaves] = [art('day_pot'), art('day_leaves')];
			const p = Math.min(k, near.width / (leaves.w * 1.12), near.height / (pot.h + leaves.h));
			const x = near.x + near.width * 0.5 + leaves.w * p * 0.3;
			add('leaves', 'day_leaves', x, near.y + near.height - pot.h * p * 0.94, leaves, p, { as: 'leaves', moves: 'always', how: { kind: 'leaves' } });
			add('pot', 'day_pot', Math.min(x, near.x + near.width - (pot.w * p) / 2), near.y + near.height, pot, p, { as: 'pot', moves: 'never', how: { kind: 'still' } });
		}
		if (floors) {
			patch('patch_day', box(strip.x + strip.width * 0.5, strip.y, strip.width * 0.42, strip.height), column);
			const size = Math.min(strip.height * 0.98, 70 * k);
			out.push({ id: 'dowel', thing: 'dowel', x: strip.x + size, y: strip.y + strip.height - size * 0.5, w: size, h: size, ax: 0.5, ay: 0.5, as: 'dowel', moves: 'always', how: { kind: 'roll', span: strip.width - size * 2, seconds: 9, every: 18 }, front: column });
		}
		if (short) patch('patch_day', onWall);
	} else if (scene === 'hold') {
		const pane = art('night_window');
		// over the wall of a tablet it would be behind the cabinets: there it is beside the bar, over the skirting board
		const [room, y, high] = aside ? [aside, aside.y, aside.height] : beside ? [near, near.y + gap, H / 2 + 0.28 * 1920 * k - near.y - gap * 1.8] : [left, 4, down - 8];
		const s = Math.min(k, room.width / (pane.w * 1.04), high / pane.h);
		if (s > 0.16) nightWindow(room.x + room.width / 2, y, s);
		if (beside) patch('night_light', box(far.x, far.y + far.height * 0.1, far.width, Math.min(far.height * 0.8, far.width * 1.6)));
		else if (floors) patch('night_light', box(strip.x + strip.width * 0.5, strip.y, strip.width * 0.42, strip.height), column);
		else if (aside) {
			const lit = lampX + (art('day_lamp').w * lampScale) / 2 + gap;
			patch('night_light', box(lit, 0, Math.min(over.width * 0.46, aside.x - gap - lit), down));
		}
	} else {
		chips(beside ? [box(left.x, 0, left.width, down), far, box(over.x, 0, over.width, down), near] : [left, over]);
		const ground = Math.max(far.y, H / 2 + (DAWN_DOOR.floor - 0.5) * 1920 * k + 4);
		if (beside) patch('dawn_light', box(far.x, ground, far.width, Math.min(far.y + far.height - ground, far.width * 1.2)));
		else if (floors) patch('dawn_light', box(strip.x + strip.width * 0.4, strip.y, strip.width * 0.5, strip.height), column);
		// on the wall, until the ceiling comes down to it (components/SceneLife.svelte)
		else patch('dawn_light', box(left.x, 2, left.width, down - 2), false, true);
		sky({ x: left.x + left.width * 0.45, y: down * 0.55 }, { x: over.x + over.width * 0.35, y: down * 0.25 }, { x: over.x + over.width * 0.55, y: down * 0.6 }, Math.min(k * 0.8, over.width / 260));
	}
	return out;
};
/** how long the large cloud takes over the window: the moon's light on the floor goes with it */
const CLOUD = 24;
/** px a cloud is thick at the least */
const THICK = 11;
/** the share of the picture over the wall that is roof and loft, from its lower edge: over that is the sky */
export const LOFT = 0.58;

/** the page's own px a pose moves the picture's corners to */
const cornersAt = (actor: Actor, pose: Pose) => {
	const [cos, sin] = [Math.cos(pose.rotation), Math.sin(pose.rotation)];
	return [[0, 0], [1, 0], [1, 1], [0, 1]].map(([u, v]) => {
		const [x, y] = [(u - actor.ax) * actor.w * pose.sx, (v - actor.ay) * actor.h * pose.sy];
		return { x: actor.x + pose.dx + x * cos - y * sin, y: actor.y + pose.dy + x * sin + y * cos };
	});
};
/** how far the curtain's corner goes from the first of its drawings to the last, share of its width */
const HEM = CURTAIN_SIDES[2].foot[CURTAIN_SIDES[2].foot.length - 1][0] - CURTAIN_SIDES[0].foot[CURTAIN_SIDES[0].foot.length - 1][0];
/** every place it gets to in a minute and a half with nothing happening, and how far its furthest corner goes between two moments: px */
export const reachOf = (actor: Actor, signals = CALM) => {
	let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];
	const span = [0, 1, 2, 3].map(() => ({ x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity }));
	let bend = 0;
	for (let t = 0; t < 90; t += 0.1) {
		const pose = poseOf(actor.how, t, signals);
		bend = Math.max(bend, pose.bend);
		if (pose.alpha < 0.05) continue;
		cornersAt(actor, pose).forEach(({ x, y }, i) => {
			[x0, y0, x1, y1] = [Math.min(x0, x), Math.min(y0, y), Math.max(x1, x), Math.max(y1, y)];
			span[i] = { x0: Math.min(span[i].x0, x), x1: Math.max(span[i].x1, x), y0: Math.min(span[i].y0, y), y1: Math.max(span[i].y1, y) };
		});
	}
	const goes = Math.max(...span.map((one) => Math.hypot(one.x1 - one.x0, one.y1 - one.y0)), (bend / 2) * HEM * actor.w);
	return { ...box(x0, y0, x1 - x0, y1 - y0), goes };
};
/** where it stands at one moment, upright box: canvas px */
export const boxAt = (actor: Actor, t: number): Rect => {
	const corners = cornersAt(actor, poseOf(actor.how, t));
	const [xs, ys] = [corners.map(({ x }) => x), corners.map(({ y }) => y)];
	return box(Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
};
/** what lies in front of the room behind: canvas px. The lead as wide as it is drawn */
export const takenBy = ({ scene, page, canvas, bar }: On): Record<string, Rect> => {
	const { frame, logo, spins, lead, behind, clock, lake, cell } = page;
	const wide = scene === 'mg' ? { width: 0.32, height: 1 } : { width: 0.47, height: 0.82 };
	const figure = lead && (behind ? behind.shown : box(lead.foot - (wide.width * lead.height) / 2, lead.y + lead.height * (1 - wide.height), wide.width * lead.height, wide.height * lead.height));
	return {
		board: frame,
		...(logo ? { logo } : {}),
		...(spins ? { plate: spins } : {}),
		...(figure ? { lead: figure } : {}),
		...(scene === 'big' ? { cabinet: box(lake.x, lake.y + lake.height - TALL.height * cell, lake.width, TALL.height * cell) } : {}),
		clock: box(0, 0, clock.name ? 20 + (300 * clock.font) / 24 : clock.font * 2.8, clock.bottom),
		...Object.fromEntries(bar.map((piece, i) => [`bar ${i}`, piece])),
		...(behind ? { 'low wall': box(0, behind.rail.y, canvas.width, canvas.height - behind.rail.y) } : {}),
	};
};
