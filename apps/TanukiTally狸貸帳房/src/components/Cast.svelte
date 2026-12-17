<script lang="ts">
	/**
	 * THE CAST: two Spine 4.3 rigs from spine-motion-kit, run live (CastFigure /
	 * game/castSpine43.ts; packed by design/build_game_cast.py, measured by
	 * design/measure_cast.mjs). The old miner stands beside the base board, the bank
	 * teller beside the BONUS board; both face left, toward the board.
	 *
	 * Where: stageLayout. Landscape: right of the housing (castSpot), sized so that
	 * every clip fits the room there; for the point he steps back (`lean`) so his
	 * hand stops at the housing's edge, and a per-frame clamp keeps his leftmost ink
	 * off it whatever the clip does (house rule: the cast never overlaps the board).
	 * Portrait: the miner waist-up behind the housing's top beam, clipped at its
	 * top edge (the board's gutters are not opaque); the teller's half-length
	 * figure top-right above the BONUS board, clipped at the board's top edge
	 * (bonusStage).
	 *
	 * What: the handlers hand over beats (fx.cast, see stateFx CastAct); this picks
	 * the clip. Per-hand reactions stay small (react_small, feet on the ground, once
	 * a hand, never restarted mid-clip); the point (gaze) is timed so the rig's
	 * `throw` lands on the beat's `throwAt` (the spark leaving the miner's fuse, the
	 * coins leaving for the teller's cell); big wins play win_big -> win_big_loop ->
	 * win_big_end, closing as the beat ends. idle_fidget now and then, only while no
	 * round plays.
	 */
	import { onDestroy, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { fx, castHooks, type CastAct } from '../game/stateFx.svelte';
	import { CAST_ART } from '../game/stageLayout';
	import { BONUS } from '../game/constants';
	import { CAST_MEASURE } from '../game/castMeasure';
	import { handRestAt } from '../game/bookEventHandlerMap';
	import type { CastSpine43 } from '../game/castSpine43';
	import CastFigure, { type CastWho } from './CastFigure.svelte';

	const context = getContext();
	const scene = $derived(context.stateGame.scene);
	// one figure in both scenes (2026-12-05: the same short, chubby fox; teller placeholder until its frames land)
	const who = $derived<CastWho>('teller');
	const portraitTeller = $derived(scene === 'freegame' && context.stateLayoutDerived.layoutType() === 'portrait');
	const spot = $derived.by(() => {
		if (portraitTeller) {
			const c = context.stateGameDerived.bonusCast();
			return c ? { x: c.x, soles: c.feet, scale: c.scale, clipY: c.clipY as number | null, inner: -Infinity, lean: 0 } : null;
		}
		const s = context.stateGameDerived.stage().cast[scene];
		if (s && scene === 'freegame') {
			const b = context.stateGameDerived.bonusLayout();
			const A = CAST_ART.freegame;
			const main = context.stateLayoutDerived.mainLayout();
			const canvas = context.stateLayoutDerived.canvasSizes();
			const inner = b.x + BONUS.width * b.scale / 2 + 16;
			const outer = main.width - 10;
			const scale = Math.min(s.scale * 1.25, canvas.height * 0.54 / main.scale / A.height, (outer - inner) / (A.reachLeft + A.pointRight));
			const x = Math.min(outer - A.bodyRight * scale, inner + A.bodyLeft * scale + 12);
			return { x, soles: s.y, scale, clipY: null, inner, lean: Math.max(0, inner + A.reachLeft * scale - x) };
		}
		return s ? { x: s.x, soles: s.y, scale: s.scale, clipY: s.clipY, inner: s.inner, lean: s.lean } : null;
	});
	const main = $derived(context.stateLayoutDerived.mainLayout());
	// the rig's origin sits `sole` off the soles' line
	const originY = $derived(spot ? spot.soles + CAST_ART[scene].sole * spot.scale : 0);
	const clip = (name: keyof (typeof CAST_MEASURE)['basegame']['clips']) => CAST_MEASURE[scene].clips[name];
	const throwTime = $derived(clip('gaze').events.find((e) => e.name === 'throw')?.at ?? 0.62);

	let figure: CastSpine43 | null = null;
	const timers = new Set<ReturnType<typeof setTimeout>>();
	const later = (seconds: number, run: () => void) => {
		const id = setTimeout(() => {
			timers.delete(id);
			run();
		}, Math.max(0, seconds * 1000));
		timers.add(id);
	};
	const clearTimers = () => {
		for (const id of timers) clearTimeout(id);
		timers.clear();
		clearTimeout(closeTimer);
		celebrating = null;
	};

	// ── the step back for the point ──────────────────────────────────────────
	const lean = new Tween(0, { duration: 360, easing: cubicOut });
	let leanWatch: ReturnType<typeof setTimeout> | undefined;
	const stepBack = () => {
		clearTimeout(leanWatch);
		void lean.set(spot?.lean ?? 0);
		// home when the CLIP says the arm is coming down (its time lags the wall clock on dropped frames)
		const watch = () => {
			if (!figure || figure.current() !== 'gaze' || figure.clipTime() >= 1.25) {
				void lean.set(0, { duration: 420 });
				return;
			}
			leanWatch = setTimeout(watch, 50);
		};
		leanWatch = setTimeout(watch, 50);
	};

	// ── beats -> clips ───────────────────────────────────────────────────────
	const QUIET = ['idle', 'idle_fidget'];
	const BIG = ['win_big', 'win_big_loop', 'win_big_end'];
	const now = () => figure?.current() ?? 'idle';
	let reactedHand = -1;
	/** react_small from rest only; `perHand`: at most once a base hand */
	const reactSmall = (perHand: boolean) => {
		if (!figure || !QUIET.includes(now())) return;
		// the spin's abacus (or its smug lowering) runs its course; the nod would cut it mid-gesture
		if (figure.spinCounting()) return;
		// the idle fidget is the same drawn tip of the hat: let it run instead of cutting it back to its first drawing
		if (now() === 'idle_fidget') return;
		if (perHand) {
			const hand = handRestAt();
			if (hand === reactedHand) return;
			reactedHand = hand;
		}
		figure.play('react_small');
	};
	/** the point, timed so its `throw` lands on act.throwAt (or as soon as it can) */
	const point = (act: CastAct) => {
		const until = ((act.throwAt ?? act.start) - performance.now()) / 1000;
		const start = () => {
			if (!figure || BIG.includes(now())) return;
			const from = Math.max(0, throwTime - ((act.throwAt ?? act.start) - performance.now()) / 1000);
			figure.play('gaze', ['idle'], false, from);
			stepBack();
		};
		if (until > throwTime) later(until - throwTime, start);
		else start();
	};
	/**
	 * win_big -> loop, and win_big_end so that it is over as the beat ends. A react_small
	 * already under way finishes first: cut mid-gesture into win_big, the teller's raised
	 * upper arm mixes back onto the plain drawing while still up and shows as a thin frayed
	 * tube (seen in the slowed blend QA, 2026-11-28); react_small is at most 1.1 s.
	 */
	// the close is rescheduled when the beat's end moves: a tapped-away big win (12-04, stateFx pressBigWinSkip)
	// brings act.end forward, and the figure lowers his arm with the screen instead of 3.5 s after it
	let closeTimer: ReturnType<typeof setTimeout> | undefined;
	let celebrating: CastAct | null = null;
	let celebrateEnd = 0;
	const scheduleClose = (act: CastAct) => {
		clearTimeout(closeTimer);
		celebrateEnd = act.end;
		const close = (act.end - performance.now()) / 1000 - clip('win_big_end').duration;
		closeTimer = setTimeout(() => {
			closeTimer = undefined;
			if (!figure || celebrating !== act) return;
			celebrating = null;
			if (now() === 'win_big_loop') figure.play('win_big_end');
			else if (now() === 'win_big') figure.queue(['win_big_end', 'idle']);
			else if (now() === 'react_small') figure.queue(['win_big', 'win_big_end', 'idle']);
		}, Math.max(0, close * 1000));
	};
	const celebrate = (act: CastAct) => {
		if (!figure) return;
		if (now() === 'react_small' && figure.clipTime() > 0.1) figure.queue(['win_big', 'win_big_loop']);
		else figure.play('win_big', ['win_big_loop']);
		celebrating = act;
		scheduleClose(act);
	};
	$effect(() => {
		const act = fx.cast[scene];
		const end = act?.end;
		untrack(() => {
			if (act && act === celebrating && end !== undefined && end !== celebrateEnd) scheduleClose(act);
		});
	});
	const perform = (act: CastAct) => {
		if (!figure) return;
		// QA (dev only): every beat the figure is handed, beside the rig's own clip starts and events
		if (import.meta.env.DEV) {
			const w = globalThis as unknown as { __TT_CAST__?: Record<string, unknown>[] };
			(w.__TT_CAST__ ??= []).push({ t: performance.now(), who: figure.label, what: `act:${act.act}`, start: act.start, end: act.end, throwAt: act.throwAt });
		}
		switch (act.act) {
			case 'strike':
			case 'nod':
				reactSmall(true);
				return;
			case 'light_fuse':
			case 'collect':
				point(act);
				return;
			case 'shrug':
				// a hand-drawn tip of the hat still under way finishes first (a cut jumps from hand-at-brim to the shrug)
				if (now() === 'idle_fidget' || (now() === 'react_small' && figure.clipTime() > 0.1)) figure.queue(['gaze_dud', 'idle']);
				else if (now() === 'idle' || now() === 'react_small') figure.play('gaze_dud');
				return;
			case 'trigger':
			case 'big_win':
				celebrate(act);
				return;
			case 'panel':
				// the settlement panel: a nod unless the big win is still on; the base entry panel follows the trigger's celebration
				if (scene === 'freegame') reactSmall(false);
				return;
			case 'stamp':
				reactSmall(false);
				return;
			case 'arrive':
				// her cell lands; the collect that follows points at it
				return;
			default: {
				const never: never = act.act;
				return never;
			}
		}
	};
	let lastAct: CastAct | null = null;
	$effect(() => {
		const act = fx.cast[scene];
		if (!act || act === lastAct) return;
		lastAct = act;
		// a beat left over from the last visit to this scene is not replayed on the way back
		if (performance.now() > act.end) return;
		untrack(() => perform(act));
	});

	// ── the spin's held action (12-06, Stone: 「像魔城一樣 轉輪時給一個固定動作」) ─────────────
	// while any base reel runs she lifts her abacus and counts; when the last one lands she lowers it with her smug look
	const reelsRunning = $derived(scene === 'basegame' && context.stateGame.board.some((r) => r.reelState.motion !== 'stopped'));
	$effect(() => {
		const on = reelsRunning;
		untrack(() => figure?.spinCount(on));
	});

	// ── idle_fidget now and then, only while no round plays ──────────────────
	let fidgetTimer: ReturnType<typeof setTimeout> | undefined;
	let fidgets = 0;
	const scheduleFidget = () => {
		clearTimeout(fidgetTimer);
		fidgetTimer = setTimeout(
			() => {
				// only while no round plays (2026-12-02): in the BONUS a collect or a stamp would cut the drawn fidget mid-gesture
				// every 3.5-6 s (12-05, Stone: 人物的動作可以頻繁一點): the abacus fidget, every third time a small cheer instead
				if (figure && now() === 'idle' && !figure.spinCounting() && !fx.upperSlide && !fx.panel && !fx.bigWin && context.stateXstateDerived.isIdle()) {
					fidgets += 1;
					figure.play(fidgets % 3 === 0 ? 'react_small' : 'idle_fidget');
				}
				scheduleFidget();
			},
			3000 + Math.random() * 2500,
		);
	};
	scheduleFidget();

	// ── the miner's lit fuse: a sparkle from the moment he lights it until the spark leaves it ──
	let fuse = $state<{ x: number; y: number } | null>(null);
	// null while the figure's rig names no fuse (the teller placeholder, 2026-12-05): the spark then starts beside the housing
	const fuseDef = CAST_MEASURE.basegame.fuse as { slot: string; attachment: string; u: number; v: number } | null;
	const fuseTip = () => {
		if (!figure || scene !== 'basegame') return null;
		// no fuse (帳房狐阿稻, all hand-drawn): from her board-side ink edge at the pointing fingertip height (gaze 4: 63 % of her height)
		if (!fuseDef) return { x: figure.view.x + figure.inkLeft() * figure.view.scale.x, y: figure.view.y - CAST_ART.basegame.height * 0.63 * Math.abs(figure.view.scale.y) };
		const p = figure.pointOn(fuseDef.slot, fuseDef.attachment, fuseDef.u, fuseDef.v);
		return p ? { x: figure.view.x + p.x * figure.view.scale.x, y: figure.view.y + p.y * figure.view.scale.y } : null;
	};
	const lit = $derived.by(() => {
		const act = fx.cast.basegame;
		return scene === 'basegame' && act?.act === 'light_fuse' ? act : null;
	});

	const onready = (f: CastSpine43 | null) => {
		figure = f;
		castHooks.fuseTip = f ? fuseTip : null;
		if (!f) {
			clearTimers();
			clearTimeout(leanWatch);
			void lean.set(0, { duration: 0 });
		}
	};
	const ontick = (f: CastSpine43) => {
		if (!spot) return;
		// the planned step back, then a hard stop: nothing of the figure passes the strip's inner edge
		const x = spot.x + lean.current;
		const left = x + f.inkLeft() * spot.scale;
		f.view.x = left < spot.inner ? x + (spot.inner - left) : x;
		const t = performance.now();
		fuse = lit && t >= lit.start && t < (lit.throwAt ?? lit.end) ? fuseTip() : null;
	};

	onDestroy(() => {
		clearTimers();
		clearTimeout(leanWatch);
		clearTimeout(fidgetTimer);
		castHooks.fuseTip = null;
		figure = null;
	});
</script>

{#if spot}
	<Container>
		<!-- nothing of the figure below the board's top edge (portrait). Always mounted: pixi-svelte
		     does not clear a parent's mask when a mask unmounts, and a dangling one crashes the renderer. -->
		<Rectangle isMask x={-main.width} y={-main.height} width={main.width * 3} height={(spot.clipY ?? main.height * 2) + main.height} />
		<CastFigure {who} x={spot.x + lean.current} y={originY} scale={spot.scale} {onready} {ontick} />
		{#if fuse}
			{@const flicker = 0.75 + 0.5 * Math.abs(Math.sin(performance.now() / 45))}
			<Sprite key="ttSpark" anchor={0.5} x={fuse.x} y={fuse.y} width={150 * spot.scale * flicker} height={150 * spot.scale * flicker} />
		{/if}
	</Container>
{/if}
