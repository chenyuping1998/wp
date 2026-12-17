<script lang="ts" module>
	import type { BookHero } from '../game/typesBookEvent';
	import type { Position } from '../game/types';
	import type { HeroId } from '../game/featureRules';

	export type HeroStageApi = {
		play: (hero: BookHero, performer: HeroId, landed: Position, levelUp: boolean, onCell: (p: Position) => void) => Promise<void>;
		showcase: (performer: HeroId, startedAt: number) => Promise<void>;
		stopShowcase: () => void;
		move: (heroes: (BookHero & { from: Position; left: boolean })[]) => Promise<void>;
		banner: (performer: HeroId | 'all') => Promise<void>;
		spinEnd: () => void;
		clear: () => void;
		restore: (heroes: BookHero[]) => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, BOARD_DIMENSIONS, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, punch, clamp01, fitPlate, plateNumberStyle, multiplierGrade } from '../game/featureStage';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { HERO_IDS, HERO_NAME, HERO_OF_SHAPE, HERO_SKILL } from '../game/featureRules';
	import { BOARD_EXIT_12, BOARD_IDLE_12, BOARD_LEVELUP_15, BOARD_WALK_12, BUST_IDLE_6, HERO_SKILL_16, HERO_SKILL_RELEASE_DRAWING, sheetDrawingAt, sheetFrames, type SheetTable } from '../game/heroSheetTables';

	/**
	 * Hero Squad's heroes on the board (SPEC §3-4).
	 * One persistent stage: every hero is a set of WILD road tiles over its cells and, when it
	 * carries x2 or more, a multiplier plate on its anchor cell.
	 *
	 *   play     the anchor cell glows, then the cells turn WILD outward from the anchor in the performer's
	 *            manner (knight: tiles slide in; archer: arrows mark each tile; mage: fire spreads at the front),
	 *            each cell becoming W on contact (onCell), then
	 *            the plate slams. A level-up flashes the hero's old tiles and adds its new cells the same way.
	 *   move     free games: every sticky hero slides one reel left; a hero whose anchor walked off fades out.
	 *   banner   free games: a band across the middle with the three heroes' busts; the performer steps forward
	 *            lit with its skill name, the other two stay dim (SPEC §3-3). Busts are the heroes' drawn
	 *            bust-call sheets (12-11): the performer shouts its skill, the others hold.
	 *
	 * Base-game heroes go at the next reveal (heroLayerSpinEnd); sticky heroes stay until the free games end.
	 */
	type Props = {
		onready: (api: HeroStageApi) => void;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => ((assets[key] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];

	/** placeholder colour per performer (tile tint, ring, bust tint) on the master palette's warm / green / violet */
	// 12-11: every hero has its own drawn tile (heroSquad/tiles), so the tiles are no longer tinted
	const TINT: Record<HeroId, number> = { knight: 0xffffff, archer: 0xffffff, mage: 0xffffff };
	const TILE_KEY: Record<HeroId, string> = { knight: 'hsKnight', mage: 'hsMage', archer: 'hsArcher' };
	/** tile landing: 8 drawings on a 72x56 canvas around the 64x42 tile (art px); 機制件 holds, no in-betweens */
	const TILE_LAND_HOLDS = [3, 3, 2, 3, 3, 4, 4, 6];
	const TILE_CANVAS = { w: 72 / 64, h: 56 / 42 };
	const BUST_KEY: Record<HeroId, string> = { knight: 'hsKnightBust', mage: 'hsMageBust', archer: 'hsArcherBust' };
	/** bust call, keys only (6 drawings: neutral, inhale, shout starts, PEAK, still shouting, proud grin) */
	// 6 keys, or 12 drawings with the in-betweens (animation brief §3-3 ③ [3,2,2,2,3,2,2,4,4,4,4,4])
	const BUST_CALL_TABLES: Record<number, number[]> = { 6: [6, 6, 5, 16, 10, 20], 12: [3, 2, 2, 2, 3, 2, 2, 4, 4, 4, 4, 4] };
	const ACCENT: Record<HeroId, number> = { knight: 0xe6a64b, archer: 0x6fae5a, mage: 0xd36a3a };
	const BUST_TINT: Record<HeroId, number> = { knight: 0xffffff, archer: 0xffffff, mage: 0xffffff };
	const DIM_TINT = 0x8a8a8a;
	const BUST_IDLE_KEY: Record<HeroId, string> = { knight: 'hsKnightBustIdle', mage: 'hsMageBustIdle', archer: 'hsArcherBustIdle' };
	/** the board heroes (animation brief §3-2): 64 x 64 art px sheets, feet at 58, the figure 46 art px tall */
	const BOARD_KEY: Record<HeroId, string> = { knight: 'hsKnight', mage: 'hsMage', archer: 'hsArcher' };
	const BOARD_FIG = { canvas: 64, foot: 58, figure: 46 };

	const speed = () => (stateBet.isTurbo ? 2 : 1);

	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void; scope?: PIXI.Container };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, scope?: PIXI.Container, delay = 0) =>
		new Promise<void>((resolve) => {
			anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve, scope });
		});
	const wait = (seconds: number, scope?: PIXI.Container) => animate(seconds, () => {}, scope);

	// ── pixel effects (design/build_hero_fx.py, wp/library/pixelfx) ──────────
	/** one art pixel on the board (a cell is 64 x 42 art px) */
	const ART = SYMBOL_WIDTH / 64;
	const snapArt = (v: number) => Math.round(v / ART) * ART;
	type FxOpts = { scale?: number; fps?: number; loop?: number; from?: number; rotation?: number; parent?: PIXI.Container; tint?: number; alpha?: number };
	/** plays sheet hsfx_<name> once (or for `loop` seconds) at x, y; resolves when it ends. 15 fps pixel beat, ×2 in Turbo */
	const playFx = (name: string, x: number, y: number, o: FxOpts = {}) => {
		const frames = sheet(`hsfx_${name}`).slice(o.from ?? 0);
		if (!frames.length) return { sprite: null as PIXI.Sprite | null, done: Promise.resolve() };
		const sp = new PIXI.Sprite(frames[0]);
		sp.roundPixels = true;
		sp.scale.set(o.scale ?? ART);
		sp.rotation = o.rotation ?? 0;
		sp.position.set(x, y);
		if (o.tint !== undefined) sp.tint = o.tint;
		sp.alpha = o.alpha ?? 1;
		(o.parent ?? fx).addChild(sp);
		const fps = (o.fps ?? 15) * speed();
		const dur = o.loop !== undefined ? o.loop : frames.length / fps;
		const done = animate(dur, (u) => {
			const f = Math.floor(u * dur * fps);
			if (u < 1) sp.texture = frames[o.loop !== undefined ? f % frames.length : Math.min(frames.length - 1, f)];
			else sp.destroy();
		}, o.parent);
		return { sprite: sp, done };
	};

	/** where the skill leaves from: the side hero's hand (base game), the banner's middle bust (free games) */
	const launchPoint = () => {
		if (stateGame.gameType === 'freegame') return { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 - SYMBOL_HEIGHT * 0.3 };
		const b = context.stateGameDerived.boardLayout();
		const h = stateGame.castHand;
		if (h.show) return { x: (h.x - b.x) / b.scale + BOARD_SIZES.width / 2, y: (h.y - b.y) / b.scale + BOARD_SIZES.height / 2 };
		return { x: BOARD_SIZES.width + SYMBOL_WIDTH * 0.7, y: BOARD_SIZES.height * 0.45 };
	};

	/** ② the projectile from `a` to `b` in the performer's manner; resolves on contact */
	const fly = async (performer: HeroId, a: { x: number; y: number }, b: { x: number; y: number }, parent = fx) => {
		const s = speed();
		const dist = Math.hypot(b.x - a.x, b.y - a.y);
		const dur = Math.min(0.34, Math.max(0.2, dist / (SYMBOL_WIDTH * 14))) / s;
		// archer: a high arc; mage: a slight lob; knight: the crescent flies flat and fast
		const lift = performer === 'archer' ? Math.min(SYMBOL_HEIGHT * 2.2, dist * 0.4) : performer === 'mage' ? dist * 0.12 : 0;
		const frames = sheet(`hsfx_proj_${performer}`);
		if (!frames.length) return wait(dur, parent);
		const sp = new PIXI.Sprite(frames[0]);
		const scale = ART * (performer === 'knight' ? 1.25 : performer === 'mage' ? 1.4 : 1.6);
		sp.roundPixels = true;
		sp.scale.set(scale);
		sp.position.set(snapArt(a.x), snapArt(a.y));
		sp.rotation = Math.atan2(b.y - a.y - 4 * lift, b.x - a.x);
		parent.addChild(sp);
		const at = (u: number) => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u - lift * 4 * u * (1 - u) });
		let lastTrail = -1;
		await animate(dur, (u) => {
			const e = performer === 'knight' ? 1 - (1 - u) ** 2 : u;
			const p = at(e);
			const q = at(Math.min(1, e + 0.02));
			sp.position.set(snapArt(p.x), snapArt(p.y));
			sp.rotation = Math.atan2(q.y - p.y, q.x - p.x);
			const f = Math.floor(u * dur * 15 * s);
			sp.texture = frames[performer === 'knight' ? Math.min(2, f) : f % frames.length];
			// afterimages every other beat: the knight's crescent and the fireball leave a trail
			if (performer !== 'archer' && f !== lastTrail && u < 0.95) {
				lastTrail = f;
				const ghost = new PIXI.Sprite(sp.texture);
				ghost.roundPixels = true;
				ghost.scale.set(scale);
				ghost.rotation = sp.rotation;
				ghost.position.copyFrom(sp.position);
				ghost.alpha = 0.5;
				ghost.tint = ACCENT[performer];
				parent.addChildAt(ghost, Math.max(0, parent.getChildIndex(sp)));
				void animate(0.16 / s, (v) => {
					ghost.alpha = 0.5 * (1 - v);
					ghost.scale.set(scale * (1 - 0.3 * v));
					if (v >= 1) ghost.destroy();
				}, parent);
			}
			if (u >= 1) sp.destroy();
		}, parent);
	};

	// ── 12-12 class impacts (動畫要符合職業風格、酷炫) ───────────────────────
	/** the longest charge shown at the hand (a longer wait for the figure's release idles first) */
	const CHARGE_MAX = 0.6;
	/** the board holds on the contact before the cells turn (Turbo halves it) */
	const HIT_STOP = 0.12;
	/** palette_herosquad: cream, gold, amber, flame, ember, leaf, bark */
	const PX = { cream: 0xfcf4e6, gold: 0xf2c25a, amber: 0xffa03a, flame: 0xd8572a, ember: 0x7b322a, leaf: 0xb4e454, moss: 0x9cb46c, bark: 0x6b3d2e };

	/** a hard-edged pixel square of `size` art px */
	const pixel = (colour: number, size: number, parent: PIXI.Container) => {
		const sp = new PIXI.Sprite(PIXI.Texture.WHITE);
		sp.anchor.set(0.5);
		sp.width = sp.height = size * ART;
		sp.tint = colour;
		sp.roundPixels = true;
		parent.addChild(sp);
		return sp;
	};
	/** A short flash inside the struck cell, held above the symbol during hit-stop. */
	const flashContact = ({ x, y }: { x: number; y: number }, colour: number, parent: PIXI.Container) => {
		const s = speed();
		const g = new PIXI.Graphics();
		const w = SYMBOL_WIDTH / 2 - 2 * ART;
		const h = SYMBOL_HEIGHT / 2 - 2 * ART;
		g.rect(-w, -h, 2 * w, 2 * h).fill({ color: colour, alpha: 0.18 });
		for (const sx of [-1, 1]) {
			for (const sy of [-1, 1]) {
				const cornerX = sx < 0 ? -w : w - 10 * ART;
				const cornerY = sy < 0 ? -h : h - 2 * ART;
				g.rect(cornerX, cornerY, 10 * ART, 2 * ART).fill(colour);
				g.rect(sx < 0 ? -w : w - 2 * ART, sy < 0 ? -h : h - 7 * ART, 2 * ART, 7 * ART).fill(colour);
			}
		}
		g.position.set(x, y);
		parent.addChild(g);
		void animate(HIT_STOP / s, (u) => {
			g.alpha = u < 0.4 ? 1 : u < 0.75 ? 0.6 : 0.3;
			if (u >= 1) g.destroy();
		}, parent);
	};
	/** a burst of pixel embers / chips: out fast, gravity, three hard alpha steps */
	const scatter = (x: number, y: number, colours: number[], count: number, reach: number, lift: number, parent: PIXI.Container) => {
		const s = speed();
		for (let i = 0; i < count; i++) {
			const a = (i / count) * Math.PI * 2 + (((i * 7919) % 97) / 97) * 0.7;
			const v = reach * (0.55 + (((i * 104729) % 89) / 89) * 0.6);
			const sp = pixel(colours[i % colours.length], 2 + (i % 3 === 0 ? 1 : 0), parent);
			sp.position.set(snapArt(x), snapArt(y));
			const d = (0.42 + (i % 4) * 0.05) / s;
			void animate(d, (u) => {
				const e = 1 - (1 - u) ** 2;
				sp.position.set(snapArt(x + Math.cos(a) * v * e), snapArt(y + Math.sin(a) * v * e * lift + SYMBOL_HEIGHT * 0.9 * u * u));
				sp.alpha = u < 0.55 ? 1 : u < 0.8 ? 0.6 : 0.25;
				if (u >= 1) sp.destroy();
			}, parent);
		}
	};
	/** the knight's slash: a long blade of light through the cell along the strike, opening then thinning */
	const slash = (x: number, y: number, angle: number, length: number, parent: PIXI.Container) => {
		const s = speed();
		const g = new PIXI.Graphics();
		g.position.set(x, y);
		g.rotation = angle;
		parent.addChild(g);
		void animate(0.26 / s, (u) => {
			g.clear();
			const open = Math.min(1, u / 0.3);
			const thin = u < 0.3 ? 1 : 1 - (u - 0.3) / 0.7;
			const len = length * (0.35 + 0.65 * open);
			const h = Math.max(1, Math.round(5 * thin)) * ART;
			g.rect(-len / 2, -h * 1.6, len, h * 3.2).fill({ color: PX.gold, alpha: 0.75 * thin });
			g.rect(-len / 2, -h / 2, len, h).fill(PX.cream);
			if (u >= 1) g.destroy();
		}, parent);
	};
	const impact = (performer: HeroId, from: { x: number; y: number }, to: { x: number; y: number }, parent = fx) => {
		flashContact(to, performer === 'mage' ? PX.amber : performer === 'archer' ? PX.leaf : PX.cream, parent);
		if (performer === 'knight') {
			// DASH STRIKE: the blade's line carries on through the cell, a crossing cut a beat later, steel chips
			const angle = Math.atan2(to.y - from.y, to.x - from.x);
			slash(to.x, to.y, angle, SYMBOL_WIDTH * 3.2, parent);
			void wait(0.07 / speed(), parent).then(() => {
				if (!parent.destroyed) slash(to.x, to.y, angle + Math.PI / 2.4, SYMBOL_WIDTH * 2, parent);
			});
			scatter(to.x, to.y, [PX.cream, PX.gold, PX.gold], 12, SYMBOL_WIDTH * 0.9, 0.5, parent);
		} else if (performer === 'mage') {
			// FIREBALL: embers blow out and fall around the target.
			scatter(to.x, to.y, [PX.gold, PX.amber, PX.flame, PX.ember], 22, SYMBOL_WIDTH * 1.4, 0.75, parent);
		} else {
			// ARROW RAIN: splinters and leaf bits kicked up where the volley bites
			scatter(to.x, to.y + SYMBOL_HEIGHT * 0.2, [PX.bark, PX.moss, PX.leaf], 14, SYMBOL_WIDTH * 0.7, 0.4, parent);
		}
	};
	/** the archer looses three: the lead arrow on the target, two flankers a hair later and wide */
	const volley = async (from: { x: number; y: number }, to: { x: number; y: number }, parent = fx) => {
		const s = speed();
		const spread = SYMBOL_WIDTH * 0.32;
		const flanker = async (delay: number, x: number, y: number) => {
			await wait(delay / s, parent);
			if (!parent.destroyed) await fly('archer', from, { x: to.x + x, y: to.y + y }, parent);
		};
		void flanker(0.05, -spread, SYMBOL_HEIGHT * 0.12);
		void flanker(0.09, spread, -SYMBOL_HEIGHT * 0.08);
		await fly('archer', from, to, parent);
	};

	// ── heroes ───────────────────────────────────────────────────────────────
	type Vis = {
		data: BookHero;
		performer: HeroId;
		root: PIXI.Container;
		tiles: Map<string, PIXI.Sprite>;
		plate: PIXI.Container | null;
		/** 1–3 level stars under the shield (batch 3 star-a: drawing 0 dark, 7 lit at rest) */
		stars: PIXI.Container | null;
		/** free games: the hero standing on its anchor cell while it sticks (§3-2) */
		fig: Fig | null;
	};
	type Fig = { s: PIXI.Sprite; hero: HeroId; table: SheetTable; sheet: 'Idle' | 'Walk' | 'Levelup' | 'Exit'; start: number; loop: boolean };
	const heroes = new Map<number, Vis>();
	const key = (p: Position) => `${p.reel}:${p.row}`;
	const centre = (p: Position) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) });

	const layer = new PIXI.Container();
	layer.sortableChildren = true;
	const fx = new PIXI.Container();
	fx.zIndex = 10;
	const bannerRoot = new PIXI.Container();
	bannerRoot.zIndex = 20;
	bannerRoot.visible = false;

	const makeTile = (p: Position, performer: HeroId) => {
		const s = new PIXI.Sprite(tex(`${TILE_KEY[performer]}Tile`));
		s.anchor.set(0.5);
		s.width = SYMBOL_WIDTH;
		s.height = SYMBOL_HEIGHT;
		s.roundPixels = true;
		const c = centre(p);
		s.position.set(c.x, c.y);
		s.tint = TINT[performer];
		(s as PIXI.Sprite & { baseTint?: number }).baseTint = TINT[performer];
		return s;
	};

	const makePlate = (multiplier: number) => {
		const plate = new PIXI.Container();
		// 12-11 batch 3: Hero Squad's bronze / silver / gold shields (board/mult_plate_*, 19x20 art px), drawn at
		// exactly one board art px per shield px; Loot Knight's plates stay the fallback until they load
		const own = tex(`hsMultPlate${Math.min(2, multiplierGrade(multiplier))}`);
		const back = new PIXI.Sprite(own);
		back.anchor.set(0.5);
		back.roundPixels = true;
		const num = new PIXI.Text({ text: `×${multiplier}`, style: plateNumberStyle(multiplier, 64) });
		num.anchor.set(0.5);
		plate.addChild(back, num);
		if (own !== PIXI.Texture.EMPTY) fitPlate(back, num, own.height * ART, SYMBOL_WIDTH);
		else fitPlate(back, num, SYMBOL_HEIGHT * 0.46, SYMBOL_WIDTH * 0.78);
		plate.zIndex = 5;
		return plate;
	};

	const placePlate = (vis: Vis) => {
		if (vis.plate) {
			vis.root.removeChild(vis.plate);
			vis.plate.destroy({ children: true });
			vis.plate = null;
		}
		placeStars(vis);
		if (vis.data.multiplier <= 1 || vis.data.reel < 0) return;
		const plate = makePlate(vis.data.multiplier);
		const c = centre({ reel: vis.data.reel, row: vis.data.row });
		plate.position.set(c.x, c.y + SYMBOL_HEIGHT * 0.14);
		vis.root.addChild(plate);
		vis.plate = plate;
	};

	// the hero's level as 1–3 stars in a row under the shield's tip (美術需求單 §4 等級星); a level-up lights the
	// newest one through the 8 drawings (lightStar)
	const STAR_LIT = 7;
	/** the hero whose newest star is about to light: it stays dark until lightStar plays it */
	let starPending: Vis | null = null;
	const placeStars = (vis: Vis) => {
		if (vis.stars) {
			vis.root.removeChild(vis.stars);
			vis.stars.destroy({ children: true });
			vis.stars = null;
		}
		const frames = sheet('hsLevelStar');
		if (!frames.length || vis.data.reel < 0) return;
		const row = new PIXI.Container();
		row.zIndex = 6;
		const n = 3;
		const step = 9 * ART;
		for (let i = 0; i < n; i++) {
			const lit = vis.data.level - (starPending === vis ? 1 : 0);
			const st = new PIXI.Sprite(frames[i < lit ? STAR_LIT : 0]);
			st.anchor.set(0.5);
			st.roundPixels = true;
			st.scale.set(ART);
			st.x = (i - (n - 1) / 2) * step;
			row.addChild(st);
		}
		const c = centre({ reel: vis.data.reel, row: vis.data.row });
		row.position.set(c.x, c.y + SYMBOL_HEIGHT * 0.47);
		vis.root.addChild(row);
		vis.stars = row;
	};
	const lightStar = (vis: Vis) => {
		const frames = sheet('hsLevelStar');
		const st = vis.stars?.children[Math.min(2, vis.data.level - 1)] as PIXI.Sprite | undefined;
		if (!st || frames.length < 8) return Promise.resolve();
		// dark → lighting → brightest (a pixel bigger) → settles: 8 drawings at 15 fps (Turbo doubles)
		return animate(8 / 15 / speed(), (u) => (st.texture = frames[Math.min(STAR_LIT, Math.floor(u * 8))]));
	};

	const newVis = (hero: BookHero, performer: HeroId): Vis => {
		const root = new PIXI.Container();
		root.sortableChildren = true;
		layer.addChild(root);
		const vis: Vis = { data: hero, performer, root, tiles: new Map(), plate: null, stars: null, fig: null };
		heroes.set(hero.id, vis);
		return vis;
	};

	/** the board hero on the anchor cell: as tall as 0.8 of a cell, feet a little above the cell's bottom edge, under
	 * the multiplier plate; idles (one breath, 3 s still), walks with every move, cheers on a level-up */
	const figAct = (vis: Vis, sheetName: Fig['sheet']) => {
		if (!vis.fig) return;
		vis.fig.sheet = sheetName;
		vis.fig.table = sheetName === 'Walk' ? BOARD_WALK_12 : sheetName === 'Levelup' ? BOARD_LEVELUP_15 : sheetName === 'Exit' ? BOARD_EXIT_12 : BOARD_IDLE_12;
		vis.fig.loop = sheetName === 'Idle';
		vis.fig.start = clock;
	};
	const placeFig = (vis: Vis) => {
		if (!vis.data.sticky || vis.data.reel < 0) return;
		if (!sheet(`${BOARD_KEY[vis.performer]}BoardIdle`).length) return;
		if (!vis.fig) {
			const s = new PIXI.Sprite(sheet(`${BOARD_KEY[vis.performer]}BoardIdle`)[0]);
			s.anchor.set(0.5, BOARD_FIG.foot / BOARD_FIG.canvas);
			s.roundPixels = true;
			s.zIndex = 4;
			const k = (SYMBOL_HEIGHT * 0.8) / BOARD_FIG.figure;
			s.scale.set(k * (BOARD_FIG.canvas / Math.max(1, s.texture.orig.height)));
			vis.root.addChild(s);
			vis.fig = { s, hero: vis.performer, table: BOARD_IDLE_12, sheet: 'Idle', start: clock, loop: true };
		}
		const c = centre({ reel: vis.data.reel, row: vis.data.row });
		vis.fig.s.position.set(c.x, c.y + SYMBOL_HEIGHT * 0.44);
	};
	const tickFig = (vis: Vis) => {
		const fig = vis.fig;
		if (!fig) return;
		const frames = sheet(`${BOARD_KEY[fig.hero]}Board${fig.sheet}`);
		if (!frames.length) return;
		const f = (clock - fig.start) * 60 * (fig.sheet === 'Idle' ? 1 : speed());
		if (!fig.loop && f >= sheetFrames(fig.table)) {
			if (fig.sheet === 'Exit') return void (fig.s.visible = false);
			return figAct(vis, 'Idle');
		}
		fig.s.texture = frames[sheetDrawingAt(fig.table, f, fig.loop) % frames.length];
	};

	const dropVis = (vis: Vis) => {
		layer.removeChild(vis.root);
		vis.root.destroy({ children: true });
		heroes.delete(vis.data.id);
	};

	const distanceFrom = (p: Position, from: Position) => Math.abs(p.reel - from.reel) + Math.abs(p.row - from.row);

	const glowCell = (p: Position, colour: number, dur: number) => {
		const g = new PIXI.Graphics();
		const c = centre(p);
		g.rect(-SYMBOL_WIDTH / 2 + 4, -SYMBOL_HEIGHT / 2 + 4, SYMBOL_WIDTH - 8, SYMBOL_HEIGHT - 8).stroke({ color: colour, width: 10 });
		g.position.set(c.x, c.y);
		fx.addChild(g);
		return animate(dur, (u) => {
			g.alpha = 0.55 + 0.45 * Math.sin(u * Math.PI * 4);
			if (u >= 1) g.destroy();
		});
	};

	/** the archer's volley: a drawn arrow drops point first onto the cell, a leaf-green spark where it bites */
	const arrowDrop = (p: Position, dur: number) => {
		const c = centre(p);
		const frames = sheet('hsfx_proj_archer');
		const sp = new PIXI.Sprite(frames[0] ?? PIXI.Texture.EMPTY);
		sp.roundPixels = true;
		sp.scale.set(ART * 1.6);
		sp.rotation = Math.PI / 2 + 0.18;
		sp.position.set(snapArt(c.x - SYMBOL_WIDTH * 0.35), snapArt(c.y - SYMBOL_HEIGHT * 1.6));
		fx.addChild(sp);
		return animate(dur, (u) => {
			const e = u * u;
			sp.position.set(snapArt(c.x - SYMBOL_WIDTH * 0.35 * (1 - e)), snapArt(c.y - SYMBOL_HEIGHT * 1.6 * (1 - e)));
			if (frames.length) sp.texture = frames[Math.floor(u * 4) % frames.length];
			if (u >= 1) {
				sp.destroy();
				void playFx('pave_archer', c.x, c.y, { rotation: -Math.PI / 2, scale: ART * 1.2 }).done;
			}
		});
	};

	/** the tile's drawn landing (drop in, touch down, squash, settle), then the resting tile */
	const landTile = (tile: PIXI.Sprite, performer: HeroId, p: Position, from: Position, onTouch: () => void) => {
		const frames = sheet(`${TILE_KEY[performer]}TileLand`);
		const rest = tex(`${TILE_KEY[performer]}Tile`);
		if (frames.length < TILE_LAND_HOLDS.length) {
			onTouch();
			return Promise.resolve();
		}
		const total = TILE_LAND_HOLDS.reduce((a, b) => a + b, 0);
		const dur = total / 60 / speed();
		const touchFrame = TILE_LAND_HOLDS[0] + TILE_LAND_HOLDS[1];
		const c = centre(p);
		const dx = performer === 'knight' ? Math.sign(p.reel - from.reel) * SYMBOL_WIDTH / 2 : 0;
		const dy = performer === 'knight' ? Math.sign(p.row - from.row) * SYMBOL_HEIGHT / 2 : 0;
		let touched = false;
		tile.texture = frames[0];
		tile.width = SYMBOL_WIDTH * TILE_CANVAS.w;
		tile.height = SYMBOL_HEIGHT * TILE_CANVAS.h;
		tile.position.set(c.x - snapArt(dx), c.y - snapArt(dy));
		return animate(dur, (u) => {
			const slide = (1 - Math.min(1, u * total / touchFrame)) ** 2;
			tile.position.set(c.x - snapArt(dx * slide), c.y - snapArt(dy * slide));
			if (!touched && u * total >= touchFrame) {
				touched = true;
				onTouch();
				void playFx('dust', c.x, c.y + SYMBOL_HEIGHT * 0.46, { scale: ART * 0.62, fps: 20 }).done;
			}
			let f = u * total;
			let i = 0;
			while (i < TILE_LAND_HOLDS.length - 1 && f >= TILE_LAND_HOLDS[i]) f -= TILE_LAND_HOLDS[i++];
			if (u < 1) {
				tile.texture = frames[i];
				tile.width = SYMBOL_WIDTH * TILE_CANVAS.w;
				tile.height = SYMBOL_HEIGHT * TILE_CANVAS.h;
			} else {
				tile.texture = rest;
				tile.width = SYMBOL_WIDTH;
				tile.height = SYMBOL_HEIGHT;
			}
		});
	};

	/** one cell turning WILD in the performer's manner */
	const turnCell = async (vis: Vis, p: Position, from: Position, onTouch: () => void) => {
		const s = speed();
		const tile = makeTile(p, vis.performer);
		tile.visible = false;
		vis.root.addChild(tile);
		vis.tiles.set(key(p), tile);
		const c = centre(p);
		if (vis.performer === 'archer') {
			await arrowDrop(p, 0.16 / s);
		} else if (vis.performer === 'mage') {
			void playFx('pave_mage', c.x, c.y + SYMBOL_HEIGHT * 0.35, { scale: ART * 0.62, fps: 18 }).done;
		} else {
			const dx = p.reel - from.reel;
			const dy = p.row - from.row;
			void playFx('pave_knight', c.x, c.y, { rotation: Math.atan2(dy, dx) + Math.PI, scale: ART * 1.1 }).done;
		}
		tile.visible = true;
		await landTile(tile, vis.performer, p, from, onTouch);
	};

	const plateSlam = async (vis: Vis) => {
		placePlate(vis);
		if (!vis.plate) return;
		const plate = vis.plate;
		const grade = multiplierGrade(vis.data.multiplier);
		const stamp = grade >= 3 ? 'multiplier_stamp_3' : grade === 2 ? 'multiplier_stamp_2' : 'multiplier_stamp';
		context.eventEmitter.broadcast({ type: 'soundCue', name: stamp, volume: 0.9 });
		if (grade > 0) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: grade });
		const d = 0.22 / speed();
		await animate(d, (u) => plate.scale.set(Math.max(0.01, punch(u * d, d))));
	};

	// The selection flourish owns only transient FX. It can be removed as soon
	// as the player opens the picker or starts a round.
	let showcaseLayer: PIXI.Container | undefined;
	const stopShowcase = () => {
		showcaseLayer?.destroy({ children: true });
		showcaseLayer = undefined;
	};
	const showcaseReleaseMs = HERO_SKILL_16.holds.slice(0, HERO_SKILL_RELEASE_DRAWING).reduce((sum, hold) => sum + hold, 0) * 1000 / 60;
	const showSkill = async (performer: HeroId, startedAt: number) => {
		if (stateGame.gameType !== 'basegame' || !context.stateXstateDerived.isIdle()) return;
		stopShowcase();
		const parent = new PIXI.Container({ label: `hero-showcase:${performer}`, eventMode: 'none' });
		showcaseLayer = parent;
		fx.addChild(parent);

		const from = stateGame.castHand.show ? launchPoint() : {
			x: BOARD_SIZES.width * 0.62,
			y: BOARD_SIZES.height - SYMBOL_HEIGHT * 0.18,
		};
		const to = centre({ reel: Math.floor(BOARD_DIMENSIONS.x / 2), row: Math.ceil(BOARD_DIMENSIONS.y / 2) });
		const lead = Math.max(0.001, (startedAt + showcaseReleaseMs - performance.now()) / 1000);
		const cue = (part: 'charge' | 'release' | 'hit', volume: number) =>
			context.eventEmitter.broadcast({ type: 'soundCue', name: `hero_${part}_${performer}`, volume });
		cue('charge', 0.55);
		void playFx(`charge_${performer}`, from.x, from.y, {
			from: performer === 'knight' ? 12 : 0, loop: lead, fps: 30, scale: ART * 0.9, parent,
		}).done;
		await wait(lead, parent);
		if (parent.destroyed) return;
		cue('release', 0.65);
		await (performer === 'archer' ? volley(from, to, parent) : fly(performer, from, to, parent));
		if (parent.destroyed) return;
		cue('hit', 0.55);
		const hit = playFx(`hit_${performer}`, to.x, to.y + SYMBOL_HEIGHT * 0.22, {
			scale: ART * 1.2, fps: 20, parent,
		});
		impact(performer, from, to, parent);
		await Promise.all([hit.done, wait(0.6 / speed(), parent)]);
		if (showcaseLayer === parent) stopShowcase();
	};

	const api: HeroStageApi = {
		showcase: showSkill,
		stopShowcase,
		play: async (hero, performer, landed, levelUp, onCell) => {
			stopShowcase();
			const s = speed();
			let vis = heroes.get(hero.id);
			if (!vis) vis = newVis(hero, performer);
			const old = new Set(vis.tiles.keys());
			vis.data = hero;
			// each hero's own sounds (音效需求單 §2-2): charge while the cell glows, release as it fires
			const sfx = (part: 'charge' | 'release' | 'hit' | 'pave') => `hero_${part}_${performer}` as const;
			// ① charge at the hand (the anchor cell already glows), ② the projectile flies, ③ it bites the HERO cell
			const from = launchPoint();
			const to = centre(landed);
			// 12-12 (音效對拍): the side hero's skill started with this play (bookEventHandlerMap cue('skill')); its
			// release drawing is the launch. Wait one tick for PixelFigure to publish when that is, then charge up to
			// it. No figure (portrait without room, a skill already over): the old fixed charge.
			await wait(0.001);
			const lead = (stateGame.castSkillRelease - performance.now()) / 1000;
			const charge = lead > 0.15 ? Math.min(lead, 1.4 / s) : 0.45 / s;
			if (charge > CHARGE_MAX / s) await wait(charge - CHARGE_MAX / s);
			const chargeFor = Math.min(charge, CHARGE_MAX / s);
			context.eventEmitter.broadcast({ type: 'soundCue', name: sfx('charge'), volume: 0.85 });
			void glowCell(landed, ACCENT[performer], chargeFor + 0.1 / s);
			if (performer === 'knight') void playFx('charge_knight', from.x, from.y, { from: 12, fps: 30, scale: ART * 0.9 }).done;
			else void playFx(`charge_${performer}`, from.x, from.y, { loop: chargeFor, fps: 30, scale: ART * 0.9 }).done;
			await wait(chargeFor);
			context.eventEmitter.broadcast({ type: 'soundCue', name: sfx('release'), volume: 0.9 });
			await (performer === 'archer' ? volley(from, to) : fly(performer, from, to));
			context.eventEmitter.broadcast({ type: 'soundCue', name: sfx('hit'), volume: 0.85 });
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: performer === 'mage' ? 1.3 : 1 });
			void playFx(`hit_${performer}`, to.x, to.y + SYMBOL_HEIGHT * 0.3, { scale: ART * 1.25, fps: 20 }).done;
			// the class's own impact (動畫: 職業風格): the knight's slash, the mage's blast, the archer's spray
			impact(performer, from, to);
			// hit-stop: the board holds on the contact a beat before the cells turn
			await wait(HIT_STOP / s);
			if (levelUp) {
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'hero_levelup', volume: 0.85 });
				// the old tiles flash white once
				const tiles = [...vis.tiles.values()];
				await animate(0.18 / s, (u) => tiles.forEach((t) => (t.alpha = u < 1 ? 0.55 + 0.45 * Math.cos(u * Math.PI * 4) : 1)));
			}
			const fresh = hero.cells.filter((p) => !old.has(key(p)));
			const waves = new Map<number, Position[]>();
			for (const p of fresh) {
				const distance = distanceFrom(p, landed);
				if (!waves.has(distance)) waves.set(distance, []);
				waves.get(distance)!.push(p);
			}
			const step = (performer === 'mage' ? 0.085 : 0.1) / s;
			const distances = [...waves.keys()].sort((a, b) => a - b);
			const landings: Promise<void>[] = [];
			let previous = distances[0];
			for (const distance of distances) {
				if (distance > previous) await wait((distance - previous) * step);
				previous = distance;
				let sounded = false;
				for (const p of waves.get(distance)!) landings.push(turnCell(vis, p, landed, () => {
					onCell(p);
					// Opposite arms land together. Give each wave one note on contact.
					if (sounded) return;
					sounded = true;
					const semis = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16][Math.min(distance - distances[0], 9)];
					context.eventEmitter.broadcast({ type: 'soundCue', name: sfx('pave'), volume: 0.6, rate: 2 ** (semis / 12) });
				}));
			}
			await Promise.all(landings);
			// cells it no longer covers (none today: areas only grow on a level-up)
			for (const [k, t] of vis.tiles) {
				if (!hero.cells.some((p) => key(p) === k)) {
					vis.root.removeChild(t);
					t.destroy();
					vis.tiles.delete(k);
				}
			}
			if (levelUp) context.eventEmitter.broadcast({ type: 'soundCue', name: 'mult_flip', volume: 0.8 });
			placeFig(vis);
			if (levelUp) {
				// the drawn LEVEL UP! burst over the anchor (gold pillar, the letters, sparks falling)
				const a = centre({ reel: hero.reel, row: hero.row });
				void playFx('levelup', a.x, a.y + SYMBOL_HEIGHT * 0.45, { scale: ART * 0.95, fps: 20 }).done;
			}
			if (levelUp && vis.fig) {
				figAct(vis, 'Levelup');
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'board_cheer', volume: 0.7, delay: (7 * 2.5) / 60 / s });
			}
			if (levelUp) starPending = vis;
			await plateSlam(vis);
			starPending = null;
			if (levelUp) await lightStar(vis);
			await wait(0.25 / s);
		},
		move: async (moves) => {
			const s = speed();
			const d = 0.35 / s;
			const moving = moves.map((m) => ({ m, vis: heroes.get(m.id) })).filter((x) => x.vis);
			if (moving.length === 0) return;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'hero_walk', volume: 0.7 });
			// a hero walking off the board dissolves into embers as it steps (§3-2 走出盤面)
			moving.forEach(({ m, vis }) => figAct(vis!, m.left && sheet(`${BOARD_KEY[vis!.performer]}BoardExit`).length ? 'Exit' : 'Walk'));
			if (moving.some(({ m }) => m.left)) context.eventEmitter.broadcast({ type: 'soundCue', name: 'hero_exit', volume: 0.7, delay: 0.1 / s });
			await animate(d, (u) => {
				const e = u * u * (3 - 2 * u);
				moving.forEach(({ m, vis }) => {
					vis!.root.x = -SYMBOL_WIDTH * e;
					// the tiles go out in steps with the figure (pixel-art fade: four hard steps)
					if (m.left) vis!.root.alpha = 1 - Math.floor(e * 4) / 4;
				});
			});
			moving.forEach(({ m, vis }) => {
				const v = vis!;
				if (m.left) return dropVis(v);
				v.root.x = 0;
				v.data = m;
				// rebuild the tiles on the new cells (a row hero at L1 grows one cell as it walks left)
				v.tiles.forEach((t) => t.destroy());
				v.tiles.clear();
				m.cells.forEach((p) => {
					const t = makeTile(p, v.performer);
					v.root.addChild(t);
					v.tiles.set(key(p), t);
				});
				placePlate(v);
				placeFig(v);
			});
		},
		banner: (performer) => showBanner(performer),
		spinEnd: () => {
			stopShowcase();
			for (const vis of [...heroes.values()]) if (!vis.data.sticky) dropVis(vis);
		},
		clear: () => {
			stopShowcase();
			for (const vis of [...heroes.values()]) dropVis(vis);
			anims.forEach((a) => a.resolve());
			anims = [];
			fx.removeChildren().forEach((c) => c.destroy());
			bannerRoot.visible = false;
		},
		restore: (list) => {
			api.clear();
			list.forEach((hero) => {
				const vis = newVis(hero, performerOf(hero));
				hero.cells.forEach((p) => {
					const t = makeTile(p, vis.performer);
					vis.root.addChild(t);
					vis.tiles.set(key(p), t);
				});
				placePlate(vis);
				placeFig(vis);
			});
		},
	};

	// free games: the shape's owner plays it (the restore has no pick to go by either)
	const performerOf = (hero: BookHero) => HERO_OF_SHAPE[hero.shape];

	// ── the skill banner ─────────────────────────────────────────────────────
	const bandW = BOARD_SIZES.width + SYMBOL_WIDTH * 0.8;
	const bandH = SYMBOL_HEIGHT * 2.1;
	// 12-11 batch 3 banner-a (board/banner, 186x71 banner px at 2 board art px each = the band's width): the cloth
	// is rows 11–54 of the drawing (44 px = 88 art px = 2.1 cells, the old band's height); it unrolls from the left
	// roller, the tassels swing once and rest. The dark band stays as the fallback until the sheet loads.
	const CLOTH = { top: 11, bottom: 55, h: 71, k: 2 };
	const cloth = new PIXI.Sprite(PIXI.Texture.EMPTY);
	cloth.anchor.set(0, (CLOTH.top + CLOTH.bottom) / 2 / CLOTH.h);
	cloth.roundPixels = true;
	cloth.scale.set(CLOTH.k * ART);
	cloth.x = -bandW / 2;
	const content = new PIXI.Container();
	const band = new PIXI.Graphics();
	band.rect(-bandW / 2, -bandH / 2, bandW, bandH).fill({ color: 0x151321, alpha: 0.92 });
	band.rect(-bandW / 2, -bandH / 2, bandW, 10).fill(0xe6a64b);
	band.rect(-bandW / 2, bandH / 2 - 10, bandW, 10).fill(0xe6a64b);
	const busts = HERO_IDS.map((id) => {
		const frames = sheet(BUST_KEY[id]);
		const s = new PIXI.Sprite(frames[0] ?? tex('hhDriver'));
		s.anchor.set(0.5, 1);
		s.roundPixels = true;
		// the bust canvas is 120 art px tall with the bust 92 of it: the bust fills ~1.05 of the band
		const h = SYMBOL_HEIGHT * 2.1 * 1.35;
		const k = h / Math.max(1, s.texture.height);
		s.scale.set(k);
		(s as PIXI.Sprite & { k?: number }).k = k;
		const name = new PIXI.Text({
			text: HERO_NAME[id],
			style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 30, fill: 0xf3e6c4, stroke: { color: 0x151321, width: 6 } },
		});
		name.anchor.set(0.5, 0);
		return { id, s, name };
	});
	const skill = new PIXI.Text({
		text: '',
		style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 64, fill: 0xe6a64b, stroke: { color: 0x151321, width: 10 } },
	});
	skill.anchor.set(0.5);
	// 12-11 batch 4: the skills' word marks (hud/words; art px dash_strike 158x21, fireball 139x21, arrow_rain
	// 172x25, hero_squad 160x61); the font text stays as the fallback until they load
	const SKILL_WORD: Record<HeroId | 'all', { key: string; w: number; h: number }> = {
		knight: { key: 'hsWordDashStrike', w: 158, h: 21 },
		mage: { key: 'hsWordFireball', w: 139, h: 21 },
		archer: { key: 'hsWordArrowRain', w: 172, h: 25 },
		all: { key: 'hsWordHeroSquad', w: 160, h: 61 },
	};
	const skillWord = new PIXI.Sprite(PIXI.Texture.EMPTY);
	skillWord.anchor.set(0.5);
	skillWord.roundPixels = true;
	content.sortableChildren = true;
	content.addChild(...busts.map((b) => b.s), ...busts.map((b) => b.name), skill, skillWord);
	bannerRoot.addChild(band, cloth, content);
	bannerRoot.position.set(BOARD_SIZES.width / 2, BOARD_SIZES.height / 2);

	let bannerIdle: HeroId[] = [];
	let bannerIdleStart = 0;
	const showBanner = async (performer: HeroId | 'all') => {
		const s = speed();
		const slotX = [-SYMBOL_WIDTH * 1.55, 0, SYMBOL_WIDTH * 1.55];
		// the performer takes the middle slot; the other two keep their order on the sides
		const order = performer === 'all' ? [...HERO_IDS] : [HERO_IDS.find((h) => h !== performer)!, performer, HERO_IDS.filter((h) => h !== performer)[1]];
		busts.forEach((b) => {
			const slot = order.indexOf(b.id);
			const lit = performer === 'all' || b.id === performer;
			const k = (b.s as PIXI.Sprite & { k?: number }).k ?? 1;
			b.s.x = slotX[slot];
			b.s.y = bandH / 2 - 10;
			b.s.scale.set(k * (lit && performer !== 'all' ? 1.18 : 0.9));
			b.s.tint = lit ? BUST_TINT[b.id] : DIM_TINT;
			b.s.zIndex = lit ? 2 : 1;
			b.name.position.set(slotX[slot], bandH / 2 - 52);
			b.name.alpha = lit ? 1 : 0.55;
		});
		skill.text = performer === 'all' ? 'HERO SQUAD!' : HERO_SKILL[performer];
		skill.position.set(performer === 'all' ? 0 : SYMBOL_WIDTH * 0.9, -bandH * 0.18);
		{
			const word = SKILL_WORD[performer];
			const wt = tex(word.key);
			skill.visible = wt === PIXI.Texture.EMPTY;
			skillWord.visible = !skill.visible;
			skillWord.texture = wt;
			// whole art px: the word's art pixel matches the board's (a cell is 64 art px), ×1.5 for the shout
			const k = ART * (performer === 'all' ? 1.1 : 1.5);
			skillWord.scale.set((k * word.w) / Math.max(1, wt.width));
			// the word rides on the band's top edge, centred over the busts (it never covers a face)
			skillWord.position.set(0, -bandH * 0.5);
		}
		bannerRoot.visible = true;
		context.eventEmitter.broadcast({ type: 'soundCue', name: 'banner_open', volume: 0.8 });
		context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
		// the drawn banner takes 5 drawings to unroll (~15 fps); the fallback band only opens
		const inD = (sheet('hsBanner').length >= 8 ? 0.33 : 0.18) / s;
		context.eventEmitter.broadcast({ type: 'soundCue', name: performer === 'all' ? 'banner_fg_all' : `hero_call_${performer}`, volume: 0.95, delay: inD });
		// the performer calls its skill (bust drawings), every bust in 'all'; the others hold their first drawing
		const callLen = sheet(BUST_KEY[performer === 'all' ? 'knight' : performer]).length;
		const BUST_CALL_HOLDS = BUST_CALL_TABLES[callLen] ?? BUST_CALL_TABLES[6];
		const total = BUST_CALL_HOLDS.reduce((a, b) => a + b, 0);
		busts.forEach((b) => (b.s.texture = sheet(BUST_KEY[b.id])[0] ?? b.s.texture));
		// the dimmed busts keep their idle (§3-3: a blink loop while the performer calls)
		bannerIdle = performer === 'all' ? [] : HERO_IDS.filter((h) => h !== performer);
		bannerIdleStart = clock;
		void animate(total / 60 / s, (u) => {
			let f = u * total;
			let i = 0;
			while (i < BUST_CALL_HOLDS.length - 1 && f >= BUST_CALL_HOLDS[i]) f -= BUST_CALL_HOLDS[i++];
			busts.forEach((b) => {
				if (performer !== 'all' && b.id !== performer) return;
				const frames = sheet(BUST_KEY[b.id]);
				if (frames.length) b.s.texture = frames[u < 1 ? Math.min(i, frames.length - 1) : frames.length - 1];
			});
		}, undefined, inD);
		const roll = sheet('hsBanner');
		const drawn = roll.length >= 8;
		band.visible = !drawn;
		cloth.visible = drawn;
		const hold = (performer === 'all' ? 1.45 : 0.65) / s;
		if (drawn) {
			// the cloth unrolls (drawings 0–4) under the busts, which rise out of it as it opens; then the tassels
			// swing out, back and rest (5–7) while the performer calls; closing rolls it back up (4 → 0)
			bannerRoot.scale.set(1);
			bannerRoot.alpha = 1;
			content.alpha = 0;
			await animate(inD, (u) => {
				cloth.texture = roll[Math.min(4, Math.floor(u * 5))];
				const v = clamp01((u - 0.55) / 0.45);
				content.alpha = v;
				content.scale.set(1, Math.max(0.01, v));
				skill.scale.set(punch(u * inD, inD) || 0.01);
				skillWord.alpha = v;
			});
			const swing = Math.min(hold, 3 / 10 / s);
			void animate(swing, (u) => (cloth.texture = roll[5 + Math.min(2, Math.floor(u * 3))]));
			await wait(hold);
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'banner_close', volume: 0.7 });
			context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			await animate(0.24 / s, (u) => {
				content.alpha = 1 - clamp01(u / 0.4);
				cloth.texture = roll[Math.max(0, 4 - Math.floor(u * 5))];
				// the rolled-up banner drops out in four hard steps (pixel-art fade)
				bannerRoot.alpha = u < 0.8 ? 1 : 1 - Math.ceil(((u - 0.8) / 0.2) * 4) / 4;
			});
			bannerRoot.visible = false;
			return;
		}
		content.alpha = 1;
		content.scale.set(1);
		await animate(inD, (u) => {
			bannerRoot.scale.set(1, Math.max(0.01, u));
			bannerRoot.alpha = u;
			skill.scale.set(punch(u * inD, inD) || 0.01);
			skillWord.alpha = Math.min(1, u * 2);
		});
		// 'all' holds for the whole trio phrase (banner_fg_all, about 1.6 s)
		await wait(hold);
		context.eventEmitter.broadcast({ type: 'soundCue', name: 'banner_close', volume: 0.7 });
		context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
		await animate(0.16 / s, (u) => {
			bannerRoot.scale.set(1, Math.max(0.01, 1 - u));
			bannerRoot.alpha = 1 - u;
		});
		bannerRoot.visible = false;
	};

	// ── frame ────────────────────────────────────────────────────────────────
	const root = createStage((t) => {
		clock = t;
		const done: Anim[] = [];
		for (const a of anims) {
			if (a.scope?.destroyed) {
				done.push(a);
				continue;
			}
			if (t < a.start) continue;
			const u = clamp01((t - a.start) / a.dur);
			a.update(u);
			if (u >= 1) done.push(a);
		}
		if (done.length) {
			anims = anims.filter((a) => !done.includes(a));
			done.forEach((a) => a.resolve());
		}
		for (const vis of heroes.values()) tickFig(vis);
		if (bannerRoot.visible)
			busts.forEach((b, i) => {
				if (!bannerIdle.includes(b.id)) return;
				const frames = sheet(BUST_IDLE_KEY[b.id]);
				if (frames.length) b.s.texture = frames[sheetDrawingAt(BUST_IDLE_6, (t - bannerIdleStart) * 60 + i * 23, true) % frames.length];
			});
		// while lines are drawn, a tile on a paying line stays lit and the others step back (as CarRun)
		const winning = context.stateGame.winningCells;
		for (const vis of heroes.values()) {
			for (const [k, tile] of vis.tiles) {
				const [reel, row] = k.split(':').map(Number);
				const paying = winning.some((w) => w.reel === reel && w.row === row);
				const base = (tile as PIXI.Sprite & { baseTint?: number }).baseTint ?? 0xffffff;
				if (tile.tint !== 0xffffff || winning.length > 0) tile.tint = winning.length > 0 && !paying ? DIM_TINT : base;
			}
		}
	});
	root.addChild(layer, fx, bannerRoot);
	root.sortableChildren = true;
	root.zIndex = 6;
	root.label = 'hero-stage';
	props.onready(api);
</script>
