<script lang="ts" module>
	// Raised by the book handler, not derived here: whether a trigger counted as
	// four scatters is something only the book knows, and a component that had to
	// go and find that out would be reaching across the game to do it.
	export type EmitterEventMascot =
		| { type: 'mascotChestBeat' }
		| { type: 'mascotCollect' }
		// the collection is over (BanditCollect): he stops flying the saucer
		| { type: 'mascotCollectEnd' }
		// Raised by the transition as it begins, so the wind-up happens before the
		// dynamite exists. See THROW_RELEASE_MS there.
		| { type: 'mascotThrow' }
		// The goggle tease. Fired at the top of a round that is GOING to trigger
		// the feature — see playBet in src/game/utils.ts, which owns the coin flip.
		| { type: 'mascotGoggleTease' }
		// A win is about to score (WinWays, 2026-12-05): `at` is the first
		// scoring beat (performance.now() ms), when the winning symbols send
		// their signal rings. In the base game the captain zaps the board so his
		// remote fires on that beat — the rings are his signal arriving.
		| { type: 'mascotZap'; at: number; total: number };
</script>

<script lang="ts">
	import { Container, Graphics, SpineProvider, SpineTrack, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { DropShadowFilter } from 'pixi-filters';

	import { onDestroy, untrack } from 'svelte';

	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import laughTiming from '../game/laughTiming.json';
	import { mascotAccent, mascotMix } from '../game/mascotMotion';
	import { msForAccent, msToBeat } from '../game/musicClock';

	const context = getContext();

	// TWO CASTS, ONE SKELETON (Sushi Monkey): the Chef stands beside the board
	// in the base game, the Lookout in free spins. Both are cut from a single
	// drawing each (design/cut_cast_layers.py, MIRRORED so both face the board)
	// onto the same rig
	// (design/generate_monkey_spine.mjs, CAST=mg|fg), so they share every
	// animation. gameType flips inside the transition's cover — while the shutter
	// is fully down — so the swap is never seen happening.
	//
	// Per cast, in skeleton units (origin on the ground between the boots):
	//   art      floor to the top of the head, and the width across
	//   release  where the sack leaves his hand in 'throwit' (printed by the
	//            generator as `release hand at`)
	//   impact   where each fist lands in the chest beat (`beat R/L fist at`)
	//   tease    the plate that lights for the trigger tell: the Chef's mask,
	//            the Lookout's flying goggles
	// Re-print release/impact whenever the rig or the beat angles change.
	const CASTS = {
		basegame: {
			key: 'gbBandit',
			art: { height: 882, width: 520 },
			// the remote held up as the signal leaves, 0.52 s into 'throwit' (design/cast_v2/acts.mjs)
			release: { x: -255, y: 549 },
			impact: { right: { x: 187, y: 318 }, left: { x: -182, y: 350 } },
			// his 'chestbeat' is a laugh (design/cast_motions.mjs): the beats pop
			// HA! off his head instead of stars off his fists
			beatFx: 'laugh',
			tease: { x: 0, y: 801, halfWidth: 70, halfHeight: 23 },
		},
		freegame: {
			key: 'gbLookout',
			art: { height: 882, width: 520 },
			// the torch's lens, held up and lit
			release: { x: -300, y: 502 },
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
		new DropShadowFilter({ offset: { x: 7, y: 6 }, color: 0x141a33, alpha: 0.72, blur: 0, quality: 1 }),
	];
	// pixi-filters draws at resolution 1 unless told otherwise, which softened him on every high-density screen
	(castShadow[0] as { resolution: number | 'inherit' }).resolution = 'inherit';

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
		const maxWidth = gapWidth * 0.835;
		const maxHeight = (layout.height - barHeight) * 0.94;
		const height = Math.min(maxHeight, (maxWidth * ART.height) / ART.width);

		// A little left of the gap's middle: the frame itself ends well inside gapLeft, while an arm thrown out to
		// the other side runs into the edge of the screen (design/cast_v2/build_acts.mjs, EDGE).
		const x = gapLeft + gapWidth * 0.447;

		return {
			x,
			// Standing on the same line the board frame sits on, so he shares its
			// ground plane instead of floating at his own height. Clamped off the
			// bet bar, which on a short layout the frame's own foot reaches into.
			y: Math.min(board.y + frameHalfHeight, layout.height - barHeight - 6),
			scale: height / ART.height,
			// the strip he may perform in, in skeleton units about his origin:
			// anything he draws (the laugh's HA!s) stays inside it, so no part of
			// a performance ever lands on the board (user rule, 2026-10-04)
			minX: (gapLeft + 16 - x) / (height / ART.height),
			maxX: (layout.width - 10 - x) / (height / ART.height),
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
	const HA_LIFE_MS = 420;
	// Only while the laugh itself is on screen: the face is bared on every HA
	// for exactly that clip (build_cast_mesh.py teeth_hold), so a caption over
	// any other clip (a cheer or the collection's 'control' cutting in) would
	// sit over a closed mouth (user, 2026-10-23; Putt's fix of 10-18)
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
	const GOGGLE_GREEN = 0xe8433a;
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

	// THE PERFORMANCE (2026-11-22, after Stake's "character animations feel
	// clunky … refined easing curves, crossfades and secondary motion"; Volt
	// Monster's state machine on this rig). The skeleton carries a library of
	// moves (design/cast_v2: layered rigs, acted from poses through a spring
	// chain, hips first and hands last); what makes them read as a character
	// rather than a clip player is decided here:
	//  - idle is short; every 4–8 s ONE idle break plays (user, 2026-11-22: more often), drawn
	//    from a bag so the same one never comes twice running, and he stands
	//    again. Nobody has spun for a while: he gets bored (stretch, nods off).
	//  - a win is answered by its size, and not the same way twice in a row. The
	//    idle REPLAY of the last win (utils.ts, replay: true) is not a win and is
	//    ignored, or he would celebrate the same spin every couple of seconds.
	//  - the held reel is a loop (he leans in), entered through a peek; a tease
	//    that comes to nothing gets a sigh or a shake of the head.
	//  - a big win: the jump (or the laugh), the groove for as long as the count
	//    runs, a bow when the plaque closes.
	//  - every change cross-fades, timed by where he is going (mascotMix): snap
	//    into a hit, ease back out into the idle.
	let animationName = $state('idle');
	let loop = $state(true);
	let mix = $state(0.22);
	const LOOPS = new Set(['idle', 'anticipation', 'dance', 'control']);
	const stopImpacts = () => {
		cancelAnimationFrame(impactRaf);
		impactClock = -1;
	};
	// a reaction in this set is not cut short by a lesser one
	const LOCKED = new Set(['cheer', 'chestbeat', 'throwit', 'taDa', 'dance', 'bow']);
	// the small things he does on his own: anything may take over from these
	const QUIET = new Set([
		'idle', 'anticipation', 'ping', 'zap', 'nod', 'glance', 'alert', 'flinch', 'lookout', 'peek', 'weightShift', 'headBob', 'stretch', 'nodOff', 'sigh', 'shakeHead',
		'salute', 'checkRemote', 'tapHelmet', 'heroPose', 'capeSwirl', 'floaty', 'wave', 'scratchHead', 'potSlip', 'skySearch', 'shiver', 'netSwing',
	]);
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
	// Each of them has his own (2026-12-26, the layered rigs of design/cast_v2): the captain shows off with his
	// remote, helmet and cape; the kid watches the sky, and his pot and net have a life of their own.
	const REPERTOIRE = {
		basegame: {
			idleBreak: bag(['glance', 'checkRemote', 'lookout', 'tapHelmet', 'weightShift', 'salute', 'headBob', 'capeSwirl', 'peek', 'heroPose']),
			boredBreak: bag(['stretch', 'nodOff', 'floaty', 'headBob', 'checkRemote']),
			smallWin: bag(['nod', 'salute', 'fistPump', 'nod', 'glance']),
			mediumWin: bag(['hopHop', 'fistPump', 'wiggle', 'heroPose', 'capeSwirl']),
			largeWin: bag(['cheer', 'taDa', 'floaty', 'hopHop', 'cheer', 'wiggle']),
			letDown: bag(['sigh', 'shakeHead', 'checkRemote']),
		},
		freegame: {
			idleBreak: bag(['skySearch', 'glance', 'scratchHead', 'lookout', 'potSlip', 'weightShift', 'wave', 'headBob', 'netSwing', 'peek', 'shiver']),
			boredBreak: bag(['stretch', 'nodOff', 'potSlip', 'headBob', 'skySearch']),
			smallWin: bag(['nod', 'wave', 'fistPump', 'nod', 'glance']),
			mediumWin: bag(['hopHop', 'fistPump', 'netSwing', 'wiggle']),
			largeWin: bag(['cheer', 'taDa', 'hopHop', 'netSwing', 'cheer', 'wiggle']),
			letDown: bag(['sigh', 'shakeHead', 'scratchHead']),
		},
	};
	const feature = () => context.stateGame.gameType === 'freegame';
	const pick = (kind: keyof (typeof REPERTOIRE)['basegame']) => REPERTOIRE[feature() ? 'freegame' : 'basegame'][kind]();
	let lastSpin = Date.now();
	let lastAction = Date.now();
	let lastReact = 0;
	let nextBreak = Date.now() + between(8000, 12000);
	let celebrating = false;
	// the base-game win: the zap is timed to the first scoring beat, and a
	// bigger win's reaction follows it (settle)
	let afterZap: string | null = null;
	let zapTimer = 0;
	/** the button lights this long into 'zap' (design/cast_v2/acts.mjs) */
	const ZAP_PRESS_MS = 570;
	// sooner in the free game, and sooner still as the meter climbs
	const breakGap = () => {
		if (context.stateGame.gameType !== 'freegame') return between(4000, 8000);
		const level = 1 + context.stateGame.banditMeter.level;
		const base = Math.max(2800, 5500 - level * 500);
		return between(base, base * 1.5);
	};
	const watching = () => context.stateGame.board.some((reel) => reel.reelState.anticipating);

	/** wait so that the move's accent falls on the music (at most half a beat; a beat for a groove), then play it */
	let cueTimer = 0;
	let startAt = $state<number | undefined>(undefined);
	const playOnBeat = (name: string, options: { force?: boolean } = {}) => {
		const { at, beats } = mascotAccent(name, msToBeat(feature()).beat / 1000);
		const wait = msForAccent(at * 1000, beats ? 1 : 2, feature());
		if (wait < 24) { play(name, options); return; }
		const from = animationName;
		clearTimeout(cueTimer);
		cueTimer = setTimeout(() => { if (animationName === from) play(name, options); }, wait) as unknown as number;
	};
	onDestroy(() => clearTimeout(cueTimer));

	/** play a move; a lesser move never cuts into a LOCKED one unless forced */
	const play = (name: string, options: { force?: boolean } = {}) => {
		if (LOCKED.has(animationName) && animationName !== name && !options.force) return false;
		// The HA!s belong to the laugh, not to a clock: anything that takes him
		// out of 'chestbeat' takes the captions with it.
		if (name !== 'chestbeat') stopImpacts();
		clearTimeout(cueTimer);
		mix = mascotMix(name);
		// a groove joins the bar where the music is, so its dips stay on the beat
		if (name === 'dance' || name === 'control') {
			const { beat, left } = msToBeat(feature());
			startAt = (beat - left) / 1000;
		} else startAt = undefined;
		animationName = name;
		loop = LOOPS.has(name);
		lastAction = Date.now();
		if (name === 'idle') nextBreak = lastAction + breakGap();
		return true;
	};
	/** where a one-shot goes when it ends */
	const settle = () => {
		// the zap hands over to the win's size reaction, if it earned one
		if (afterZap && animationName === 'zap' && !celebrating) {
			const next = afterZap;
			afterZap = null;
			play('idle', { force: true });
			playOnBeat(next, { force: true });
			return;
		}
		afterZap = null;
		if (celebrating) play('dance', { force: true });
		else play(watching() ? 'anticipation' : 'idle', { force: true });
	};

	const breakTimer = setInterval(() => {
		if (!placement || animationName !== 'idle' || Date.now() < nextBreak) return;
		playOnBeat(pick(Date.now() - lastSpin > 30000 ? 'boredBreak' : 'idleBreak'));
	}, 500);
	onDestroy(() => clearInterval(breakTimer));
	onDestroy(() => clearTimeout(zapTimer));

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
		// track, so restarting the caption clock here would run it ahead of the face.
		if (animationName === 'chestbeat') return;
		play('chestbeat', { force: true });
		say('roar');
		if (placement) startImpacts();
	};

	context.eventEmitter.subscribeOnMount({
		winUpdate: ({ winLevelData }) => {
			// a big win: big / superwin jump, mega and up laugh; then the groove
			// (settle) for as long as the coin loop runs, and a bow when it stops
			if (winLevelData.type !== 'big') return;
			clearTimeout(zapTimer);
			afterZap = null;
			celebrating = true;
			const alias = winLevelData.alias;
			if (alias === 'mega' || alias === 'epic' || alias === 'max') beatChest();
			else play('cheer', { force: true });
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop' || !celebrating) return;
			celebrating = false;
			if (animationName === 'dance') playOnBeat('bow', { force: true });
		},
		mascotChestBeat: () => beatChest(),
		// through the whole collection he is FLYING the saucer (2026-10-23):
		// the captain's remote up and lit, the kid's torch on it
		mascotCollect: () => {
			if (animationName !== 'control') play('control', { force: true });
		},
		mascotCollectEnd: () => {
			if (animationName === 'control') play('nod', { force: true });
		},

		// the tell is acted, not lit (2026-11-06): he pricks up, a sensor blip
		mascotGoggleTease: () => {
			if (!placement || animationName !== 'idle') return;
			play('alert');
			context.eventEmitter.broadcast({ type: 'soundTeaseBlip' });
		},

		mascotThrow: () => {
			play('throwit', { force: true });
			// on the release, not on the wind-up
			clearTimeout(voiceTimer);
			voiceTimer = setTimeout(() => say('effort'), 520) as unknown as number;
		},

		// THE CAPTAIN SENDS THE SIGNAL (2026-12-05, Stake: "The character could
		// be more interactive"). He aims the remote at the board and presses on
		// the first scoring beat; the winning symbols' rings and the neon trace
		// (WinLight) are his signal landing. Most small wins get the zap alone;
		// a bigger one carries on into its size reaction after it.
		// In the free game the kid's pot aerial pings on every paying spin ('ping': the score's own effect), and
		// only a win worth noticing, at most every 4 s, gets a bigger move. Both are timed to the first scoring
		// beat; the idle replay of an old win never comes through here. Amounts are hundredths of the bet.
		mascotZap: ({ at, total }) => {
			if (celebrating || !QUIET.has(animationName) || animationName === 'anticipation') return;
			const cue = (name: string, accentMs: number) => {
				clearTimeout(zapTimer);
				zapTimer = setTimeout(() => {
					if (celebrating || !QUIET.has(animationName)) { afterZap = null; return; }
					play(name);
				}, Math.max(0, at - accentMs - performance.now())) as unknown as number;
			};
			const accentOf = (name: string) => mascotAccent(name, msToBeat(feature()).beat / 1000).at * 1000;
			afterZap = null;
			const small = total < 150;
			if (feature()) {
				const now = Date.now();
				let name = 'ping';
				if (total >= 100 && now - lastReact >= 4000) {
					lastReact = now;
					name = total >= 500 ? pick('largeWin') : small ? pick('smallWin') : pick('mediumWin');
				}
				cue(name, accentOf(name));
				return;
			}
			lastReact = Date.now();
			if (small && Math.random() < 0.3) {
				const name = pick('smallWin');
				cue(name, accentOf(name));
				return;
			}
			cue('zap', ZAP_PRESS_MS);
			afterZap = total >= 500 ? pick('largeWin') : small ? null : pick('mediumWin');
		},

		// A rung up the meter: he takes notice and leans in.
		banditLevelUp: () => {
			if (QUIET.has(animationName)) play('alert');
		},

		// Now and then he leans in as the reels start. Not every spin: a tic
		// repeated every two seconds is worse than none.
		soundPressBet: () => {
			lastSpin = Date.now();
			clearTimeout(zapTimer);
			afterZap = null;
			if (animationName === 'idle' && Date.now() - lastAction > 3500 && Math.random() < 0.4) play('peek');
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
				if (scattersInView() < 3 && Math.random() < 0.7) play(pick('letDown'), { force: true });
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
	<SpineProvider
		key={cast.key}
		x={placement.x}
		y={placement.y}
		scale={placement.scale}
	>
		<SpineTrack
			trackIndex={0}
			{animationName}
			{loop}
			{...{
				/*
				 * Cross-fade instead of cut. Every change of animation used to be a
				 * hard swap: idle stops mid-breath, cheer starts from its own first
				 * frame, and the pose jumps between the two on one frame.
				 *
				 * Short on purpose. This is a reaction set — a nod that fades in over
				 * a third of a second has missed the thing it was reacting to — so it
				 * is just long enough to cover the pop.
				 */
				mixDuration: mix,
				trackTime: startAt,
			}}
			listener={{
				complete: (entry) => {
					const finished = entry.animation?.name;
					// loops complete on every pass; only a one-shot that is still
					// the current move has anywhere to go from here
					if (finished && finished === animationName && !LOOPS.has(finished)) settle();
				},
			}}
		/>
		<!-- TRACK 1, ALWAYS: his breath and the tail's own mind (`flutter`,
		     design/cast_v2/acts.mjs), on bones no act keys. The cape, the aerials,
		     the net and the tail's root hang on the runtime's physics. -->
		<SpineTrack trackIndex={1} animationName="flutter" loop />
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
					fill: 0xe8433a,
					stroke: { color: 0x141a33, width: 12, join: 'round' },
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
