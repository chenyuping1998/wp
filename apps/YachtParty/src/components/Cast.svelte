<script lang="ts">
	/**
	 * THE CAST: two Spine 4.3 rigs from spine-motion-kit, run live (CastFigure /
	 * game/castSpine43.ts; packed by design/build_game_cast.py, measured by
	 * design/measure_cast.mjs), showing the hand-drawn clips over hidden rig parts
	 * (castDrawn). The host stands beside the base board, the captain in the FREE
	 * GAME and the BONUS; both face left, toward the board (her drawings are
	 * mirrored at export).
	 *
	 * Where: stageLayout. Landscape: right of the housing (castSpot), sized so that
	 * every clip fits the room there; for the point he steps back (`lean`) so his
	 * hand stops at the housing's edge, and a per-frame clamp keeps his leftmost ink
	 * off it whatever the clip does (house rule: the cast never overlaps the board).
	 * In the BONUS she stands beside the BONUS board instead. Portrait: waist-up
	 * behind the housing's top beam, clipped at its top edge (the board's gutters
	 * are not opaque), the captain too in the FREE GAME; in the BONUS her
	 * half-length figure stands top-right above the BONUS board, clipped at the
	 * board's top edge and clear of the logo (bonusStage).
	 *
	 * What: the handlers hand over beats (fx.cast, see stateFx CastAct: the approved
	 * motion table, Yacht Party 2026-12-05); this picks the clip. Per-hand reactions
	 * stay small (react_small, feet on the ground, once a hand, never restarted
	 * mid-clip); the throw (gaze: the host's card, the captain's cork) is timed so the
	 * prop leaves the hand in the drawing (castDrawnData `release`) on the beat's
	 * `throwAt`, or plays from its start and calls the beat's `onRelease` with that
	 * point; big wins and her settlement panel play win_big -> win_big_loop ->
	 * win_big_end, closing as the beat ends. idle_fidget now and then, only while no
	 * round plays.
	 *
	 * The host's anticipation (2026-12-08): while a base spin's or a respin board's slow stop teases
	 * (symbolWin.svelte.ts teaseLive), he raises his hand to his sunglasses and holds it there, adjusting them
	 * (castDrawn.ts anticipate_in -> anticipate_hold, his accepted fidget drawings). As the tease ends - the
	 * teased reel landing, STOP, turbo, autoplay alike - he lowers it from the drawing on show (anticipate_out, or
	 * anticipate_back while still raising it); what the hand turns into follows from rest: the throw (gaze) on a
	 * trigger or a card, the shrug (gaze_dud) on a miss, nothing on a respin. A throw whose prop is timed (the
	 * trigger's card) lowers faster and enters the throw a few drawings in, so the card still leaves the hand on
	 * its beat. Only from idle (or handed over from the same drawings of a fidget under way); the captain has none.
	 *
	 * The crouch while the reels run (2026-12-14, Stone: 「轉輪時人物也要有蓄力動態像相撲猴」; Sumo's 'ready'): every
	 * base hand, respin board, FREE GAME spin and BONUS round (stateFx `charge`) he or she goes down from rest
	 * (ready_in -> the ready loop, art/cast/tools/add_ready.py: feet planted, knees bending, one gathering pulse a
	 * loop) and stands up (ready_up) as the last reel lands. It took the place of the 12-13 tip of the hat on each
	 * spin. It is the lowest beat: it waits for rest, and anything else stands the figure up first (sped up when a
	 * beat is timed) and keeps it up until the next spin: the tease (the hand to the glasses), a throw, a nod, a
	 * shrug, a big win. A spin starting while the figure stands up (a dead free spin) goes straight back down from
	 * the height it is at; a crouch is never held past CHARGE_GUARD.
	 *
	 * 12-29 (Stone: 「改成 spine … 要很順很專業」): a figure whose rig plays every move (castSet.ts, `figure.whole`) needs no
	 * hand-over drawing: any clip is cut into any other where it stands, the bones blend and the arms' drawings follow the
	 * bend (castPose.ts). So a throw, a shrug or a big win starts at once from the raised hand, the tip of the hat or the last
	 * throw; a clip that begins with the same raise is entered at the matching moment (`match`), the hand staying on the brim;
	 * and the big win's close no longer waits for the loop's one drawing. The v23 paths stay for the switch.
	 */
	import { onDestroy, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { Container, Rectangle } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { fx, castHooks, handOff, type Release, type CastAct } from '../game/stateFx.svelte';
	import { CAST_ART } from '../game/stageLayout';
	import { BONUS } from '../game/constants';
	import { castMeasure } from '../game/castSet';
	import { handRestAt } from '../game/bookEventHandlerMap';
	import type { CastSpine43 } from '../game/castSpine43';
	import { castDrawn, drawnIndexAt, drawnLength, drawnStart, ANTICIPATE_CLIPS } from '../game/castDrawn';
	import { teaseLive } from '../game/symbolWin.svelte';
	import type { Point } from '../game/stateFx.svelte';
	import CastFigure, { type CastWho } from './CastFigure.svelte';

	const context = getContext();
	const scene = $derived(context.stateGame.scene);
	const who = $derived<CastWho>(scene === 'basegame' ? 'host' : 'captain');
	// the BONUS board's own spots, BONUS only: in the FREE GAME the reels' housing stands where the BONUS board would,
	// and she takes the housing's cast spot like the host (2026-12-05: on the BONUS spots her portrait cut line floated
	// 35 px above the FREE strip, and in landscape the housing covered her left half)
	const bonusBoard = $derived(scene === 'freegame' && context.stateGame.feature !== 'FREE');
	const portraitCaptain = $derived(bonusBoard && context.stateLayoutDerived.layoutType() === 'portrait');
	const spot = $derived.by(() => {
		if (portraitCaptain) {
			const c = context.stateGameDerived.bonusCast();
			return c ? { x: c.x, soles: c.feet, scale: c.scale, clipY: c.clipY as number | null, inner: -Infinity, lean: 0 } : null;
		}
		const s = context.stateGameDerived.stage().cast[scene];
		if (s && bonusBoard && context.stateLayoutDerived.layoutType() !== 'portrait') {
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
	const clip = (name: string) => castMeasure(scene).clips[name];
	const throwTime = $derived(clip('gaze').events.find((e) => e.name === 'throw')?.at ?? 0.62);
	/** where and when the prop leaves the hand in the throw's drawings (export_game.py `release`), else the rig's `throw` */
	const release = $derived(castMeasure(scene).release ?? castDrawn(who).gaze?.release ?? null);
	const releaseTime = $derived(release?.at ?? throwTime);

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
			const c = figure?.current() ?? null;
			// (a throw queued behind the lowering of the anticipation or the stand-up: keep stepping back until it has played)
			if (!figure || (c !== 'gaze' && !lowering() && c !== 'ready_up') || (c === 'gaze' && figure.clipTime() >= 1.25)) {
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

	// ── the crouch while the reels run (add_ready.py) ────────────────────────
	// ready_in: READY_HOLD s at rest (the legs hand over from their IK while the mix out of the idle runs), then down;
	// ready: loops at the bottom; ready_up: stands up, the body back at rest after UP_BODY of it (the chest settles)
	const CHARGE = ['ready_in', 'ready', 'ready_up'];
	const READY_HOLD = 0.16;
	const UP_BODY = 0.6;
	/** seconds: Sumo's guard; a crouch is never held longer (a bet that never resolves, a stuck round) */
	const CHARGE_GUARD = 6;
	const inCharge = () => CHARGE.includes(now());
	/**
	 * Stand up from the crouch now, `speed` times as fast as made (a stand-up under way only speeds up); the seconds
	 * until at rest, 0 when not crouching. Part-way down it rises from the height it is at (ready_up entered where it
	 * is as low), never down to the bottom first; still at rest (the hold) it simply returns to the idle.
	 */
	const riseNow = (speed = 1) => {
		if (!figure || !inCharge()) return 0;
		const up = clip('ready_up').duration;
		const t = figure.clipTime();
		if (now() === 'ready_in') {
			if (t <= READY_HOLD) {
				figure.play('idle', [], true);
				return 0;
			}
			const down = Math.min(1, (t - READY_HOLD) / (clip('ready_in').duration - READY_HOLD));
			figure.play('ready_up', ['idle'], false, UP_BODY * up * (1 - down));
		} else if (now() === 'ready') figure.play('ready_up', ['idle']);
		if (speed > 1) figure.speed(speed);
		return Math.max(0, up - figure.clipTime()) / speed;
	};
	/** stand up (riseNow), then `names` (the last one loops); false when not crouching (the caller plays from rest) */
	const riseThen = (names: string[], speed = 1) => {
		if (!figure || !inCharge()) return false;
		riseNow(speed);
		if (now() !== 'ready_up') return false;
		figure.queue(names);
		return true;
	};
	let wantCharge = false;
	let chargeSkipped = 0;
	let chargePoll: ReturnType<typeof setTimeout> | undefined;
	let chargeGuard: ReturnType<typeof setTimeout> | undefined;
	/** down: from rest, or straight back down from a stand-up under way; a reaction plays out first */
	const tryCharge = () => {
		clearTimeout(chargePoll);
		if (!figure || !wantCharge) return;
		const name = now();
		if (name === 'ready_in' || name === 'ready') return;
		// one rig for every move: he goes down out of the idle's own little act too, on the press
		if (name === 'idle' || (figure.whole && name === 'idle_fidget')) {
			figure.play('ready_in', ['ready']);
			return;
		}
		// a beat waits behind the stand-up (riseThen: a shrug, a nod, the hand to the glasses): it plays first
		if (name === 'ready_up' && figure.next() === 'idle') {
			// the next spin as the last one lands (a dead free spin): from the height it is at
			const rose = Math.min(1, figure.clipTime() / (UP_BODY * clip('ready_up').duration));
			figure.play('ready_in', ['ready'], false, READY_HOLD + (clip('ready_in').duration - READY_HOLD) * (1 - rose));
			return;
		}
		chargePoll = setTimeout(tryCharge, 50);
	};
	let guarded = 0;
	/** the reels' charge (fx.charge, its start or 0) as it changes; a tease (or a beat) ends it for that spin */
	const chargeWhile = (start: number, tease: boolean) => {
		if (import.meta.env.DEV) {
			const w = globalThis as unknown as { __TT_CAST__?: Record<string, unknown>[] };
			(w.__TT_CAST__ ??= []).push({ t: performance.now(), who: figure?.label, what: `charge:${start ? 'on' : 'off'}${tease ? ':tease' : ''}`, start });
		}
		if (start && tease) chargeSkipped = start;
		const on = !!start && start !== chargeSkipped && performance.now() - start < CHARGE_GUARD * 1000;
		// the guard runs from each spin's own start (a new spin while still down re-arms it)
		if (on && start !== guarded) {
			guarded = start;
			clearTimeout(chargeGuard);
			chargeGuard = setTimeout(() => {
				chargeSkipped = start;
				chargeWhile(start, false);
			}, start + CHARGE_GUARD * 1000 - performance.now());
		}
		if (on === wantCharge) return;
		wantCharge = on;
		clearTimeout(chargePoll);
		if (on) tryCharge();
		else {
			clearTimeout(chargeGuard);
			guarded = 0;
			riseNow();
		}
	};

	// ── the anticipation (the host only; castDrawn.ts) ───────────────────────
	const drawnClip = (name: string) => castDrawn(who)[name];
	const anticipating = () => ANTICIPATE_CLIPS.includes(now());
	/** on the way down: the clips that end at rest */
	const lowering = () => now() === 'anticipate_out' || now() === 'anticipate_back';
	/** seconds left of the clip on show, at its current speed */
	const clipLeft = () => {
		const d = figure ? drawnClip(now()) : undefined;
		return d && figure ? Math.max(0, drawnLength(d) - figure.clipTime()) : 0;
	};
	/**
	 * Lower the hand from the drawing on show, `speed` times as fast as drawn; the seconds until he is at rest (0 when
	 * he was not anticipating). Raising: back down the way it came; at the glasses: on down through the fidget's own
	 * lowering, from the drawing on show (f4, the in-between or f5).
	 */
	const lowerNow = (speed = 1) => {
		if (!figure || !anticipating()) return 0;
		if (figure.whole) {
			// still raising it: back down the way it came, from where the hand is; at the brim: the lowering
			if (now() === 'anticipate_in') figure.play('anticipate_back', ['idle'], false, figure.match('anticipate_back'));
			else if (now() === 'anticipate_hold') figure.play('anticipate_out', ['idle']);
			figure.speed(speed);
			return Math.max(0, clip(now()).duration - figure.clipTime()) / speed;
		}
		const name = now();
		const t = figure.clipTime();
		if (name === 'anticipate_in') {
			const back = drawnClip('anticipate_back');
			const i = drawnIndexAt(drawnClip('anticipate_in')!, t);
			if (back) figure.play('anticipate_back', ['idle'], false, drawnStart(back, back.frames.length - 1 - i));
		} else if (name === 'anticipate_hold') {
			const hold = drawnClip('anticipate_hold')!;
			const out = drawnClip('anticipate_out')!;
			const key = hold.frames[drawnIndexAt(hold, t)].key;
			figure.play('anticipate_out', ['idle'], false, drawnStart(out, Math.max(0, out.frames.findIndex((f) => f.key === key))));
		}
		figure.speed(speed);
		return clipLeft() / speed;
	};
	/** a whole figure's fidget (host_acts.ts idle_fidget): the finger tips are on the brim between these seconds */
	const FIDGET_AT_BRIM = [0.45, 1.4];
	let wantAntic = false;
	let anticPoll: ReturnType<typeof setTimeout> | undefined;
	/** raise the hand: from idle, or from a fidget under way on the same drawings; anything else first plays out */
	const tryAnticipate = () => {
		clearTimeout(anticPoll);
		if (!figure || !wantAntic || !(figure.whole ? clip('anticipate_in') : drawnClip('anticipate_in'))) return;
		// crouched for the reels (the tease has ended the crouch, chargeWhile): up twice as fast, then the hand
		if (riseThen(['anticipate_in', 'anticipate_hold'], 2)) return;
		const name = now();
		if (name === 'idle') {
			figure.play('anticipate_in', ['anticipate_hold']);
			return;
		}
		if (figure.whole && name === 'idle_fidget') {
			// the same raise to the brim: carry on from where the hand is, or simply stay there
			const t = figure.clipTime();
			if (t < FIDGET_AT_BRIM[0]) figure.play('anticipate_in', ['anticipate_hold'], false, figure.match('anticipate_in'));
			else if (t < FIDGET_AT_BRIM[1]) figure.play('anticipate_hold', [], true);
			if (now() !== name) return;
		} else if (name === 'idle_fidget') {
			// the fidget's first drawings are the raise itself: carry on from the same drawing
			const fid = drawnClip('idle_fidget')!;
			const i = drawnIndexAt(fid, figure.clipTime());
			const into = figure.clipTime() - drawnStart(fid, i);
			if (i <= 5) {
				figure.play('anticipate_in', ['anticipate_hold'], false, figure.clipTime());
				return;
			}
			if (i <= 8) {
				const hold = drawnClip('anticipate_hold')!;
				figure.play('anticipate_hold', [], true, drawnStart(hold, i - 6) + Math.min(into, hold.holds[i - 6] - 0.01));
				return;
			}
		}
		// a reaction still playing (a nod, last hand's shrug, the fidget already lowering): look again shortly
		anticPoll = setTimeout(tryAnticipate, 50);
	};
	const anticipateWhile = (on: boolean) => {
		if (on === wantAntic) return;
		wantAntic = on;
		if (on) tryAnticipate();
		else {
			clearTimeout(anticPoll);
			// still standing up for it: the hand is not raised after all
			if (now() === 'ready_up') figure?.queue(['idle']);
			// a third of a kind landed: the throw follows at once (the trigger), so the hand comes down 2.5x as fast and
			// is at rest as it starts (12-08 QA: tease end to the trigger's throw 0.245 s; the lowering from f5 0.52 s)
			lowerNow(thirdLanded() ? 2.5 : 1);
		}
	};
	const thirdLanded = () => {
		const n: Record<string, number> = {};
		for (const reel of context.stateGame.board)
			for (const s of reel.reelState.symbols.slice(1, -1)) if (s.rawSymbol.name === 'S1' || s.rawSymbol.name === 'S2') n[s.rawSymbol.name] = (n[s.rawSymbol.name] ?? 0) + 1;
		return Object.values(n).some((k) => k >= 3);
	};
	// a base spin's (or respin board's) tease, as it shows: from the reels before it at rest until the last teased reel
	// lands (the slow stops, STOP, turbo and autoplay all end it the same way)
	const teasing = $derived(scene === 'basegame' && who === 'host' && teaseLive(true));
	$effect(() => {
		const on = teasing;
		untrack(() => anticipateWhile(on));
	});
	let reactedHand = -1;
	/** react_small from rest only; `perHand`: at most once a base hand */
	const reactSmall = (perHand: boolean) => {
		if (!figure || (!QUIET.includes(now()) && !inCharge())) return;
		// the idle fidget is the same drawn tip of the hat: let it run instead of cutting it back to its first drawing
		if (now() === 'idle_fidget') return;
		if (perHand) {
			const hand = handRestAt();
			if (hand === reactedHand) return;
			reactedHand = hand;
		}
		// standing up from the reels' crouch: the tip of the hat as he is up
		if (riseThen(['react_small', 'idle'])) return;
		figure.play('react_small');
	};
	/** the release point while the throw shows, in the base board's units (the 'base' fx space) */
	const releaseOnBoard = (): Release | null => {
		if (!figure || !release || now() !== 'gaze') return null;
		const b = context.stateGameDerived.boardLayout();
		handOff.at = performance.now();
		handOff.out = false;
		const card = figure.letGo(() => handOff.out);
		const x = figure.view.x + (card?.x ?? release.x) * figure.view.scale.x;
		const y = figure.view.y + (card?.y ?? -release.y) * figure.view.scale.y;
		// `size` / `turn` (12-29, a whole figure): as large and as tilted as it was between his fingers, so the card that
		// flies is the one he held (it used to appear three times as large, FxLayer.svelte grows it on the way)
		const held = card ? { size: (card.size * figure.view.scale.y) / b.scale, turn: card.turn } : {};
		return { x: (x - b.x) / b.scale + b.pivot.x, y: (y - b.y) / b.scale + b.pivot.y, ...held };
	};
	/**
	 * The throw (gaze). With `throwAt` it is timed so the prop leaves the hand then (or as soon as it can);
	 * without, the whole gesture plays from its start and the prop leaves `releaseTime` later. Either way
	 * the beat's `onRelease` gets the release point at that moment (null when a big win kept the figure busy).
	 */
	const point = (act: CastAct) => {
		const at = act.throwAt ?? act.start + releaseTime * 1000;
		const start = () => {
			const lead = Math.max(0, (at - performance.now()) / 1000);
			if (figure?.whole && !BIG.includes(now())) {
				// from wherever he stands: a little faster when the prop has to leave the hand soon, and only then part-way in
				const speed = Math.min(MAX_THROW_SPEED, Math.max(1, releaseTime / Math.max(0.01, lead)));
				figure.play('gaze', ['idle'], false, Math.max(0, releaseTime - lead * speed));
				figure.speed(speed);
				if (speed > 1) later(lead, () => now() === 'gaze' && figure?.speed(1));
				stepBack();
				if (act.onRelease) later(lead, () => act.onRelease?.(releaseOnBoard()));
				return;
			}
			if (figure && !BIG.includes(now())) {
				const from = Math.max(0, releaseTime - lead);
				// still crouched (or standing up) from the reels: up first, like the tip of the hat below
				riseNow();
				const rising = now() === 'ready_up';
				// the spin press's tip of the hat still under way: a slam-stop on a trigger hand throws ~0.6 s after the
				// press, with the hat still pulled over the eyes, and a cut there jumped to the throw's first drawing
				// (12-14 QA, book 7000 slammed at 350 ms)
				const tipping = now() === 'react_small';
				if (anticipating() || tipping || rising) {
					// still lowering from the glasses (or tipping the hat, or standing up): finish that (at most 0.12 s,
					// sped up as needed), then the throw a little way in, so the prop still leaves the hand at `at`
					const left = tipping ? Math.max(0, clip('react_small').duration - figure.clipTime()) : rising ? riseNow() : lowerNow(1);
					const fast = left > 0.12 ? left / 0.12 : 1;
					if (fast > 1) figure.speed(fast);
					figure.queueFrom('gaze', from + left / fast, ['idle']);
				} else figure.play('gaze', ['idle'], false, from);
				stepBack();
			}
			const onRelease = act.onRelease;
			if (onRelease) later(lead, () => onRelease(releaseOnBoard()));
		};
		const until = (at - performance.now()) / 1000;
		// the hand comes down from the glasses now (he stands up from the crouch now), so it is at rest (or nearly)
		// when the throw starts
		if (!figure?.whole || until > releaseTime) {
			lowerNow();
			riseNow();
		}
		if (until > releaseTime) later(until - releaseTime, start);
		else start();
	};
	/** a whole figure's throw runs at most this much faster than made */
	const MAX_THROW_SPEED = 1.5;
	/**
	 * win_big -> loop, and win_big_end so that it is over as the beat ends. A react_small
	 * already under way finishes first: cut mid-gesture into win_big, the captain's raised
	 * upper arm mixes back onto the plain drawing while still up and shows as a thin frayed
	 * tube (seen in the slowed blend QA, 2026-11-28); react_small is at most 1.1 s.
	 */
	// the close is rescheduled when the beat's end moves: a tapped-away big win (12-04, stateFx pressBigWinSkip)
	// brings act.end forward, and the figure lowers his arm with the screen instead of 3.5 s after it
	let closeTimer: ReturnType<typeof setTimeout> | undefined;
	let celebrating: CastAct | null = null;
	let celebrateEnd = 0;
	/**
	 * When to close, `close` s from now, so that win_big_end starts on the loop's last drawing (the hat high, f6, the
	 * drawing win_big_end steps on from): cutting the drawn loop anywhere else jumps a pose (2026-12-05, Stone
	 * 「可以再順一點」). The loop runs on from where it is now (or from win_big's end): the start of the last
	 * f6 hold at or before `close` (`close` itself when it falls inside one, else a third into the one before);
	 * never later than `close`, so the figure is back at rest as the beat ends. Before the loop has reached its
	 * first f6, win_big's own closing f6 is that hold (the end then queues after win_big).
	 */
	const onLoopTop = (close: number) => {
		const d = castDrawn(who).win_big_loop;
		if (!figure || !(d || figure.whole)) return close;
		const L = clip('win_big_loop').duration;
		const last = d ? d.holds[d.holds.length - 1] : 0;
		// loop time now: negative while win_big (or a react_small queued before it, see celebrate) still plays
		const leads: Record<string, number> = { win_big_loop: 0, win_big: clip('win_big').duration, react_small: clip('react_small').duration + clip('win_big').duration };
		const lead = leads[now()] as number | undefined;
		const into = lead === undefined ? null : figure.clipTime() - lead;
		if (into === null) return close;
		const p = into + close;                                   // loop time at the close
		if (p <= 0) return Math.min(close, Math.max(0, -into - 0.05)); // still in win_big: the end queues after it
		if (figure.whole) return close;                           // the bones blend from anywhere in the wave
		const m = Math.min(last / 3, 0.05);                       // keep clear of the hold's edges (timer jitter)
		const cycle = Math.floor(p / L);
		const phase = p - cycle * L;
		if (phase >= L - last + m && phase <= L - m) return close;
		const k = phase > L - m ? cycle : cycle - 1;              // the f6 hold just before (or the one ending now)
		// a third into that hold; before the loop's first f6 it is win_big's closing f6 (just before win_big ends)
		const back = k >= 0 ? k * L + (L - last) + last / 3 - into : Math.min(close, -into - 0.05);
		if (back >= 0) return back;
		// that hold is already past (the close moved forward, a tapped-away win): the next one if it comes soon,
		// else close now and let the cut jump
		const fwd = (phase < L - last + m ? cycle : cycle + 1) * L + (L - last) + m - into;
		return fwd - close <= 0.4 ? fwd : close;
	};
	const scheduleClose = (act: CastAct) => {
		clearTimeout(closeTimer);
		celebrateEnd = act.end;
		const close = onLoopTop((act.end - performance.now()) / 1000 - clip('win_big_end').duration);
		closeTimer = setTimeout(() => {
			closeTimer = undefined;
			if (!figure || celebrating !== act) return;
			celebrating = null;
			if (now() === 'win_big_loop') figure.play('win_big_end');
			else if (now() === 'win_big') figure.queue(['win_big_end', 'idle']);
			else if (now() === 'react_small' || now() === 'ready_up') figure.queue(['win_big', 'win_big_end', 'idle']);
		}, Math.max(0, close * 1000));
	};
	const HAT_ON = 0.42;
	/** a whole figure's clips with the hand at the brim, and how far into win_big one of them may enter (s): later, and the blend ends with the hat already off */
	const HAT_CLIPS = ['anticipate_in', 'anticipate_hold', 'anticipate_out', 'anticipate_back', 'idle_fidget', 'react_small', 'win_big_end'];
	const TO_HAT = 0.24;
	const celebrate = (act: CastAct) => {
		if (!figure) return;
		if (figure.whole) {
			// at once, from wherever he stands: a hand at the brim (or on its way) stays there and takes the hat off, any other
			// (mid-throw, an open hand) reaches for it from win_big's start, so the hat never rises before the hand; the hat still
			// in his hand from the last big win simply goes back up (HAT_ON: win_big_end sets it on his head)
			if (now() === 'win_big_end' && figure.clipTime() < HAT_ON) figure.play('win_big_loop', [], true);
			else if (now() !== 'win_big' && now() !== 'win_big_loop') figure.play('win_big', ['win_big_loop'], false, HAT_CLIPS.includes(now()) ? figure.match('win_big', 0, TO_HAT) : 0);
		} else if (anticipating()) {
			// the hand comes down from the glasses first (quickly), then the big win from rest
			lowerNow(2);
			figure.queue(['win_big', 'win_big_loop']);
		} else if (riseThen(['win_big', 'win_big_loop'], 2)) {
			// up from the reels' crouch (quickly), then the big win from rest
		} else if (now() === 'react_small' && figure.clipTime() > 0.1) figure.queue(['win_big', 'win_big_loop']);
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
		// any beat ends the reels' crouch for this spin: the figure stands for it and stays up until the next spin
		if (fx.charge[scene]) {
			chargeSkipped = fx.charge[scene];
			chargeWhile(fx.charge[scene], false);
		}
		switch (act.act) {
			case 'nod':
				// the host once a base hand (a line win); the captain after a collect, the fireworks, a booth
				reactSmall(scene === 'basegame');
				return;
			case 'card':
			case 'trigger':
			case 'level_up':
				point(act);
				return;
			case 'shrug':
				// a hand-drawn tip of the hat still under way finishes first (a cut jumps from hand-at-brim to the shrug)
				// a miss after a tease: the hand comes down from the glasses, then the shrug from rest
				if (figure.whole) {
					// from the brim, the crouch or a tip of the hat straight into the open hand
					if (now() !== 'gaze_dud' && now() !== 'gaze' && !BIG.includes(now())) figure.play('gaze_dud');
				} else if (anticipating()) {
					lowerNow();
					figure.queue(['gaze_dud', 'idle']);
				} else if (riseThen(['gaze_dud', 'idle'])) {
					// up from the reels' crouch, then the shrug from rest
				} else if (now() === 'idle_fidget' || (now() === 'react_small' && figure.clipTime() > 0.1)) figure.queue(['gaze_dud', 'idle']);
				else if (now() === 'idle' || now() === 'react_small') figure.play('gaze_dud');
				return;
			case 'big_win':
				celebrate(act);
				return;
			case 'panel':
				// the settlement panel: she raises her cap until it leaves (showPanel moves act.end); the entry panel
				// follows the host's trigger throw and adds nothing
				if (scene === 'freegame') celebrate(act);
				return;
			default: {
				const never: never = act.act;
				return never;
			}
		}
	};
	// the reels' crouch: its start (or 0) for this scene, and the host's tease, which ends it for that spin
	$effect(() => {
		const start = fx.charge[scene];
		const tease = teasing;
		untrack(() => chargeWhile(start, tease));
	});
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
				if (figure && now() === 'idle' && !fx.bonusSpin && !fx.panel && !fx.bigWin && context.stateXstateDerived.isIdle()) figure.play('idle_fidget');
				scheduleFidget();
			},
			8000 + Math.random() * 4800,
		);
	};
	scheduleFidget();

	const onready = (f: CastSpine43 | null) => {
		figure = f;
		castHooks.releaseOnBoard = f ? releaseOnBoard : null;
		castHooks.releaseDelay = f ? releaseTime : null;
		if (f && wantAntic) tryAnticipate();
		if (f && wantCharge) tryCharge();
		if (!f) {
			clearTimeout(anticPoll);
			clearTimeout(chargePoll);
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
		// QA (dev only): the clamp pushing the figure while it crouches would slide its planted feet
		if (import.meta.env.DEV && left < spot.inner && CHARGE.includes(f.current() ?? '')) {
			const w = globalThis as unknown as { __TT_CAST__?: Record<string, unknown>[] };
			(w.__TT_CAST__ ??= []).push({ t: performance.now(), who: f.label, what: 'clamp', clip: f.current(), by: spot.inner - left });
		}
	};

	onDestroy(() => {
		clearTimeout(anticPoll);
		clearTimeout(chargePoll);
		clearTimeout(chargeGuard);
		clearTimers();
		clearTimeout(leanWatch);
		clearTimeout(fidgetTimer);
		castHooks.releaseOnBoard = null;
		castHooks.releaseDelay = null;
		figure = null;
	});
</script>

{#if spot}
	<Container>
		<!-- nothing of the figure below the board's top edge (portrait). Always mounted: pixi-svelte
		     does not clear a parent's mask when a mask unmounts, and a dangling one crashes the renderer. -->
		<Rectangle isMask x={-main.width} y={-main.height} width={main.width * 3} height={(spot.clipY ?? main.height * 2) + main.height} />
		<CastFigure {who} x={spot.x + lean.current} y={originY} scale={spot.scale} {onready} {ontick} />
	</Container>
{/if}
