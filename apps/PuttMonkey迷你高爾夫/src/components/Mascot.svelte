<script lang="ts" module>
	// Raised by the book handler, not derived here: whether a trigger counted as
	// four scatters is something only the book knows, and a component that had to
	// go and find that out would be reaching across the game to do it.
	export type EmitterEventMascot =
		| { type: 'mascotChestBeat' }
		| { type: 'mascotCollect' }
		// Raised by the transition as it begins, so the wind-up happens before the
		// dynamite exists. See THROW_RELEASE_MS there.
		| { type: 'mascotThrow' }
		// The goggle tease. Fired at the top of a round that is GOING to trigger
		// the feature — see playBet in src/game/utils.ts, which owns the coin flip.
		| { type: 'mascotGoggleTease' };
</script>

<script lang="ts">
	import { Container, Graphics, SpineProvider, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { DropShadowFilter } from 'pixi-filters';

	import { onDestroy, untrack } from 'svelte';

	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import laughTiming from '../game/laughTiming.json';
	import { CADDIE, GOLFER } from '../game/castFigures';
	import type { CastActor } from '../game/castActor';
	import { gridMs, secondsToGrid } from '../game/musicClock';
	import CastFigure from './CastFigure.svelte';

	const context = getContext();

	// TWO CASTS: the golfer stands beside the board in the base game, the caddie
	// in free spins. Each is cut into layers from his own drawing and rigged by
	// design/cast_v3 (2026-12-26), and performed live by game/castActor.ts.
	// gameType flips inside the transition's cover, so the swap is never seen.
	//
	// Per cast, in skeleton units (origin on the ground between the shoes):
	//   art      floor to the top of the head, and the width across
	//   release  where 'throwit' lets go
	//   impact   where a fist lands, for a cast whose beat does (neither does now)
	//   tease    the plate that lights for the trigger tell
	const CASTS = {
		basegame: {
			key: 'gbBandit',
			figure: GOLFER,
			art: { height: 882, width: 520 },
			release: { x: -285, y: 361 },
			impact: { right: { x: 187, y: 318 }, left: { x: -182, y: 350 } },
			// his 'chestbeat' is a laugh (design/cast_motions.mjs): the beats pop
			// HA! off his head instead of stars off his fists
			beatFx: 'laugh',
			tease: { x: 0, y: 801, halfWidth: 70, halfHeight: 23 },
		},
		freegame: {
			key: 'gbLookout',
			figure: CADDIE,
			art: { height: 882, width: 520 },
			release: { x: -288, y: 453 },
			impact: { right: { x: 214, y: 367 }, left: { x: -208, y: 364 } },
			// Apprentice laughs on the same six voice beats, with her own body motion.
			beatFx: 'laugh',
			tease: { x: -6, y: 794, halfWidth: 65, halfHeight: 22 },
		},
	} as const;

	// Printed off the backdrop rather than outlined: the figure's own silhouette
	// in ink, set a few pixels low and right like the misregistered plate under
	// every card. The Chef's red sweater and green trousers are the backdrop's
	// own two inks, and without this he melted into the sun and the warehouse
	// (2026-10-04). Hard (no blur) — a soft shadow is a different medium.
	const castShadow = [
		new DropShadowFilter({ offset: { x: 7, y: 6 }, color: 0x1b2a22, alpha: 0.72, blur: 0, quality: 1, resolution: 'inherit' as unknown as number }),
	];

	const cast = $derived(context.stateGame.gameType === 'freegame' ? CASTS.freegame : CASTS.basegame);
	const ART = $derived(cast.art);
	const RELEASE = $derived(cast.release);

	// Below this there is no room to stand him next to the board without either
	// overlapping the frame or shrinking him to a thumbnail. Tablet (1000x1000)
	// and portrait (800x1422) both fall here, and he is simply absent — which is
	// the honest answer for those layouts, and better than a 90px smudge in the
	// margin.
	const MIN_GAP = 260;

	const placement = $derived.by(() => {
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		// BoardFrame draws the housing at 1.28x the board (its FRAME_SCALE).
		const frameHalfWidth = (board.width * board.scale * 1.28) / 2;
		const frameHalfHeight = (board.height * board.scale * 1.28) / 2;

		// The bet bar's height in this layout's units, recovered from where
		// boardLayout has already centred the board above it, rather than by
		// importing the bar's own theme and re-deriving the same fraction twice.
		const barHeight = layout.height - board.y * 2;

		const gapLeft = board.x + frameHalfWidth;
		const gapWidth = layout.width - gapLeft;
		if (gapWidth < MIN_GAP) return null;

		// One scale, not a width and a height: setting both on a pixi container
		// sets scale.x and scale.y independently, and any rounding between the two
		// squashes him. Fit to whichever of the two limits bites first.
		const maxWidth = gapWidth * 0.86;
		const maxHeight = (layout.height - barHeight) * 0.94;
		const height = Math.min(maxHeight, (maxWidth * ART.height) / ART.width);

		return {
			x: gapLeft + gapWidth / 2,
			// Standing on the same line the board frame sits on, so he shares its
			// ground plane instead of floating at his own height. Clamped off the
			// bet bar, which on a short layout the frame's own foot reaches into.
			y: Math.min(board.y + frameHalfHeight, layout.height - barHeight - 6),
			scale: height / ART.height,
			// the strip he may perform in, in skeleton units about his origin:
			// anything he draws (the laugh's HA!s) stays inside it, so no part of
			// a performance ever lands on the board (user rule, 2026-10-04)
			minX: (gapLeft + 16 - (gapLeft + gapWidth / 2)) / (height / ART.height),
			maxX: (layout.width - 10 - (gapLeft + gapWidth / 2)) / (height / ART.height),
		};
	});

	// Publish the release point for the transition to spawn its dynamite at, in
	// main-layout coordinates. null when he is not on screen, which is how the
	// transition knows to fall back to dropping one in from above.
	// THE CLEAN-UP DOES NOT NULL THIS. That is the whole point of the change.
	//
	// It used to, and an effect's clean-up runs before every RE-RUN, not only on
	// unmount — so every time `placement` was recomputed the origin went null for
	// an instant and then came back. `placement` depends on boardLayout(), which
	// depends on gameType, which is changed by a transition's own cover. Any
	// transition that mounted inside that window read null, decided the mascot was
	// off screen, and dropped the dynamite in from above without ever telling him
	// to throw it — which is what "he doesn't throw when you buy Hold and Spin"
	// was: that mode's transition fires on the round's very first reveal, with far
	// less slack around it than the free-spin ones.
	//
	// Nulling on real unmount still happens, below, where it belongs.
	$effect(() => {
		context.stateGame.mascotThrowOrigin = placement
			? {
					x: placement.x + RELEASE.x * placement.scale,
					y: placement.y - RELEASE.y * placement.scale,
				}
			: null;
	});

	// ── comic impacts on the chest beat ────────────────────────────────────
	//
	// Six strikes, six hits. These are drawn here rather than baked into the
	// skeleton because they are not part of the body: a Spine slot can only show
	// a drawing, and this wants to be generated - a different jag on every hit,
	// so six of them in a row do not read as the same stamp six times.
	//
	// Shared with the face/body timeline patch; captions follow all ten beats.
	const BEAT_START_MS = laughTiming.startMs;
	const BEAT_GAP_MS = laughTiming.gapMs;
	const BEATS = laughTiming.beats;
	const IMPACT_LIFE_MS = 280;
	// Where each fist lands, in skeleton units. Right takes beats 0/2/4, left
	// takes 1/3/5, matching which arm owns which strike in the skeleton.
	//
	// MEASURED, not guessed. design/generate_monkey_spine.mjs walks the bone chain
	// and prints the wrist's world position at the top of each strike:
	//
	//     beat     R fist at (60, 437)
	//              L fist at (-63, 380)
	//
	// The previous single point (50, 500) mirrored for both sides was a guess at a
	// pose from an earlier rig, and the two arms do not reach the same place — the
	// left is one rigid piece on a long lever, the right is a two-piece arm. Stars
	// were landing above and inboard of both fists, which is why the hits read as
	// decoration floating on his chest rather than as something he did.
	//
	// Re-print these whenever the beat's angles change.
	const IMPACT_AT = $derived(cast.impact);
	// At 96 the star was two-thirds of his body width and stopped being a hit on
	// his chest — it became an explosion he happened to be standing behind.
	const IMPACT_R = 76;

	// Ink and fill of a printed panel: flat colour, hard black line, no gradient.
	const INK = 0x1a1206;
	const FLASH = 0xfff7d6;
	const GOLD = 0xffcf4a;

	let impactClock = $state(-1);
	let impactRaf = 0;

	const stopImpacts = () => {
		cancelAnimationFrame(impactRaf);
		impactClock = -1;
	};
	const startImpacts = () => {
		cancelAnimationFrame(impactRaf);
		const t0 = performance.now();
		const end = BEAT_START_MS + (BEATS - 1) * BEAT_GAP_MS + IMPACT_LIFE_MS;
		const step = (now: number) => {
			impactClock = now - t0;
			if (impactClock >= end) {
				impactClock = -1;
				return;
			}
			impactRaf = requestAnimationFrame(step);
		};
		impactRaf = requestAnimationFrame(step);
	};
	// The throw's grunt is on a timer (it lands on the release, not on the
	// wind-up), so it can outlive the component if a resize takes him off screen
	// mid-throw.
	let voiceTimer = 0;
	onDestroy(() => {
		context.stateGame.mascotThrowOrigin = null;
		cancelAnimationFrame(impactRaf);
		cancelAnimationFrame(teaseRaf);
		clearTimeout(voiceTimer);
	});

	// A jagged star. `seed` varies the jag so no two hits are the same shape, and
	// it is derived from the beat index rather than random per frame — a star
	// that re-jags every frame is a boiling blob, not an impact.
	const starPoints = (cx: number, cy: number, outer: number, inner: number, spikes: number, seed: number) => {
		const pts: number[] = [];
		for (let i = 0; i < spikes * 2; i++) {
			const wobble = Math.sin(seed * 12.9898 + i * 4.1) * 0.5 + 0.5;
			const r = i % 2 === 0 ? outer * (0.78 + 0.22 * wobble) : inner * (0.7 + 0.3 * wobble);
			const a = (i / (spikes * 2)) * Math.PI * 2 + seed;
			pts.push(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
		}
		return pts;
	};

	// The Chef's laugh: one HA! per beat, alternating either side of his head
	// and climbing, printed red on an ink rim like every other caption.
	// Shorter than the beat gap plus the settle, so the last HA! is gone before
	// laughTiming's settle face (endMs - 150) shows.
	const HA_LIFE_MS = Math.min(360, BEAT_GAP_MS * 1.5);
	const haPops = $derived.by(() => {
		if (impactClock < 0 || cast.beatFx !== 'laugh' || animationName !== 'chestbeat') return [];
		const pops = [];
		for (let i = 0; i < BEATS; i++) {
			const t = (impactClock - (BEAT_START_MS + i * BEAT_GAP_MS)) / HA_LIFE_MS;
			if (t < 0 || t > 1) continue;
			const side = i % 2 === 0 ? 1 : -1;
			const scale = (t < 0.15 ? 0.6 + 0.6 * (t / 0.15) : 1.2 - 0.2 * Math.min(1, (t - 0.15) / 0.3)) * (1 + 0.04 * Math.min(i, 5));
			// Bungee "HA!" at 92px is ~250 wide; keep the whole word, at its
			// largest, inside the strip beside the board — never over it
			const halfW = 125 * 1.4 * (1 + 0.06 * i);
			const lo = (placement?.minX ?? -Infinity) + halfW;
			const hi = (placement?.maxX ?? Infinity) - halfW;
			const want = side * (150 + 14 * i) - 20;
			pops.push({
				i,
				x: lo > hi ? (lo + hi) / 2 : Math.min(hi, Math.max(lo, want)),
				// Keep the caption above the head; extra beats must stay on screen.
				y: -(ART.height * 1.04 + 8 * Math.min(i, 5)) - 45 * t,
				scale,
				rotation: side * (0.18 + 0.03 * Math.min(i, 5)),
				alpha: t < 0.6 ? 1 : 1 - (t - 0.6) / 0.4,
			});
		}
		return pops;
	});

	const drawImpacts = (g: PixiGraphics) => {
		g.clear();
		if (impactClock < 0) return;
		// the comic stars are kept for a cast whose beat lands on its chest
		if ((cast.beatFx as string) !== 'stars') return;
		for (let i = 0; i < BEATS; i++) {
			const t = (impactClock - (BEAT_START_MS + i * BEAT_GAP_MS)) / IMPACT_LIFE_MS;
			if (t < 0 || t > 1) continue;
			// Snap out, hold, then go. A symmetric in-and-out reads as a pulse; an
			// impact has to arrive already at full size.
			const grow = t < 0.18 ? t / 0.18 : 1;
			const alpha = t < 0.62 ? 1 : 1 - (t - 0.62) / 0.38;
			const scale = 0.55 + 0.45 * grow + t * 0.35;
			// beat 0 is the right fist; the skeleton alternates from there
			const landing = i % 2 === 0 ? IMPACT_AT.right : IMPACT_AT.left;
			const cx = landing.x;
			// pixi y is down, skeleton y is up
			const cy = -landing.y;
			const seed = i * 1.7;

			// speed lines first, so the star sits on top of them
			for (let k = 0; k < 7; k++) {
				const a = seed * 0.6 + (k / 7) * Math.PI * 2;
				const r0 = IMPACT_R * 0.82 * scale;
				const r1 = r0 + (30 + 26 * ((k * 7919) % 11) / 11) * scale;
				g.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
				g.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
			}
			g.stroke({ width: 7 * scale, color: INK, alpha: alpha * 0.85 });

			// The outer star is drawn TWICE — once filled, once stroked. In pixi v8
			// a fill() consumes the accumulated path, so a stroke() after it has
			// nothing left to outline.
			const outer = starPoints(cx, cy, IMPACT_R * scale, IMPACT_R * 0.46 * scale, 11, seed);
			g.poly(outer);
			g.fill({ color: GOLD, alpha });
			g.poly(outer);
			g.stroke({ width: 6 * scale, color: INK, alpha });

			const inner = starPoints(cx, cy, IMPACT_R * 0.56 * scale, IMPACT_R * 0.23 * scale, 9, seed + 0.9);
			g.poly(inner);
			g.fill({ color: FLASH, alpha });
		}
	};

	// ── the goggle tease ───────────────────────────────────────────────────
	//
	// A tell, not an announcement. The round already knows it is going to trigger
	// the feature; half the time the goggles warm up while the reels are still
	// turning, so a player who is watching him gets a second or two of knowing
	// before the scatters land.
	//
	// It is 50/50 on purpose. A tell that fires every single time is not a tell,
	// it is the result displayed early — the reels stop mattering. Firing half the
	// time means a lit visor is worth leaning in for and an unlit one means
	// nothing, which is the only way this reads as luck rather than as a spoiler.
	// It is also strictly one-directional: it never lights on a round that does
	// not trigger, so it can promise but never lie.
	//
	// Drawn here rather than tinted onto the Spine slot: the visor art is already
	// a lit green screen, and multiplying a colour over it can only make it
	// darker. A glow has to be added ON TOP, which a slot tint cannot do.
	//
	// The goggle plate in skeleton units, from its layer box in the PSD
	// (head_1_eye at 232,95, 204x77) put through toSpine.
	const GOGGLE = $derived(cast.tease);
	// banana yellow: the game's one colour for money on its way
	const GOGGLE_GREEN = 0xe5432f;
	// Slow in, hold, slow out. A visor that snaps on is a fault light; one that
	// warms up is a machine noticing something.
	const TEASE_IN_MS = 620;
	const TEASE_HOLD_MS = 900;
	const TEASE_OUT_MS = 760;
	const TEASE_LIFE_MS = TEASE_IN_MS + TEASE_HOLD_MS + TEASE_OUT_MS;
	// Deliberately low. This is meant to be noticed by someone looking at him, not
	// to pull the eye off the reels, which are where the round actually happens.
	const TEASE_PEAK = 0.5;

	let teaseClock = $state(-1);
	let teaseRaf = 0;

	const startTease = () => {
		cancelAnimationFrame(teaseRaf);
		const t0 = performance.now();
		const step = (now: number) => {
			teaseClock = now - t0;
			if (teaseClock >= TEASE_LIFE_MS) {
				teaseClock = -1;
				return;
			}
			teaseRaf = requestAnimationFrame(step);
		};
		teaseRaf = requestAnimationFrame(step);
	};

	const drawTease = (g: PixiGraphics) => {
		g.clear();
		if (teaseClock < 0) return;
		const t = teaseClock;
		const level =
			t < TEASE_IN_MS
				? t / TEASE_IN_MS
				: t < TEASE_IN_MS + TEASE_HOLD_MS
					? 1
					: 1 - (t - TEASE_IN_MS - TEASE_HOLD_MS) / TEASE_OUT_MS;
		// A slow breath on top of the envelope, so the hold is not a flat panel of
		// colour for the best part of a second.
		const breathe = 0.86 + 0.14 * Math.sin((t / 1000) * 5.2);
		const alpha = Math.max(0, level) * TEASE_PEAK * breathe;
		if (alpha <= 0.002) return;

		const cx = GOGGLE.x;
		const cy = -GOGGLE.y; // pixi y is down, skeleton y is up

		// Three passes, widest and faintest first: the bloom around the visor, the
		// plate itself, then a hot core. Rounded to match the goggle's own shape.
		const passes = [
			{ pad: 34, radius: 30, a: 0.28 },
			{ pad: 12, radius: 18, a: 0.5 },
			{ pad: -6, radius: 10, a: 1 },
		];
		for (const pass of passes) {
			const w = GOGGLE.halfWidth + pass.pad;
			const h = GOGGLE.halfHeight + pass.pad;
			g.roundRect(cx - w, cy - h, w * 2, h * 2, pass.radius);
			g.fill({ color: GOGGLE_GREEN, alpha: alpha * pass.a });
		}
	};

	// THE PERFORMANCE. The rig carries a library of moves (design/cast_v3/acts_*.mjs)
	// and castActor.ts takes any of them over from any other without a jump; what
	// makes him a character rather than a clip player is decided here:
	//  - standing is short; every few seconds ONE idle break plays, drawn from a
	//    bag so the same one never comes twice running, and he stands again.
	//    Nobody has spun for a while: he gets bored (stretches, whistles, nods off).
	//  - a win is answered by its size, and not the same way twice in a row. The
	//    idle REPLAY of the last win (utils.ts, replay: true) is not a win and is
	//    ignored, or he would celebrate the same spin every couple of seconds.
	//  - the held reel is a loop (he leans in), entered through a peek; a tease
	//    that comes to nothing gets a sigh or a shake of the head.
	//  - a big win: a jump (or the laugh), the groove for as long as the count
	//    runs, a bow when the plaque closes.
	//  - the hit of a move (the ball struck, the landing, the nod) falls on the
	//    music's beat, and between moves his eyes follow what is going on.
	let animationName = $state('idle');
	let hitIn = $state<number | undefined>(undefined);
	const LOOPS = new Set(['idle', 'anticipation', 'dance']);
	// a reaction in this set is not cut short by a lesser one
	const LOCKED = new Set(['cheer', 'tapIn', 'chestbeat', 'throwit', 'taDa', 'dance', 'bow']);
	// the small things he does on his own: anything may take over from these
	const QUIET = new Set(['idle', 'anticipation', 'nod', 'glance', 'alert', 'flinch', 'lookout', 'peek', 'weightShift', 'headBob', 'stretch', 'nodOff', 'sigh', 'shakeHead', 'whistle', 'tapShoe', 'wipe', 'toss', 'readLine', 'pendulum', 'puttMiss', 'heft', 'twirl']);
	const between = (a: number, b: number) => a + Math.random() * (b - a);
	/** draw without replacement; a fresh bag never opens on the move that closed the last */
	function bag<T>(items: T[]) {
		let left: T[] = [];
		let last: T | undefined;
		return () => {
			if (!left.length) left = items.filter((item) => item !== last);
			last = left.splice(Math.floor(Math.random() * left.length), 1)[0];
			return last;
		};
	}
	// The golfer putts often (user, 2026-11-22), and no hand of either goes up:
	// raised arms read as broken. 'cheer' is the full putt, 'tapIn' the short
	// one, 'puttMiss' the one that lips out, which never follows a win.
	const ACTS = {
		gbBandit: {
			idle: bag(['cheer', 'glance', 'tapIn', 'readLine', 'cheer', 'lookout', 'pendulum', 'puttMiss', 'weightShift', 'tapIn', 'toss', 'headBob', 'cheer', 'wipe', 'peek', 'tapShoe']),
			bored: bag(['stretch', 'whistle', 'nodOff', 'toss', 'weightShift', 'wipe', 'puttMiss']),
			small: bag(['nod', 'tapIn', 'yes', 'glance', 'nod', 'yes']),
			medium: bag(['tapIn', 'hopHop', 'yes', 'wiggle', 'cheer']),
			large: bag(['hopHop', 'cheer', 'taDa', 'wiggle']),
			big: bag(['hopHop', 'taDa', 'tapIn']),
			letDown: bag(['sigh', 'shakeHead', 'sigh']),
		},
		gbLookout: {
			idle: bag(['heft', 'glance', 'twirl', 'lookout', 'headBob', 'whistle', 'weightShift', 'tapShoe', 'peek']),
			bored: bag(['stretch', 'whistle', 'nodOff', 'heft', 'weightShift']),
			small: bag(['nod', 'yes', 'glance', 'yes']),
			medium: bag(['yes', 'hopHop', 'twirl', 'wiggle']),
			large: bag(['cheer', 'hopHop', 'taDa', 'wiggle']),
			big: bag(['cheer', 'taDa', 'hopHop']),
			letDown: bag(['sigh', 'shakeHead', 'sigh']),
		},
	};
	const acts = $derived(ACTS[cast.key]);
	let lastSpin = Date.now();
	let lastAction = Date.now();
	let lastReact = 0;
	let nextBreak = Date.now() + between(8000, 12000);
	let celebrating = false;
	// sooner in the free game, and sooner still as the meter climbs
	const breakGap = () => {
		if (context.stateGame.gameType !== 'freegame') return between(3500, 7000);
		const level = 1 + context.stateGame.banditMeter.level;
		const base = Math.max(2800, 5500 - level * 500);
		return between(base, base * 1.5);
	};
	const watching = () => context.stateGame.board.some((reel) => reel.reelState.anticipating);

	/**
	 * When a move started now should land its hit: the beat nearest to where it
	 * falls on its own (a quick one may take the half beat). The actor stretches
	 * the run-up by a fifth at most, so far off the grid it lands as drawn.
	 */
	const beatFor = (name: string) => {
		const own = cast.figure.accents[name];
		if (!own) return undefined;
		const perBeat = own < 0.7 ? 2 : 1;
		const next = secondsToGrid(perBeat);
		if (next === null) return undefined;
		const step = gridMs(perBeat) / 1000;
		return next + Math.max(0, Math.round((own - next) / step)) * step;
	};
	/** ms to wait so that a move nobody is waiting for lands exactly on a beat */
	const onBeat = (name: string) => {
		const own = cast.figure.accents[name], next = secondsToGrid(1);
		if (!own || next === null) return 0;
		const step = gridMs(1) / 1000;
		return ((((next - own) % step) + step) % step) * 1000;
	};

	// Moves with something to finish: the ball on its way to the cup, the feet
	// off the ground. Any of them can be cut cleanly now, but a request that can
	// wait (queue) lets him finish first.
	const FINISHING = new Set(['cheer', 'tapIn', 'hopHop', 'taDa']);
	let queued: string | null = null;
	/** play a move; a lesser move never cuts into a LOCKED one unless forced */
	const play = (wanted: string, options: { force?: boolean; queue?: boolean } = {}) => {
		// he has no throw of his own: his putt stands in
		const name = wanted === 'throwit' && cast.key === 'gbBandit' ? 'cheer' : wanted;
		if (options.queue && FINISHING.has(animationName) && animationName !== name) {
			queued = name;
			return false;
		}
		if (LOCKED.has(animationName) && animationName !== name && !options.force) return false;
		// The HA!s and the voice belong to the laugh, not to a clock: anything
		// that takes him out of 'chestbeat' takes them with it.
		if (name !== 'chestbeat' && animationName === 'chestbeat') {
			stopImpacts();
			clearTimeout(voiceTimer);
		}
		hitIn = beatFor(name);
		animationName = name;
		lastAction = Date.now();
		if (name === 'idle') nextBreak = lastAction + breakGap();
		return true;
	};
	/** where a one-shot goes when it ends */
	const settle = () => {
		if (queued) {
			const next = queued;
			queued = null;
			play(next, { force: true });
			return;
		}
		if (celebrating) play('dance', { force: true });
		else play(watching() ? 'anticipation' : 'idle', { force: true });
	};

	// he greets the player with a putt once he is on screen
	const hello = setTimeout(() => { if (placement && animationName === 'idle') play('cheer'); }, 1400);
	onDestroy(() => clearTimeout(hello));
	let breakStart = 0;
	const breakTimer = setInterval(() => {
		if (!placement || animationName !== 'idle' || Date.now() < nextBreak) return;
		const bored = Date.now() - lastSpin > 30000;
		let next = bored ? acts.bored() : acts.idle();
		// a putt that lips out right after a win would be sour
		if (next === 'puttMiss' && Date.now() - lastReact < 15000) next = 'tapIn';
		nextBreak = Date.now() + 1500;
		clearTimeout(breakStart);
		breakStart = setTimeout(() => { if (animationName === 'idle') play(next); }, onBeat(next)) as unknown as number;
	}, 500);
	onDestroy(() => { clearInterval(breakTimer); clearTimeout(breakStart); });

	// ── where he looks ─────────────────────────────────────────────────────
	// The board is on his left hand of the picture. While the reels turn he
	// watches them, a win holds his eyes on it, and in between they wander:
	// mostly to the player. The actor turns head and eyes on springs, and how
	// far depends on the move (a putt is not looked away from).
	let actor: CastActor | null = null;
	let spinning = false;
	let looksAtWinUntil = 0;
	let nextLook = 0;
	const lookTimer = setInterval(() => {
		const now = performance.now();
		if (!actor || now < looksAtWinUntil || now < nextLook) return;
		if (spinning) {
			actor.look(-between(0.75, 1), between(-0.45, 0.35));
			nextLook = now + between(350, 750);
			return;
		}
		const roll = Math.random();
		if (roll < 0.5) actor.look(0, 0);
		else if (roll < 0.75) actor.look(-between(0.5, 0.95), between(-0.4, 0.3));
		else if (roll < 0.9) actor.look(between(0.35, 0.9), between(-0.2, 0.4));
		else actor.look(-between(0.1, 0.4), -between(0.6, 1));
		nextLook = now + between(1300, 3800);
	}, 120);
	onDestroy(() => clearInterval(lookTimer));

	// The cast swap (inside a transition's cover) remounts the skeleton from
	// its first frame; a caption clock carried across would no longer match it.
	// Only cast.key is a dependency. play() READS animationName (its lock check)
	// and the game type (breakGap); tracked here, every move he started re-ran
	// this effect and snapped him straight back to idle — he never visibly
	// moved (2026-11-22). untrack keeps those reads out of the effect.
	$effect(() => {
		cast.key;
		untrack(() => {
			stopImpacts();
			celebrating = false;
			queued = null;
			play('idle', { force: true });
		});
	});

	// He makes a noise for two things, and stays quiet for everything else:
	// squaring up for the trigger (the laugh) and the effort of the throw. A
	// character who vocalises on every win is a notification sound.
	const say = (name: 'roar' | 'effort') => {
		context.eventEmitter.broadcast({ type: 'soundMascotVoice', name });
	};

	// The laugh, with its voice and its HA!s: the free-game trigger, the top
	// big-win tiers and the collection.
	const beatChest = () => {
		// Already laughing: setting the same clip does not restart the Spine
		// track, so restarting the caption clock here would run it ahead of the
		// face.
		if (animationName === 'chestbeat') return;
		play('chestbeat', { force: true });
		laughFx();
	};
	const laughFx = () => {
		clearTimeout(voiceTimer);
		const delay = (laughTiming as { voiceDelayMs?: number }).voiceDelayMs ?? 0;
		if (delay > 0) voiceTimer = setTimeout(() => say('roar'), delay) as unknown as number;
		else say('roar');
		if (placement) startImpacts();
	};

	context.eventEmitter.subscribeOnMount({
		winUpdate: ({ winLevelData }) => {
			// a big win: big / superwin jump, mega and up laugh; then the groove
			// (settle) for as long as the coin loop runs, and a bow when it stops
			if (winLevelData.type !== 'big') return;
			celebrating = true;
			const alias = winLevelData.alias;
			if (alias === 'mega' || alias === 'epic' || alias === 'max') beatChest();
			// after the putt or hop he may still be in (queue), not through it
			else play(acts.big(), { force: true, queue: true });
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop' || !celebrating) return;
			celebrating = false;
			if (animationName === 'dance') play('bow', { force: true });
		},
		mascotChestBeat: () => beatChest(),
		// the collection is his putting: the balls roll into the cup at his feet,
		// so the putt takes over from the laugh the collect beat opens with
		// (it used to be blocked by the laugh's lock — 2026-11-22)
		mascotCollect: () => {
			play(cast.key === 'gbBandit' ? 'tapIn' : 'cheer', { force: true });
		},

		// The glow is pinned to the goggles' REST position, so it is only correct
		// while the head is where the idle put it.
		mascotGoggleTease: () => {
			if (!placement) return;
			if (animationName !== 'idle') return;
			startTease();
		},

		mascotThrow: () => {
			play('throwit', { force: true });
			// on the release, not on the wind-up
			clearTimeout(voiceTimer);
			voiceTimer = setTimeout(() => say('effort'), 520) as unknown as number;
		},

		// An ordinary win, answered by its size (amounts are hundredths of the
		// bet). In the free game only a win worth noticing, at most every 4 s:
		// at up to 18 spins, most of them paying, more would be near-continuous.
		winLinesShow: ({ wins, replay }) => {
			if (!replay && wins.length) {
				// his eyes go to the lines, whatever he does about them
				const rows = wins.flatMap((w) => w.positions.map((p) => p.row));
				const middle = rows.reduce((sum, row) => sum + row, 0) / Math.max(1, rows.length);
				looksAtWinUntil = performance.now() + 1500;
				actor?.look(-1, Math.max(-0.7, Math.min(0.5, (2.5 - middle) * 0.35)));
			}
			if (replay || celebrating || !QUIET.has(animationName) || animationName === 'anticipation') return;
			const total = wins.reduce((sum, w) => sum + w.win, 0);
			const now = Date.now();
			if (context.stateGame.gameType === 'freegame' && (total < 100 || now - lastReact < 4000)) return;
			lastReact = now;
			if (total >= 500) play(acts.large());
			else if (total >= 150) play(acts.medium());
			else play(acts.small());
		},

		// A rung up the meter: he takes notice and leans in.
		banditLevelUp: () => {
			if (QUIET.has(animationName)) play('alert');
		},

		// Now and then he leans in as the reels start. Not every spin: a tic
		// repeated every two seconds is worse than none.
		soundGroove: ({ reason, on }) => {
			if (reason !== 'spin') return;
			spinning = on;
			nextLook = 0;
			if (!on) return;
			lastSpin = Date.now();
			if (animationName === 'idle' && Date.now() - lastAction > 3500 && Math.random() < 0.4) play('peek');
		},
	});

	// A reel lands: a small dip of head and hips, no more than the frame's own
	// recoil is worth. Not under turbo, where five would run together.
	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => {
			if (!QUIET.has(animationName) || (stateBet.isTurbo && (strength ?? 1) < 0.5)) return;
			actor?.bump(Math.min(0.8, (strength ?? 1) * 0.9));
		},
	});

	// The held reel: a peek, then the lean-in loop (settle) for as long as it
	// is held. When it lets go without the feature he is let down — not every
	// time, a reaction to every near miss would nag.
	let wasAnticipating = false;
	let letDownTimer = 0;
	onDestroy(() => clearTimeout(letDownTimer));
	const scattersInView = () =>
		context.stateGame.board.reduce(
			(n, reel) => n + reel.reelState.symbols.filter((sym, row) => row >= 1 && row <= reel.reelState.symbols.length - 2 && sym.rawSymbol.name === 'S').length,
			0,
		);
	$effect(() => {
		// the board's anticipation is the only dependency (see the cast effect)
		const anticipating = watching();
		untrack(() => react(anticipating));
	});
	function react(anticipating: boolean) {
		if (anticipating && !wasAnticipating && placement && QUIET.has(animationName)) play('peek');
		if (!anticipating && wasAnticipating && (animationName === 'anticipation' || animationName === 'peek')) {
			clearTimeout(letDownTimer);
			letDownTimer = setTimeout(() => {
				if (animationName !== 'anticipation' && animationName !== 'peek') return;
				if (scattersInView() < 3 && Math.random() < 0.7) play(acts.letDown(), { force: true });
				else play('idle', { force: true });
			}, 250) as unknown as number;
		}
		wasAnticipating = anticipating;
	}
</script>

{#if placement}
	{#key cast.key}
	<Container>
	<!-- No paper spotlight behind either figure: it read as a pale slab stuck on
	     the backdrop (user, 2026-10-04). The backdrops are knocked back toward
	     the paper instead (design/print_finish.py) and the ink shadow below
	     separates the figure. -->
	<Container zIndex={-1} filters={castShadow}>
	<SpineProvider key={cast.key} x={placement.x} y={placement.y} scale={placement.scale}>
		<CastFigure
			figure={cast.figure}
			{animationName}
			{hitIn}
			onready={(ready) => (actor = ready)}
			oncomplete={(move) => { if (move === animationName && !LOOPS.has(move)) settle(); }}
		/>
	</SpineProvider>
	</Container>
	</Container>
	{/key}

	<!--
		After the spine, so the hits land in front of him rather than inside him.
		Same origin and scale as the skeleton, so the impacts are placed in
		skeleton units and follow him at whatever size the layout gives him.
	-->
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawImpacts} />
		{#each haPops as pop (pop.i)}
			<Text
				anchor={0.5}
				x={pop.x}
				y={pop.y}
				scale={pop.scale}
				rotation={pop.rotation}
				alpha={pop.alpha}
				text="HA!"
				style={{
					fontFamily: GAME_FONT,
					fontWeight: GAME_FONT_WEIGHT,
					fontSize: 76,
					fill: 0xe5432f,
					stroke: { color: 0x1b2a22, width: 12, join: 'round' },
				}}
			/>
		{/each}
	</Container>

	<!--
		Its own container so the tease is not caught by the impact graphics' clear.
		Same origin and scale as the skeleton, like the impacts.
	-->
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawTease} blendMode="add" />
	</Container>
{/if}
