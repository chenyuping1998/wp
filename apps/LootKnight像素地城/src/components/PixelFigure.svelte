<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Texture } from 'pixi.js';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import ParentRef from './ParentRef.svelte';
	import type { Container as PixiContainer } from 'pixi.js';
	import { drawKnightGuard, drawKnightImpact } from '../game/knightFx';
	import {
		CAST_ART_FACTOR,
		CAST_BIG_FPS,
		CAST_FLOURISH,
		CAST_SIGH,
		CAST_WATCH,
		castIdle,
		castBigDrawingAt,
		castBigHolds,
		castBigSequence,
		castReact,
	} from '../game/castBigTimeline';

	/**
	 * Loot Knight's side figure.
	 * 12-05 rewrite ("動態要更順"):
	 * - the clock is the display's own frame (rAF), so a 2-frame hold shows 2 frames; it used to be a
	 *   15 Hz setInterval that skipped short holds and showed the idle on uneven 67 / 133 ms steps;
	 * - one size for every sheet: the idle grid is 112×160 art px, the castbig sheets carry the same grid at
	 *   `meta.artFactor` (3), so one art pixel is the same size on screen in all of them;
	 * - the idle restarts at its first drawing when an action ends.
	 * 12-05 second pass ("轉輪啟動時騎士的動作太短像抽動", "人物動作不夠大"):
	 * - `watch` (the reels spin) goes into a ready pose (castbig/<who>_watch), breathes on it while the reels run
	 *   and goes back to rest on the next cue (the stop, a win), never cut;
	 * - small reactions and celebrations have separate sheets and timing.
	 * An action is a list of steps (sheet, drawing, hold); a cue that comes while the figure is ready plays the
	 * watch exit first.
	 */
	type Action = 'idle' | 'react' | 'celebrate' | 'watch' | 'sigh';
	type Props = {
		who: 'driver' | 'rival';
		x: number;
		y: number;
		height: number;
		width?: number;
		action: Action;
		seq: number;
		rate?: number;
		repeat?: number;
		alpha?: number;
		facing?: 'left' | 'right';
		/** the board-side figure (Cast): plays its foley on the drawn keys and draws its contact shadow, landing
		 *  squash and dust. Off for the cards' copies. */
		fx?: boolean;
	};
	type Sheet = 'idle' | 'still' | 'celebrate' | 'small' | 'watch' | 'lose' | 'getup' | 'flourish';
	type Step = { sheet: Sheet; drawing: number; hold: number };

	/**
	 * 12-12 "人物動作跟音效再優化": the drawn keys get their sound and their weight. A cue fires when the step that
	 * shows that drawing starts (sheet + drawing, by the sheet's drawing count so a short sheet never fires a long
	 * sheet's table); `land` adds the squash and the dust on that drawing (its strength). The boss swaps the steel
	 * for her staff and the sword's ring for a spell.
	 */
	type CueName =
		| 'cast_swing' | 'cast_jump' | 'cast_cheer' | 'cast_land' | 'cast_clang' | 'cast_pump' | 'cast_ready'
		| 'cast_nod' | 'cast_kneel' | 'cast_toss' | 'cast_catch' | 'cast_staff' | 'cast_magic';
	type Cue = { name: CueName; volume: number; land?: number; onlyWatch?: boolean };
	/** 12-18 「人物動作的音效跟動畫要再加強」: every cast cue a quarter louder, and the big beats get a second layer */
	const CUE_GAIN = 1.25;
	type Layer = { name: 'sword_cut' | 'duel_fall' | 'sword_draw' | 'coin_shimmer' | 'duel_flash'; volume: number; delay: number; rate?: number };
	const LAYERS: Partial<Record<CueName, Layer[]>> = {
		cast_swing: [{ name: 'sword_cut', volume: 0.32, delay: 0.03 }],
		// the big win's landing: the body's thud, then the flash of the slam (fx/cast/cast_slam)
		cast_land: [{ name: 'duel_fall', volume: 0.55, delay: 0 }, { name: 'duel_flash', volume: 0.3, delay: 0.02 }],
		cast_kneel: [{ name: 'duel_fall', volume: 0.3, delay: 0 }],
		// 12-18 second pass: the take-off whooshes the steel, the top of the jump rings, the shield bites
		cast_jump: [{ name: 'sword_draw', volume: 0.22, delay: 0 }],
		cast_cheer: [{ name: 'coin_shimmer', volume: 0.2, delay: 0.05 }],
		cast_clang: [{ name: 'sword_cut', volume: 0.2, delay: 0, rate: 1.35 }],
		cast_pump: [{ name: 'sword_cut', volume: 0.14, delay: 0.02, rate: 1.5 }],
	};
	/** shield beats: the gold parry sparks (fx/cast/cast_clang) on the shield, art px from the foot anchor */
	const SHIELD_FX: Partial<Record<Sheet, Record<number, { x: number; y: number }>>> = {
		celebrate: { 10: { x: 22, y: -82 } },
		getup: { 8: { x: 18, y: -62 } },
		small: { 10: { x: 20, y: -70 } },
	};
	const CUES: Partial<Record<Sheet, { drawings: number; at: Record<number, Cue> }>> = {
		// rest, m, dip (2), m, the wide stance (4) … ready (8): only on the way in
		watch: { drawings: 12, at: { 2: { name: 'cast_ready', volume: 0.4, onlyWatch: true }, 4: { name: 'cast_nod', volume: 0.3, onlyWatch: true, land: 0.35 } } },
		// crouch, the swing round (4), the fist pump / staff slam (10)
		small: { drawings: 15, at: { 4: { name: 'cast_swing', volume: 0.45 }, 10: { name: 'cast_pump', volume: 0.65, land: 0.5 } } },
		// crouch, take-off (4), the jump's top (6), landing (8), the shield raised high (10; 12-12 redrawn from 9 + 11 by
		// design/cels/fix_shield/raise_shield.py, the shield arm used to show beside the helmet), the swing (12)
		celebrate: {
			drawings: 30,
			at: {
				4: { name: 'cast_jump', volume: 0.55 },
				6: { name: 'cast_cheer', volume: 0.7 },
				8: { name: 'cast_land', volume: 0.85, land: 1 },
				10: { name: 'cast_pump', volume: 0.6 },
				12: { name: 'cast_swing', volume: 0.45 },
			},
		},
		// the shock (4), the knee (10)
		lose: { drawings: 15, at: { 4: { name: 'cast_nod', volume: 0.4 }, 10: { name: 'cast_kneel', volume: 0.7, land: 0.7 } } },
		// push up (4), the sword pulled out (6), the shield slap (8)
		getup: { drawings: 12, at: { 4: { name: 'cast_nod', volume: 0.3 }, 6: { name: 'cast_ready', volume: 0.45 }, 8: { name: 'cast_clang', volume: 0.45 } } },
		// the toss (4), the catch behind the back (10): quiet, it plays while idle
		flourish: { drawings: 15, at: { 4: { name: 'cast_toss', volume: 0.32 }, 10: { name: 'cast_catch', volume: 0.42 } } },
	};
	type KnightBeat = { kind: 'cut' | 'guard' | 'contact'; x: number; y: number; span: number; dx?: number; dy?: number };
	// Offset from the foot anchor on the round 2 drawing. The shield's rim
	// stays outside the forearm; the cut begins on the exposed sword edge.
	const KNIGHT_BEATS: Partial<Record<Sheet, Record<number, KnightBeat>>> = {
		watch: { 4: { kind: 'guard', x: 21, y: -73, span: 240 } },
		small: { 8: { kind: 'cut', x: -43, y: -46, dx: -20, dy: 31, span: 240 } },
		celebrate: {
			6: { kind: 'cut', x: -34, y: -164, dx: 12, dy: -37, span: 240 },
			10: { kind: 'contact', x: 22, y: -82, span: 210 },
			12: { kind: 'cut', x: -44, y: -100, dx: -34, dy: -26, span: 280 },
		},
	};
	const RIVAL_SWAP: Partial<Record<CueName, CueName>> = { cast_clang: 'cast_staff', cast_cheer: 'cast_magic', cast_land: 'cast_staff', cast_catch: 'cast_staff' };
	/** celebrate drawings where the figure is off the ground (the contact shadow shrinks) */
	const AIRBORNE: Record<number, number> = { 4: 0.8, 5: 0.7, 6: 0.6, 7: 0.75 };

	const props: Props = $props();
	const app = getContextApp();
	const keys = {
		driver: {
			idle: 'lkKnightIdle', still: 'hhDriver', celebrate: 'hhCastBigDriver', small: 'lkKnightSmall', watch: 'lkKnightWatch',
			lose: 'hhCastLoseDriver', getup: 'lkKnightGetup', flourish: 'lkKnightFlourish',
		},
		rival: {
			idle: 'lkBossIdle', still: 'hhRival', celebrate: 'hhCastBigRival', small: 'lkBossSmall', watch: 'lkBossWatch',
			lose: 'hhCastLoseRival', getup: 'lkBossGetup', flourish: 'lkBossFlourish',
		},
	} as const;
	/** the idle grid's height in art px (design/build_loot_knight_art.py figures) */
	const GRID_H = 160;
	/** atlas px per art px of the castbig sheets (their JSON meta.artFactor; round 2 stores 1) */
	const BIG_FACTOR = CAST_ART_FACTOR;
	/** the idle sheet (people/<who>_idle) is stored at art size */
	const IDLE_FACTOR = 1;
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	let time = $state(performance.now());
	let started = $state(performance.now());
	const boardKnight = $derived(Boolean(props.fx && props.who === 'driver'));
	let knightElapsed = $state(0);
	/** the action shown before the current cue (a cue after `watch` plays its exit first) */
	let from: Action = 'idle';
	let fromAction = $state<Action>('idle');

	const frames = (sheet: Sheet): Texture[] => {
		const list = assets[keys[props.who][sheet]];
		return Array.isArray(list) ? list : [];
	};
	const steps = (sheet: Sheet, s: { sequence: readonly number[]; holds: readonly number[] }): Step[] =>
		s.sequence.map((drawing, i) => ({ sheet, drawing, hold: s.holds[i] ?? 0 }));

	$effect(() => {
		props.seq;
		const now = props.action;
		fromAction = from;
		from = now;
		started = performance.now();
		knightElapsed = 0;
	});

	onMount(() => {
		let raf = 0;
		let previous = performance.now();
		const tick = (now: number) => {
			time = now;
			// Present the weapon beats even when the board is expensive to draw.
			if (boardKnight) knightElapsed += Math.min(40, Math.max(0, now - previous));
			previous = now;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const watchTable = $derived(CAST_WATCH[frames('watch').length]);

	/** the cue's steps: the watch exit when it comes out of the ready pose, then the action's own */
	const plan = $derived.by((): Step[] => {
		const out: Step[] = [];
		if (fromAction === 'watch' && props.action !== 'watch' && watchTable) out.push(...steps('watch', watchTable.exit));
		const big = frames('celebrate').length;
		// (a second `watch` while ready, the scatter tease, keeps breathing on the pose)
		if (props.action === 'watch' && watchTable) {
			if (fromAction !== 'watch') out.push(...steps('watch', watchTable.enter));
		}
		else if (props.action === 'react' && frames('small').length) out.push(...steps('small', castReact(frames('small').length)));
		else if (props.action === 'celebrate' && big)
			out.push(...steps('celebrate', { sequence: castBigSequence(props.who, big), holds: castBigHolds(props.who, big) }));
		// 12-12 a lost tease: down onto one knee with a sigh, then back up (lose 15 + getup 12, the getup's first
		// drawing is the lose's last)
		else if (props.action === 'sigh' && frames('lose').length >= 15 && frames('getup').length >= 12) {
			out.push(...steps('lose', CAST_SIGH.lose), ...steps('getup', CAST_SIGH.getup));
		}
		return out;
	});

	const sum = (holds: readonly number[]) => holds.reduce((a, b) => a + b, 0);
	const pick = (sheet: Sheet, drawing: number) => {
		const list = frames(sheet);
		return list.length ? (list[drawing % list.length] ?? null) : null;
	};

	/** the drawing on screen and whether it comes from a castbig sheet */
	type Shown = { texture: Texture | null; big: boolean; key?: string; sheet?: Sheet; drawing?: number };
	const shown = $derived.by((): Shown => {
		const elapsed = boardKnight ? knightElapsed : Math.max(0, time - started);
		const frames60 = (elapsed * (props.rate ?? 1) * CAST_BIG_FPS) / 1000;
		const holds = plan.map((s) => s.hold);
		const length = sum(holds);
		const gap = (props.repeat ?? 0) * CAST_BIG_FPS;
		const local = props.repeat && length ? frames60 % (length + gap) : frames60;
		if (local < length) {
			const index = castBigDrawingAt(holds, local);
			const step = plan[index];
			const texture = step && pick(step.sheet, step.drawing);
			if (texture) return { texture, big: step.sheet !== 'idle', key: `p${started}:${index}`, sheet: step.sheet, drawing: step.drawing };
		}
		const after = local - length;
		// ready: breathe on the ready pose until the next cue
		if (props.action === 'watch' && watchTable) {
			const loop = watchTable.loop;
			const step = castBigDrawingAt(loop.holds, after % sum(loop.holds));
			const texture = pick('watch', loop.sequence[step] ?? 0);
			if (texture) return { texture, big: true };
		}
		// idle (from its first drawing once an action is over; on the wall clock when nothing has played)
		const idleAt = plan.length || props.action !== 'idle' ? after : (time * CAST_BIG_FPS) / 1000;
		const idle = frames('idle');
		const table = castIdle(idle.length);
		const idleLen = sum(table.holds);
		const inCycle = Math.max(0, idleAt);
		// 12-12: every CAST_FLOURISH.every idle cycles the figure plays its little show (the sword tossed and
		// caught / the staff twirled), then the idle starts again
		const flourish = frames('flourish');
		if (flourish.length >= 15) {
			const showLen = sum(CAST_FLOURISH.holds);
			const period = idleLen * CAST_FLOURISH.every + showLen;
			const at = inCycle % period;
			if (at >= idleLen * CAST_FLOURISH.every) {
				const step = castBigDrawingAt(CAST_FLOURISH.holds, at - idleLen * CAST_FLOURISH.every);
				const drawing = CAST_FLOURISH.sequence[step] ?? 0;
				const texture = flourish[drawing];
				if (texture) return { texture, big: true, key: `f${Math.floor(inCycle / period)}:${step}`, sheet: 'flourish', drawing };
			}
			if (idle.length) {
				const step = castBigDrawingAt(table.holds, at % idleLen);
				return { texture: idle[(table.sequence[step] ?? 0) % idle.length] ?? idle[0], big: false };
			}
		}
		if (idle.length) {
			const step = castBigDrawingAt(table.holds, inCycle % idleLen);
			return { texture: idle[(table.sequence[step] ?? 0) % idle.length] ?? idle[0], big: false };
		}
		return { texture: null, big: false };
	});

	const texture = $derived(shown.texture ?? (assets[keys[props.who].still] as Texture | undefined) ?? Texture.EMPTY);

	/** screen units per art pixel: the idle grid fills `height`, clamped by `width` */
	const artPx = $derived.by(() => {
		const byHeight = props.height / GRID_H;
		const idleW = 112;
		return props.width ? Math.min(byHeight, props.width / idleW) : byHeight;
	});
	const drawScale = $derived(shown.big ? artPx / BIG_FACTOR : artPx / IDLE_FACTOR);

	// ── 12-18 library fx (wp/library/pixelfx via design/build_cast_fx.py): sword slash, landing dust ──
	type FxKey = 'lkCastSlash' | 'lkCastLanding' | 'lkCastClang' | 'lkCastSlam';
	type FxPlay = { key: FxKey; at: number; x: number; y: number; flip: number; size: number };
	/** the sheets are every second frame of a 30 fps render: the game's 15 fps pixel beat */
	const FX_FRAME_MS = 1000 / 15;
	/** one effect pixel on screen, as a share of the figure's art pixel (the renders are drawn for a bigger actor) */
	const FX_SCALE: Record<FxKey, number> = { lkCastSlash: 0.65, lkCastLanding: 0.55, lkCastClang: 0.5, lkCastSlam: 0.6 };
	const fxFrames = (key: FxKey) => ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[key] as Texture[] | undefined;
	let fxPlays = $state<FxPlay[]>([]);
	let fxNode: PixiContainer | undefined;
	/** x, y in art px from the foot anchor; flip 1 = as rendered (swings to the right) */
	const playFx = (key: FxKey, x: number, y: number, flip: number, size: number) => {
		if (!props.fx || !fxFrames(key)?.length) return;
		const now = performance.now();
		fxPlays = [...fxPlays.filter((f) => now - f.at < (fxFrames(f.key)?.length ?? 0) * FX_FRAME_MS), { key, at: now, x, y, flip, size }];
	};

	// ── 12-12 foley + weight (fx) ──
	const context = props.fx ? getContext() : null;
	let lastKey: string | undefined;
	let primed = false;
	/** the last landing: when (ms) and how hard (0..1) */
	let landing = $state({ at: -1e9, size: 0 });
	let knightBeats = $state<{ at: number; seq: number; beat: KnightBeat }[]>([]);
	/** the steps of a run (`p<start>` = the cue's plan, `f<cycle>` = an idle flourish) */
	const runSteps = (run: string): { sheet: Sheet; drawing: number }[] =>
		run.startsWith('p') ? plan : CAST_FLOURISH.sequence.map((drawing) => ({ sheet: 'flourish' as const, drawing }));
	const fire = (sheet: Sheet, drawing: number) => {
		const table = CUES[sheet];
		if (!table || frames(sheet).length !== table.drawings) return;
		const beat = KNIGHT_BEATS[sheet]?.[drawing];
		// 12-19 (「一般連線得分時角色揮劍，左下方的黃色劍氣不要殘留」): the line win's swing sends the crescent along
		// the lines (WinLines) instead; only the big reaction keeps its slash fx
		if (beat && boardKnight && beat.kind === 'cut' && sheet === 'small') {
			// no fx
		} else if (beat && boardKnight && beat.kind === 'cut') {
			// 12-18: the cut is the library's sword slash (fx/cast/cast_slash), swung the way the figure faces
			const direction = props.facing === 'right' ? -1 : 1;
			playFx('lkCastSlash', beat.x * direction, beat.y, -direction, 1);
		} else if (beat && boardKnight && (sheet !== 'watch' || props.action === 'watch')) {
			knightBeats = knightBeats.filter((item) => knightElapsed - item.at < item.beat.span && item.seq === props.seq);
			knightBeats.push({ at: knightElapsed, seq: props.seq, beat });
		}
		const cue = table.at[drawing];
		if (!cue || (cue.onlyWatch && props.action !== 'watch')) return;
		const name = props.who === 'rival' ? (RIVAL_SWAP[cue.name] ?? cue.name) : cue.name;
		if (props.who === 'driver' && cue.name === 'cast_swing') {
			// 12-19 (「劍氣改成從騎士手上飛出去」): the win lines' crescent leaves from the sword hand — the small
			// reaction's cut point (KNIGHT_BEATS small 8), turned the way the figure faces
			const hand = KNIGHT_BEATS.small?.[8];
			const direction = props.facing === 'right' ? -1 : 1;
			stateGame.knightSwingFrom = hand && fxNode ? fxNode.toGlobal({ x: hand.x * direction * artPx, y: hand.y * artPx }) : null;
			stateGame.knightSwingAt = performance.now();
		}
		context?.eventEmitter.broadcast({ type: 'soundCue', name, volume: Math.min(1, cue.volume * CUE_GAIN) });
		const layers = props.who === 'driver' || name === cue.name ? LAYERS[cue.name] : undefined;
		for (const layer of layers ?? []) {
			context?.eventEmitter.broadcast({ type: 'soundCue', name: layer.name, volume: layer.volume, delay: layer.delay, rate: layer.rate });
		}
		const shield = props.who === 'driver' ? SHIELD_FX[sheet]?.[drawing] : undefined;
		if (shield) playFx('lkCastClang', shield.x * (props.facing === 'right' ? -1 : 1), shield.y, 1, 1);
		if (cue.land) {
			landing = { at: performance.now(), size: cue.land };
			// the full landing of the big win slams; the rest raise dust
			playFx(cue.land >= 1 ? 'lkCastSlam' : 'lkCastLanding', 0, 0, 1, cue.land);
		}
	};
	$effect(() => {
		const { key } = shown;
		if (!props.fx) return;
		// never sound a step the figure was already on when it mounted
		if (!primed) {
			primed = true;
			lastKey = key;
			return;
		}
		if (key === lastKey) return;
		const [run, index] = key ? key.split(':') : ['', ''];
		const [lastRun, lastIndex] = lastKey ? lastKey.split(':') : ['', ''];
		lastKey = key;
		if (!key) return;
		// a dropped frame can pass over a short hold: sound every step since the last one shown in the same run
		// (a hidden tab that comes back far into a run sounds only where it is, not a pile-up)
		let from = run === lastRun ? Number(lastIndex) + 1 : 0;
		if (Number(index) - from > 3) from = Number(index);
		const steps = runSteps(run);
		for (let i = Math.max(0, Math.min(from, Number(index))); i <= Number(index); i++) {
			const step = steps[i];
			if (step) untrack(() => fire(step.sheet, step.drawing));
		}
	});

	/** 0..1 of the landing still to go, in three steps (pixel art: the squash snaps, it does not ease) */
	const LAND_MS = 150;
	const landLeft = $derived(Math.max(0, 1 - (time - landing.at) / LAND_MS));
	const squash = $derived(props.fx ? Math.ceil(landLeft * 3) / 3 * landing.size : 0);
	/** 12-18: a heavy landing (>= 0.7) kicks the figure sideways a whole art pixel or two, alternating, for ~130 ms */
	const SHAKE_MS = 130;
	const shakeX = $derived.by(() => {
		if (!props.fx || landing.size < 0.7) return 0;
		const t = time - landing.at;
		if (t < 0 || t >= SHAKE_MS) return 0;
		const step = Math.floor(t / (1000 / 30));
		return (step % 2 ? -1 : 1) * Math.ceil(2 * landing.size * (1 - t / SHAKE_MS)) * artPx;
	});
	const DUST_MS = 420;
	const dustT = $derived((time - landing.at) / DUST_MS);
	/** six puffs either side of the boots: dx, rise (art px over the life), size */
	const PUFFS = [
		[-1, 7, 3], [-1, 12, 2], [-1, 17, 2],
		[1, 8, 3], [1, 13, 2], [1, 18, 2],
	] as const;
	const air = $derived(shown.sheet === 'celebrate' && shown.drawing !== undefined ? (AIRBORNE[shown.drawing] ?? 1) : 1);

	const drawShadow = (g: PixiGraphics) => {
		g.clear();
		if (!props.fx) return;
		const px = artPx;
		const w = 30 * air;
		// a stepped ellipse, one art pixel per row
		const rows = [0.55, 0.9, 1, 0.9, 0.55];
		rows.forEach((k, i) => {
			const rw = Math.round(w * k);
			g.rect(Math.round((-rw / 2) * px), Math.round((i - 3) * px), Math.round(rw * px), Math.ceil(px));
		});
		g.fill({ color: 0x07080f, alpha: 0.34 * air });
	};
	const drawWeaponFx = (g: PixiGraphics) => {
		g.clear();
		if (props.who !== 'driver') return;
		const px = Math.max(1, Math.round(artPx * 1.8));
		const direction = props.facing === 'right' ? -1 : 1;
		for (const { at, seq, beat } of knightBeats) {
			if (seq !== props.seq) continue;
			const phase = (knightElapsed - at) * (props.rate ?? 1) / beat.span;
			const x = beat.x * artPx * direction * (1 + 0.03 * squash);
			const y = beat.y * artPx * (1 - 0.05 * squash);
			if (beat.kind === 'guard') {
				drawKnightGuard(g, x, y, px, phase, direction);
			} else {
				drawKnightImpact(g, x, y, px, phase);
			}
		}
	};
	const drawDust = (g: PixiGraphics) => {
		g.clear();
		if (!props.fx || dustT < 0 || dustT >= 1) return;
		const px = artPx;
		const spread = 1 - (1 - dustT) * (1 - dustT);
		const alpha = 0.55 * (1 - dustT) * landing.size;
		for (const [side, reach, size] of PUFFS) {
			const x = side * (10 + reach * landing.size * spread);
			const y = -1 - 4 * spread * (reach / 18);
			const s = Math.max(1, Math.round(size * (1 - dustT * 0.5)));
			g.rect(Math.round(x * px - (s * px) / 2), Math.round(y * px - s * px), Math.round(s * px), Math.round(s * px));
		}
		g.fill({ color: 0x8d90a6, alpha });
	};
</script>

<Container x={Math.round(props.x)} y={Math.round(props.y)} alpha={props.alpha ?? 1}>
	{#if props.fx}
		<Graphics draw={drawShadow} />
	{/if}
</Container>
<Container
	x={Math.round(props.x + shakeX)}
	y={Math.round(props.y)}
	alpha={props.alpha ?? 1}
	scale={{ x: (props.facing === 'right' ? -1 : 1) * (1 + 0.03 * squash), y: 1 - 0.05 * squash }}
>
	<BaseSprite
		{texture}
		roundPixels
		anchor={texture.defaultAnchor ?? { x: 0.5, y: 0.95 }}
		width={texture.orig.width * drawScale}
		height={texture.orig.height * drawScale}
	/>
</Container>
{#if props.fx}
	<Container x={Math.round(props.x)} y={Math.round(props.y)} alpha={props.alpha ?? 1}>
		<Graphics draw={drawDust} />
		<ParentRef onref={(node) => (fxNode = node)} />
		{#each fxPlays as play (play.at + play.key)}
			{@const frames = fxFrames(play.key) ?? []}
			{@const index = Math.floor((time - play.at) / FX_FRAME_MS)}
			{#if index >= 0 && index < frames.length}
				{@const s = artPx * FX_SCALE[play.key] * (play.key === 'lkCastLanding' ? 0.6 + 0.4 * play.size : 1)}
				<BaseSprite
					texture={frames[index]}
					roundPixels
					anchor={frames[index].defaultAnchor ?? { x: 0.5, y: 0.5 }}
					x={Math.round(play.x * artPx)}
					y={Math.round(play.y * artPx)}
					scale={{ x: play.flip * s, y: s }}
					alpha={play.key === 'lkCastLanding' ? 0.55 + 0.45 * play.size : 1}
				/>
			{/if}
		{/each}
		{#if props.who === 'driver'}
			<Graphics label="lk-side-weapon-fx" draw={drawWeaponFx} />
		{/if}
	</Container>
{/if}
