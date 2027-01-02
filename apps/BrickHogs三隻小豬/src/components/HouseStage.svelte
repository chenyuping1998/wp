<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookHouse, BookHouseBuilt } from '../game/typesBookEvent';

	export type HouseStageApi = {
		build: (built: BookHouseBuilt[]) => Promise<void>;
		blow: (houses: BookHouse[], multiplier: number) => Promise<void>;
		arrive: (houses: BookHouse[], multiplier: number) => Promise<void>;
		set: (houses: BookHouse[], multiplier: number) => void;
		win: (positions: Position[]) => void;
		clear: () => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { HOUSE_FRAMES, type HouseAct } from '../game/actSheets';
	import { DIM_LOOK, boardLook } from '../game/boardLook';
	import { BOARD_ART_DOT as U, BOARD_SIZES, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, clamp01 } from '../game/featureStage';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { musicClock } from '../game/musicClock';
	import { PIG_FX, type PigFx } from '../game/pigFx';
	import type { SfxName } from './Sound.svelte';

	/**
	 * The houses (SPEC §3): whole painted cells over the reels, drawn cel by cel, whole art px only.
	 *
	 *   build   a page unfolds into a house; on a standing house it comes up one tier, on brick a chimney goes on and
	 *           the multiplier turns over
	 *   blow    the wolf breathes in (stateGame.wolf), the houses creak; his breath crosses the board from the right:
	 *           straw flies off, wood comes down to straw, brick holds. Something left standing turns the multiplier over
	 *   win     a paying house jumps with its line
	 *
	 * Turbo runs the same drawings faster.
	 */
	type Props = { onready: (api: HouseStageApi) => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const pick = (normal: number, turbo: number) => (stateBet.isTurbo ? turbo : normal);
	const snap = (v: number) => Math.round(v / U) * U;
	const texture = (key: string) => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		return found instanceof PIXI.Texture ? found : PIXI.Texture.EMPTY;
	};
	const say = (name: SfxName, volume = 0.8, rate = 1, delay = 0) => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay, act: true });
	/** seconds to the first point of the music's grid (1 beats, 2 eighths, 4 sixteenths) at least `min` away */
	const onGrid = (min: number, perBeat: number) => Math.max(0, (musicClock.next(min * 1000, perBeat) - performance.now()) / 1000);
	const cue = (kind: 'command' | 'upgrade' | 'sigh') => {
		context.stateGame.castReaction = { kind, seq: context.stateGame.castReaction.seq + 1 };
	};
	const wolf = (act: 'inhale' | 'blow' | 'huffed' | 'laugh', seconds: number) => {
		context.stateGame.wolf = { act, seconds, seq: context.stateGame.wolf.seq + 1 };
	};
	const INK = 0x2b1a1e;

	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	/** a cleared stage ends what was running */
	let run = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});

	const houses = new PIXI.Container();
	const wind = new PIXI.Graphics();
	const fx = new PIXI.Container();
	const plate = new PIXI.Container();

	/** one of the rendered effects (design/build_pig_fx.mjs), its point at x, y */
	const play = async (name: PigFx, x: number, y: number, delay = 0, rate = pick(1, 1.8)) => {
		const { frames, seconds } = PIG_FX[name];
		const s = new PIXI.Sprite(PIXI.Texture.EMPTY);
		s.scale.set(U);
		s.position.set(snap(x), snap(y));
		fx.addChild(s);
		await animate(seconds / rate, (u) => {
			if (s.destroyed) return;
			const t = texture(`bhFx_${name}${Math.min(frames - 1, Math.floor(u * frames))}`);
			s.texture = t;
			if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
		}, delay);
		if (!s.destroyed) s.destroy();
	};

	// ── a house ──────────────────────────────────────────────────────────────
	type House = { reel: number; row: number; tier: number; chimneys: number; sprite: PIXI.Sprite; act: HouseAct | null; frame: number; seq: number };
	const standing = new Map<string, House>();
	const keyOf = (p: Position) => `${p.reel}:${p.row}`;
	const show = (h: House) => {
		const key = h.act ? `bhHouse${h.tier}_${h.act}${h.frame}` : h.tier === 3 && h.chimneys ? `bhHouse3_chimney${Math.min(2, h.chimneys)}` : `bhHouse${h.tier}_still0`;
		const t = texture(key);
		h.sprite.texture = t;
		if (t.defaultAnchor) h.sprite.anchor.copyFrom(t.defaultAnchor);
	};
	const put = (reel: number, row: number, tier: number): House => {
		const sprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
		sprite.scale.set(U);
		sprite.position.set(reelCenterX(reel), rowCenterY(row));
		houses.addChild(sprite);
		const h: House = { reel, row, tier, chimneys: 0, sprite, act: null, frame: 0, seq: 0 };
		standing.set(keyOf(h), h);
		show(h);
		return h;
	};
	const remove = (h: House) => {
		if (standing.get(keyOf(h)) === h) standing.delete(keyOf(h));
		if (!h.sprite.destroyed) h.sprite.destroy();
	};
	/** an act's drawings once over `seconds`; a newer act takes over */
	const perform = async (h: House, act: HouseAct, seconds: number, delay = 0) => {
		const seq = ++h.seq;
		const n = HOUSE_FRAMES[act];
		await animate(seconds, (u) => {
			if (h.sprite.destroyed || h.seq !== seq) return;
			h.act = act;
			h.frame = Math.min(n - 1, Math.floor(u * n));
			show(h);
		}, delay);
		if (h.sprite.destroyed || h.seq !== seq) return;
		h.act = null;
		show(h);
	};
	const footOf = (p: Position) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) + 18 * U });

	// ── the multiplier on the frame's right post ─────────────────────────────
	let multiplier = 1;
	const post = new PIXI.Sprite(PIXI.Texture.EMPTY);
	post.anchor.set(0.5);
	post.scale.set(U);
	const num = new PIXI.Text({ text: '', style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 24 * U, fill: 0xf8cf52, stroke: { color: INK, width: 2 * U, join: 'miter' } } });
	num.anchor.set(0.5);
	plate.addChild(post, num);
	plate.visible = false;
	const showMultiplier = (value: number) => {
		multiplier = value;
		post.texture = texture('bhMult');
		num.text = `x${value}`;
		num.scale.set(1);
		const room = 46 * U;
		if (num.width > room) num.scale.set(room / num.width);
		plate.visible = value > 1 || context.stateGame.gameType === 'freegame';
	};
	const FLIP = [0.6, 0.15, 0.15, 0.6, 1.1, 1];
	/** the plate turns over in hard steps on the music and comes back one rung up */
	const flip = async (value: number) => {
		if (value === multiplier) return;
		const first = !plate.visible;
		const mine = run;
		const seconds = pick(0.3, 0.16);
		const at = Math.max(0, onGrid(seconds / 2, 2) - seconds / 2);
		say('rung_up', 0.9, 1, at);
		let turned = first;
		if (first) showMultiplier(value);
		await animate(seconds, (u) => {
			if (u >= 0.45 && !turned) {
				turned = true;
				showMultiplier(value);
			}
			plate.scale.set(FLIP[Math.min(5, Math.floor(u * 6))], 1);
		}, at);
		if (mine !== run) return;
		plate.scale.set(1);
	};

	// ── the wolf's breath: streaks and torn paper, drawn in whole art px ─────
	const hash = (n: number) => {
		const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
		return v - Math.floor(v);
	};
	const WIDE = BOARD_SIZES.width / U;
	const TALL = BOARD_SIZES.height / U;
	const GUSTS = Array.from({ length: 26 }, (_, i) => ({ y: hash(i) * TALL, late: hash(i + 40) * 0.35, long: 30 + hash(i + 80) * 60, bend: hash(i + 120) * 6, thick: i % 4 === 0 ? 2 : 1 }));
	const SCRAPS = Array.from({ length: 18 }, (_, i) => ({ y: hash(i + 200) * TALL, late: hash(i + 240) * 0.4, sway: 4 + hash(i + 280) * 9, w: 2 + Math.floor(hash(i + 320) * 3) }));
	const drawWind = (u: number) => {
		wind.clear();
		if (u >= 1) return;
		for (const g of GUSTS) {
			const v = (u - g.late) / 0.6;
			if (v <= 0 || v >= 1.35) continue;
			const head = WIDE + 40 - v * (WIDE + 80);
			for (let s = 0; s < g.long; s += 6) {
				const x = head + s;
				if (x > WIDE + 42) break;
				const y = Math.round(g.y + Math.sin((x + g.y) / 22) * g.bend);
				wind.rect(Math.round(x) * U, y * U, 6 * U, g.thick * U).fill({ color: s < g.long * 0.5 ? 0xfffdf4 : 0xd3f0f7, alpha: s < g.long * 0.5 ? 0.9 : 0.5 });
			}
		}
		SCRAPS.forEach((c, i) => {
			const v = (u - c.late) / 0.6;
			if (v <= 0 || v >= 1.2) return;
			const x = Math.round(WIDE + 20 - v * (WIDE + 60));
			const y = Math.round(c.y + Math.sin(v * 9 + i) * c.sway);
			const turn = Math.floor(v * 14 + i) % 2;
			wind.rect((x - 1) * U, (y - 1) * U, ((turn ? c.w : 2) + 2) * U, ((turn ? 2 : c.w) + 2) * U).fill(INK);
			wind.rect(x * U, y * U, (turn ? c.w : 2) * U, (turn ? 2 : c.w) * U).fill([0xfbeecd, 0xf8cf52, 0x8cc257][i % 3]);
		});
	};

	const BUILD_SOUND: readonly SfxName[] = ['build_straw', 'build_wood', 'build_brick'];
	const raise = (reel: number, row: number, tier: number, delay: number) => {
		const old = standing.get(keyOf({ reel, row }));
		const seconds = pick(0.42, 0.22);
		const mine = run;
		say(BUILD_SOUND[tier - 1], 0.8, 1, delay);
		return wait(delay).then(async () => {
			if (mine !== run) return;
			if (old) remove(old);
			const h = put(reel, row, tier);
			const foot = footOf(h);
			void play('puff', foot.x, foot.y);
			if (tier === 3) {
				void play('thud', foot.x, foot.y, seconds * 0.5);
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.35 });
			}
			await perform(h, 'build', seconds);
		});
	};

	const api: HouseStageApi = {
		build: async (built) => {
			const mine = run;
			cue('command');
			await wait(pick(0.16, 0.06));
			for (const b of built) {
				if (mine !== run) return;
				const old = standing.get(keyOf(b));
				if (b.chimney && old) {
					// a chimney on a brick house: one rung up
					old.chimneys += 1;
					const foot = footOf(old);
					say('build_brick', 0.7, 1.15);
					void play('puff', foot.x, foot.y - 26 * U);
					void perform(old, 'win', pick(0.5, 0.3));
					cue('upgrade');
					await flip(b.multiplier);
				} else {
					const delay = onGrid(0.03, pick(2, 4));
					void raise(b.reel, b.row, b.tier, delay);
					await wait(delay + pick(0.2, 0.08));
				}
			}
			await wait(pick(0.3, 0.16));
		},

		blow: async (left, value) => {
			const mine = run;
			const after = new Map(left.map((h) => [keyOf(h), h.tier]));
			// a long breath in, and out on the beat
			const breath = onGrid(pick(0.85, 0.42), pick(1, 2));
			wolf('inhale', breath);
			say('wolf_inhale', 0.85, Math.max(0.7, 0.9 / Math.max(0.2, breath)));
			say('house_creak', 0.5, 1, breath * 0.45);
			for (const h of standing.values()) void perform(h, 'shake', breath * 0.5, breath * 0.5);
			await wait(breath);
			if (mine !== run) return;
			const sweep = pick(0.75, 0.42);
			wolf('blow', sweep + 0.15);
			say('wolf_blow', 1, pick(1, 1.5));
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.8 });
			const gone: Promise<void>[] = [animate(sweep * 1.25, drawWind)];
			const hitAt = (h: House) => sweep * (0.12 + 0.55 * (1 - reelCenterX(h.reel) / BOARD_SIZES.width));
			for (const h of [...standing.values()]) {
				const to = after.get(keyOf(h)) ?? 0;
				const at = hitAt(h);
				const foot = footOf(h);
				if (to === h.tier) {
					gone.push(perform(h, 'shake', pick(0.5, 0.28), at));
					void play('puff', foot.x + 20 * U, foot.y, at);
					if (h.tier === 3) say('brick_hold', 0.7, 1, at);
					continue;
				}
				say(h.tier === 1 ? 'fall_straw' : 'fall_wood', 0.85, 1, at);
				void play(h.tier === 1 ? 'hay' : 'rubble', foot.x, foot.y, at);
				gone.push(
					wait(at).then(async () => {
						if (mine !== run) return;
						// its walls fly off; a wooden house leaves a straw one standing in its place
						standing.delete(keyOf(h));
						const below = to ? put(h.reel, h.row, to) : null;
						if (!h.sprite.destroyed) houses.addChild(h.sprite);
						if (below) void perform(below, 'shake', pick(0.5, 0.28));
						await perform(h, 'fall', pick(0.55, 0.3));
						if (!h.sprite.destroyed) h.sprite.destroy();
					}),
				);
			}
			await Promise.all(gone);
			wind.clear();
			if (mine !== run) return;
			if (left.length) {
				// something stands: he is out of breath, the pigs jump, the multiplier climbs
				wolf('huffed', pick(1.3, 0.8));
				say('wolf_huff', 0.7);
				cue('upgrade');
				await flip(value);
				await wait(pick(0.25, 0.1));
			} else {
				wolf('laugh', pick(1.1, 0.7));
				say('wolf_laugh', 0.7);
				cue('sigh');
				showMultiplier(value);
				await wait(pick(0.45, 0.2));
			}
		},

		arrive: async (list, value) => {
			const mine = run;
			for (const h of list) {
				if (mine !== run) return;
				const delay = onGrid(0.03, 2);
				void raise(h.reel, h.row, h.tier, delay);
				await wait(delay + 0.18);
			}
			await wait(0.35);
			if (mine !== run) return;
			await flip(value);
			await wait(pick(0.35, 0.15));
		},

		set: (list, value) => {
			const want = new Map(list.map((h) => [keyOf(h), h]));
			for (const h of [...standing.values()]) if (!want.has(keyOf(h))) remove(h);
			for (const h of list) {
				const had = standing.get(keyOf(h));
				if (had?.tier === h.tier) continue;
				if (had) remove(had);
				put(h.reel, h.row, h.tier);
			}
			showMultiplier(value);
		},

		win: (positions) => {
			const cells = new Set(positions.map(keyOf));
			for (const h of standing.values()) if (cells.has(keyOf(h))) void perform(h, 'win', pick(1.1, 0.7));
		},

		clear: () => {
			run += 1;
			const waiting = anims;
			anims = [];
			waiting.forEach((a) => a.resolve());
			for (const h of standing.values()) if (!h.sprite.destroyed) h.sprite.destroy();
			standing.clear();
			houses.removeChildren().forEach((c) => !c.destroyed && c.destroy());
			fx.removeChildren().forEach((c) => !c.destroyed && c.destroy());
			wind.clear();
			multiplier = 1;
			plate.scale.set(1);
			plate.visible = false;
		},
	};

	const DIM = DIM_LOOK[boardLook];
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
		// beside the lines only the paying houses stay lit
		const lit = context.stateGame.winCelebrationShow ? [] : context.stateGame.winningCells;
		for (const h of standing.values()) h.sprite.tint = lit.length && !lit.some((c) => c.reel === h.reel && c.row === h.row) ? DIM.tint : 0xffffff;
		const canvas = context.stateLayoutDerived.canvasSizes();
		if (canvas.height > canvas.width) plate.position.set((WIDE - 18) * U, -46 * U);
		else plate.position.set((WIDE + 19 + 24) * U, 40 * U);
	});
	root.label = 'houses';
	root.zIndex = 7;
	root.addChild(houses, wind, fx, plate);
	props.onready(api);
</script>
