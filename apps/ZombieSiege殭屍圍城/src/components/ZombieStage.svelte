<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookShot, BookStickyWild } from '../game/typesBookEvent';

	export type ZombieStageApi = {
		shoot: (shots: BookShot[], sticky: BookStickyWild[], free: boolean, onCell: (p: Position) => void) => Promise<void>;
		dawn: (sticky: BookStickyWild[]) => Promise<void>;
		arrive: (by: 'heli' | 'tank', sticky: BookStickyWild[], onCell: (p: Position) => void) => Promise<void>;
		block: (cell: Position) => Promise<void>;
		setSticky: (sticky: BookStickyWild[]) => void;
		spinEnd: () => void;
		clear: () => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT as U, BOARD_SIZES, SYMBOL_CARD, artNameOf, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, clamp01 } from '../game/featureStage';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import type { HeroId } from '../game/featureRules';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { DIM_LOOK, boardLook } from '../game/boardLook';
	import { actKeys, actPace, frameActAt } from '../game/symbolFrameAct';
	import { musicClock, delayTo } from '../game/musicClock';
	import { siegeNow } from '../game/siegeNow';
	import { SIEGE_FX, type SiegeFx } from '../game/siegeFx';
	import { zombieMoanCue } from '../game/zombieLooks';
	import { clearKicks, kickCell } from '../game/cellKick.svelte';
	import type { SfxName } from './Sound.svelte';

	/**
	 * Zombie Siege's board layer (SPEC §3, animation brief): what happens over the symbols, all in whole art px.
	 *
	 *   shoot   the zombies in the lines of fire see it coming and tremble. The figure beside the board fires once for
	 *           every row, top first (a row of three or more last), each shot on the music's beat; the round leaves that hand, passes the survivor's
	 *           tile, which fires with it, and goes along the row. A zombie it meets is struck, held for a moment, and
	 *           thrown off its card, legs and all; the empty card turns over and is WILD. Each survivor's own way:
	 *             sheriff   a trick shot off the frame's post, sparks; they go over backwards. The shotgun lifts plates
	 *             cheer     the ball bounces from head to head; they go up like balls themselves
	 *             courier   the pizza box sweeps them out to the side and comes back into the hand
	 *           The last of three or more in a row lands on the screen and slides down it; a comic balloon with it.
	 *           Free games: the WILD is pinned and taped (8 drawings) and stays. A taped WILD already in the row flips
	 *           its plate one up.
	 *   dawn    the sun's light crosses the board from the right; each plate it reaches flips to double, its frame turns
	 *           orange; fireworks beside the board.
	 *   arrive  the helicopter slows over the board with its lamp on the cells and drops, or the tank recoils and lobs, the
	 *           WILD the richer features start with.
	 *   block   a zombie in the way of a line shrugs.
	 *
	 * Turbo shortens the holds; no drawing is skipped.
	 */
	type Props = { onready: (api: ZombieStageApi) => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const speed = () => (stateBet.isTurbo ? 2 : 1);
	const snap = (v: number) => Math.round(v / U) * U;
	const keyOf = (p: Position) => `${p.reel}:${p.row}`;
	const centre = (p: Position) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) });
	const texture = (key: string) => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		return found instanceof PIXI.Texture ? found : PIXI.Texture.EMPTY;
	};
	const say = (name: SfxName, volume = 0.8, rate = 1, delay = 0) => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay });
	/** seconds per beat of the music at this stage's pace: Turbo counts half beats */
	const beat = () => musicClock.beat() / speed();

	const INK = 0x1c0618;
	const DAWN = 0xfc8718;

	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});

	// ── layers ───────────────────────────────────────────────────────────────
	const tiles = new PIXI.Container();
	const acts = new PIXI.Container();
	const plates = new PIXI.Container();
	const fx = new PIXI.Container();
	/** zombies on their way out, over everything on the board */
	const bodies = new PIXI.Container();
	/** the comic balloons, over those */
	const front = new PIXI.Container();
	/** under the symbols' acts and over the cards: the helicopter's lamp, the landing mark, the sunrise */
	const glow = new PIXI.Container();

	const sprite = (key: string, parent: PIXI.Container, at: { x: number; y: number }) => {
		const s = new PIXI.Sprite(texture(key));
		s.anchor.set(0.5);
		s.scale.set(U);
		s.position.set(at.x, at.y);
		parent.addChild(s);
		return s;
	};

	/** one of the rendered effects (design/build_siege_fx.mjs), its point at x, y; it takes its own time, half in Turbo */
	const play = async (name: SiegeFx, x: number, y: number, options?: { parent?: PIXI.Container; flip?: boolean; delay?: number; rate?: number; at?: number }) => {
		const { parent = fx, flip = false, delay = 0, rate = speed(), at } = options ?? {};
		const { frames, seconds } = SIEGE_FX[name];
		const s = new PIXI.Sprite(PIXI.Texture.EMPTY);
		s.scale.set(flip ? -U : U, U);
		s.position.set(snap(x), snap(y));
		if (at === undefined) parent.addChild(s);
		else parent.addChildAt(s, at);
		await animate(
			seconds / rate,
			(u) => {
				if (s.destroyed) return;
				const t = texture(`zsFx_${name}${Math.min(frames - 1, Math.floor(u * frames))}`);
				s.texture = t;
				if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
			},
			delay,
		);
		if (!s.destroyed) s.destroy();
	};

	type CelOptions = { card?: string; rate?: number; delay?: number; on?: (i: number) => void; keep?: boolean };
	/** run drawings over a cell; the card under them hides the reel's own symbol. `on(i)` as drawing i comes up */
	const cels = async (
		p: Position,
		keys: readonly string[],
		holds: readonly number[],
		options?: CelOptions,
	) => {
		const { card, rate = speed(), delay = 0, on, keep = false } = options ?? {};
		const c = centre(p);
		const box = new PIXI.Container();
		box.visible = false;
		acts.addChild(box);
		if (card) sprite(card, box, c);
		const s = sprite(keys[0], box, c);
		const total = holds.reduce((a, b) => a + b, 0);
		let shown = -1;
		await animate(
			total / 60 / rate,
			(u) => {
				if (box.destroyed) return;
				box.visible = true;
				let f = u * total;
				let i = 0;
				while (i < holds.length - 1 && f >= holds[i]) f -= holds[i++];
				while (shown < i) {
					shown++;
					on?.(shown);
				}
				s.texture = texture(keys[i]);
			},
			delay,
		);
		if (!keep) box.destroy({ children: true });
		return box;
	};

	// ── the WILD a shot leaves: one spin in the base game, taped down in the free games ─────────────────────────
	type Cell = { p: Position; mult: number; sticky: boolean; tile: PIXI.Container | null; face: PIXI.Sprite | null; edge: PIXI.Graphics | null; plate: PIXI.Container | null; phase: number; wonAt: number };
	const cells = new Map<string, Cell>();

	/** the four taped corners of the drawn W, cut once, laid over whatever drawing the tile is on */
	let corners: { t: PIXI.Texture; x: number; y: number }[] | null = null;
	const tape = () => {
		if (corners) return corners;
		const held = texture('zsWHeld');
		if (held === PIXI.Texture.EMPTY) return [];
		const { x, y, width: w, height: h } = held.frame;
		const cw = 20;
		const ch = 16;
		corners = [[0, 0], [w - cw, 0], [0, h - ch], [w - cw, h - ch]].map(([dx, dy]) => ({
			t: new PIXI.Texture({ source: held.source, frame: new PIXI.Rectangle(x + dx, y + dy, cw, ch) }),
			x: (dx - w / 2) * U,
			y: (dy - h / 2) * U,
		}));
		return corners;
	};
	const makeTile = (p: Position) => {
		const box = new PIXI.Container();
		const c = centre(p);
		box.position.set(c.x, c.y);
		const face = sprite('zsW', box, { x: 0, y: 0 });
		for (const corner of tape()) {
			const s = new PIXI.Sprite(corner.t);
			s.scale.set(U);
			s.position.set(corner.x, corner.y);
			box.addChild(s);
		}
		tiles.addChild(box);
		return { box, face };
	};

	const drawEdge = (g: PIXI.Graphics) => {
		g.clear();
		for (const [inset, color] of [[0, DAWN], [1, 0xfeef6f]] as const) {
			const w = 62 - inset * 2;
			const h = 46 - inset * 2;
			for (const [x, y, rw, rh] of [[-w / 2, -h / 2, w, 1], [-w / 2, h / 2 - 1, w, 1], [-w / 2, -h / 2, 1, h], [w / 2 - 1, -h / 2, 1, h]])
				g.rect(x * U, y * U, rw * U, rh * U).fill(color);
		}
	};

	/** a strip of tape with the number inked on it */
	const makePlate = (mult: number, p: Position) => {
		const plate = new PIXI.Container();
		const num = new PIXI.Text({
			text: `x${mult}`,
			style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 14 * U, fill: INK },
		});
		num.anchor.set(0.5);
		const w = Math.max(24, Math.ceil(num.width / U) + 8);
		const back = new PIXI.Graphics();
		const box = (inset: number, color: number) => back.rect((-w / 2 + inset) * U, (-8 + inset) * U, (w - 2 * inset) * U, (16 - 2 * inset) * U).fill(color);
		box(0, INK);
		box(1, stateDawn ? 0xfeef6f : 0xfde5b9);
		// the lower edge in shade, two torn teeth at each end
		back.rect((-w / 2 + 1) * U, 5 * U, (w - 2) * U, 2 * U).fill(stateDawn ? DAWN : 0xd7b391);
		for (const side of [-w / 2 - 1, w / 2]) for (const y of [-5, 1]) back.rect(side * U, y * U, U, 3 * U).fill(INK);
		plate.addChild(back, num);
		const c = centre(p);
		plate.position.set(snap(c.x + (29 - w / 2) * U), snap(c.y + 14 * U));
		plates.addChild(plate);
		return plate;
	};
	let stateDawn = false;

	const setCell = (p: Position, mult: number, sticky: boolean) => {
		const k = keyOf(p);
		let cell = cells.get(k);
		if (!cell) {
			cell = { p: { reel: p.reel, row: p.row }, mult: 0, sticky, tile: null, face: null, edge: null, plate: null, phase: (p.reel * 3 + p.row * 5) % 8, wonAt: -1 };
			cells.set(k, cell);
		}
		cell.sticky = sticky;
		if (sticky && !cell.tile) {
			const made = makeTile(p);
			cell.tile = made.box;
			cell.face = made.face;
		}
		if (stateDawn && cell.tile && !cell.edge) {
			cell.edge = new PIXI.Graphics();
			drawEdge(cell.edge);
			cell.tile.addChildAt(cell.edge, 1);
		}
		if (cell.mult !== mult) {
			cell.plate?.destroy({ children: true });
			cell.plate = mult >= 2 ? makePlate(mult, p) : null;
			cell.mult = mult;
		}
		return cell;
	};
	const dropCell = (k: string) => {
		const cell = cells.get(k);
		if (!cell) return;
		cell.tile?.destroy({ children: true });
		cell.plate?.destroy({ children: true });
		cells.delete(k);
	};

	/** the plate turns over once in hard steps and comes back one up */
	const FLIP = [0.6, 0.15, 0.15, 0.6, 1, 1];
	const flipPlate = async (p: Position, mult: number) => {
		const before = cells.get(keyOf(p))?.plate ?? null;
		const d = 0.24 / speed();
		await animate(d / 2, (u) => before && !before.destroyed && before.scale.set(FLIP[Math.min(2, Math.floor(u * 3))], 1));
		const cell = setCell(p, mult, true);
		const plate = cell.plate;
		await animate(d / 2, (u) => plate && !plate.destroyed && plate.scale.set(FLIP[3 + Math.min(2, Math.floor(u * 3))], 1));
		plate && !plate.destroyed && plate.scale.set(1);
	};

	// ── the shot ─────────────────────────────────────────────────────────────
	/** the survivor tile's 15 drawings; the shot leaves on the 5th */
	const SHOT_HOLDS = [4, 3, 3, 3, 6, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3];
	const SHOT_LEAD = SHOT_HOLDS.slice(0, 4).reduce((a, b) => a + b, 0) / 60;
	/** the hit on its card, held as long as it takes to see it: struck, both hands up, going over */
	const HIT_HOLDS = [2, 5, 3];
	/** and how far the blow has pushed it by then, art px */
	const HIT_PUSH = [2, 5, 8];
	const STICK_HOLDS = [2, 3, 3, 3, 3, 3, 3, 4];
	/**
	 * On the music: the shot leaves on the beat (CrewFigure waits for it), the round reaches the second reel FIRST_HIT beats
	 * later and every further reel a COLUMN after that: a bullet, a ball that bounces on every head, a pizza box. What it hit
	 * is WILD one beat after the hit, as the next row's shot goes off.
	 */
	const COLUMN: Record<HeroId, number> = { sheriff: 1 / 8, cheer: 1 / 4, courier: 1 / 4 };
	const FIRST_HIT: Record<HeroId, number> = { sheriff: 1 / 4, cheer: 1 / 2, courier: 1 / 2 };
	/** art px from the tile's gun to the first reel's hit, and from reel to reel */
	const TO_FIRST = 64 - 28 - 14;
	/** the frame's left post: what the sheriff's bullet goes off */
	const POST_X = -9 * U;
	/** the sound of a cocked gun, a wound-up throw: this long before the shot */
	const AIM_LEAD = 0.28;

	/** how the round leaves the hand */
	const muzzle = (x: number, y: number, heavy: boolean) => {
		const hero = heroPick.hero;
		if (hero === 'sheriff') void play(heavy ? 'mzShotgun' : 'mzSheriff', x, y);
		else void play(hero === 'cheer' ? 'mzCheer' : 'mzCourier', x, y);
	};
	/** what the round does to what it meets; `last`: the end of its row */
	const impact = (p: Position, last: boolean) => {
		const c = centre(p);
		const hero = heroPick.hero;
		if (hero === 'sheriff') void play('hitSheriff', c.x - 4 * U, c.y - 2 * U);
		else if (hero === 'courier') void play('hitCourier', c.x, c.y - 2 * U);
		else if (last) void play('hitCheer', c.x, c.y - 4 * U);
		else void puff(p);
	};

	/** the picked survivor's round in flight: a tracer, a bouncing confetti ball, a spinning pizza box that comes back */
	const projectile = (stops: readonly number[]) => {
		const hero = heroPick.hero;
		const light = CREW_LIGHT[hero];
		const trail = new PIXI.Graphics();
		fx.addChild(trail);
		const body = hero === 'sheriff' ? null : sprite(hero === 'cheer' ? 'zsConfetti1' : 'zsPizza1', fx, { x: 0, y: 0 });
		/** the last few places of the thrown thing: its streak follows the way it really went */
		const past: { x: number; y: number }[] = [];
		const streak = (x: number, y: number) => {
			past.unshift({ x, y });
			if (past.length > 7) past.pop();
			past.forEach((q, i) => {
				if (i < 1) return;
				const s = (i < 3 ? 5 : i < 5 ? 3 : 2) * U;
				trail.rect(snap(q.x - s / 2), snap(q.y - s / 2), s, s).fill({ color: i % 2 ? light.band : light.hi, alpha: 0.85 - i * 0.1 });
			});
		};
		const spin = (t: number) => {
			if (!body) return;
			const n = Math.floor(t * 30);
			body.texture = texture(hero === 'cheer' ? `zsConfetti${1 + (n % 4)}` : `zsPizza${1 + (n % 8)}`);
		};
		return {
			/** out of the survivor's hand beside the board to the gun of the tile, u 0..1 */
			hop: (m: { x: number; y: number }, to: { x: number; y: number }, u: number, t: number) => {
				trail.clear();
				if (body) {
					spin(t);
					const x = m.x + (to.x - m.x) * u;
					const y = m.y + (to.y - m.y) * u - 20 * U * 4 * u * (1 - u);
					body.position.set(snap(x), snap(y));
					streak(x, y);
					return;
				}
				// the sheriff's trick shot: level out of the barrel, off the frame's post, up it, and into the row
				const legs = [m, { x: POST_X, y: m.y }, { x: POST_X, y: to.y }, to];
				const long = legs.slice(1).reduce((n, q, i) => n + Math.abs(q.x - legs[i].x) + Math.abs(q.y - legs[i].y), 0);
				const head = u * (long + 40 * U);
				let gone = 0;
				for (let i = 1; i < legs.length; i++) {
					const [p, q] = [legs[i - 1], legs[i]];
					const d = Math.abs(q.x - p.x) + Math.abs(q.y - p.y);
					const from = Math.max(0, head - 90 * U - gone);
					const till = Math.min(d, head - gone);
					if (till > from && d > 0) {
						const at = (v: number) => ({ x: snap(p.x + ((q.x - p.x) * v) / d), y: snap(p.y + ((q.y - p.y) * v) / d) });
						const [k, l] = [at(from), at(till)];
						const [x, y, w, h] = [Math.min(k.x, l.x), Math.min(k.y, l.y), Math.abs(k.x - l.x), Math.abs(k.y - l.y)];
						trail.rect(x - U, y - U, w + 3 * U, h + 3 * U).fill({ color: 0xfc8718, alpha: 0.8 });
						trail.rect(x, y, w + U, h + U).fill(light.hi);
					}
					gone += d;
				}
			},
			move: (x: number, y: number, x0: number, t: number) => {
				trail.clear();
				const n = Math.floor(t * 30);
				if (!body) {
					const long = Math.min(70, Math.round((x - x0) / U));
					trail.rect(x - long * U, y, long * U, U).fill({ color: light.band, alpha: 0.55 });
					trail.rect(x - Math.min(long, 30) * U, y - U, Math.min(long, 30) * U, 3 * U).fill({ color: 0xfc8718, alpha: 0.8 });
					trail.rect(x - 12 * U, y - U, 12 * U, 3 * U).fill(light.band);
					trail.rect(x - 5 * U, y - U, 7 * U, 3 * U).fill(light.hi);
					return;
				}
				let high = 0;
				if (hero === 'cheer') {
					// from head to head: an arc between each two it touches
					const from = [...stops].reverse().find((v) => v <= x) ?? x0;
					const to = stops.find((v) => v > x);
					if (to !== undefined) {
						const u = clamp01((x - from) / (to - from));
						high = 15 * 4 * u * (1 - u);
					}
				}
				body.texture = texture(hero === 'cheer' ? `zsConfetti${1 + (n % 4)}` : `zsPizza${1 + (n % 8)}`);
				body.position.set(snap(x), snap(y - high * U));
				streak(x, y - high * U);
			},
			/** the box turns round past the last zombie and flies home over the row */
			back: async (x: number, y: number, home: number, hand: { x: number; y: number; at: number } | null) => {
				if (!body || hero !== 'courier') return;
				past.length = 0;
				if (hand && hand.at - clock > 0.12) {
					// the last one goes all the way home, over the board: he jumps and has it on the beat
					const d = hand.at - clock;
					await animate(d, (u) => {
						const e = u * u * (3 - 2 * u) * 0.5 + u * 0.5;
						trail.clear();
						body.texture = texture(`zsPizza${8 - (Math.floor(u * d * 30) % 8)}`);
						const bx = x + (hand.x - x) * e;
						const by = y + (hand.y - y) * e - 46 * U * 4 * u * (1 - u);
						body.position.set(snap(bx), snap(by));
						streak(bx, by);
					});
					say('act_salute', 0.7);
					void play('mzCourier', hand.x, hand.y, { rate: speed() * 1.6 });
					return;
				}
				await animate(0.36 / speed(), (u) => {
					const e = u * u * (3 - 2 * u);
					trail.clear();
					body.texture = texture(`zsPizza${8 - (Math.floor(u * 11) % 8)}`);
					const bx = x + (home - x) * e;
					const by = y - 22 * U * 4 * u * (1 - u);
					body.position.set(snap(bx), snap(by));
					streak(bx, by);
				});
				void play('mzCourier', home, y, { rate: speed() * 1.6 });
			},
			end: () => {
				trail.destroy();
				body?.destroy();
			},
		};
	};
	const puff = async (p: Position) => {
		const s = sprite('zsConfetti5', fx, centre(p));
		await animate(0.28 / speed(), (u) => (s.texture = texture(`zsConfetti${5 + Math.min(3, Math.floor(u * 4))}`)));
		s.destroy();
	};
	/** a minor pentatonic up the row: each zombie a shot reaches sounds a step higher */
	const STEPS = [0, 3, 5, 7, 10];
	const step = (n: number) => 2 ** (STEPS[Math.min(STEPS.length - 1, n)] / 12);

	// ── what becomes of a zombie ─────────────────────────────────────────────
	type Gone = { name: string; p: Position; nth: number };
	/** it sees the gun: wide eyes, hands up, and trembling there until its turn comes. The drawing each freezes on */
	const SCARED: Record<string, number> = { ZO: 7, ZC: 3, ZJ: 5 };
	const scared = new Map<string, () => void>();
	const frights = new Set<(t: number) => void>();
	const zombieAt = (p: Position) => {
		const raw = context.stateGame.board[p.reel]?.reelState.symbols[p.row]?.rawSymbol;
		return { raw, name: artNameOf(raw?.name === 'Z' ? raw : { name: 'Z' }) };
	};
	const scare = (p: Position, delay: number) => {
		const { name } = zombieAt(p);
		const last = SCARED[name] ?? 3;
		const c = centre(p);
		const box = new PIXI.Container();
		box.visible = false;
		acts.addChild(box);
		sprite(SYMBOL_CARD[name], box, c);
		const s = sprite(`zs${name}b1`, box, c);
		const since = clock + delay;
		const tick = (t: number) => {
			if (t < since || box.destroyed) return;
			box.visible = true;
			const f = Math.floor((t - since) * 60);
			s.texture = texture(`zs${name}b${Math.min(last, 1 + Math.floor(f / 3))}`);
			s.x = c.x + (f > last * 3 && f % 8 > 3 ? U : 0);
		};
		frights.add(tick);
		scared.set(keyOf(p), () => {
			frights.delete(tick);
			scared.delete(keyOf(p));
			if (!box.destroyed) box.destroy({ children: true });
		});
	};
	/**
	 * How it leaves. Every survivor has two or three ways, taken in turn, so that a volley is never the same fall twice:
	 *   sheriff   over   blown over backwards, comes down on a symbol and is thrown off it again
	 *             plant  up and over, head first into the frame's foot; the legs kick, then sink
	 *   cheer     blow   the cannon fills it with air; it lets go and whistles round the board until it is gone
	 *             ball   up like a ball, down, and from symbol to symbol
	 *   courier   post   swept flat against the frame's right post; it holds, and slides down
	 *             top    sent spinning like a top, along the row and out
	 *             over   swept out past the post
	 * The symbols it meets feel it (game/cellKick.svelte.ts).
	 */
	type Way = 'over' | 'plant' | 'blow' | 'ball' | 'post' | 'top';
	const WAYS: Record<HeroId, readonly Way[]> = { sheriff: ['over', 'plant'], cheer: ['blow', 'ball'], courier: ['post', 'top', 'over'] };
	let fallen = 0;
	const colOf = (x: number) => Math.round((x - reelCenterX(0)) / (64 * U));
	const rowOf = (y: number) => Math.round((y - rowCenterY(1)) / (48 * U)) + 1;
	/** the drawing `key` of this zombie on its own anchor */
	const wear = (s: PIXI.Sprite, name: string, key: string) => {
		const t = texture(`zsKo${name}${key}`);
		s.texture = t;
		if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
	};
	/** knocks each cell it comes over, once */
	const brush = (power: number, skip: Position) => {
		let last = `${skip.reel}:${skip.row}`;
		return (x: number, y: number, dx: number) => {
			const [reel, row] = [colOf(x), rowOf(y)];
			if (`${reel}:${row}` === last) return;
			last = `${reel}:${row}`;
			kickCell(reel, row, { dx, power });
		};
	};
	const loseHat = async (name: string, c: { x: number; y: number }, vx: number) => {
		if (texture(`zsKo${name}p1`) === PIXI.Texture.EMPTY) return;
		const hat = sprite(`zsKo${name}p1`, bodies, c);
		const T = 1.5;
		await animate(T / FALL_RATE(), (u) => {
			const t = u * T;
			// its own way: up, and down slower
			hat.position.set(snap(c.x + 14 * U - vx * 0.18 * t), snap(c.y - 22 * U - 210 * U * t + (430 * U * t * t) / 2));
			wear(hat, name, `p${1 + (Math.floor(t * 12) % 8)}`);
		});
		hat.destroy();
	};
	const FALL_RATE = () => (speed() > 1 ? 1.5 : 1);
	/** still over the board: the lines wait for them, within reason */
	const leaving = new Set<Promise<void>>();
	const fly = (gone: Gone) => {
		const flight = leave(gone).finally(() => leaving.delete(flight));
		leaving.add(flight);
		return flight;
	};
	const leave = async ({ name, p, nth }: Gone) => {
		const c = centre(p);
		const ways = WAYS[heroPick.hero];
		const way = ways[fallen++ % ways.length];
		const s = sprite(`zsKo${name}f1`, bodies, c);
		await { over, plant, blow, ball, post, top }[way](s, name, p, c, nth);
		if (!s.destroyed) s.destroy();
	};
	type Leave = (s: PIXI.Sprite, name: string, p: Position, c: { x: number; y: number }, nth: number) => Promise<void>;
	/** thrown: a free fall that comes down on up to `bounces` symbols on its way; art px and seconds, `spin` turns a second */
	const thrown = async (s: PIXI.Sprite, name: string, p: Position, c: { x: number; y: number }, v: { vx: number; vy: number; g: number; spin: number }, bounces: number) => {
		void loseHat(name, c, v.vx * U);
		let [x0, y0, vx, vy, t0, turned] = [c.x + 8 * U, c.y - 4 * U, v.vx * U, v.vy * U, 0, 0];
		const g = v.g * U;
		const T = 1.7;
		let onto = p.row + 1;
		let left = bounces;
		let gone = () => {};
		const out = new Promise<void>((resolve) => (gone = resolve));
		const fall = animate(T / FALL_RATE(), (u) => {
			if (s.destroyed) return;
			let t = u * T - t0;
			let y = y0 + vy * t + (g * t * t) / 2;
			const falling = vy + g * t > 0;
			const top = rowCenterY(onto) - 22 * U;
			const x = x0 + vx * t;
			const reel = colOf(x);
			if (left > 0 && falling && onto <= 4 && y >= top && reel >= 0 && reel <= 4) {
				// down on a symbol: it is pressed flat and throws it off again, lower each time
				left -= 1;
				kickCell(reel, onto, { dx: vx > 0 ? -1 : 1, power: 1 });
				say('boing', 0.55, 1 + 0.12 * (bounces - left - 1));
				void play('land', x, rowCenterY(onto) - 8 * U, { rate: speed() * 1.5 });
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.25 });
				turned += t * v.spin * 16;
				vy = -Math.min(Math.abs(vy + g * t) * 0.72, 290 * U);
				[x0, y0, t0, onto] = [x, top, u * T, onto + 1];
				t = 0;
				y = top;
			}
			if (y > BOARD_SIZES.height + 100 * U || x > BOARD_SIZES.width + 120 * U) gone();
			s.position.set(snap(x), snap(y));
			wear(s, name, `f${1 + (((Math.floor(turned + t * v.spin * 16) % 16) + 16) % 16)}`);
		});
		await Promise.race([fall, out]);
	};
	const over: Leave = (s, name, p, c, nth) =>
		heroPick.hero === 'courier'
			? thrown(s, name, p, c, { vx: 430 * (1 + 0.14 * (nth - 1)), vy: -130, g: 420, spin: -2.3 }, 0)
			: thrown(s, name, p, c, { vx: 120 * (1 + 0.2 * (nth - 1)), vy: -290, g: 900, spin: 1.7 }, 1);
	const ball: Leave = (s, name, p, c, nth) => thrown(s, name, p, c, { vx: nth % 2 ? 62 : -62, vy: -380, g: 980, spin: 1.1 }, 3);
	const plant: Leave = async (s, name, p, c, nth) => {
		const floor = BOARD_SIZES.height - U;
		const reel = Math.max(0, Math.min(4, p.reel + (nth % 2 ? 1 : -1)));
		const to = reelCenterX(reel) + 6 * U;
		const d = 0.66 + 0.05 * (4 - p.row);
		const rate = FALL_RATE();
		void loseHat(name, c, 190 * U);
		say('dive', 0.5, 1, d / rate - 0.34);
		// up over the board, the head down all the way from the top of it
		const high = Math.max(60, 130 - 20 * p.row) * U;
		await animate(d / rate, (u) => {
			const y = c.y - 4 * U + (floor - 26 * U - c.y) * u * u - high * 4 * u * (1 - u);
			s.position.set(snap(c.x + (to - c.x) * u), snap(y));
			wear(s, name, `f${1 + Math.min(8, Math.floor(u * 1.7 * 8))}`);
		});
		say('plant', 0.9);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.8 });
		void play('land', to, floor - 4 * U, { parent: front });
		for (const [dx, power] of [[-1, 0.8], [0, 1], [1, 0.8]]) kickCell(reel + dx, 4, { dx, power });
		// stuck to the waist: what is under the frame's edge is out of sight
		const edge = new PIXI.Graphics();
		edge.rect(-60 * U, -140 * U, 120 * U, 140 * U).fill(0xffffff);
		edge.position.set(to, floor);
		bodies.addChild(edge);
		s.mask = edge;
		const stay = 0.95;
		await animate(stay / rate, (u) => {
			const t = u * stay;
			// shaken by the landing, kicks, and the last kicks as it goes down
			const shaken = t < 0.16 ? (Math.floor(t * 50) % 2 ? 2 : -2) : 0;
			wear(s, name, `u${1 + (Math.floor(t * (t < 0.3 ? 9 : 15)) % 4)}`);
			s.position.set(to + shaken * U, snap(floor + (t > 0.68 ? 46 * U * ((t - 0.68) / 0.27) ** 2 : 0)));
		});
		s.mask = null;
		edge.destroy();
	};
	const blow: Leave = async (s, name, p, c, nth) => {
		const rate = FALL_RATE();
		const side = nth % 2 ? 1 : -1;
		say('inflate', 0.7, rate);
		const start = { x: c.x, y: Math.max(30 * U, c.y - 16 * U) };
		await animate(0.44 / rate, (u) => {
			// in three breaths, and it trembles when it is full
			const f = Math.min(4, Math.floor(u * 5.2));
			wear(s, name, `b${[1, 2, 3, 4, 5][f]}`);
			s.position.set(snap(c.x + (start.x - c.x) * u) + (u > 0.7 && Math.floor(u * 40) % 2 ? U : 0), snap(c.y - 2 * U + (start.y - c.y) * u));
			if (u > 0.55) kickCell(p.reel, p.row - 1, { power: 0.5 });
		});
		say('deflate', 0.75, rate);
		const T = 0.95;
		const touch = brush(0.45, p);
		let puffs = 0;
		let [px, py] = [start.x, start.y];
		await animate(T / rate, (u) => {
			// wider and wider, and up out of the board
			const a = side * (u ** 0.8) * 11 - 0.6;
			const r = 92 * U * Math.sin(Math.min(1, u * 1.5) * Math.PI * 0.5);
			const x = start.x + (Math.sin(a) + Math.sin(0.6)) * r * 1.25 + side * 50 * U * u;
			const y = start.y + (Math.cos(a) - Math.cos(0.6)) * r * 0.8 - 300 * U * u ** 3;
			s.position.set(snap(x), snap(y));
			// the head first, the way it goes
			const dir = Math.atan2(y - py, x - px) + Math.PI / 2;
			wear(s, name, `z${1 + ((Math.round((dir / (2 * Math.PI)) * 8) % 8) + 8) % 8}`);
			[px, py] = [x, y];
			touch(x, y, side);
			if (u * 13 > puffs) {
				puffs += 1;
				void play('mzCourier', x, y + 8 * U, { rate: 2, at: 0 });
			}
		});
	};
	const post: Leave = async (s, name, p, c) => {
		const rate = FALL_RATE();
		const wall = BOARD_SIZES.width - 9 * U;
		const d = 0.1 + 0.05 * (4 - p.reel);
		const touch = brush(0.8, p);
		void loseHat(name, c, 300 * U);
		await animate(d / rate, (u) => {
			const x = c.x + (wall - 20 * U - c.x) * u;
			s.position.set(snap(x), snap(c.y - 8 * U * 4 * u * (1 - u)));
			wear(s, name, `f${1 + (15 - (Math.floor(u * 6) % 16))}`);
			touch(x, c.y, 1);
		});
		say('splat', 0.8);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.7 });
		void play('goo', wall - 4 * U, c.y + 8 * U);
		const smear = new PIXI.Graphics();
		bodies.addChildAt(smear, 0);
		say('glass_slide', 0.4, rate * 1.2, 0.34 / rate);
		const stay = 1.05;
		const drop = BOARD_SIZES.height + 60 * U - c.y;
		await animate(stay / rate, (u) => {
			const t = u * stay;
			wear(s, name, t < 0.07 ? 'q1' : t < 0.14 ? 'q2' : t < 0.2 ? 'q1' : 'q3');
			const down = t < 0.34 ? 0 : t < 0.7 ? 34 * U * ((t - 0.34) / 0.36) : 34 * U + (drop - 34 * U) * ((t - 0.7) / 0.35) ** 2;
			s.position.set(wall - 8 * U, snap(c.y - 4 * U + down));
			smear.clear();
			const long = Math.min(down, 60 * U);
			if (long > 2 * U) for (const [x, w] of [[-14, 3], [-4, 5]]) smear.rect(wall + x * U, snap(c.y - 10 * U), w * U, snap(long)).fill({ color: w > 4 ? 0x909b27 : 0xc1ca3b, alpha: u < 0.75 ? 0.75 : 0.35 });
		});
		smear.destroy();
	};
	const top: Leave = async (s, name, p, c) => {
		const rate = FALL_RATE();
		const T = 1.25;
		const end = BOARD_SIZES.width + 90 * U;
		const touch = brush(0.9, p);
		let dust = 0;
		void loseHat(name, c, 60 * U);
		say('whirl', 0.6, rate);
		await animate(T / rate, (u) => {
			const t = u * T;
			// on the spot first, then off along the row in curves, quicker and quicker
			const go = Math.max(0, (t - 0.3) / (T - 0.3)) ** 1.7;
			const x = c.x + (end - c.x) * go + Math.sin(t * 11) * 5 * U;
			const y = c.y + Math.sin(t * 7.5) * 9 * U * Math.min(1, t * 2);
			s.position.set(snap(x), snap(y));
			// a turn is six drawings there and the same back
			wear(s, name, `t${1 + (Math.floor(t * (22 + 20 * Math.min(1, t))) % 6)}`);
			touch(x, c.y, 1);
			if (t > dust) {
				dust += 0.13;
				void play('land', x, c.y + 20 * U, { rate: 2, at: 0 });
			}
		});
	};
	/**
	 * The last of three or more goes the other way: at the screen. Bigger and bigger, flat on the glass with both hands
	 * out, out cold, and down it slides, leaving slime. Every size is drawn on the board's own pixel grid (zombie_ko.py).
	 * Resolves when it has let go, so the lines start as it slips off.
	 */
	const slap = ({ name, p }: Gone, hits: number, reach: number) => {
		const c = centre(p);
		const to = { x: snap(BOARD_SIZES.width * 0.5), y: snap(BOARD_SIZES.height * 0.5) };
		const s = sprite(`zsKo${name}c1`, bodies, c);
		const smear = new PIXI.Graphics();
		bodies.addChildAt(smear, 0);
		const show = (key: string) => {
			const t = texture(`zsKo${name}${key}`);
			s.texture = t;
			if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
		};
		const rate = speed();
		// the drawings before it each ended a part of a frame late: back to the grid
		const due = musicClock.beatsAt(performance.now() + reach * 1000);
		if (due !== null) reach = Math.max(0.05, reach + (Math.round(due * 8) / 8 - due) * musicClock.beat());
		const run = async () => {
			// it is on the glass on the beat the card under it turns; it squeaks down from the next eighth but one
			say('glass_slap', 1, 1, reach);
			say('zombie_moan', 0.5, 0.8, reach + 0.38 / rate);
			say('glass_slide', 0.7, rate, reach + 0.38 / rate + 0.36 / rate);
			await animate(reach, (u) => {
				show(`c${u < 0.34 ? 1 : u < 0.6 ? 2 : u < 0.82 ? 3 : 4}`);
				s.position.set(snap(c.x + (to.x - c.x) * u), snap(c.y + (to.y - c.y) * u - 34 * U * 4 * u * (1 - u)));
			});
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1 });
			void play(hits >= 4 ? 'kaboom' : heroPick.hero === 'courier' ? 'wham' : 'pow', to.x + 84 * U, to.y - 62 * U, { parent: front, rate: stateBet.isTurbo ? 1.5 : 1.15 });
			await animate(0.38 / rate, (u) => {
				const f = Math.floor(u * 23);
				show(f < 4 ? 's1' : f < 8 ? 's2' : f < 11 ? 's3' : 's2');
				s.position.set(to.x + (f < 6 && f % 2 ? 2 * U : 0), to.y);
			});
		};
		const slide = async () => {
			// holds on for a moment, slips, and the rest goes quickly
			await animate(0.8 / rate, (u) => {
				const down = u < 0.5 ? 30 * (u / 0.5) ** 2 : 30 + 300 * ((u - 0.5) / 0.5) ** 1.7;
				show(u < 0.42 ? 's4' : 's5');
				s.y = snap(to.y + down * U);
				smear.clear();
				for (const [x, w, top] of [[-44, 5, -8], [-38, 3, 6], [30, 4, -2], [36, 6, -14]]) {
					const long = Math.min(down, 96) - (w % 2) * 6;
					if (long > 2) smear.rect(to.x + x * U, to.y + top * U, w * U, snap(long * U)).fill({ color: w > 4 ? 0x909b27 : 0xc1ca3b, alpha: u < 0.7 ? 0.75 : u < 0.85 ? 0.5 : 0.25 });
				}
			});
			s.destroy();
			smear.destroy();
		};
		return run().then(() => void slide()).then(() => wait(0.66 / rate));
	};

	/** what the round does along its row, `from` seconds from now at the tile's gun */
	const rowCues = (shot: BookShot, stops: { p: Position; lift: boolean }[], free: boolean, after: Map<string, number>, from: number, x0: number, perReel: number) => {
		let struck = 0;
		for (const { p, lift } of stops) {
			const at = from + ((reelCenterX(p.reel) - 14 * U - x0) / (64 * U)) * perReel;
			if (lift) {
				say('wild_up', 0.8, 2 ** (Math.min(12, (after.get(keyOf(p)) ?? 1) - 1) / 12), at);
				continue;
			}
			struck += 1;
			say('zombie_hit', 0.8, 1 + (struck - 1) * 0.04, at);
			say('zombie_pop', 0.75, step(struck - 1), at);
			if (struck === 1) say(zombieMoanCue(context.stateGame.board[p.reel]?.reelState.symbols[p.row]?.rawSymbol.look), 0.4, 1.35, at);
			say('wild_flip', 0.75, step(struck - 1), at + beat());
			if (free) {
				say('wild_pin', 0.75, 1, at + 1.25 * beat());
				say('wild_tape', 0.7, 1, at + 1.5 * beat());
			}
		}
	};
	/** the gun's height inside the tile, art px above its centre */
	const MUZZLE_Y = 2;
	/** `muzzleAt`: the hand beside the board the round comes out of, in the board's own px; `finale`: this row ends on the glass; `home`: where and when (stage clock) the courier catches this row's box */
	const fireRow = async (shot: BookShot, release: number, muzzleAt: { x: number; y: number } | null, finale: boolean, free: boolean, onCell: (p: Position) => void, after: Map<string, number>, home: { x: number; y: number; at: number } | null) => {
		const hero = heroPick.hero;
		const from = { reel: 0, row: shot.row };
		const raw = context.stateGame.board[0].reelState.symbols[shot.row]?.rawSymbol;
		const name = artNameOf(raw?.name === 'SV' ? raw : { name: 'SV' });
		const y = rowCenterY(shot.row) - MUZZLE_Y * U;
		const x0 = reelCenterX(0) + 28 * U;
		// a shot that lifts a taped WILD is the heavy one
		const heavy = shot.lifted.length > 0;
		const stops = [
			...shot.targets.map((p) => ({ p, lift: false })),
			...shot.lifted.map((p) => ({ p, lift: true })),
		].sort((a, b) => a.p.reel - b.p.reel);
		const lastX = stops.length ? reelCenterX(stops[stops.length - 1].p.reel) : BOARD_SIZES.width;
		// the tracer goes on out of the board; what is thrown ends on the last zombie it meets
		const x1 = hero === 'sheriff' || !stops.length ? BOARD_SIZES.width + 40 * U : lastX;
		const perReel = COLUMN[hero] * beat();
		const flight = ((x1 - x0) / (64 * U)) * perReel;
		// from the hand beside the board to the tile's gun; with nobody there (upright) the tile itself waits that long
		const lead = FIRST_HIT[hero] * beat() - (TO_FIRST / 64) * perReel;
		const hop = muzzleAt ? lead : 0;
		if (!muzzleAt) release += lead;
		const shotAt = release + hop;
		say(`aim_${hero}` as SfxName, 0.7, 1, Math.max(0, release - AIM_LEAD));
		// the tile's own survivor fires as the round comes by
		void cels(from, actKeys(name, 'a', 1, 15), SHOT_HOLDS, { card: SYMBOL_CARD[name], delay: Math.max(0, shotAt - SHOT_LEAD / speed()) });
		// every sound of the row is handed over now, each to be heard on its own sixteenth
		say(`shot_${hero}${heavy ? '_2' : ''}` as SfxName, 0.95, 1, release);
		rowCues(shot, stops, free, after, release + hop, x0, perReel);
		await wait(release);
		// the muzzle lights the roof behind (Background.svelte)
		if (muzzleAt) context.eventEmitter.broadcast({ type: 'sceneFlash', from: context.stateGame.castMuzzle, tint: CREW_LIGHT[hero].band, power: heavy ? 1 : 0.8 });
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: heavy ? 0.45 : 0.25 });
		const round = projectile(stops.map((stop) => reelCenterX(stop.p.reel)));
		if (muzzleAt) {
			muzzle(muzzleAt.x, muzzleAt.y, heavy);
			if (hero === 'sheriff') void play('hitSheriff', POST_X, muzzleAt.y, { delay: 0.02, rate: speed() * 1.4 });
			await animate(hop, (u) => round.hop(muzzleAt, { x: x0, y }, u, u * hop));
		}
		// the big gun's smoke stays outside with the figure: here it would hide the plate that goes up
		muzzle(x0, y, heavy && !muzzleAt);
		const running: Promise<unknown>[] = [];
		const hits = shot.targets.length;
		let next = 0;
		let hit = 0;
		// what stands in the row and is not hit feels it go by
		const met = new Set(stops.map((stop) => stop.p.reel));
		let past = 0;
		await animate(flight, (u) => {
			const x = snap(x0 + (x1 - x0) * u);
			round.move(x, y, x0, u * flight);
			while (past < 4 && x >= reelCenterX(past + 1) - 6 * U) {
				past += 1;
				if (!met.has(past)) kickCell(past, shot.row, { dx: 1, power: hero === 'sheriff' ? 0.35 : 0.55 });
			}
			while (next < stops.length && (x >= reelCenterX(stops[next].p.reel) - 14 * U || u >= 1)) {
				const { p, lift } = stops[next++];
				const last = next === stops.length;
				if (lift) {
					running.push(raise(p, after.get(keyOf(p)) ?? 1, last));
					continue;
				}
				hit += 1;
				const glass = finale && hit === hits;
				running.push(knock(p, free ? (after.get(keyOf(p)) ?? 1) : shot.multiplier, free, onCell, hit, last, glass ? hits : 0));
				if (hit === hits && hits >= 3 && !glass) balloon(p, hits);
			}
		});
		await round.back(x1, y, x0, home);
		round.end();
		await Promise.all(running);
	};
	/** one round through three or four of them: the page shouts it. It stays inside the board */
	const balloon = (p: Position, hits: number) => {
		const c = centre(p);
		const x = Math.min(BOARD_SIZES.width - 52 * U, c.x);
		const y = Math.max(34 * U, c.y - 20 * U);
		void play(hits >= 4 ? 'kaboom' : heroPick.hero === 'courier' ? 'wham' : 'pow', x, y, { parent: front, delay: 0.07 / speed(), rate: stateBet.isTurbo ? 1.5 : 1.15 });
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: hits >= 4 ? 1 : 0.8 });
	};
	/** a taped WILD that is hit jumps in its cell with its plate, comes down and bounces once; the tape holds */
	const jolt = (p: Position) => {
		const c = centre(p);
		// down again an eighth after the hit
		return animate(beat() / 2 / 0.62, (u) => {
			const cell = cells.get(keyOf(p));
			const [v, high] = u < 0.62 ? [u / 0.62, 13] : [(u - 0.62) / 0.38, 4];
			const up = u >= 1 ? 0 : Math.round(high * 4 * v * (1 - v)) * U;
			if (cell?.tile && !cell.tile.destroyed) cell.tile.position.set(c.x + (up && u < 0.62 ? 2 * U : 0), c.y - up);
			if (cell?.plate && !cell.plate.destroyed) cell.plate.y = snap(c.y + 14 * U) - Math.round(up * 1.3);
		});
	};
	const raise = async (p: Position, mult: number, last: boolean) => {
		const c = centre(p);
		if (heroPick.hero === 'sheriff') void play('lift', c.x + 16 * U, c.y + 14 * U);
		else impact(p, last);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.4 });
		await Promise.all([flipPlate(p, mult), jolt(p)]);
	};
	/** `glass`: 0, or how many this row got, and this one ends on the screen */
	const knock = async (p: Position, mult: number, free: boolean, onCell: (p: Position) => void, nth: number, last: boolean, glass: number) => {
		const { name } = zombieAt(p);
		const c = centre(p);
		scared.get(keyOf(p))?.();
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.3 + 0.12 * nth });
		impact(p, last);
		kickCell(p.reel, p.row - 1, { power: 0.3 });
		kickCell(p.reel, p.row + 1, { power: 0.3 });
		// struck where it stands, for as long as it takes to see it, pushed over its card's edge
		const box = new PIXI.Container();
		acts.addChild(box);
		sprite(SYMBOL_CARD[name], box, c);
		const s = sprite(`zs${name}h2`, box, c);
		const total = HIT_HOLDS.reduce((a, b) => a + b, 0);
		const standing = total / 60 / speed();
		await animate(standing, (u) => {
			if (box.destroyed) return;
			let f = u * total;
			let i = 0;
			while (i < HIT_HOLDS.length - 1 && f >= HIT_HOLDS[i]) f -= HIT_HOLDS[i++];
			s.texture = texture(`zs${name}h${i + 2}`);
			s.x = c.x + HIT_PUSH[i] * U;
		});
		if (!s.destroyed) s.visible = false;
		const gone = { name, p, nth };
		const shown = glass ? slap(gone, glass, beat() - standing) : void fly(gone);
		// the slime it leaves on the empty card
		void play('goo', c.x + 3 * U, c.y + 19 * U);
		// the card comes down WILD one beat after the hit
		await wait(Math.max(0.02, beat() - standing - (0.3 * 0.66) / speed()));
		if (!box.destroyed) box.destroy({ children: true });
		await turnOver(p, name, onCell);
		if (free) await pin(p);
		setCell(p, mult, free);
		await shown;
	};
	/** the card it stood on jumps, turns over in the air in hard steps and comes down WILD, a dot or two over size */
	const TURN = [1, 0.78, 0.42, 0.12, 0.12, 0.45, 0.82, 1, 1.12, 1.05, 0.98, 1];
	const TURN_TALL = [1, 1.06, 1.06, 1.06, 1.06, 1.06, 1.06, 1.06, 0.86, 0.96, 1.03, 1];
	const turnOver = async (p: Position, name: string, onCell: (p: Position) => void) => {
		const c = centre(p);
		const box = new PIXI.Container();
		box.position.set(c.x, c.y);
		// the empty cell behind the turning card: the reel's own symbol is already the WILD
		const hole = new PIXI.Graphics();
		hole.rect(-31 * U, -23 * U, 62 * U, 46 * U).fill(0x2a1530);
		const card = new PIXI.Container();
		const back = sprite(SYMBOL_CARD[name], card, { x: 0, y: 0 });
		const face = sprite('zsW', card, { x: 0, y: 0 });
		face.visible = false;
		box.addChild(hole, card);
		acts.addChild(box);
		let turned = false;
		let down = false;
		await animate(0.3 / speed(), (u) => {
			if (box.destroyed) return;
			const i = Math.min(TURN.length - 1, Math.floor(u * TURN.length));
			if (i >= 4 && !turned) {
				turned = true;
				onCell(p);
				back.visible = false;
				face.visible = true;
			}
			const air = clamp01(u / 0.66);
			card.y = snap(-13 * U * 4 * air * (1 - air));
			card.scale.set(TURN[i], TURN_TALL[i]);
			if (air >= 1 && !down) {
				down = true;
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.25 });
			}
		});
		if (!turned) onCell(p);
		if (!box.destroyed) box.destroy({ children: true });
	};
	/** nailed down, squashed, sprung back, a strip of tape over each corner */
	const pin = async (p: Position) => {
		await cels(p, actKeys('W', 'p', 1, 8), STICK_HOLDS);
	};

	// ── the deliveries ───────────────────────────────────────────────────────
	/** `shelled`: it came out of the tank's gun and goes off where it lands */
	const land = async (w: BookStickyWild, onCell: (p: Position) => void, shelled: boolean) => {
		const c = centre(w);
		onCell(w);
		// nailed a sixteenth later, taped after that (its landing was handed over as it left)
		say('wild_pin', 0.7, 1, beat() / 4);
		say('wild_tape', 0.6, 1, beat() / 2);
		say('wild_up', 0.8, 1, beat());
		void play(shelled ? 'shell' : 'land', c.x, c.y + 20 * U);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: shelled ? 1 : 0.8 });
		await pin(w);
		setCell(w, w.multiplier, true);
	};
	/** the cell a delivery is coming down on: its four corners close in on it */
	const mark = async (w: BookStickyWild, seconds: number, delay: number) => {
		const c = centre(w);
		const g = new PIXI.Graphics();
		glow.addChild(g);
		await animate(
			seconds,
			(u) => {
				g.clear();
				const out = Math.round(9 * (1 - u) ** 2);
				const w2 = 29 + out;
				const h2 = 21 + out;
				for (const sx of [-1, 1])
					for (const sy of [-1, 1]) {
						const at = (x: number, y: number, rw: number, rh: number, color: number) => g.rect(c.x + Math.min(sx * x, sx * (x - rw)) * U, c.y + Math.min(sy * y, sy * (y - rh)) * U, rw * U, rh * U).fill(color);
						at(w2 + 1, h2 + 1, 11, 4, INK);
						at(w2 + 1, h2 + 1, 4, 11, INK);
						at(w2, h2, 9, 2, 0xfdcb25);
						at(w2, h2, 2, 9, 0xfdcb25);
					}
			},
			delay,
		);
		g.destroy();
	};
	const helicopter = async (sticky: BookStickyWild[], onCell: (p: Position) => void) => {
		const y = 16 * U;
		const from = BOARD_SIZES.width + 200 * U;
		const to = -200 * U;
		const lamp = new PIXI.Graphics();
		glow.addChild(lamp);
		const s = sprite('zsHeli1', fx, { x: from, y });
		say('heli', 0.85);
		const list = [...sticky].sort((a, b) => b.reel - a.reel || a.row - b.row);
		const running: Promise<unknown>[] = [];
		let next = 0;
		const d = 2.6;
		// each comes down on an eighth (a sixteenth when there are many), never two at once
		const grid = list.length > 4 ? 4 : 2;
		let lastDown = 0;
		await animate(d / speed(), (u) => {
			// in fast, slow over the board, away fast
			const x = from + (to - from) * (u + 0.085 * Math.sin(2 * Math.PI * u));
			const f = Math.floor(u * d * 20);
			s.texture = texture(`zsHeli${1 + (f % 4)}`);
			const sy = snap(y + Math.sin(u * d * 4.2) * 3 * U);
			s.position.set(snap(x), sy);
			// its lamp feels along the board in steps of an art px
			lamp.clear();
			const foot = BOARD_SIZES.height;
			const sway = Math.sin(u * d * 2.6) * 26 * U;
			for (const [half, alpha] of [[40, 0.1], [26, 0.14]] as const)
				for (let row = sy + 30 * U; row < foot; row += 4 * U) {
					const v = (row - sy) / (foot - sy);
					const mid = x - 8 * U + sway * v;
					const l = Math.max(0, snap(mid - (5 + half * v) * U));
					const r = Math.min(BOARD_SIZES.width, snap(mid + (5 + half * v) * U));
					if (r > l && row >= 0) lamp.rect(l, snap(row), r - l, Math.min(4 * U, foot - snap(row))).fill({ color: 0xfeef6f, alpha });
				}
			while (next < list.length && x <= reelCenterX(list[next].reel) + 6 * U) {
				const w = list[next];
				const down = Math.max(musicClock.next((FALL * 1000) / speed(), grid), lastDown + musicClock.beatMs() / grid);
				lastDown = down;
				const left = delayTo(down);
				say('drop_land', 0.85, 1, left);
				void mark(w, left, 0);
				running.push(drop(w, sy + 34 * U, left - FALL / speed()).then(() => land(w, onCell, false)));
				next += 1;
			}
		});
		s.destroy();
		lamp.destroy();
		await Promise.all(running);
	};
	/** seconds from the helicopter's hook to the cell */
	const FALL = 0.34;
	const drop = async (w: BookStickyWild, fromY: number, delay: number) => {
		const c = centre(w);
		const tile = sprite('zsW', fx, { x: c.x, y: fromY });
		tile.visible = false;
		fx.setChildIndex(tile, 0);
		await animate(
			FALL / speed(),
			(u) => {
				tile.visible = true;
				tile.y = snap(fromY + (c.y - fromY) * u * u);
			},
			Math.max(0, delay),
		);
		tile.destroy();
	};
	const tank = async (sticky: BookStickyWild[], onCell: (p: Position) => void) => {
		const canvas = context.stateLayoutDerived.canvasSizes();
		const upright = canvas.height > canvas.width;
		const from = BOARD_SIZES.width + 230 * U;
		const stop = BOARD_SIZES.width + (upright ? -44 : 62) * U;
		const y = BOARD_SIZES.height - 40 * U;
		const s = sprite('zsTank1', fx, { x: from, y });
		/** ease: 'out' brakes at the end, 'in' pulls away */
		const roll = (a: number, b: number, d: number, ease: 'in' | 'out') => {
			let dust = 0;
			return animate(d / speed(), (u) => {
				const e = ease === 'out' ? 1 - (1 - u) ** 2 : u * u;
				const x = a + (b - a) * e;
				s.position.set(snap(x), y + (Math.floor(u * d * 12) % 3 === 0 ? -U : 0));
				const turn = Math.floor(Math.abs(x - a) / (9 * U));
				s.texture = texture(`zsTank${1 + (((b < a ? turn : -turn) % 4) + 4) % 4}`);
				if (u * d > dust) {
					dust += 0.34;
					void play('land', x + (b < a ? 34 : -34) * U, y + 44 * U, { at: 0 });
				}
			});
		};
		say('tank', 0.85);
		await roll(from, stop, 1.1, 'out');
		s.texture = texture('zsTank5');
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.6 });
		// it rocks on its brakes
		await animate(0.24 / speed(), (u) => (s.x = snap(stop - Math.sin(u * Math.PI) * 4 * U)));
		const running: Promise<unknown>[] = [];
		// a shell a beat; each goes off as the next one leaves
		const shells = [...sticky].sort((a, b) => a.reel - b.reel || a.row - b.row);
		const opens = musicClock.next(0, 1);
		shells.forEach((_, i) => {
			say('tank_fire', 0.9, 1, delayTo(opens) + i * beat());
			say('drop_land', 0.85, 1, delayTo(opens) + (i + 1) * beat());
		});
		for (const [i, w] of shells.entries()) {
			await wait(delayTo(opens + i * beat() * 1000));
			const shell = beat();
			void mark(w, shell, 0);
			s.texture = texture('zsTank6');
			context.eventEmitter.broadcast({ type: 'sceneFlash', tint: 0xffb050, power: 1 });
			const m = { x: stop - 54 * U, y: y - 18 * U };
			void play('mzShotgun', m.x, m.y, { flip: true });
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.5 });
			running.push(lob(w, m, shell).then(() => land(w, onCell, true)));
			// the gun throws the whole tank back and it rolls up again
			await animate(shell - 0.02, (u) => {
				s.texture = texture(u < 0.21 ? 'zsTank6' : u < 0.52 ? 'zsTank7' : 'zsTank8');
				s.x = snap(stop + 9 * U * (u < 0.12 ? u / 0.12 : (1 - (u - 0.12) / 0.88) ** 2));
			});
			s.x = stop;
		}
		await Promise.all(running);
		await roll(stop, from, 0.8, 'in');
		s.destroy();
	};
	const lob = async (w: BookStickyWild, m: { x: number; y: number }, flight: number) => {
		const c = centre(w);
		const smoke = new PIXI.Graphics();
		const tile = sprite('zsW', fx, m);
		fx.addChildAt(smoke, 0);
		const past: { x: number; y: number }[] = [];
		await animate(flight, (u) => {
			tile.position.set(snap(m.x + (c.x - m.x) * u), snap(m.y + (c.y - m.y) * u - 70 * U * 4 * u * (1 - u)));
			past.unshift({ x: tile.x, y: tile.y });
			if (past.length > 16) past.pop();
			smoke.clear();
			past.forEach((q, i) => {
				if (i % 3 !== 2) return;
				const r = 4 + Math.floor(i / 2);
				smoke.rect(q.x - r * U, q.y - (r - 2) * U, 2 * r * U, 2 * (r - 2) * U).rect(q.x - (r - 2) * U, q.y - r * U, 2 * (r - 2) * U, 2 * r * U).fill({ color: i < 6 ? 0xd7b391 : 0x6c5a78, alpha: 0.8 - i * 0.04 });
			});
		});
		tile.destroy();
		smoke.destroy();
	};

	// ── the dawn ─────────────────────────────────────────────────────────────
	/** how far the light's edge travels: it passes a reel every sixteenth, `sunAt` seconds after it sets out */
	const SUN_LONG = BOARD_SIZES.width + 150 * U;
	const sunAt = (x: number) => ((BOARD_SIZES.width + 20 * U - x) / (64 * U)) * (beat() / 4);
	/** the light comes over the board from the right in stepped bands; `reach(x)` as its edge passes */
	const sunrise = async (reach: (x: number) => void) => {
		const g = new PIXI.Graphics();
		glow.addChild(g);
		const BANDS = [[0, 10, 0xfeef6f, 0.75], [10, 26, 0xfdcb25, 0.5], [36, 44, 0xfc8718, 0.34], [80, 70, 0xf63787, 0.18]] as const;
		const w = BOARD_SIZES.width;
		const long = SUN_LONG;
		const d = (long / (64 * U)) * (beat() / 4);
		await animate(d, (u) => {
			const edge = w + 20 * U - long * u;
			reach(edge);
			g.clear();
			for (let row = 0; row < BOARD_SIZES.height; row += 8 * U) {
				// the rays lean: the top of the board catches the sun first
				const lean = (row / BOARD_SIZES.height) * 34 * U;
				for (const [at, wide, color, alpha] of BANDS) {
					const l = Math.max(0, snap(edge + lean + at * U));
					const r = Math.min(w, snap(edge + lean + (at + wide) * U));
					if (r > l) g.rect(l, row, r - l, Math.min(8 * U, BOARD_SIZES.height - row)).fill({ color, alpha });
				}
			}
		});
		// what is left of the glow goes out in four steps
		await animate(0.2, (u) => (g.alpha = 1 - Math.floor(u * 4) / 4));
		g.destroy();
	};

	/** s into the block drawings at which the arms are out */
	const SHRUG = 0.45;
	const SUN = 0.8;
	const DAWN_BPM = 126;
	const api: ZombieStageApi = {
		shoot: async (shots, sticky, free, onCell) => {
			const after = new Map(sticky.map((w) => [keyOf(w), w.multiplier]));
			const rows = [...shots].sort((a, b) => a.row - b.row);
			// one zombie a volley may end on the screen: the last of the best row, when that row got three or more. That
			// row fires last, so nothing happens behind it
			const best = rows.reduce((a, b) => (b.targets.length >= a.targets.length ? b : a), rows[0]);
			const finale = best !== undefined && best.targets.length >= 3;
			if (finale) rows.push(...rows.splice(rows.indexOf(best), 1));
			// every zombie in a line of fire sees it coming
			rows.forEach((shot, i) => shot.targets.forEach((p, n) => scare(p, 0.05 + 0.04 * n + 0.06 * i)));
			const victims = rows.some((shot) => shot.targets.length);
			// the figure beside the board takes its cue on the next frame and says when its first shot leaves, and from where
			await wait(0.02);
			const { castSkillRelease, castMuzzle, castVolley, castCatch } = context.stateGame;
			const release = (castSkillRelease - siegeNow()) / 1000;
			const cued = release > 0 && release < 2.5;
			const hand = cued && castMuzzle ? root.toLocal(castMuzzle) : null;
			// upright, the figure stands under the board: its tile fires alone
			const muzzleAt = hand && hand.x < POST_X ? { x: snap(hand.x), y: snap(hand.y) } : null;
			const first = cued ? release : SHOT_LEAD / speed();
			// two beats after his last throw he has the box again (crewSheets.ts stunt)
			const caught = muzzleAt && castCatch ? root.toLocal(castCatch) : null;
			const home = caught ? { x: snap(caught.x), y: snap(caught.y), at: clock + first + (rows.length - 1) * castVolley.gap + 2 * beat() } : null;
			// their teeth chatter in sixteenths up to the shot
			if (victims) for (let n = 1, step16 = musicClock.beat() / 4; n <= 4 && first - n * step16 > 0.06; n++) say('scare', 0.6 - 0.1 * n, n % 2 ? 1 : 0.9, first - n * step16);
			await Promise.all(rows.map((shot, i) => fireRow(shot, first + i * castVolley.gap, muzzleAt, finale && shot === best, free, onCell, after, i === rows.length - 1 ? home : null)));
			if (leaving.size) await Promise.race([Promise.all([...leaving]), wait(0.55 / speed())]);
			for (const stop of [...scared.values()]) stop();
			// the book's sticky set after the shots is the truth
			if (free) api.setSticky(sticky);
			await wait(0.1 / speed());
		},
		dawn: async (sticky) => {
			// the sting (design/build_zombie_siege_audio.py) has the sun on the roof 0.8 s in, and is the beat from there
			const up = musicClock.next(SUN * 1000 + musicClock.leadMs(), 1);
			say('dawn', 1, 1, delayTo(up) - SUN);
			if (sticky.length) say('dawn_double', 0.9, 1, delayTo(up));
			await wait(delayTo(up) - SUN);
			musicClock.solo(DAWN_BPM, up, 'dawn');
			context.eventEmitter.broadcast({ type: 'soundDawnMusic' });
			await wait(delayTo(up));
			stateDawn = true;
			// fireworks over the roofs beside the board, never on it
			const canvas = context.stateLayoutDerived.canvasSizes();
			const wide = canvas.width > canvas.height;
			for (const [i, side] of ([-1, 1, -1] as const).entries())
				void play(i % 2 ? 'rocketPink' : 'rocketGold', wide ? (side < 0 ? -70 * U : BOARD_SIZES.width + 70 * U) : BOARD_SIZES.width * (side < 0 ? 0.2 : 0.8), (wide ? 30 + i * 14 : -44) * U, { delay: 0.12 + i * 0.32, rate: 1, parent: glow });
			const todo = [...sticky].sort((a, b) => b.reel - a.reel || a.row - b.row);
			const flips: Promise<unknown>[] = [];
			// so that the edge is on the fifth reel a sixteenth after the sun
			const sweep = ((12 / 64) * beat()) / 4;
			todo.forEach((w, i) => say('wild_up', 0.55, step(i % 5), sweep + sunAt(reelCenterX(w.reel))));
			await wait(sweep);
			await sunrise((x) => {
				while (todo.length && x <= reelCenterX(todo[0].reel)) {
					const w = todo.shift()!;
					context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.3 });
					flips.push(flipPlate(w, w.multiplier));
				}
			});
			flips.push(...todo.map((w) => flipPlate(w, w.multiplier)));
			await Promise.all(flips);
			api.setSticky(sticky);
			await wait(0.45 / speed());
		},
		arrive: async (by, sticky, onCell) => {
			await (by === 'tank' ? tank : helicopter)(sticky, onCell);
			api.setSticky(sticky);
			await wait(0.25 / speed());
		},
		block: async (cell) => {
			const raw = context.stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol;
			if (raw?.name !== 'Z') return;
			const name = artNameOf(raw);
			// its arms are out 0.45 s in: on an eighth, with two notes that say what it thinks of the board
			const out = musicClock.next(SHRUG * 1000, 2);
			context.eventEmitter.broadcast({ type: 'soundCue', name: zombieMoanCue(raw.look), volume: 0.35, delay: Math.max(0.06, delayTo(out) - SHRUG), act: true });
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'mock', volume: 0.6, delay: delayTo(out), act: true });
			await wait(delayTo(out) - SHRUG);
			await cels(cell, actKeys(name, 'b', 1, 15), [3, 3, 3, 3, 4, 3, 4, 4, 10, 4, 5, 4, 5, 4, 4], { card: SYMBOL_CARD[name], rate: 1 });
		},
		setSticky: (sticky) => {
			const keep = new Set(sticky.map(keyOf));
			for (const [k, cell] of cells) if (cell.sticky && !keep.has(k)) dropCell(k);
			for (const w of sticky) setCell(w, w.multiplier, true);
		},
		spinEnd: () => {
			// a shrug or a chip still on its way does not ride over the next spin
			for (const stop of [...scared.values()]) stop();
			clearKicks();
			acts.removeChildren().forEach((child) => child.destroy({ children: true }));
			for (const [k, cell] of cells) if (!cell.sticky) dropCell(k);
		},
		clear: () => {
			stateDawn = false;
			for (const stop of [...scared.values()]) stop();
			clearKicks();
			acts.removeChildren().forEach((child) => child.destroy({ children: true }));
			for (const k of [...cells.keys()]) dropCell(k);
		},
	};

	// ── frame ────────────────────────────────────────────────────────────────
	const DIM = DIM_LOOK[boardLook];
	const root = createStage((t) => {
		clock = t;
		for (const tick of frights) tick(t);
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
		// a taped WILD is the reel's own symbol under tape: it steps back, wins and idles with the board
		const winning = context.stateGame.winCelebrationShow ? [] : context.stateGame.winningCells;
		for (const cell of cells.values()) {
			const lit = winning.some((w) => w.reel === cell.p.reel && w.row === cell.p.row);
			const back = winning.length > 0 && !lit;
			if (cell.plate) cell.plate.alpha = back ? 0.45 : 1;
			if (!cell.tile || !cell.face) continue;
			cell.tile.alpha = back ? DIM.alpha : 1;
			cell.tile.tint = back ? DIM.tint : 0xffffff;
			if (lit && cell.wonAt < 0) cell.wonAt = t;
			if (!lit) cell.wonAt = -1;
			const act = lit ? frameActAt('W', ((t - cell.wonAt) * 1000) / actPace()) : back ? null : frameActAt('W_idle', ((t + cell.phase * 1.3) % 10.4) * 1000);
			cell.face.texture = texture(act?.key ?? 'zsW');
			cell.face.anchor.set(act ? act.ax / act.w : 0.5, act ? act.ay / act.h : 0.5);
			cell.face.position.set((act?.dx ?? 0) * U, (act?.dy ?? 0) * U);
		}
	});
	root.addChild(tiles, glow, acts, plates, fx, bodies, front);
	root.zIndex = 7;
	root.label = 'zombie-stage';
	props.onready(api);
	$effect(() => () => {
		corners?.forEach((c) => c.t.destroy());
	});
</script>
