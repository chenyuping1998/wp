<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookMech, BookMechStep } from '../game/typesBookEvent';

	export type MechStageApi = {
		land: (cell: Position, delay: number) => void;
		go: (steps: BookMechStep[], free: boolean, onCell: (p: Position) => void, onSpin: () => void) => Promise<void>;
		arrive: (mech: BookMech, onCell: (p: Position) => void) => Promise<void>;
		set: (mech: BookMech | null) => void;
		/** a free spin starts: it braces as the reels run behind it */
		brace: () => void;
		/** its multiplier plate fires at a line's amount, `delay` s from now (WinLines draws the bolt) */
		shoot: (delay: number) => void;
		spinEnd: () => void;
		clear: () => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS, BOARD_SIZES, ROBOT, SYMBOL_HEIGHT, SYMBOL_WIDTH, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, clamp01, smooth } from '../game/featureStage';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { HERO_IDS, type HeroId } from '../game/featureRules';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { crewSheetKey } from '../game/crewSheets';
	import { joltBoard } from '../game/boardJolt.svelte';
	import { mechSpot } from '../game/mechSpot';
	import { DIM_LOOK, boardLook } from '../game/boardLook';
	import { musicClock } from '../game/musicClock';
	import { MECH_BODY, MECH_FRAMES } from '../game/mechSheets';
	import { stageNow } from '../game/stageNow';
	import { MECH_FX, type MechFx } from '../game/mechFx';
	import type { SfxName } from './Sound.svelte';

	/**
	 * Mecha Squad's robot (SPEC §3, animation brief): drawn cel by cel, moved in whole art px over the symbols.
	 *
	 *   land     it comes down with reel 3, or from the gantry as the free games open
	 *   go       the pilot's order lights its chest; it walks to the nearest core cell by cell (sideways on foot, up and
	 *            down in hops) and every cell it steps on is pressed into a WILD plate; from the cell before, it draws the
	 *            core into its chest; the charge lamps fill; enough of them and it grows: the pilot
	 *            cuts in over the board, then 1 -> 2 cells by its own move (the rhino leaps and splits the floor, the
	 *            falcon dives in from over the board, the tortoise shells the cells it will stand on), 2 -> 3 the other two
	 *            robots fly in and the three merge; grown out, charge lifts the multiplier, the chest lamp fired up over
	 *            the board
	 *   no core  a short patrol step, without an order
	 *   lines    a winning run through its body: it cheers and its multiplier plate jumps
	 *
	 * Turbo runs the same drawings faster; none is skipped by design.
	 */
	type Props = { onready: (api: MechStageApi) => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const pick = (normal: number, turbo: number) => (stateBet.isTurbo ? turbo : normal);
	const snap = (v: number) => Math.round(v / U) * U;
	const texture = (key: string) => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		return found instanceof PIXI.Texture ? found : PIXI.Texture.EMPTY;
	};
	/** handed over ahead of its moment (`delay`), so it is heard on the beat and not on the frame after it */
	const say = (name: SfxName, volume = 0.8, rate = 1, delay = 0) => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay, act: true });
	/** seconds to the first point of the music's grid (1 beats, 2 eighths, 4 sixteenths) at least `min` away: what an act's hit is timed by */
	const onGrid = (min: number, perBeat: number) => (musicClock.next(min * 1000, perBeat) - performance.now()) / 1000;
	/** a hit on the beat is the strong one */
	const accent = (delay: number) => {
		const beat = musicClock.beatsAt(performance.now() + delay * 1000);
		return beat === null || Math.abs(beat - Math.round(beat)) < 0.1 ? 1 : 0.72;
	};
	const KIND = { R: 'rhino', F: 'falcon', T: 'tortoise' } as const;
	const kindOf = () => KIND[ROBOT[heroPick.hero] as keyof typeof KIND];
	const cue = (kind: 'command' | 'upgrade') => {
		context.stateGame.castReaction = { kind, seq: context.stateGame.castReaction.seq + 1 };
	};

	const INK = 0x240a0c;
	const CORE = [0x6a1a5c, 0xd0389c, 0xff94d4, 0xfdfdfd] as const;

	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	/** a cleared stage ends what was running: every step of an act checks the run it belongs to */
	let run = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});

	// ── layers ───────────────────────────────────────────────────────────────
	const shade = new PIXI.Graphics();
	const plates = new PIXI.Container();
	const back = new PIXI.Container();
	const robots = new PIXI.Container();
	const fx = new PIXI.Container();
	const badges = new PIXI.Container();
	const cutins = new PIXI.Container();
	/** what runs along the floor ends at the housing */
	const floor = new PIXI.Container();
	const floorEdge = new PIXI.Graphics().rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill(0xffffff);
	floor.mask = floorEdge;
	shade.alpha = 0;
	const glare = new PIXI.Graphics();
	glare.alpha = 0;

	/** one of the rendered effects (design/build_mecha_fx.mjs), its point at x, y */
	const play = async (name: MechFx, x: number, y: number, options?: { parent?: PIXI.Container; flip?: boolean; delay?: number; rate?: number }) => {
		const { parent = fx, flip = false, delay = 0, rate = pick(1, 2) } = options ?? {};
		const { frames, seconds } = MECH_FX[name];
		const s = new PIXI.Sprite(PIXI.Texture.EMPTY);
		s.scale.set(flip ? -U : U, U);
		s.position.set(snap(x), snap(y));
		parent.addChild(s);
		await animate(
			seconds / rate,
			(u) => {
				if (s.destroyed) return;
				const t = texture(`msFx_${name}${Math.min(frames - 1, Math.floor(u * frames))}`);
				s.texture = t;
				if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
			},
			delay,
		);
		if (!s.destroyed) s.destroy();
	};

	// ── the robot ────────────────────────────────────────────────────────────
	type Act = 'idle' | 'walk' | 'hop' | 'absorb' | 'land' | 'win' | 'grow' | 'power' | 'merge';
	type Robot = {
		at: BookMech;
		body: string;
		box: PIXI.Container;
		sprite: PIXI.Sprite;
		/** the same drawing again, added: its chest and armour flare */
		flare: PIXI.Sprite;
		flareTint: number;
		flareA: number;
		flip: 1 | -1;
		act: Act;
		/** drawing shown by a running act; idle counts for itself */
		frame: number;
		busy: boolean;
		wonAt: number;
		badge: PIXI.Container | null;
		lamps: PIXI.Graphics;
	};
	let robot: Robot | null = null;

	const bodyOf = (size: number) => (size >= 3 ? 'TI' : `${ROBOT[heroPick.hero]}${Math.max(1, size)}`);
	/** between its feet: the foot of its block of cells */
	const feet = (p: Position, size: number) => ({ x: (p.reel + size / 2) * SYMBOL_WIDTH, y: (p.row - 1 + size) * SYMBOL_HEIGHT - 2 * U });
	const cellsOf = (p: Position, size: number): Position[] =>
		Array.from({ length: size * size }, (_, i) => ({ reel: p.reel + (i % size), row: p.row + Math.floor(i / size) }));
	const inBody = (r: Robot, p: Position) => p.reel >= r.at.reel && p.reel < r.at.reel + r.at.size && p.row >= r.at.row && p.row < r.at.row + r.at.size;
	const framesOf = (body: string, act: Act) => MECH_FRAMES[`${body}_${act}`] ?? 0;

	const make = (at: BookMech): Robot => {
		const box = new PIXI.Container();
		const shadow = new PIXI.Graphics();
		const half = Math.round(MECH_BODY[bodyOf(at.size)][1] * 0.42);
		for (const [row, cut] of [[-1, 4], [0, 0], [1, 5]]) shadow.rect(-(half - cut) * U, row * U, 2 * (half - cut) * U, U).fill({ color: INK, alpha: 0.5 });
		shadow.label = 'shadow';
		const sprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
		const flare = new PIXI.Sprite(PIXI.Texture.EMPTY);
		flare.blendMode = 'add';
		flare.alpha = 0;
		const lamps = new PIXI.Graphics();
		box.addChild(shadow, sprite, flare);
		robots.addChild(box);
		badges.addChild(lamps);
		const p = feet(at, at.size);
		box.position.set(p.x, p.y);
		const made: Robot = {
			at: { ...at }, body: bodyOf(at.size), box, sprite, flare, flareTint: CORE[2], flareA: 0, flip: at.reel + at.size / 2 > BOARD_DIMENSIONS.x / 2 ? -1 : 1,
			act: 'idle', frame: 0, busy: false, wonAt: -1, badge: null, lamps,
		};
		return made;
	};
	const drop = (r: Robot | null) => {
		if (!r) return;
		r.box.destroy({ children: true });
		r.badge?.destroy({ children: true });
		r.lamps.destroy();
		if (robot === r) robot = null;
	};
	const pose = (r: Robot) => {
		const n = framesOf(r.body, r.act);
		const i = r.act === 'idle' ? Math.floor((clock / 1.6) * n) % Math.max(1, n) : Math.min(n - 1, r.frame);
		const t = n ? texture(`msMech${r.body}_${r.act}${i}`) : PIXI.Texture.EMPTY;
		const show = t === PIXI.Texture.EMPTY ? texture(`msMech${r.body}_still0`) : t;
		for (const s of [r.sprite, r.flare]) {
			s.texture = show;
			if (show.defaultAnchor) s.anchor.copyFrom(show.defaultAnchor);
			s.scale.set(r.flip * U, U);
		}
		r.flare.tint = r.flareTint;
		r.flare.alpha = Math.round(r.flareA * 6) / 6;
	};
	/** run an act's drawings (or only from..to of them, 0-1) once over `seconds`; `on(u)` every frame */
	const perform = async (r: Robot, act: Act, seconds: number, on?: (u: number) => void, part: readonly [number, number] = [0, 1]) => {
		const [from, to] = part;
		const n = Math.max(1, framesOf(r.body, act));
		const first = Math.floor(from * n);
		const last = Math.max(first, Math.ceil(to * n) - 1);
		r.busy = true;
		r.act = act;
		r.frame = first;
		await animate(seconds, (u) => {
			if (r.box.destroyed) return;
			r.frame = Math.min(last, first + Math.floor(u * (last - first + 1)));
			on?.(u);
		});
		if (r.box.destroyed) return;
		r.act = 'idle';
		r.busy = false;
	};
	const flash = (r: Robot, seconds: number, peak: number, tint: number = CORE[2]) =>
		animate(seconds, (u) => {
			if (r.box.destroyed) return;
			r.flareTint = tint;
			r.flareA = peak * (u < 0.25 ? u / 0.25 : 1 - (u - 0.25) / 0.75);
		});
	const face = (r: Robot, to: number) => {
		if (Math.abs(to) > 0.01) r.flip = to > 0 ? 1 : -1;
	};

	// ── what it carries: charge lamps and the multiplier plate ───────────────
	/** cores for the next growth, or the next rung once grown out (game_config.py GROW_AT, RUNG_EVERY) */
	const NEED = [0, 1, 3, 2];
	const drawLamps = (r: Robot) => {
		const g = r.lamps;
		g.clear();
		const n = NEED[r.at.size] ?? 1;
		const wide = n * 7 + 3;
		const x = Math.round(r.box.x / U) - Math.round(wide / 2);
		const y = Math.round(r.box.y / U) - 5;
		g.rect(x * U, y * U, wide * U, 8 * U).fill(INK);
		g.rect((x + 1) * U, (y + 1) * U, (wide - 2) * U, 6 * U).fill(0x3b5349);
		for (let i = 0; i < n; i++) {
			const on = i < r.at.charge;
			g.rect((x + 2 + i * 7) * U, (y + 2) * U, 6 * U, 4 * U).fill(INK);
			g.rect((x + 3 + i * 7) * U, (y + 2) * U, 4 * U, 4 * U).fill(on ? CORE[1] : 0x1f2530);
			if (on) g.rect((x + 3 + i * 7) * U, (y + 2) * U, 2 * U, 2 * U).fill(CORE[3]);
		}
	};
	/** three grades of plate: painted steel, hot orange, core light */
	const GRADE = [
		{ at: 2, rim: 0xb9c1bf, face: 0xfde5c4, low: 0xa99076, ink: INK, size: 13 },
		{ at: 8, rim: 0xfcad13, face: 0xfd8a18, low: 0xbd680c, ink: INK, size: 15 },
		{ at: 20, rim: 0xff94d4, face: 0xd0389c, low: 0x6a1a5c, ink: 0xfdfdfd, size: 17 },
	];
	const makeBadge = (mult: number) => {
		const look = [...GRADE].reverse().find((g) => mult >= g.at) ?? GRADE[0];
		const box = new PIXI.Container();
		const num = new PIXI.Text({ text: `x${mult}`, style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: look.size * U, fill: look.ink } });
		num.anchor.set(0.5);
		const w = Math.max(24, Math.ceil(num.width / U) + 10);
		const h = look.size + 5;
		const g = new PIXI.Graphics();
		const rect = (inset: number, color: number) => {
			g.rect((-w / 2 + inset + 2) * U, (-h / 2 + inset) * U, (w - 2 * inset - 4) * U, (h - 2 * inset) * U).fill(color);
			g.rect((-w / 2 + inset) * U, (-h / 2 + inset + 2) * U, (w - 2 * inset) * U, (h - 2 * inset - 4) * U).fill(color);
		};
		rect(0, INK);
		rect(1, look.rim);
		rect(2, look.face);
		g.rect((-w / 2 + 4) * U, (h / 2 - 5) * U, (w - 8) * U, 2 * U).fill(look.low);
		box.addChild(g, num);
		badges.addChild(box);
		return box;
	};
	const placeBadge = (r: Robot, jump = 0) => {
		if (!r.badge) return;
		const tall = MECH_BODY[r.body][2];
		// over its head; at the top of the board on its chest, never over the frame
		const over = r.box.y / U - tall - 4;
		const y = over < 10 ? r.box.y / U - tall * 0.42 : over;
		const room = BOARD_SIZES.width / U;
		const x = Math.min(room - 16, Math.max(16, r.box.x / U));
		r.badge.position.set(Math.round(x) * U, Math.round(y + jump) * U);
	};
	const dress = (r: Robot) => {
		r.badge?.destroy({ children: true });
		r.badge = r.at.multiplier >= 2 ? makeBadge(r.at.multiplier) : null;
		placeBadge(r);
		drawLamps(r);
	};
	const FLIP = [0.6, 0.15, 0.15, 0.6, 1, 1];
	/** the plate turns over in hard steps and comes back one rung up */
	const flipBadge = async (r: Robot, mult: number) => {
		const old = r.badge;
		const half = pick(0.13, 0.07);
		if (old) await animate(half, (u) => !old.destroyed && old.scale.set(FLIP[Math.min(2, Math.floor(u * 3))], 1));
		if (r.box.destroyed) return;
		r.at.multiplier = mult;
		dress(r);
		const fresh = r.badge;
		if (fresh) await animate(half, (u) => !fresh.destroyed && fresh.scale.set(FLIP[3 + Math.min(2, Math.floor(u * 3))], 1));
	};

	// ── on the board ─────────────────────────────────────────────────────────
	type OnCell = (p: Position) => void;
	/** the plate goes down under its foot (8 drawings), and the cell is WILD */
	const press = (p: Position, onCell: OnCell) => {
		onCell(p);
		const s = new PIXI.Sprite(texture('msWstep0'));
		s.position.set(reelCenterX(p.reel), rowCenterY(p.row));
		s.scale.set(U);
		plates.addChild(s);
		void animate(pick(0.2, 0.12), (u) => {
			if (s.destroyed) return;
			const t = texture(`msWstep${Math.min(7, Math.floor(u * 8))}`);
			s.texture = t;
			if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
		}).then(() => !s.destroyed && s.destroy());
	};
	const pending = new Set<string>();
	/** a row of cells the body comes onto that were not under it before */
	const pressAll = (at: Position, size: number, seen: Set<string>, onCell: OnCell) => {
		for (const p of cellsOf(at, size)) {
			const k = `${p.reel}:${p.row}`;
			// a core still to be drawn in keeps its card until then
			if (seen.has(k) || pending.has(k)) continue;
			seen.add(k);
			press(p, onCell);
		}
	};
	// ── what it stirs up (design/build_mecha_fx.mjs) ─────────────────────────
	/** the chest window is not quite between the feet (measured on the still drawings, art px, facing right) */
	const GLASS: Record<string, number> = { F2: 2, R2: 1, TI: 3 };
	const glass = (r: Robot) => ({ x: r.flip * (GLASS[r.body] ?? 0) * U, y: MECH_BODY[r.body][0] * U });
	const chestOf = (r: Robot) => ({ x: r.box.x + glass(r).x, y: r.box.y + glass(r).y });
	/** power gathering in the window for `seconds`; it goes where the robot goes */
	const gather = (r: Robot, seconds: number) => void play('gather', glass(r).x, glass(r).y, { parent: r.box, rate: MECH_FX.gather.seconds / Math.max(0.05, seconds) });
	/** the falcon's speed: the drawing it was on stays behind for a moment in its own teal */
	const GHOST = [0.55, 0.4, 0.25, 0.12];
	const ghost = (r: Robot) => {
		if (r.box.destroyed || r.sprite.texture === PIXI.Texture.EMPTY) return;
		const g = new PIXI.Sprite(r.sprite.texture);
		g.anchor.copyFrom(r.sprite.anchor);
		g.scale.copyFrom(r.sprite.scale);
		g.position.copyFrom(r.box.position);
		g.tint = 0x5ac2c5;
		g.blendMode = 'add';
		back.addChild(g);
		void animate(pick(0.24, 0.14), (u) => !g.destroyed && (g.alpha = GHOST[Math.min(3, Math.floor(u * 4))])).then(() => !g.destroyed && g.destroy());
	};
	/** steam out of both sides, at this height (art px over its feet) */
	const vent = (r: Robot, up: number, delay = 0) => {
		const wide = MECH_BODY[r.body][1] / 2;
		for (const side of [-1, 1]) void play('steam', r.box.x + side * wide * 0.75 * U, r.box.y - up * U, { parent: back, flip: side < 0, delay });
	};
	/** lightning between two points, struck anew every 50 ms, in whole art px: a white heart in a pink skin */
	const arc = (g: PIXI.Graphics, from: { x: number; y: number }, to: { x: number; y: number }, strike: number) => {
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		const long = Math.hypot(dx, dy) / U;
		const n = Math.max(2, Math.round(long / 7));
		const pts = Array.from({ length: n + 1 }, (_, i) => {
			const v = Math.sin((i + 1) * 12.9898 + strike * 78.233) * 43758.5453;
			const off = i === 0 || i === n ? 0 : ((v - Math.floor(v)) * 2 - 1) * Math.min(9, long * 0.16);
			return { x: (from.x + (dx * i) / n) / U - (dy / U / Math.max(1, long)) * off, y: (from.y + (dy * i) / n) / U + (dx / U / Math.max(1, long)) * off };
		});
		const dots: [number, number][] = [];
		for (let i = 0; i < n; i++) {
			const a = pts[i];
			const b = pts[i + 1];
			const steps = Math.max(1, Math.ceil(Math.max(Math.abs(b.x - a.x), Math.abs(b.y - a.y))));
			for (let k = 0; k < steps; k++) dots.push([Math.round(a.x + ((b.x - a.x) * k) / steps), Math.round(a.y + ((b.y - a.y) * k) / steps)]);
		}
		for (const [x, y] of dots) g.rect((x - 1) * U, (y - 1) * U, 3 * U, 3 * U);
		g.fill(CORE[1]);
		for (const [x, y] of dots) g.rect(x * U, y * U, U, U);
		g.fill(CORE[3]);
	};

	/** no two steps quite alike: playback rates */
	const GAIT = [1, 0.95, 1.03, 0.97];
	let strides = 0;
	/** one step, down on the next eighth (Turbo: sixteenth): a march */
	const stride = async (r: Robot, to: Position, pressing: boolean) => {
		const size = r.at.size;
		const a = feet(r.at, size);
		const b = feet(to, size);
		const sideways = to.row === r.at.row;
		face(r, to.reel - r.at.reel);
		const act: Act = sideways ? 'walk' : 'hop';
		const n = Math.max(1, framesOf(r.body, act));
		const seconds = onGrid(sideways ? pick(0.17, 0.09) : pick(0.19, 0.095), pick(2, 4));
		r.busy = true;
		r.act = act;
		// a stride is half of the walk (the feet come down on drawings 0 and 6), a hop is its whole act
		const from = sideways ? (strides % 2) * (n / 2) : 0;
		const span = sideways ? n / 2 : n;
		strides += 1;
		const loud = accent(seconds);
		if (size >= 3) say('step_titan', 0.8 * loud, GAIT[strides % 4], seconds);
		else say(`step_${kindOf()}`, (size === 2 ? 0.85 : 0.7) * loud, GAIT[strides % 4] * (size === 2 ? 0.84 : 1), seconds);
		if (pressing) say('plate_press', 0.45 * loud, 1, seconds);
		const kind = size >= 3 ? 'titan' : kindOf();
		// it pushes off: steam behind the rhino, sparks under the tortoise's treads
		const heel = { x: a.x - r.flip * MECH_BODY[r.body][1] * 0.35 * U, y: a.y };
		if (kind === 'rhino' && (size > 1 || strides % 2)) void play('steam', heel.x, heel.y, { parent: back, flip: r.flip > 0, rate: pick(1.8, 3) });
		if (kind === 'tortoise') void play('grind', heel.x, heel.y, { flip: r.flip > 0, rate: pick(1.3, 2.4) });
		let ghosts = 0;
		await animate(seconds, (u) => {
			if (r.box.destroyed) return;
			r.frame = Math.floor(from + Math.min(span - 1, u * span)) % n;
			// a hop leaves the ground after its crouch and is down before its last drawings
			const way = sideways ? u : smooth((u - 0.2) / 0.55);
			r.box.position.set(snap(a.x + (b.x - a.x) * way), snap(a.y + (b.y - a.y) * way));
			if (kind === 'falcon' && u < 0.95 && u * 4 >= ghosts) {
				ghosts += 1;
				ghost(r);
			}
			placeBadge(r);
			drawLamps(r);
		});
		if (r.box.destroyed) return;
		r.at.reel = to.reel;
		r.at.row = to.row;
		void play(size >= 3 ? 'land' : 'step', b.x, b.y, { parent: back, rate: pick(1.4, 2.4) });
		if (size === 2) void play('step', b.x + r.flip * 22 * U, b.y, { parent: back, flip: true, rate: pick(1.6, 2.6) });
		if (size > 1) {
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: size === 3 ? 0.35 : 0.15 });
			joltBoard('floor', b.x, b.y, size === 3 ? 4 : 2);
		}
	};

	/** the three ways to take a core: lightning (rhino, titan), a slipstream wound round itself (falcon), the magnet's steps (tortoise) */
	const stream = (g: PIXI.Graphics, from: { x: number; y: number }, to: { x: number; y: number }) => {
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		const long = Math.max(1, Math.hypot(dx, dy) / U);
		const turn = Math.floor(clock / 0.033) * 0.55;
		for (let strand = 0; strand < 2; strand++)
			for (let d = 0; d < long; d += 2) {
				const wide = 2 + 6 * Math.sin((Math.PI * d) / long);
				const off = Math.sin(d * 0.28 - turn + strand * Math.PI) * wide;
				const near = Math.cos(d * 0.28 - turn + strand * Math.PI) > 0;
				g.rect(snap(from.x + (dx * d) / long - (dy / U / long) * off * U), snap(from.y + (dy * d) / long + (dx / U / long) * off * U), 2 * U, (near ? 2 : 1) * U).fill(near ? 0xfdfdfd : 0x5ac2c5);
			}
	};
	const magnet = (g: PIXI.Graphics, from: { x: number; y: number }, to: { x: number; y: number }) => {
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		const long = Math.max(1, Math.hypot(dx, dy) / U);
		const along = Math.abs(dx) >= Math.abs(dy);
		// rungs walk from the core to the chest, smaller as they come in
		for (let d = Math.floor(clock / 0.04) % 9; d < long; d += 9) {
			const half = Math.round(4 + 7 * (1 - d / long));
			const x = Math.round((from.x + (dx * d) / long) / U);
			const y = Math.round((from.y + (dy * d) / long) / U);
			for (const [grow, color] of [[1, INK], [0, 0xfcad13]] as const)
				if (along) g.rect((x - 1 - grow) * U, (y - half - grow) * U, (3 + 2 * grow) * U, (2 * half + 2 * grow) * U).fill(color);
				else g.rect((x - half - grow) * U, (y - 1 - grow) * U, (2 * half + 2 * grow) * U, (3 + 2 * grow) * U).fill(color);
			if (along) g.rect((x - 1) * U, (y - half) * U, U, 2 * half * U).fill(0xfde5c4);
			else g.rect((x - half) * U, (y - 1) * U, 2 * half * U, U).fill(0xfde5c4);
		}
	};
	/** three talons across a place: each tears open in 50 ms and closes from both ends; `long` art px */
	const rake = (x: number, y: number, long: number, flip: boolean, delay = 0) => {
		const g = new PIXI.Graphics();
		g.position.set(snap(x), snap(y));
		fx.addChild(g);
		void animate(0.42, (u) => {
			if (g.destroyed) return;
			g.clear();
			const t = u * 0.42;
			for (let i = 0; i < 3; i++) {
				const a = t - i * 0.04;
				if (a < 0) continue;
				const open = clamp01(a / 0.05);
				const shut = clamp01((a - 0.12) / 0.16);
				for (let d = Math.round((shut * long) / 2); d < open * long - (shut * long) / 2; d++) {
					const v = d / long;
					const wide = Math.max(1, Math.round(Math.sin(Math.PI * v) * (a < 0.09 ? 6 : 4) * (1 - shut)));
					// a shallow bow, leaning the way it was struck
					const px = (i - 1) * long * 0.2 + (0.5 - v) * long * 0.55 + Math.sin(Math.PI * v) * long * 0.1;
					const color = a < 0.07 ? 0xfdfdfd : a < 0.16 ? 0x5ac2c5 : 0x14808b;
					g.rect((flip ? -1 : 1) * Math.round(px) * U - (flip ? wide * U : 0), Math.round(d - long / 2) * U, wide * U, U).fill(color);
				}
			}
		}, delay).then(() => !g.destroyed && g.destroy());
	};

	/** the core stretches off its card and goes into the chest, motes with it */
	const absorb = async (r: Robot, core: Position, onCell: OnCell) => {
		// it is in the chest on the music: a beat's pull
		const seconds = onGrid(pick(0.38, 0.2), pick(2, 4));
		const from = { x: reelCenterX(core.reel), y: rowCenterY(core.row) };
		face(r, from.x - r.box.x);
		const chest = chestOf(r);
		const s = new PIXI.Sprite(texture('msCOREact0'));
		s.scale.set(U);
		s.position.set(from.x, from.y);
		const motes = new PIXI.Graphics();
		fx.addChild(motes, s);
		pending.delete(`${core.reel}:${core.row}`);
		onCell(core);
		// its catch is 0.44 s in, as the core reaches the chest
		say(r.at.size >= 3 ? 'absorb_titan' : `absorb_${kindOf()}`, 0.85, 0.45 / seconds);
		// power runs along an arc the whole way, gathers in the chest and strikes home as the core does
		gather(r, seconds);
		const way = r.at.size >= 3 ? 'rhino' : kindOf();
		const pullBy = (g: PIXI.Graphics, a: { x: number; y: number }, b: { x: number; y: number }) => {
			if (way === 'falcon') return stream(g, a, b);
			if (way === 'tortoise') return magnet(g, a, b);
			arc(g, a, b, Math.floor(clock / 0.05));
			if (r.at.size >= 3) arc(g, a, { x: b.x + 6 * U, y: b.y - 8 * U }, Math.floor(clock / 0.05) + 31);
		};
		// the card gives: torn open by talons, jolted loose by the others
		if (way === 'falcon') rake(from.x, from.y, 40, r.flip < 0, seconds * 0.12);
		else joltBoard('burst', from.x, from.y, r.at.size >= 3 ? 5 : 3);
		const left = from.x < chest.x || (from.x === chest.x && r.flip < 0);
		void play('zap', chest.x, chest.y, { delay: seconds - 0.03, flip: !left, rate: pick(1.1, 1.8) });
		const pull = animate(seconds, (u) => {
			if (s.destroyed) return;
			const t = texture(`msCOREact${Math.min(13, Math.floor(u * 14))}`);
			s.texture = t;
			if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
			// it holds on for a moment, then goes quickly
			const e = clamp01((u - 0.28) / 0.72) ** 2;
			s.position.set(snap(from.x + (chest.x - from.x) * e), snap(from.y + (chest.y - from.y) * e));
			motes.clear();
			if (u > 0.2 && (way !== 'rhino' || Math.floor(clock / 0.05) % 4 !== 3)) pullBy(motes, s.position, chest);
			for (let i = 0; i < 7; i++) {
				const v = clamp01(u * 1.5 - i * 0.08);
				if (v <= 0 || v >= 1) continue;
				const side = ((i * 37) % 30) - 15;
				const w = v * v;
				const px = from.x + side * U * (1 - w) + (chest.x - from.x) * w;
				const py = from.y + (((i * 23) % 24) - 12) * U * (1 - w) + (chest.y - from.y) * w;
				const d = i % 3 === 0 ? 3 : 2;
				motes.rect(snap(px), snap(py), d * U, d * U).fill(CORE[1 + (i % 3)]);
			}
		});
		await Promise.all([perform(r, 'absorb', seconds + pick(0.12, 0.04)), pull, flash(r, seconds + pick(0.2, 0.08), 0.85)]);
		if (!s.destroyed) s.destroy();
		if (!motes.destroyed) motes.destroy();
	};

	const dim = (on: boolean) => animate(pick(0.16, 0.08), (u) => (shade.alpha = Math.round((on ? u : 1 - u) * 4) / 4));
	/** two frames of white over the board under the robot, in hard steps */
	const whiteOut = () => animate(pick(0.16, 0.1), (u) => (glare.alpha = [0.8, 0.45, 0.2, 0][Math.min(3, Math.floor(u * 4))])).then(() => void (glare.alpha = 0));
	/** a stretch of machinery recorded with its hit `bang` seconds in, laid so that it ends on ours */
	const working = (name: SfxName, bang: number, hit: number) => say(name, 0.9, Math.max(1, bang / hit), Math.max(0, hit - bang));
	const slam = (merging: boolean, hit: number) => {
		say(merging ? 'titan_slam' : 'robot_slam', 1, 1, hit);
		if (!merging) return;
		// the theme's two notes: on the beat, and held from the eighth after it
		say('stab', 0.8, 1, hit);
		say('merge_chord', 0.9, 1, hit + musicClock.beat() / 2);
	};
	// ── the growth skills ────────────────────────────────────────────────────
	/** the board in art px */
	const WIDE = BOARD_SIZES.width / U;
	const TALL = BOARD_SIZES.height / U;
	const MOVE: Record<HeroId, string> = { striker: 'HORN\nQUAKE', scout: 'TALON\nDIVE', mechanic: 'SHELL\nBARRAGE' };
	/** a pilot's own field behind them: dark, middle */
	const FIELD: Record<HeroId, readonly [number, number]> = { striker: [0x300707, 0xa4271f], scout: [0x124a5c, 0x14808b], mechanic: [0x693b2d, 0xbd680c] };
	/** the drawing of `command` a pilot is shown in, and the one it comes from: the arm goes out as the picture opens */
	const POSE: Record<HeroId, readonly [number, number]> = { striker: [4, 7], scout: [4, 7], mechanic: [2, 5] };
	const OPENS = [0.12, 0.55, 1.08, 1];
	const SLIDES = [150, 74, 26, 6, -4, 0];
	/** the pilot cuts in over the board: a band tears open, the arm goes out, the move is called; three panels for the merge */
	const cutIn = async (who: readonly HeroId[], words: string, delay: number, seconds: number, apart = 0) => {
		const many = who.length > 1;
		const half = many ? 66 : 54;
		const box = new PIXI.Container();
		box.visible = false;
		box.position.set(0, Math.round(TALL / 2) * U);
		const inside = new PIXI.Container();
		const lid = new PIXI.Graphics();
		const rim = new PIXI.Graphics();
		const wide = WIDE / who.length;
		const panels = who.map((hero, i) => {
			const field = new PIXI.Graphics();
			const list = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[crewSheetKey(hero, 'command')];
			const drawings = Array.isArray(list) ? (list as PIXI.Texture[]) : [];
			const pilot = new PIXI.Sprite(drawings[POSE[hero][1]] ?? PIXI.Texture.EMPTY);
			const held = pilot.texture;
			// twice the board's dot; the head just under the band's upper edge
			pilot.scale.set(2 * U);
			const headY = -half + 9 + (held.defaultAnchor?.y ?? 1) * held.height * 2;
			const shape = new PIXI.Graphics();
			const lean = many ? 9 : 0;
			const [x0, x1] = [i * wide, (i + 1) * wide];
			shape.poly([x0 + (i ? lean : 0), -half, x1 + (i < who.length - 1 ? lean : 0), -half, x1 - (i < who.length - 1 ? lean : 0), half, x0 - (i ? lean : 0), half].map((v) => v * U)).fill(0xffffff);
			const panel = new PIXI.Container();
			panel.addChild(field, pilot, shape);
			panel.mask = shape;
			panel.visible = false;
			inside.addChild(panel);
			return { hero, field, drawings, pilot, panel, headY, x0, x1 };
		});
		const title = new PIXI.Text({
			text: words,
			style: { fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: (many ? 30 : 27) * U, lineHeight: 30 * U, align: many ? 'center' : 'left', fill: 0xfde5c4, stroke: { color: INK, width: 4 * U, join: 'miter' } },
		});
		title.anchor.set(many ? 0.5 : 0, 0.5);
		const room = (many ? WIDE - 24 : WIDE * 0.5) * U;
		if (title.width > room) title.scale.set(room / title.width);
		title.visible = false;
		// under the faces, on its own dark strip
		const strip = new PIXI.Graphics();
		if (many) inside.addChild(strip);
		inside.addChild(title);
		inside.addChild(lid);
		inside.mask = lid;
		box.addChild(inside, rim);
		cutins.addChild(box);
		await animate(
			seconds,
			(u) => {
				if (box.destroyed) return;
				box.visible = true;
				const ms = u * seconds * 1000;
				const left = (1 - u) * seconds * 1000;
				const open = left < 90 ? [0.06, 0.3, 0.75][Math.min(2, Math.floor(left / 30))] : OPENS[Math.min(OPENS.length - 1, Math.floor(ms / 34))];
				const h = Math.round(half * open);
				lid.clear().rect(0, -h * U, WIDE * U, 2 * h * U).fill(0xffffff);
				rim.clear();
				for (const side of [-1, 1]) {
					const y = side < 0 ? -h - 4 : h;
					rim.rect(0, y * U, WIDE * U, 4 * U).fill(INK);
					rim.rect(0, (side < 0 ? y + 3 : y) * U, WIDE * U, U).fill(0xfde5c4);
				}
				for (const [i, p] of panels.entries()) {
					const t = ms - i * apart * 1000;
					p.panel.visible = t >= 0;
					if (t < 0) continue;
					const [dark, mid] = FIELD[p.hero];
					const light = CREW_LIGHT[p.hero];
					const g = p.field;
					g.clear();
					g.rect((p.x0 - 10) * U, -half * 1.1 * U, (wide + 20) * U, half * 2.2 * U).fill(t < 50 ? 0xfdfdfd : dark);
					if (t >= 50) {
						g.rect((p.x0 - 10) * U, Math.round(half * 0.15) * U, (wide + 20) * U, half * U).fill(mid);
						// the air goes by: long thin streaks from the pilot's side of the picture to the back
						for (let k = 0; k < (many ? 12 : 20); k++) {
							const y = Math.round(((k * 0.618) % 1) * 2 * half - half);
							const long = 26 + ((k * 29) % 60);
							const run = ((t / 1000) * (420 + ((k * 97) % 340)) + k * 83) % (wide + 2 * long);
							g.rect((p.x0 - long + Math.round(run)) * U, y * U, long * U, (k % 4 ? 1 : 2) * U).fill(k % 3 ? light.band : light.hi);
						}
					}
					const slide = SLIDES[Math.min(SLIDES.length - 1, Math.floor(t / 34))];
					const [from, to] = POSE[p.hero];
					const d = p.drawings[Math.min(to, from + Math.floor(t / 70))];
					if (d) {
						p.pilot.texture = d;
						if (d.defaultAnchor) p.pilot.anchor.copyFrom(d.defaultAnchor);
					}
					const x = many ? (p.x0 + p.x1) / 2 + 4 : WIDE * 0.74;
					p.pilot.position.set(Math.round(x + slide - t / 90) * U, Math.round(p.headY) * U);
					if (i > 0) {
						// the seam between two panels, in whole dots
						const lean = 9;
						for (let y = -half; y < half; y += 2) rim.rect(Math.round(p.x0 - 2 - (lean * y) / half) * U, Math.max(-h, y) * U, 4 * U, 2 * U);
						rim.fill(INK);
					}
				}
				const t = ms - (many ? (who.length - 1) * apart * 1000 + 60 : 90);
				title.visible = t >= 0;
				title.tint = t < 50 || !many ? 0xffffff : 0xfcad13;
				if (many && t >= 0) {
					const tall = [3, 9, 15, 17][Math.min(3, Math.floor(t / 34))];
					const mid = Math.round(half - 21);
					strip.clear().rect(0, (mid - tall) * U, WIDE * U, 2 * tall * U).fill(INK);
					for (const y of [mid - tall, mid + tall - 1]) strip.rect(0, y * U, WIDE * U, U).fill(0xfcad13);
				}
				const step = [-46, -16, 5, 2, 0][Math.min(4, Math.max(0, Math.floor(t / 34)))];
				title.position.set((many ? WIDE / 2 : 12) * U + (many ? 0 : step * U), (many ? half - 21 - step * 0.4 : half * 0.22) * U);
			},
			delay,
		);
		if (!box.destroyed) box.destroy({ children: true });
	};

	/** burning boots for `seconds`, under whatever carries it */
	const jetOn = (holder: PIXI.Container, seconds: number, size = 2, delay = 0) => {
		const { frames } = MECH_FX.jet;
		const jets = (size > 1 ? [-11, 11] : [0]).map((x) => {
			const s = new PIXI.Sprite(PIXI.Texture.EMPTY);
			s.scale.set(U);
			// the drawings in the air stand a little over their own ground
			s.position.set(x * U, (size > 1 ? -18 : -9) * U);
			holder.addChildAt(s, 0);
			return s;
		});
		void animate(seconds, (u) => {
			for (const [i, s] of jets.entries()) {
				if (s.destroyed) continue;
				const t = texture(`msFx_jet${(Math.floor((u * seconds) / 0.045) + i * 4) % frames}`);
				s.texture = t;
				if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
			}
		}, delay).then(() => jets.forEach((s) => !s.destroyed && s.destroy()));
	};
	/** the chest lamp fires straight up, over the board and through the roof */
	const beam = (r: Robot, seconds: number, delay = 0) => {
		const g = new PIXI.Graphics();
		fx.addChildAt(g, 0);
		void animate(seconds, (u) => {
			if (g.destroyed || r.box.destroyed) return;
			g.clear();
			const at = chestOf(r);
			const x = Math.round(at.x / U);
			const foot = Math.round(at.y / U);
			const top = -110;
			const wide = u < 0.08 ? 3 : u < 0.16 ? 15 : u < 0.7 ? 11 + (Math.floor(clock / 0.045) % 2) * 2 : Math.round(11 * (1 - (u - 0.7) / 0.3));
			if (wide < 1) return;
			for (const [grow, color] of [[6, CORE[0]], [3, CORE[1]], [0, CORE[2]], [-4, CORE[3]]] as const) {
				const half = wide / 2 + grow;
				if (half >= 1) g.rect(Math.round(x - half) * U, top * U, Math.round(2 * half) * U, (foot - top) * U).fill(color);
			}
			// rungs of power run up it
			for (let i = 0; i < 7; i++) {
				const y = foot - ((clock * 520 + i * 41) % (foot - top));
				const half = Math.round(wide / 2 + 8);
				for (const side of [-1, 1]) g.rect((x + side * half - 1) * U, Math.round(y) * U, 2 * U, 9 * U).fill(i % 2 ? CORE[2] : CORE[3]);
			}
			g.rect((x - Math.round(wide * 0.9) - 2) * U, (foot - 3) * U, (Math.round(wide * 1.8) + 4) * U, 7 * U).fill(CORE[3]);
		}, delay).then(() => !g.destroyed && g.destroy());
	};

	/** robots in the air for the merge: each sweeps in from off the board, across it, and up to the meeting point */
	type Flyer = { body: string; from: [number, number]; via: [number, number] };
	const SWEEP = (b: { x: number; y: number }, first: string, second: string): Flyer[] => [
		{ body: first, from: [-70, -30], via: [Math.min(WIDE, b.x / U + 110), TALL * 1.15] },
		{ body: second, from: [WIDE + 70, -60], via: [Math.max(0, b.x / U - 110), TALL * 0.75] },
	];
	const converge = async (list: readonly Flyer[], b: { x: number; y: number }, seconds: number) => {
		const hub = { x: b.x / U, y: b.y / U - 34 };
		await Promise.all(
			list.map(({ body, from, via }, i) => {
				const box = new PIXI.Container();
				const sprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
				sprite.scale.set(U);
				box.addChild(sprite);
				box.visible = false;
				fx.addChild(box);
				const late = seconds * 0.12 * i;
				jetOn(box, seconds - late, 2, late);
				say('flyby', 0.6, 1.12 - 0.14 * i, late);
				let before = from[0];
				let ghosts = 0;
				return animate(
					seconds - late,
					(u) => {
						if (box.destroyed) return;
						box.visible = true;
						// quick in, a wide slow turn, and quick home
						const e = u < 0.5 ? u * (1.5 - u) : 0.5 + (u - 0.5) * (0.5 + (u - 0.5));
						const v = 1 - e;
						const x = v * v * from[0] + 2 * v * e * via[0] + e * e * hub.x;
						const y = v * v * from[1] + 2 * v * e * via[1] + e * e * hub.y;
						const t = texture(`msMech${body}_hop${4 + (Math.floor(clock / 0.08) % 4)}`);
						sprite.texture = t;
						if (t.defaultAnchor) sprite.anchor.copyFrom(t.defaultAnchor);
						if (Math.abs(x - before) > 0.2) sprite.scale.x = (x > before ? 1 : -1) * U;
						before = x;
						box.position.set(Math.round(x) * U, Math.round(y) * U);
						if (u * seconds > ghosts * 0.07 && u < 0.96) {
							ghosts += 1;
							const g = new PIXI.Sprite(t);
							g.anchor.copyFrom(sprite.anchor);
							g.scale.copyFrom(sprite.scale);
							g.position.copyFrom(box.position);
							g.tint = [0xfb6538, 0x5ac2c5, 0xfcad13]['RFT'.indexOf(body[0])];
							g.blendMode = 'add';
							back.addChild(g);
							void animate(0.26, (w) => !g.destroyed && (g.alpha = GHOST[Math.min(3, Math.floor(w * 4))])).then(() => !g.destroyed && g.destroy());
						}
						// the last moment: they are light already
						if (u > 0.88) sprite.tint = CORE[2];
					},
					late,
				).then(() => !box.destroyed && box.destroy({ children: true }));
			}),
		);
	};
	const mates = () => HERO_IDS.filter((id) => id !== heroPick.hero);

	/** the tortoise's shells: up off its back, over, and down on one cell after another, which is a plate from then on */
	const shells = (from: { x: number; y: number }, cells: readonly Position[], hit: number, apart: number, flight: number, seen: Set<string>, onCell: OnCell) => {
		cells.forEach((cell, i) => {
			const lands = hit - (cells.length - 1 - i) * apart;
			const start = Math.max(0, lands - flight);
			const to = { x: reelCenterX(cell.reel), y: rowCenterY(cell.row) + 18 * U };
			const g = new PIXI.Graphics();
			fx.addChild(g);
			say('mortar', 0.6, 0.94 + 0.04 * i, start);
			say('shell_hit', 0.62 + 0.06 * i, 0.9 + 0.05 * i, lands);
			void animate(Math.max(0.1, lands - start), (u) => {
				if (g.destroyed) return;
				g.clear();
				const at = (v: number) => {
					const w = clamp01(v);
					return { x: from.x + (to.x - from.x) * w, y: from.y + (to.y - from.y) * w - 4 * w * (1 - w) * 130 * U };
				};
				for (let k = 7; k >= 1; k--) {
					const p = at(u - k * 0.035);
					if (u - k * 0.035 > 0) g.rect(Math.round(p.x / U - k / 3) * U, Math.round(p.y / U) * U, Math.max(1, 4 - Math.floor(k / 2)) * U, Math.max(1, 4 - Math.floor(k / 2)) * U).fill(k < 3 ? 0xfcad13 : k < 5 ? 0xfb6538 : 0x8b8f94);
				}
				const p = at(u);
				const [x, y] = [Math.round(p.x / U), Math.round(p.y / U)];
				g.rect((x - 4) * U, (y - 5) * U, 8 * U, 10 * U).fill(INK);
				g.rect((x - 3) * U, (y - 4) * U, 6 * U, 8 * U).fill(0xb9c1bf);
				g.rect((x - 3) * U, (u < 0.5 ? y - 4 : y + 1) * U, 6 * U, 3 * U).fill(0xfcad13);
			}, start).then(() => {
				if (g.destroyed) return;
				g.destroy();
				void play('shell', to.x, to.y, { rate: pick(1.2, 2) });
				joltBoard('burst', to.x, to.y, 7);
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.45 });
				const key = `${cell.reel}:${cell.row}`;
				if (seen.has(key) || pending.has(key)) return;
				seen.add(key);
				press(cell, onCell);
			});
		});
	};

	/** the four sixteenths into a hit */
	const fill = (hit: number, loud = 0.5) => {
		for (let i = 4; i >= 1; i--) say('tom_hit', loud + 0.06 * (4 - i), 0.84 + 0.09 * (4 - i), hit - (i * musicClock.beat()) / 4);
	};
	/** the body meets the floor */
	const strike = (r: Robot, to: BookMech, free: boolean, seen: Set<string>, onCell: OnCell, onSpin: () => void) => {
		if (r.box.destroyed) return;
		const merging = to.size >= 3;
		const b = feet(to, to.size);
		r.body = bodyOf(to.size);
		r.box.position.set(b.x, b.y);
		pressAll(to, to.size, seen, onCell);
		const heart = chestOf(r);
		if (merging) {
			// bolts into the floor, the floor up in the air, and the board white for a blink
			void play('slam', b.x, b.y, { parent: back, rate: pick(1.1, 1.8) });
			void play('clap', b.x, b.y, { rate: pick(1, 1.7) });
			void whiteOut();
			joltBoard('floor', b.x, b.y, 15);
		} else if (kindOf() === 'rhino') {
			void play('quake', b.x, b.y, { parent: floor, rate: pick(1, 1.7) });
			joltBoard('floor', b.x, b.y, 13);
		} else if (kindOf() === 'falcon') {
			rake(b.x, heart.y, 104, r.flip < 0);
			rake(b.x, heart.y, 104, r.flip > 0, 0.11);
			void play('land', b.x, b.y, { parent: back });
			joltBoard('gust', b.x, heart.y, 13);
		} else {
			void play('land', b.x, b.y, { parent: back });
			joltBoard('burst', b.x, heart.y, 9);
		}
		void play('burst', heart.x, heart.y, { rate: pick(1, 1.7) });
		vent(r, 4, 0.05);
		void flash(r, 0.35, 0.9, CORE[3]);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: merging ? 1.3 : 0.9 });
		// the hangar's chains and tools go on shaking after it
		say('rattle', merging ? 0.6 : 0.42, merging ? 0.92 : 1.05, 0.13);
		if (free) void plusOne(r, onSpin);
	};
	const light = (level: number) => context.eventEmitter.broadcast({ type: 'sceneLight', level });

	/**
	 * It grows. On the music: the cut-in on an eighth, the body on the floor on a beat two beats on (the merge four, Turbo half
	 * of that), a fill into it.
	 */
	const grow = async (r: Robot, to: BookMech, free: boolean, seen: Set<string>, onCell: OnCell, onSpin: () => void) => {
		const merging = to.size >= 3;
		const kind = kindOf();
		const beat = musicClock.beat();
		const cutAt = onGrid(0.04, pick(2, 4));
		const beats = (merging ? 4 : 2) * pick(1, 0.5);
		const hit = onGrid(cutAt + (beats - 0.1) * beat, pick(1, 2));
		const shown = beats * beat * 0.48;
		const go = cutAt + shown - 0.06;
		const move = hit - go;
		const a = { x: r.box.x, y: r.box.y };
		const b = feet(to, to.size);
		const small = r.body;
		r.badge?.destroy({ children: true });
		r.badge = null;
		r.lamps.clear();
		cue('upgrade');
		say('cut_in', 0.8, 1, cutAt);
		if (merging) {
			// a panel for each pilot, each with its stab
			const apart = (beat / 2) * pick(1, 0.5);
			for (let i = 1; i < 3; i++) say('stab', 0.5 + 0.1 * i, musicClock.stepRate(i), cutAt + i * apart);
			void cutIn([mates()[0], heroPick.hero, mates()[1]], 'TITAN COMBINE', cutAt, shown, apart);
			void wait(cutAt).then(() => {
				if (r.box.destroyed) return;
				void dim(true);
				light(0.5);
			});
		} else void cutIn([heroPick.hero], MOVE[heroPick.hero], cutAt, shown);
		working(merging ? 'merge' : `grow_${kind}`, merging ? 1.15 : 0.558, hit);
		slam(merging, hit);
		fill(hit, merging ? 0.6 : 0.48);
		if (!merging) say(`skill_${kind}`, 0.85, 1, hit);
		// everything it has eaten gathers at the chest until the slam
		gather(r, hit);
		await wait(go);
		if (r.box.destroyed) return;
		r.at = { ...to };
		const e = (u: number) => smooth(u / 0.8);
		if (merging) {
			// up to the meeting point, the other two sweeping in
			for (let i = 0; i < 6; i++) say('lock', 0.5 + 0.05 * i, 0.9 + 0.06 * i, move - ((6 - i) * beat) / pick(4, 8));
			say('jet_up', 0.7);
			jetOn(r.box, move);
			const others = mates().map((id) => `${ROBOT[id]}2`);
			const own = perform(r, 'hop', move, (u) => {
				r.frame = 4 + (Math.floor(clock / 0.08) % 4);
				r.box.position.set(snap(a.x + (b.x - a.x) * e(u)), snap(a.y + (b.y - 34 * U - a.y) * e(u)));
				if (u > 0.85) [r.flareTint, r.flareA] = [CORE[3], (u - 0.85) / 0.15];
			});
			await Promise.all([own, converge(SWEEP(b, others[0], others[1]), b, move)]);
		} else if (kind === 'rhino') {
			// its frame opens up on the spot, both fists over its head, and it goes up to come down
			r.body = bodyOf(to.size);
			await perform(r, 'grow', move, (u) => {
				const up = u < 0.62 ? 0 : 4 * ((u - 0.62) / 0.38) * (1 - (u - 0.62) / 0.38);
				r.box.position.set(snap(a.x + (b.x - a.x) * e(u)), snap(a.y + (b.y - a.y) * e(u) - 44 * U * up));
			}, [0, 0.75]);
		} else if (kind === 'falcon') {
			// off the top of the board small, and back from the far corner at twice the size
			const climb = move * 0.42;
			say('jet_up', 0.75);
			jetOn(r.box, climb, 1);
			let ghosts = 0;
			const trail = (u: number) => {
				if (u * 7 < ghosts) return;
				ghosts += 1;
				ghost(r);
			};
			await perform(r, 'hop', climb, (u) => {
				r.box.position.set(snap(a.x), snap(a.y - (a.y + 30 * U) * u * u));
				trail(u);
			}, [0.2, 0.67]);
			if (r.box.destroyed) return;
			r.body = bodyOf(to.size);
			const side = b.x > BOARD_SIZES.width / 2 ? -1 : 1;
			r.flip = side > 0 ? -1 : 1;
			ghosts = 0;
			await perform(r, 'hop', move - climb, (u) => {
				const v = 1 - u * u;
				r.box.position.set(snap(b.x + side * 150 * U * v), snap(b.y - (b.y + 20 * U) * v));
				trail(u);
			}, [0.5, 0.67]);
		} else {
			// braced on the spot while its shells go up and come down on the cells it will stand on
			const cells = cellsOf(to, to.size);
			shells({ x: a.x, y: a.y - MECH_BODY[small][2] * U }, cells, move, beat / pick(4, 8), Math.min(pick(0.5, 0.26), move * 0.6), seen, onCell);
			await perform(r, 'absorb', move, (u) => {
				const kick = Math.floor(u * 8) % 2;
				r.box.position.set(snap(a.x + (b.x - a.x) * e(u)), snap(a.y + (b.y - a.y) * e(u)) + kick * U);
			}, [0.25, 0.5]);
		}
		if (r.box.destroyed) return;
		r.flareA = 0;
		strike(r, to, free, seen, onCell, onSpin);
		if (merging) {
			light(1);
			void dim(false);
			await perform(r, 'merge', musicClock.beat() / 2, undefined, [0.7, 1]);
			if (r.box.destroyed) return;
			// it shows what it is, on the theme's held chord
			beam(r, pick(0.62, 0.4));
			await perform(r, 'power', pick(0.7, 0.4));
		} else await perform(r, 'grow', pick(0.42, 0.24), undefined, [kind === 'rhino' ? 0.75 : 0.55, 1]);
		if (r.box.destroyed) return;
		dress(r);
	};
	/** a free spin won by growing: +1 goes from the robot to the spins' board on the frame's left post */
	const plusOne = async (r: Robot, onSpin: () => void) => {
		const t = new PIXI.Text({
			text: '+1',
			style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 24 * U, fill: 0xfcad13, stroke: { color: INK, width: 3 * U, join: 'miter' } },
		});
		t.anchor.set(0.5);
		badges.addChild(t);
		const from = { x: r.box.x, y: r.box.y - MECH_BODY[r.body][2] * 0.6 * U };
		const canvas = context.stateLayoutDerived.canvasSizes();
		const to = canvas.height > canvas.width ? { x: 18 * U, y: -60 * U } : { x: -47 * U, y: 40 * U };
		const seconds = onGrid(pick(0.75, 0.45), pick(1, 2));
		say('count_tick', 0.6, 1.3);
		say('plus_one', 0.85, 1, seconds);
		await animate(seconds, (u) => {
			if (t.destroyed) return;
			const e = smooth((u - 0.35) / 0.65);
			t.position.set(snap(from.x + (to.x - from.x) * e), snap(from.y + (to.y - from.y) * e - 18 * U * Math.sin(Math.PI * Math.min(1, u / 0.35)) * (1 - e)));
		});
		if (!t.destroyed) t.destroy();
		onSpin();
	};
	const charge = async (r: Robot, to: BookMech) => {
		const up = to.multiplier !== r.at.multiplier;
		r.at.charge = to.charge;
		// the lamp that was filled is seen full before a rung empties the row
		if (up) {
			r.at.charge = NEED[r.at.size] ?? 1;
			drawLamps(r);
			cue('upgrade');
			// the plate turns over on the music; in the recording that is 0.35 s in, less or more in another key
			const turn = 0.35 / musicClock.keyRate() / pick(1, 1.6);
			const turnAt = onGrid(turn, 2);
			say('power_up', 0.9, pick(1, 1.6), turnAt - turn);
			void flash(r, pick(0.5, 0.3), 0.9);
			const chest = chestOf(r);
			gather(r, turnAt);
			void play('burst', chest.x, chest.y, { delay: turnAt, rate: pick(1.1, 1.8) });
			if (r.at.size >= 3) {
				say('titan_beam', 0.75, 1, turnAt);
				beam(r, pick(0.6, 0.34), turnAt);
			}
			void wait(turnAt).then(() => {
				if (r.box.destroyed) return;
				joltBoard('floor', r.box.x, r.box.y, 8);
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.55 });
			});
			const act = framesOf(r.body, 'power') ? 'power' : 'absorb';
			await Promise.all([perform(r, act, turnAt + pick(0.45, 0.25)), wait(Math.max(0, turnAt - pick(0.13, 0.07))).then(async () => {
				if (!r.box.destroyed) await flipBadge(r, to.multiplier);
			})]);
			if (r.box.destroyed) return;
			r.at = { ...to };
			drawLamps(r);
			return;
		}
		// the cell lights a sixteenth after the foot
		const lit = onGrid(0.05, pick(4, 8));
		say('lamp', 0.8, musicClock.stepRate(to.charge), lit);
		await wait(lit);
		if (r.box.destroyed) return;
		drawLamps(r);
		await wait(0.05);
	};

	/** a snare and boots under a long march, for as long as it goes (Sound.svelte) */
	const march = (on: boolean) => context.eventEmitter.broadcast({ type: 'soundMarch', on });

	const api: MechStageApi = {
		land: (cell, delay) => {
			drop(robot);
			const r = make({ ...cell, size: 1, multiplier: 1, charge: 0 });
			robot = r;
			drawLamps(r);
			say(`boot_${kindOf()}`, 0.75, 1, delay);
			r.box.visible = false;
			void wait(delay).then(() => {
				if (r.box.destroyed) return;
				// from here the reel carries its plate and the robot is this one: never two at once while the reel springs back
				r.box.visible = true;
				const symbol = context.stateGame.board[cell.reel]?.reelState.symbols[cell.row];
				if (symbol) symbol.rawSymbol = { name: 'W', wild: true };
				void play('land', r.box.x, r.box.y, { parent: back });
				void perform(r, 'land', pick(0.5, 0.28));
			});
		},
		go: async (steps, free, onCell, onSpin) => {
			const mine = run;
			const gone = () => mine !== run || !robot || robot.box.destroyed;
			if (!robot) return;
			pending.clear();
			for (const { core } of steps) if (core) pending.add(`${core.reel}:${core.row}`);
			const seen = new Set(cellsOf(robot.at, robot.at.size).map((p) => `${p.reel}:${p.row}`));
			if (steps.some((step) => step.core)) {
				// the pilot's arm and the robot's chest light together, once for the whole move
				cue('command');
				await wait(0.02);
				const release = (context.stateGame.castSkillRelease - stageNow()) / 1000;
				const ready = onGrid(release > 0 && release < 1 ? release : pick(0.2, 0.1), pick(2, 4));
				say('order', 0.8, 1, ready);
				await wait(ready);
				if (gone()) return;
				if (steps.reduce((n, step) => n + step.path.length - 1 + (step.core ? 1 : 0), 0) >= 4) march(true);
				await flash(robot!, pick(0.3, 0.15), 0.8);
			}
			for (const step of steps) {
				if (gone()) return;
				const r = robot!;
				const way = step.path.slice(1);
				const { core } = step;
				const last = way.length - 1;
				for (const [i, to] of way.entries()) {
					// it reaches for the core from the cell before
					if (core && i === last) await absorb(r, core, onCell);
					if (gone()) return;
					const pressing = cellsOf(to, r.at.size).some((p) => !seen.has(`${p.reel}:${p.row}`));
					pressAll(to, r.at.size, seen, onCell);
					await stride(r, to, pressing);
					if (gone()) return;
				}
				if (!core) continue;
				if (last < 0) await absorb(r, core, onCell);
				if (gone()) return;
				const state: BookMech = { reel: step.reel, row: step.row, size: step.size, multiplier: step.multiplier, charge: step.charge };
				if (step.size > r.at.size) {
					r.at.charge = NEED[r.at.size] ?? 1;
					drawLamps(r);
					await wait(pick(0.12, 0.06));
					if (gone()) return;
					await grow(r, state, free, seen, onCell, onSpin);
				} else await charge(r, state);
			}
			march(false);
			if (!gone()) await wait(pick(0.12, 0.04));
		},
		arrive: async (mech, onCell) => {
			drop(robot);
			const r = make(mech);
			robot = r;
			const end = feet(mech, mech.size);
			const seen = new Set<string>();
			if (mech.size >= 3) {
				// FINAL FORM opens with the merge itself: all three out of the sky and into one
				r.box.visible = false;
				cue('upgrade');
				void dim(true);
				light(0.5);
				const hit = onGrid(3.6 * musicClock.beat(), 1);
				working('merge', 1.15, hit);
				slam(true, hit);
				fill(hit, 0.6);
				for (let i = 0; i < 6; i++) say('lock', 0.5 + 0.05 * i, 0.9 + 0.06 * i, hit - ((6 - i) * musicClock.beat()) / 4);
				const [one, two] = mates().map((id) => `${ROBOT[id]}2`);
				await converge([...SWEEP(end, one, two), { body: `${ROBOT[heroPick.hero]}2`, from: [end.x / U, -150], via: [end.x / U, TALL * 0.9] }], end, hit);
				if (r.box.destroyed) return;
				r.box.visible = true;
				strike(r, mech, false, seen, onCell, () => {});
				light(1);
				void dim(false);
				await perform(r, 'merge', musicClock.beat() / 2, undefined, [0.7, 1]);
				if (r.box.destroyed) return;
				beam(r, 0.62);
				await perform(r, 'power', 0.7);
			} else {
				// down from the gantry on its burners
				const high = -(MECH_BODY[r.body][2] + 40) * U;
				r.box.y = high;
				r.act = 'hop';
				r.busy = true;
				r.frame = 5;
				await wait(musicClock.untilNextAfter(0.5, 1));
				say('robot_fall', 0.7);
				say(mech.size === 2 ? 'titan_slam' : 'robot_slam', 1, 1, 0.5);
				jetOn(r.box, 0.42, mech.size);
				await animate(0.5, (u) => !r.box.destroyed && r.box.position.set(end.x, snap(high + (end.y - high) * u * u)));
				if (r.box.destroyed) return;
				pressAll(mech, mech.size, seen, onCell);
				void play(mech.size >= 2 ? 'slam' : 'land', end.x, end.y, { parent: back, rate: 1 });
				joltBoard('floor', end.x, end.y, mech.size >= 2 ? 12 : 7);
				if (mech.size >= 2) vent(r, 4, 0.05);
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: mech.size >= 2 ? 1 : 0.5 });
				await perform(r, 'land', 0.55);
			}
			if (r.box.destroyed) return;
			dress(r);
			await wait(0.35);
		},
		shoot: (delay) => {
			const r = robot;
			if (!r) return;
			void wait(delay).then(() => {
				if (r.box.destroyed) return;
				void flash(r, 0.16, 0.5, CORE[2]);
				if (r.badge) void play('spark', r.badge.x, r.badge.y);
			});
		},
		brace: () => {
			const r = robot;
			if (!r || r.busy || r.box.destroyed) return;
			const on = musicClock.untilNext(2);
			say('brace', r.at.size >= 3 ? 0.55 : 0.45, [1.15, 1.1, 1, 0.84][r.at.size], on);
			void wait(on).then(() => {
				if (r.box.destroyed || r.busy || robot !== r) return;
				if (r.at.size >= 2) vent(r, 4);
				void flash(r, 0.3, 0.45);
				void perform(r, 'land', 0.34, undefined, [0.35, 1]);
			});
		},
		set: (mech) => {
			if (!mech) return drop(robot);
			const now = robot?.at;
			if (robot && now && now.reel === mech.reel && now.row === mech.row && now.size === mech.size && now.multiplier === mech.multiplier && now.charge === mech.charge) return;
			drop(robot);
			robot = make(mech);
			dress(robot);
		},
		spinEnd: () => {
			run += 1;
			march(false);
			plates.removeChildren().forEach((child) => child.destroy());
			if (!robot || context.stateGame.gameType === 'freegame') return;
			// the base game's robot fires its boots and is gone over the gantry
			const r = robot;
			robot = null;
			r.badge?.destroy({ children: true });
			r.badge = null;
			r.lamps.clear();
			leaving.add(r);
			r.act = 'hop';
			r.busy = true;
			const y = r.box.y;
			jetOn(r.box, pick(0.42, 0.26), r.at.size);
			void animate(pick(0.42, 0.26), (u) => {
				if (r.box.destroyed) return;
				r.frame = Math.min(6, Math.floor(u * 16));
				r.box.y = snap(y - clamp01((u - 0.15) / 0.85) ** 2 * (y + 420 * U));
			}).then(() => {
				leaving.delete(r);
				if (!r.box.destroyed) drop(r);
			});
		},
		clear: () => {
			run += 1;
			pending.clear();
			shade.alpha = 0;
			glare.alpha = 0;
			context.eventEmitter.broadcast({ type: 'sceneLight', level: 1 });
			march(false);
			for (const r of leaving) if (!r.box.destroyed) drop(r);
			leaving.clear();
			drop(robot);
			for (const holder of [plates, floor, back, fx, badges, cutins]) holder.removeChildren().forEach((child) => child.destroy({ children: true }));
		},
	};
	const leaving = new Set<Robot>();

	// ── frame ────────────────────────────────────────────────────────────────
	const DIM = DIM_LOOK[boardLook];
	const JUMP = [-2, -5, -6, -4, -1, 0];
	const root = createStage((t) => {
		clock = t;
		const done: Anim[] = [];
		for (const a of anims) {
			if (t < a.start) continue;
			const u = clamp01((t - a.start) / a.dur);
			a.update(u);
			if (u >= 1) done.push(a);
		}
		if (done.length) {
			anims = anims.filter((a) => !done.includes(a));
			done.forEach((a) => a.resolve());
		}
		for (const r of leaving) if (!r.box.destroyed) pose(r);
		mechSpot.at = null;
		if (!robot) return;
		const r = robot;
		const winning = context.stateGame.winCelebrationShow ? [] : context.stateGame.winningCells;
		const lit = winning.some((w) => inBody(r, w));
		// a grown robot stays lit: the lines reach it a moment after the first cells
		const away = winning.length > 0 && !lit && r.at.size < 2;
		r.box.tint = away ? DIM.tint : 0xffffff;
		r.lamps.tint = away ? DIM.tint : 0xffffff;
		if (r.badge) r.badge.tint = away ? DIM.tint : 0xffffff;
		if (lit && r.wonAt < 0) {
			r.wonAt = t;
			if (!r.busy) void perform(r, 'win', pick(1.15, 0.7));
			if (r.at.multiplier >= 2) void flash(r, 0.4, 0.6);
			if (r.at.size >= 2) vent(r, MECH_BODY[r.body][2] * 0.45, 0.12);
		}
		if (!lit) r.wonAt = -1;
		else placeBadge(r, JUMP[Math.min(JUMP.length - 1, Math.floor((t - r.wonAt) / 0.05))]);
		pose(r);
		mechSpot.at = r.badge ? { x: r.badge.x, y: r.badge.y } : null;
	});
	shade.rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill({ color: INK, alpha: 0.55 });
	glare.rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill({ color: CORE[3] });
	root.addChild(plates, shade, glare, floor, floorEdge, back, robots, fx, badges, cutins);
	root.zIndex = 7;
	root.label = 'mech-stage';
	props.onready(api);
</script>
