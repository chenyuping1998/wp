<script lang="ts">
	/**
	 * THE CAST: two Spine 4.3 rigs from spine-motion-kit, run live (CastFigure /
	 * game/castSpine43.ts; packed by design/build_game_cast.py, measured by
	 * design/measure_cast.mjs). The old miner stands beside the base board, the bank
	 * teller beside the BONUS board; both face left, toward the board.
	 *
	 * Where: stageLayout. Landscape: right of the housing (castSpot), sized so that
	 * every clip fits the room there; for the point (and the teller's collect reach) the figure steps back (`lean`)
	 * so the hand stops at the housing's edge, and a per-frame clamp keeps the leftmost ink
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
	 * coins leaving for the teller's cell; her collect, with only 0.2 s, her quick reach collect_reach); big wins
	 * play win_big -> win_big_loop -> win_big_end, closing on the loop's f6 by the beat's end. idle_fidget now and
	 * then, only while no round plays. v21 (12-08): a new move starts only from a rest picture (onRest); a drawn move
	 * under way finishes on its rest drawing first, so no beat cuts one drawing to another the art did not draw (A17).
	 *
	 * The tease (B2, 2026-12-08): while two dynamite wait on a slow stop (stateGame.teaseReels) the miner points at
	 * the board with the lit stick up (castDrawn.ts anticipate_in -> anticipate_hold, his accepted point drawings,
	 * a sparkle on the drawn fuse) until the teased reels have stopped - the slow stops, STOP, turbo and autoplay
	 * alike - then lowers it from the drawing on show (anticipate_out), the fuse going out in a puff of smoke on a
	 * miss; a spark keeps the hand up and the throw (light_fuse) carries on from it; a third dynamite brings it down
	 * quickly for the trigger's celebration.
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
	import { castDrawn, drawnLength, drawnIndexAt, drawnStart, ANTICIPATE_CLIPS, FUSE_TIPS } from '../game/castDrawn';
	import type { CastSpine43 } from '../game/castSpine43';
	import { BodySpring, bodyTarget } from '../game/castSpring';
	import CastFigure, { type CastWho } from './CastFigure.svelte';

	const context = getContext();
	const scene = $derived(context.stateGame.scene);
	const who = $derived<CastWho>(scene === 'basegame' ? 'miner' : 'teller');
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
		if (lean.target !== (spot?.lean ?? 0)) kickDust(spot?.lean ?? 0);
		void lean.set(spot?.lean ?? 0);
		// home when the CLIP says the arm is coming down (its time lags the wall clock on dropped frames)
		const watch = () => {
			if (!figure || !leanHeld()) {
				kickDust(0);
				void lean.set(0, { duration: 420 });
				return;
			}
			leanWatch = setTimeout(watch, 50);
		};
		leanWatch = setTimeout(watch, 50);
	};

	// ── beats -> clips ───────────────────────────────────────────────────────
	const BIG = ['win_big', 'win_big_loop', 'win_big_end'];
	const now = () => figure?.current() ?? 'idle';
	/** a clip's length: the rig's measured one, or a drawn-only clip's drawings (the tease's, castDrawn.ts) */
	const clipLength = (name: string) =>
		(CAST_MEASURE[scene].clips as Record<string, { duration: number } | undefined>)[name]?.duration ?? drawnLength(castDrawn(who)[name] ?? { frames: [], holds: [], loop: false });

	// ── the tease (B2 12-08; the miner only; castDrawn.ts ANTICIPATION) ──────
	const drawnClip = (name: string) => castDrawn(who)[name];
	const anticipating = () => ANTICIPATE_CLIPS.includes(now());
	/**
	 * On a rest picture (v21, 12-08): idle (the rig's rest), or a drawn move showing the rest drawing (its first or its
	 * closing one; a drawn move into idle no longer mixes, castSpine43, so its last 0.03-0.18 s is that drawing). A new
	 * move may start from here without a jump; anywhere else the move under way finishes first (house rule A17).
	 */
	const onRest = () => {
		if (!figure) return false;
		const name = now();
		if (name === 'idle') return true;
		const d = drawnClip(name);
		if (!d || d.loop) return false;
		return d.frames[drawnIndexAt(d, figure.clipTime())].key === `tt43d_${who}_rest`;
	};
	/** a drawn move under way that ends on its rest drawing (not a big win, not a raised tease hand) */
	const finishing = () => !!drawnClip(now()) && !BIG.includes(now()) && !anticipating();
	/** the hand up at the board (raising, holding, or walking the throw's drawings back to the hold) */
	const handUp = () => anticipating() && now() !== 'anticipate_out';
	/** the step back for the point holds while the arm is out: the gaze until it comes down (1.25 s), the tease's
	 *  clips until anticipate_out has brought it in to f2 (its ink 230 px nearer the body than f4's), the teller's
	 *  collect_reach (the gaze's drawings re-timed) until its m_f6_f7, where the gaze's 1.25 s falls. v21 visual pass
	 *  (12-08): without that branch the lean went home 50 ms into the reach and the per-frame clamp shoved her ~30 px
	 *  out for collect_f4's three frames and back (landscape) */
	const OUT_HOME = 5;
	const REACH_HOME = 10;
	const leanHeld = () => {
		if (!figure) return false;
		const c = now();
		if (c === 'gaze') return figure.clipTime() < 1.25;
		if (c === 'anticipate_out') return drawnIndexAt(drawnClip(c)!, figure.clipTime()) < OUT_HOME;
		if (c === 'collect_reach') return drawnIndexAt(drawnClip(c)!, figure.clipTime()) < REACH_HOME;
		return anticipating();
	};
	/**
	 * Lower the hand from the drawing on show, `speed` times as fast as drawn; the seconds until he is at rest (0 when
	 * he was not anticipating). Raising or holding: down the way it came (anticipate_out from the same drawing). On
	 * the throw's drawings (anticipate_back: f6, m_f5_f6, f5): on through the gaze's own lowering from that drawing.
	 */
	const lowerNow = (speed = 1) => {
		if (!figure || !anticipating()) return 0;
		const name = now();
		const t = figure.clipTime();
		if (name !== 'anticipate_out') {
			const d = drawnClip(name)!;
			const key = d.frames[drawnIndexAt(d, t)].key;
			const out = drawnClip('anticipate_out')!;
			const i = out.frames.findIndex((f) => f.key === key);
			if (i >= 0) figure.play('anticipate_out', ['idle'], false, drawnStart(out, i));
			else {
				const g = drawnClip('gaze')!;
				// (a hair into the drawing: the gaze's `throw` event sits on f5's first instant and must not fire again)
				figure.play('gaze', ['idle'], false, drawnStart(g, Math.max(0, g.frames.findIndex((f, k) => k > 7 && f.key === key))) + 0.005);
			}
		}
		figure.speed(speed);
		const d = drawnClip(now());
		return d ? Math.max(0, drawnLength(d) - figure.clipTime()) / speed : 0;
	};
	let wantAntic = false;
	let teaseOutcome: 'trigger' | 'spark' | 'miss' = 'miss';
	let anticPoll: ReturnType<typeof setTimeout> | undefined;
	let sparkWait: ReturnType<typeof setTimeout> | undefined;
	/** raise the hand: from rest, or from the press's point still under way on the same drawings; else look again soon */
	const tryAnticipate = () => {
		clearTimeout(anticPoll);
		if (!figure || !wantAntic || !drawnClip('anticipate_in') || BIG.includes(now()) || anticipating()) return;
		const name = now();
		const t = figure.clipTime();
		if (name === 'idle') {
			figure.play('anticipate_in', ['anticipate_hold']);
			stepBack();
			return;
		}
		if (name === 'gaze') {
			const g = drawnClip('gaze')!;
			const i = drawnIndexAt(g, t);
			if (i <= 5) {
				// still raising: the same drawings with the same holds, so on from the same instant
				figure.play('anticipate_in', ['anticipate_hold'], false, t);
				stepBack();
				return;
			}
			if (i <= 7) {
				const hold = drawnClip('anticipate_hold')!;
				const into = t - drawnStart(g, i);
				figure.play('anticipate_hold', [], true, drawnStart(hold, i - 6) + Math.min(into, hold.holds[i - 6] - 0.01));
				stepBack();
				return;
			}
			if (i <= 10) {
				// past the throw (turbo: the tease starts while the press's point is out): its drawings back to the hold
				const back = drawnClip('anticipate_back')!;
				figure.play('anticipate_back', ['anticipate_hold'], false, drawnStart(back, 10 - i));
				stepBack();
				return;
			}
		}
		// lowering from the press's point, a fidget or last hand's reaction: once it is back at rest
		anticPoll = setTimeout(tryAnticipate, 50);
	};
	/** the fuse going out on a miss: a puff of smoke off the drawn wick (main-layout units) */
	let puff = $state<{ x: number; y: number; start: number } | null>(null);
	const PUFF_S = 0.7;
	const anticipateWhile = (on: boolean) => {
		if (on === wantAntic) return;
		wantAntic = on;
		clearTimeout(anticPoll);
		if (on) {
			teaseOutcome = fx.tease?.outcome ?? 'miss';
			tryAnticipate();
			return;
		}
		if (!handUp()) return;
		if (teaseOutcome === 'spark') {
			// the spark tops the dynamite up: the hand stays up, lit, for the throw (light_fuse follows at once;
			// should it not come, down after a while)
			clearTimeout(sparkWait);
			sparkWait = setTimeout(() => {
				if (fx.cast.basegame?.act !== 'light_fuse') lowerNow();
			}, 2500);
			return;
		}
		if (teaseOutcome === 'miss') {
			const tip = fuseTip();
			if (tip) puff = { ...tip, start: performance.now() };
		}
		// a third dynamite: the trigger's celebration follows at once, so the hand comes down 2.5x as fast
		lowerNow(teaseOutcome === 'trigger' ? 2.5 : 1);
	};
	// a base spin's tease: from the second dynamite's landing (the reels before the first teased reel have hit,
	// as the music's lowpass closes) until the last teased reel has stopped, its bounce over (as symbolWin teaseLive)
	const teasing = $derived.by(() => {
		if (scene !== 'basegame' || who !== 'miner') return false;
		const tease = context.stateGame.teaseReels;
		const board = context.stateGame.board;
		if (!tease.length) return false;
		for (let r = 0; r < tease[0]; r++) if (board[r]?.reelState.motion === 'spinning') return false;
		return tease.some((r) => board[r]?.reelState.motion !== 'stopped');
	});
	$effect(() => {
		const on = teasing;
		untrack(() => anticipateWhile(on));
	});
	let reactedHand = -1;
	/** react_small from rest only; `perHand`: at most once a base hand */
	const reactSmall = (perHand: boolean) => {
		// from rest only (idle, or a move's closing rest drawing); the idle fidget is the same drawn tip of the hat:
		// let it run instead of cutting it back to its first drawing
		if (!figure || now() === 'idle_fidget' || !onRest()) return;
		if (perHand) {
			const hand = handRestAt();
			if (hand === reactedHand) return;
			reactedHand = hand;
		}
		figure.play('react_small');
	};
	/**
	 * The point on its own, no throw to time (12-07): the miner sends the reels on at every press, the teller
	 * presents every BONUS round. From rest at once; a drawn move still under way finishes first (a cut jumps
	 * between drawings); never over a big win.
	 */
	let respins = 0;
	const goPoint = () => {
		if (!figure || BIG.includes(now())) return;
		if (anticipating()) {
			// (a hand left up: down first, quickly; the press's point is skipped this once)
			lowerNow(2.5);
			return;
		}
		if (now() === 'idle') {
			figure.play('gaze');
			stepBack();
			return;
		}
		if (now() === 'gaze') return;
		const left = Math.max(0, clipLength(now()) - figure.clipTime());
		if (left > 1.3) return; // a fidget just begun: the point would start after the reels are well on
		figure.queue(['gaze', 'idle']);
		later(left, stepBack);
	};
	/** the point, timed so its `throw` lands on act.throwAt (or as soon as it can) */
	const point = (act: CastAct) => {
		const at = act.throwAt ?? act.start;
		if (scene === 'basegame' && handUp()) {
			// the tease's point is still up (a spark tops the two dynamite up): hold it, lit, until the throw's own f4
			// would show, then on into the throw from there, so the spark still leaves the fuse at `throwAt`
			clearTimeout(sparkWait);
			const f4 = drawnStart(drawnClip('gaze')!, 6);
			const go = () => {
				if (!figure || BIG.includes(now())) return;
				const lead = Math.max(0, (at - performance.now()) / 1000);
				if (now() === 'anticipate_in') figure.play('gaze', ['idle'], false, figure.clipTime());
				else if (handUp()) figure.play('gaze', ['idle'], false, Math.max(f4, throwTime - lead));
				else figure.play('gaze', ['idle'], false, Math.max(0, throwTime - lead));
				stepBack();
			};
			const wait = (at - performance.now()) / 1000 - (throwTime - f4);
			if (wait > 0) later(wait, go);
			else go();
			return;
		}
		const until = (at - performance.now()) / 1000;
		// v21 (12-08): the teller's collect hands her collectorReach (0.2 s) before the coins leave, less than her
		// gaze's 0.62 s to its throw: her quick reach (castDrawn collect_reach, the same drawings at two frames or
		// more each, palm out 0.08 s after the coins leave) instead of starting the gaze 0.42 s in (rest -> f4, A17)
		const reach = drawnClip('collect_reach');
		const start = () => {
			if (!figure || BIG.includes(now())) return;
			// the press's point still reaching out (turbo): let it land instead of restarting the drawings
			if (now() === 'gaze' && figure.clipTime() < throwTime) return;
			const lead = Math.max(0, (at - performance.now()) / 1000);
			const from = Math.max(0, throwTime - lead);
			const name = from >= (drawnClip('gaze')?.holds[0] ?? 0) && reach ? 'collect_reach' : 'gaze';
			if (!onRest()) {
				// a drawn move still under way is not cut mid-drawing (A17): the point follows it if it ends soon
				const left = clipLength(now()) - figure.clipTime();
				if (finishing() && left < 0.35) {
					figure.queue([name, 'idle']);
					later(left, stepBack);
				}
				return;
			}
			// from the gaze's rest drawing at most: never into the middle of the reach (the throw lands late instead)
			figure.play(name, ['idle'], false, name === 'gaze' && from < (drawnClip('gaze')?.holds[0] ?? 0) ? from : 0);
			stepBack();
		};
		if (until > throwTime) later(until - throwTime, start);
		else start();
	};
	/**
	 * win_big -> loop, and win_big_end so that it is over as the beat ends. A move already under way finishes on its
	 * rest drawing first (A17; cut mid-gesture into win_big, the teller's raised upper arm mixed back onto the plain
	 * drawing while still up and showed as a thin frayed tube, slowed blend QA 2026-11-28).
	 */
	// the close is rescheduled when the beat's end moves: a tapped-away big win (12-04, stateFx pressBigWinSkip)
	// brings act.end forward, and the figure lowers his arm with the screen instead of 3.5 s after it
	let closeTimer: ReturnType<typeof setTimeout> | undefined;
	let celebrating: CastAct | null = null;
	let celebrateEnd = 0;
	/**
	 * When to close, seconds from now (v21, 12-08; Starboard Sweetheart's onLoopTop of 12-05, adapted): win_big_end
	 * steps on from raise_f6, the hat high, which is win_big's closing drawing and here the loop's FIRST one (win_big_loop:
	 * f6, m_f5_f6, f5, m_f4_f5, f4, m_f4_f5, f5, m_f5_f6, back to f6; in Starboard f6 is the loop's last). Closing the loop
	 * on any other drawing cut a pose (v20: raise_f5 / m_f4_f5 / f4 -> raise_f6). `close` itself when the loop shows f6
	 * then (or the m_f5_f6 leading into it); else the latest f6 before `close`, a third into its hold, so the figure is
	 * still at rest as the beat ends; when that one is already past (a tapped-away win brought the end forward), the next
	 * f6, at most a loop (1.2 s) later: never a cut (Starboard's last resort, close now and let the cut jump, is dropped).
	 * While win_big still plays the end queues after its closing f6.
	 */
	const onLoopTop = (closeAt: number) => {
		const close = Math.max(0, closeAt); // (an end tapped forward past the close: now)
		const d = drawnClip('win_big_loop');
		if (!figure || !d) return close;
		const L = drawnLength(d);
		const top = d.holds[0];
		const tail = d.holds[d.holds.length - 1];
		const leads: Record<string, number> = { win_big_loop: 0, win_big: clipLength('win_big') };
		const lead = leads[now()];
		// not in the big win yet (a move ending on its rest drawing first): the close sorts it out when it comes
		if (lead === undefined) return close;
		const into = figure.clipTime() - lead; // loop time now (negative while win_big plays)
		const p = into + close; // loop time at the close
		if (p < 0) return close;
		const m = Math.min(top / 3, 0.05); // clear of the hold's edges (timer jitter)
		const cycle = Math.floor(p / L);
		const phase = p - cycle * L;
		if (phase <= top - m || phase >= L - tail) return close;
		const back = cycle * L + top / 3 - into;
		return back >= 0 ? back : (cycle + 1) * L + m - into;
	};
	/** the loop shows f6 now, or the m_f5_f6 leading into it: win_big_end (from f6) follows without a cut */
	const onLoopF6 = () => {
		const d = drawnClip('win_big_loop');
		const key = figure?.drawnKey();
		return !d || key === d.frames[0].key || key === d.frames[d.frames.length - 1].key;
	};
	const scheduleClose = (act: CastAct) => {
		clearTimeout(closeTimer);
		celebrateEnd = act.end;
		const fire = () => {
			closeTimer = undefined;
			if (!figure || celebrating !== act) return;
			if (now() === 'win_big_loop') {
				// the timer runs on the wall clock, the clip on frames: if it is off f6 after all, wait for the next one
				if (!onLoopF6()) {
					const d = drawnClip('win_big_loop')!;
					const L = drawnLength(d);
					const phase = ((figure.clipTime() % L) + L) % L;
					closeTimer = setTimeout(fire, (L - phase + 0.02) * 1000);
					return;
				}
				celebrating = null;
				figure.play('win_big_end');
				return;
			}
			celebrating = null;
			if (now() === 'win_big') figure.queue(['win_big_end', 'idle']);
			// not in the big win yet: the move under way ends on its rest drawing, then the whole of it, then down
			else if (finishing()) figure.queue(['win_big', 'win_big_end', 'idle']);
		};
		closeTimer = setTimeout(fire, Math.max(0, onLoopTop((act.end - performance.now()) / 1000 - clipLength('win_big_end')) * 1000));
	};
	const celebrate = (act: CastAct) => {
		if (!figure) return;
		// the tease's hand comes down first (quickly), then the big win from rest
		if (anticipating()) {
			lowerNow(2.5);
			figure.queue(['win_big', 'win_big_loop']);
		}
		// already raised (a second big beat): carry on, this beat's end closes it
		else if (now() === 'win_big' || now() === 'win_big_loop') {
			// (nothing to start)
		} else if (onRest()) figure.play('win_big', ['win_big_loop']);
		// a drawn move still under way (a nod, the point, win_big_end) ends on its rest drawing first, then the big win (A17)
		else figure.queue(['win_big', 'win_big_loop']);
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
				// a miss after a tease: the hand comes down from the board first, then the shrug from rest
				if (anticipating()) {
					lowerNow();
					figure.queue(['gaze_dud', 'idle']);
				} else if (onRest()) figure.play('gaze_dud');
				// a drawn move still under way (the hat tip, the press's point) finishes first: a cut jumps a pose (A17)
				else if (finishing()) figure.queue(['gaze_dud', 'idle']);
				return;
			case 'tip':
				// B4 (12-08): an Assay Spin's near miss - the drawn hat tip (react_small), never the shrug; this hand's
				// react_small, so the ores' strike or the win's nod do not tip the hat a second time
				reactedHand = handRestAt();
				if (anticipating()) {
					lowerNow();
					figure.queue(['react_small', 'idle']);
				}
				// (idle_fidget / react_small: the same drawn tip is already playing)
				else if (now() === 'idle_fidget' || now() === 'react_small') return;
				else if (onRest()) figure.play('react_small');
				// a drawn move still under way (the press's point) ends on its rest drawing first (A17)
				else if (finishing()) figure.queue(['react_small', 'idle']);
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
			case 'spin':
				goPoint();
				return;
			case 'respin':
				// alternate the open-palm present and the visor tip so the rounds do not repeat one gesture
				respins += 1;
				if (respins % 2 === 1) goPoint();
				else reactSmall(false);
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

	// ── idle_fidget now and then, only while no round plays ──────────────────
	let fidgetTimer: ReturnType<typeof setTimeout> | undefined;
	const scheduleFidget = () => {
		clearTimeout(fidgetTimer);
		fidgetTimer = setTimeout(
			() => {
				// only while no round plays (2026-12-02): in the BONUS a collect or a stamp would cut the drawn fidget mid-gesture
				if (figure && now() === 'idle' && !fx.upperSlide && !fx.panel && !fx.bigWin && context.stateXstateDerived.isIdle()) figure.play('idle_fidget');
				scheduleFidget();
			},
			// 12-07: every 4.5-7 s at rest (was 8-12.8 s) - the miner read as standing still between hands
			4500 + Math.random() * 2500,
		);
	};
	scheduleFidget();

	// ── the miner's lit fuse: a sparkle from the moment he lights it until the spark leaves it ──
	let fuse = $state<{ x: number; y: number } | null>(null);
	const fuseDef = CAST_MEASURE.basegame.fuse;
	const fuseTip = () => {
		if (!figure || scene !== 'basegame') return null;
		// posed live (12-24): the resting hand's wick wherever the hand is this frame; a drawing on show as a cel: its own
		// wick (castDrawn FUSE_TIPS); under the rig: the rig's hand
		const drawn = FUSE_TIPS[figure.drawnKey() ?? ''];
		const wick = FUSE_TIPS.tt43d_miner_rest;
		const p = figure.posed ? figure.onHand(wick[0], wick[1]) : drawn ? { x: drawn[0], y: drawn[1] } : fuseDef ? figure.pointOn(fuseDef.slot, fuseDef.attachment, fuseDef.u, fuseDef.v) : null;
		// (through the view's turn: castSpring leans the figure about its feet)
		return p ? figure.toParent(p) : null;
	};
	const lit = $derived.by(() => {
		const act = fx.cast.basegame;
		return scene === 'basegame' && act?.act === 'light_fuse' ? act : null;
	});

	const onready = (f: CastSpine43 | null) => {
		figure = f;
		body.reset();
		castHooks.fuseTip = f && who === 'miner' ? fuseTip : null;
		if (!f) {
			clearTimers();
			clearTimeout(leanWatch);
			clearTimeout(anticPoll);
			clearTimeout(sparkWait);
			wantAntic = false;
			puff = null;
			flash = null;
			dust = null;
			embers = [];
			lastTip = null;
			void lean.set(0, { duration: 0 });
		}
	};
	const BREATH_MS = 3400;
	/** 12-11 (v22 rejected, Poor animations): the side figure breathes - 1.4 % taller, a third of that narrower, on a 3.4 s cycle */
	const BREATH_Y = 0.014;
	const BREATH_X = BREATH_Y * 0.3;
	/**
	 * 12-20 (v37 rejected, Poor animations; review-1220-cast-smooth): the body spring under the drawings (castSpring.ts) -
	 * each drawing names a lean about the feet and a squash, a spring chases them, so the figure winds up, keeps moving
	 * through a held drawing and settles with a small rebound. The squash narrows / widens X by a third of its Y.
	 */
	const body = new BodySpring();
	const SQUASH_X = 0.3;

	// ── small effects that ride on the figure (12-20; all within the side strip: on his fuse, at his feet) ──
	/** embers off the lit fuse: a few every frame it shows, and a streak along any jump of the hand between drawings */
	type Ember = { x: number; y: number; vx: number; vy: number; born: number };
	let embers = $state<Ember[]>([]);
	const EMBER_MS = 320;
	let lastTip: { x: number; y: number } | null = null;
	let lastEmber = 0;
	const ember = (x: number, y: number, t: number): Ember => {
		const k = spot?.scale ?? 1;
		// up and away from the board (+x), never toward it
		return { x, y, vx: (10 + Math.random() * 40) * k, vy: -(70 + Math.random() * 90) * k, born: t };
	};
	/** the throw: a flash on the fuse as the spark leaves it (it covers the hand's swap to the throw drawing) */
	let flash = $state<{ x: number; y: number; start: number } | null>(null);
	const FLASH_MS = 200;
	/** dust off his boots as he steps back for the point and home again (landscape: his feet on show) */
	let dust = $state<{ x: number; y: number; start: number; dir: number } | null>(null);
	const DUST_MS = 520;
	const kickDust = (to: number) => {
		if (!spot || spot.clipY !== null || spot.lean < 6) return;
		dust = { x: spot.x + lean.current, y: spot.soles, start: performance.now(), dir: to > lean.current ? 1 : -1 };
	};

	/** the effects' clock: performance.now() read in the template is not reactive, so an effect set once (the puff,
	 *  the flash, the dust) would sit on its first frame; it advances every frame while any of them shows */
	let clock = $state(0);
	/**
	 * 12-25: the hat tip ends with the hand flung down through a straight arm. The clamp below alone shoved the whole
	 * figure ~38 px out and back within 0.1 s; now the body sways back over the third of a second before it and comes
	 * home after: just as far as the flung hand needs at this layout (TIP_REACH: how far left of the feet it gets, rig units).
	 */
	const TIP_REACH = { miner: 660, teller: 559 };
	const tipRoom = $derived(spot ? Math.max(0, spot.inner + TIP_REACH[who] * spot.scale - spot.x) : 0);
	const smooth = (x: number) => ((x = Math.min(1, Math.max(0, x))), x * x * (3 - 2 * x));
	const swayAt = (f: CastSpine43) => {
		const d = drawnClip(f.current() ?? 'idle');
		const i = d ? d.frames.findIndex((frame) => frame.key.endsWith('_tip_f7')) : -1;
		if (!d || i < 0) return 0;
		const t = f.clipTime() - drawnStart(d, i);
		return smooth((t + 0.44) / 0.34) * (1 - smooth((t - 0.04) / 0.46));
	};
	/** the short tip is over before the body is home, and any clip may cut in: from there it eases home by itself */
	let swayed = 0;
	let swayTime = 0;
	const sway = (f: CastSpine43, t: number) => {
		swayed = Math.max(swayAt(f), swayed * Math.exp(-Math.min(100, t - swayTime) / 160));
		if (swayed < 0.004) swayed = 0;
		swayTime = t;
		return swayed;
	};
	const ontick = (f: CastSpine43) => {
		if (!spot) return;
		const t = performance.now();
		// breathing (12-11): the chest rises and settles about the feet (the skeleton origin), so the
		// figure never stands frozen between drawn moves; X narrows a touch as Y grows
		const breath = (1 - Math.cos((t / BREATH_MS) * Math.PI * 2)) / 2;
		body.step(bodyTarget(f.drawnKey()), t);
		// (castSpring lean: degrees, <= 0 away from the board; pixi turns clockwise, so away is a positive rotation)
		f.view.rotation = (-body.lean * Math.PI) / 180;
		f.view.scale.set(spot.scale * (1 - BREATH_X * breath) * (1 - SQUASH_X * body.squash), spot.scale * (1 + BREATH_Y * breath) * (1 + body.squash));
		// the planned step back, then a hard stop: nothing of the figure passes the strip's inner edge (its ink box as
		// scaled and turned now)
		const x = spot.x + Math.max(lean.current, tipRoom * sway(f, t));
		const left = x + f.inkLeftInParent();
		f.view.x = left < spot.inner ? x + (spot.inner - left) : x;
		// lit from the moment he lights it until the spark leaves it; and while his hand is up through a tease
		const was = fuse;
		fuse = (lit && t >= lit.start && t < (lit.throwAt ?? lit.end)) || (who === 'miner' && handUp()) ? fuseTip() : null;
		if (was && !fuse && lit?.throwAt !== undefined && t >= lit.throwAt && t < lit.throwAt + 150) flash = { ...was, start: t };
		if (flash && t - flash.start > FLASH_MS) flash = null;
		if (dust && t - dust.start > DUST_MS) dust = null;
		let born: Ember[] | null = null;
		if (fuse) {
			const from = lastTip ?? fuse;
			const gap = Math.hypot(fuse.x - from.x, fuse.y - from.y);
			const n = Math.min(5, Math.floor(gap / (12 * spot.scale)));
			born = [];
			for (let i = 1; i <= n; i++) born.push(ember(from.x + ((fuse.x - from.x) * i) / (n + 1), from.y + ((fuse.y - from.y) * i) / (n + 1), t));
			if (t - lastEmber > 60) {
				born.push(ember(fuse.x, fuse.y, t));
				lastEmber = t;
			}
			lastTip = fuse;
		} else lastTip = null;
		if (born?.length || embers.length) embers = [...embers.filter((e) => t - e.born < EMBER_MS), ...(born ?? [])];
		if (puff && t - puff.start > PUFF_S * 1000) puff = null;
		if (fuse || puff || flash || dust || embers.length) clock = t;
	};

	onDestroy(() => {
		clearTimers();
		clearTimeout(leanWatch);
		clearTimeout(fidgetTimer);
		clearTimeout(anticPoll);
		clearTimeout(sparkWait);
		castHooks.fuseTip = null;
		figure = null;
	});
</script>

{#if spot}
	<Container>
		<!-- nothing of the figure below the board's top edge (portrait). Always mounted: pixi-svelte
		     does not clear a parent's mask when a mask unmounts, and a dangling one crashes the renderer. -->
		<Rectangle isMask x={-main.width} y={-main.height} width={main.width * 3} height={(spot.clipY ?? main.height * 2) + main.height} />
		<!-- the boots scuffing the ground as the figure steps: two small puffs of the painted dust, rolling out and up.
		     Behind the figure (12-21, v38: a puff sat over a boot toe): pixi-svelte appends a block that mounts later on
		     top of its siblings and sorts only by zIndex, so the puffs live in this always-mounted container below the
		     figure's own zIndex -1; and they fade in over the first ~80 ms instead of popping in at full strength. -->
		<Container zIndex={-2}>
		{#if dust}
			{@const p = Math.min(1, (clock - dust.start) / DUST_MS)}
			{#each [-1, 1] as side (side)}
				<Sprite
					key="ttFxPuff"
					anchor={0.5}
					x={dust.x + side * 70 * spot.scale + dust.dir * 40 * spot.scale * p}
					y={dust.y - 20 * spot.scale - 50 * spot.scale * p}
					width={(80 + 110 * p) * spot.scale}
					height={(55 + 70 * p) * spot.scale}
					tint={0xb59f80}
					alpha={0.75 * Math.min(1, p / 0.15) * (1 - p) * (1 - p)}
				/>
			{/each}
		{/if}
		</Container>
		<CastFigure {who} x={spot.x + lean.current} y={originY} scale={spot.scale} {onready} {ontick} />
		{#each embers as e, i (i)}
			{@const a = Math.min(1, (clock - e.born) / EMBER_MS)}
			<Sprite key="ttSpark" anchor={0.5} x={e.x + e.vx * a * EMBER_MS / 1000} y={e.y + e.vy * a * EMBER_MS / 1000} width={46 * spot.scale * (1 - a * 0.7)} height={46 * spot.scale * (1 - a * 0.7)} alpha={1 - a * a} />
		{/each}
		{#if flash}
			{@const p = Math.min(1, (clock - flash.start) / FLASH_MS)}
			<Sprite key="ttSpark" anchor={0.5} x={flash.x} y={flash.y} width={(170 + 230 * p) * spot.scale} height={(170 + 230 * p) * spot.scale} alpha={1 - p * p} />
		{/if}
		{#if fuse}
			{@const flicker = 0.75 + 0.5 * Math.abs(Math.sin(clock / 45))}
			<Sprite key="ttSpark" anchor={0.5} x={fuse.x} y={fuse.y} width={150 * spot.scale * flicker} height={150 * spot.scale * flicker} />
		{/if}
		{#if puff}
			<!-- the fuse going out: the painted puff, greyed to smoke, drifting up off the wick -->
			{@const p = Math.min(1, (clock - puff.start) / 1000 / PUFF_S)}
			<Sprite
				key="ttFxPuff"
				anchor={0.5}
				x={puff.x + 40 * spot.scale * p}
				y={puff.y - 160 * spot.scale * p}
				width={(120 + 150 * p) * spot.scale}
				height={(120 + 150 * p) * spot.scale}
				tint={0xb5aa98}
				alpha={0.9 * (1 - p * p)}
			/>
		{/if}
	</Container>
{/if}
