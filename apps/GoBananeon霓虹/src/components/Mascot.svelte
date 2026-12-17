<script lang="ts" module>
	// Raised by the book handler, not derived here: whether a trigger counted as
	// four scatters is something only the book knows, and a component that had to
	// go and find that out would be reaching across the game to do it.
	export type EmitterEventMascot =
		| { type: 'mascotDjPreview' }
		| { type: 'mascotPunchPreview' }
		| { type: 'mascotIdlePreview'; animation: 'club_idle' | 'idle_original' | 'iron_idle_weave' | 'iron_idle_bounce' }
		| { type: 'mascotChestBeat' }
		// Raised by the transition as it begins, so the wind-up happens before the
		// dynamite exists. See THROW_RELEASE_MS there.
		| { type: 'mascotThrow' }
		// The goggle tease. Fired at the top of a round that is GOING to trigger
		// the feature — see playBet in src/game/utils.ts, which owns the coin flip.
		| { type: 'mascotGoggleTease' };
</script>

<script lang="ts">
	import { BaseSprite, Container, Graphics, Sprite, SpineProvider, SpineTrack } from 'pixi-svelte';
	import { castAura, castSmoke } from '../game/castFx';
	import { blastLook, type BlastLook } from '../game/blastTimeline';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { onDestroy, onMount } from 'svelte';
	import { stateBet, stateModal } from 'state-shared';

	import { getContext } from '../game/context';
	import MascotBeatLock from './MascotBeatLock.svelte';
	import { HOLD_AND_SPIN_MODE_KEY } from '../game/constants';
	import { MascotIdleDirector, type MascotIdleGesture } from '../game/mascotDirector';

	const context = getContext();

	// Skeleton units are the source PSD's pixels, and its origin sits on the
	// ground between the boots (design/generate_monkey_spine.mjs). So the figure
	// is 846 units from the floor to the top of the beret, 518 across, and
	// positioning it means putting its FEET somewhere rather than working out
	// where the centre of a bounding box ought to go.
	const ART = { height: 884, width: 560 };

	// Where the dynamite leaves his hand, in skeleton units, printed by
	// design/generate_monkey_spine.mjs when it builds the 'throwit' animation:
	// the left hand at full extension, at RELEASE_AT = 0.38s.
	const RELEASE = { x: -349, y: 495 };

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
		// A tall phone has a clear stage above the reels. Keep the DJ visible
		// there at a useful size, with his feet just above the housing.
		if (context.stateLayoutDerived.layoutType() === 'portrait') {
			const top = board.y - frameHalfHeight;
			const height = Math.min(340, top - 70);
			if (height >= 220) return { x: layout.width * 0.76, y: top - 12, scale: height / ART.height };
		}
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
	// The timings mirror design/generate_monkey_spine.mjs (BEAT_START 0.48,
	// BEAT_GAP 0.30). They are duplicated, which is a cost, and the alternative -
	// firing an event per strike out of an animation that has no event track -
	// would mean adding one to the skeleton for six numbers that have not moved.
	const BEAT_START_MS = 480;
	const BEAT_GAP_MS = 300;
	const BEATS = 6;
	const IMPACT_LIFE_MS = 280;
	// Where each fist lands, in skeleton units. Right takes beats 0/2/4, left
	// takes 1/3/5, matching which arm owns which strike in the skeleton.
	//
	// MEASURED, not guessed. design/generate_monkey_spine.mjs walks the bone chain
	// and prints the wrist's world position at the top of each strike:
	//
	//     beat     R fist at (45, 526)
	//              L fist at (-28, 466)
	//
	// The previous single point (50, 500) mirrored for both sides was a guess at a
	// pose from an earlier rig, and the two arms do not reach the same place — the
	// left is one rigid piece on a long lever, the right is a two-piece arm. Stars
	// were landing above and inboard of both fists, which is why the hits read as
	// decoration floating on his chest rather than as something he did.
	//
	// Re-print these whenever the beat's angles change.
	const IMPACT_AT = {
		right: { x: 45, y: 526 },
		left: { x: -28, y: 466 },
	};
	// At 96 the star was two-thirds of his body width and stopped being a hit on
	// his chest — it became an explosion he happened to be standing behind.
	const IMPACT_R = 76;

	// Ink and fill of a printed panel: flat colour, hard black line, no gradient.
	// neon: night-violet ink, white-hot flash, hot pink burst
	const INK = 0x140a30;
	const FLASH = 0xf4eaff;
	const GOLD = 0xff4fd8;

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

	const drawImpacts = (g: PixiGraphics) => {
		g.clear();
		if (impactClock < 0) return;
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
	const GOGGLE = { x: 38, y: 750, halfWidth: 84, halfHeight: 34 };
	const GOGGLE_GREEN = 0xff42de;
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

	// idle loops; cheer, chestbeat and nod are one-shots that return to it.
	// Transitions run off the track's own complete callback rather than timers, so
	// a one-shot cannot be cut short or leave him stuck in a pose because a frame
	// was dropped.
	let idleName = $state('club_idle');
	let animationName = $state('club_idle');
	let previousAnimation = $state('');
	let lastReaction = '', smallNod = false;
	let loop = $state(true);
	const clubRate = $derived((context.stateGame.gameType === 'basegame' && stateBet.activeBetModeKey !== HOLD_AND_SPIN_MODE_KEY ? 105 : 128) / 125);
	const idleRate = $derived(animationName === 'club_idle' || (animationName === 'idle' && idleName === 'club_idle') ? clubRate : 1);
	const ONE_SHOTS = ['cheer', 'chestbeat', 'nod', 'throwit', 'flinch', 'alert', 'glance', 'iron_punch', 'dj_scratch', 'look_around', 'weight_shift', 'disappoint', 'groove', 'cast', 'jump_fist', 'proud_nod', 'stretch', 'disco_point', 'headbang', 'dj_drop', 'shoulder_bounce'];
	// The small reactions (flinch, alert, glance, nod) may interrupt each other
	// and idle; they never cut into the big three, which each mean something.
	const INTERRUPTIBLE = ['idle', 'club_idle', 'idle_original', 'iron_idle_weave', 'iron_idle_bounce', 'nod', 'glance', 'alert', 'flinch', 'look_around', 'weight_shift', 'anticipate', 'disappoint', 'stretch', 'shoulder_bounce', 'proud_nod'];
	const IDLE_NAME = () => idleName;
	const react = (name: string) => {
		if (!INTERRUPTIBLE.includes(animationName)) return;
		play(name, false);
	};

	let directedGesture: MascotIdleGesture | null = null;
	let stageVisible = true;
	const play = (name: string, loops: boolean, directed = false) => {
		directedGesture = directed ? name as MascotIdleGesture : null;
		if (name !== 'throwit') clearTimeout(voiceTimer);
		if (animationName === 'dj_scratch' && name !== 'dj_scratch') {
			context.eventEmitter.broadcast({ type: 'soundDjScratchStop' });
		}
		if (name === 'dj_scratch' && animationName !== 'dj_scratch') {
			context.eventEmitter.broadcast({ type: 'soundDjScratch' });
		}
		previousAnimation = animationName;
		animationName = name;
		loop = loops;
	};
	onDestroy(() => context.eventEmitter.broadcast({ type: 'soundDjScratchStop' }));

	// The continuous beat has occasional small acts and one sparse DJ phrase.
	// Busy reels, presentations, menus and hidden tabs never bank gestures.
	onMount(() => {
		const director = new MascotIdleDirector({ random: Math.random });
		const manualReview = import.meta.env.DEV && new URL(window.location.href).searchParams.get('artReview') === '1';
		const timer = setInterval(() => {
			const gesture = director.tick(performance.now(), {
				enabled: !manualReview,
				visible: !document.hidden,
				onStage: placement !== null && stageVisible,
				idle: animationName === idleName,
				boardSettled: context.stateGame.board.every((reel) => reel.reelState.motion === 'stopped'),
				winActive: context.stateGame.winLitCells !== null,
				modalOpen: stateModal.modal !== null,
				activeGesture: directedGesture,
			});
			if (gesture) play(gesture, false, true);
		}, 200);
		const onVisibility = () => {
			director.reset();
			if (document.hidden && (animationName === 'dj_scratch' || directedGesture)) play(idleName, true);
		};
		document.addEventListener('visibilitychange', onVisibility);
		return () => {
			clearInterval(timer);
			director.stop();
			document.removeEventListener('visibilitychange', onVisibility);
		};
	});

	// He makes a noise for two things, and stays quiet for everything else.
	//
	// The nod is silent because it fires on most paying base spins, and a
	// character who vocalises that often is not alive, he is a notification
	// sound. The big-win cheer is silent for the opposite reason: that moment
	// already has a blast, a coin shimmer and a plaque counting up, and one more
	// voice in it was noise on top of a pile of noise rather than a reaction to
	// anything. He still jumps — the animation is the reaction.
	//
	// What is left are the two moments that are otherwise quiet enough to hear
	// him: squaring up for a four-scatter trigger, and the effort of the throw.
	// ── the cast aura (castFx.ts), in the blast's palette
	let castAt = -1, castRaf = 0;
	let castT = $state(-1), castLook = $state<BlastLook | null>(null);
	const startCast = (look: BlastLook) => {
		if (!placement) return;
		castLook = look; castAt = performance.now(); cancelAnimationFrame(castRaf);
		const loop = (now: number) => { const t = now - castAt; castT = t < 420 ? t : -1; if (t < 420) castRaf = requestAnimationFrame(loop); };
		castRaf = requestAnimationFrame(loop);
	};
	onDestroy(() => cancelAnimationFrame(castRaf));
	const aura = $derived(castT >= 0 ? castAura(castT, { x: RELEASE.x, y: RELEASE.y }) : []);
	const say = (name: 'roar' | 'effort') => {
		context.eventEmitter.broadcast({ type: 'soundMascotVoice', name });
	};

	// The chest beat, with its roar and its six impacts. A function rather than
	// inline in the handler because two things raise it: the free-game trigger,
	// and the top three big-win tiers.
	const beatChest = () => {
		play('chestbeat', false);
		// one clip covering all six strikes, so the grunts cannot drift out of
		// sync with them
		say('roar');
		// no point running a clock for something with nowhere to be drawn
		if (placement) startImpacts();
	};


	// ── character acting (2026-11-15, tools/monkey_moves.py): the tease, the let-down, graded wins, crossfades
	// The mix depends on what he is leaving and what he is going into: reactions cut in fast (a nod that fades in
	// late has missed its moment), idle breaks and the let-down melt in and out slowly, the tease eases in.
	const mixFor = (from: string, to: string) => {
		if (to === 'flinch') return 0.07;
		if (to === 'throwit') return 0.09;
		if (to === 'cast') return 0.1;
		if (to === 'nod' || to === 'alert') return 0.12;
		if (to === 'anticipate') return 0.22;
		if (to === 'disappoint' || from === 'disappoint') return 0.3;
		if (['look_around', 'weight_shift', 'stretch', 'shoulder_bounce'].includes(to) || ['look_around', 'weight_shift', 'stretch', 'shoulder_bounce'].includes(from)) return 0.32;
		if (['groove', 'disco_point', 'headbang', 'jump_fist', 'dj_drop'].includes(to)) return 0.14;
		if (from === 'anticipate') return 0.18;
		return 0.16;
	};
	const mixDurationNow = $derived(mixFor(previousAnimation, animationName));
	// Leaning in while a reel teases, a slump if it comes to nothing. "Nothing" = the tease ended and no feature
	// trigger (the throw / chest beat) followed within ~0.8 s.
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating));
	let triggered = false, letDownTimer = 0;
	$effect(() => {
		if (teasing) {
			triggered = false; clearTimeout(letDownTimer);
			if (INTERRUPTIBLE.includes(animationName) && placement) play('anticipate', true);
		} else if (animationName === 'anticipate') {
			play(IDLE_NAME(), true);
			clearTimeout(letDownTimer);
			letDownTimer = setTimeout(() => {
				if (!triggered && context.stateGame.gameType === 'basegame' && INTERRUPTIBLE.includes(animationName)) play('disappoint', false);
			}, 800) as unknown as number;
		}
	});
	onDestroy(() => clearTimeout(letDownTimer));
	// a medium base-game win (5x the bet or more, short of a big win) gets more than the nod
	const winMultiple = (wins: { win?: number }[]) => wins.reduce((sum, w) => sum + (w.win ?? 0), 0) / Math.max(1e-9, stateBet.betAmount);

	context.eventEmitter.subscribeOnMount({
		boardHide: () => { stageVisible = false; if (directedGesture) play(idleName, true); },
		boardShow: () => { stageVisible = true; },
		mascotDjPreview: () => {
			if (import.meta.env.DEV && INTERRUPTIBLE.includes(animationName)) play('dj_scratch', false);
		},
		mascotPunchPreview: () => {
			if (import.meta.env.DEV && INTERRUPTIBLE.includes(animationName)) play('iron_punch', false);
		},
		mascotIdlePreview: ({ animation }) => {
			if (!import.meta.env.DEV) return;
			idleName = animation;
			if (INTERRUPTIBLE.includes(animationName)) play(idleName, true);
		},
		winUpdate: ({ winLevelData }) => {
			// Only for a win the game is itself making a fuss about. Reacting to
			// every paying spin would have him bouncing through most of an 18-spin
			// feature, and a mascot who celebrates everything is celebrating
			// nothing.
			if (winLevelData.type !== 'big') return;
			// HE ESCALATES WITH THE TIER. Every big win used to get the same cheer,
			// so a 20x big win and the 10,000x cap drew the identical reaction from
			// him — alongside identical audio, which soundWinTier now also fixes.
			//
			//   big, superwin      cheer — the jump, arms up
			//   mega, epic, max    the chest beat, with its roar and impacts
			//
			// The chest beat is the biggest thing he does, and it already means the
			// feature trigger. Sharing it with the top tiers is deliberate rather
			// than an accident of reuse: both say "this is the big one", and a
			// separate animation for it is not something this rig has the arm range
			// to make read differently (see 'brace', and why it was dropped).
			//
			// Each ends standing, and that is the whole of it. There used to be a
			// looping 'celebrate' held while the plaque was up; the plaque waits for
			// the player, so that ran unbounded and read as something jammed.
			const alias = winLevelData.alias;
			if (alias === 'mega' || alias === 'epic' || alias === 'max') beatChest();
			else play('cheer', false);
		},
		// The gorilla, for the biggest way into the feature. Deliberately not the
		// same gesture as the win: using one celebration for "you are going in" and
		// "you won" makes both of them mean less.
		mascotChestBeat: () => { triggered = true; beatChest(); },

		// Interrupts whatever he was doing, unlike the others. A transition is the
		// scene being torn down; finishing a shrug first would put the wind-up
		// after the dynamite should already be in the air.
		// The glow is pinned to the goggles' REST position, so it is only correct
		// while the head is where the idle put it. That is the only state it fires
		// in anyway — the tease runs during the spin — but a big win landing on the
		// spin before would start a cheer, and the visor would be left glowing in
		// mid-air where his head used to be.
		mascotGoggleTease: () => {
			if (!placement) return;
			if (animationName !== idleName) return;
			startTease();
		},

		mascotThrow: () => {
			triggered = true;
			play('throwit', false);
			// on the release, not on the wind-up
			clearTimeout(voiceTimer);
			voiceTimer = setTimeout(() => say('effort'), 580) as unknown as number;
		},

		// An ordinary base-game win. This is the common case by a wide margin, so
		// it is the smallest thing he does — see the 'nod' animation, which is
		// deliberately almost nothing.
		//
		// Only from idle. A win line resolving during a big-win presentation would
		// otherwise cut the celebration short with a shrug, and the free game is
		// excluded entirely: at up to 18 spins, most of them paying, a reaction per
		// win would be near-continuous and would stop meaning anything.
		winLinesShow: ({ wins, live }) => {
			// Only the round's OWN win. Between spins the board keeps replaying the last win (utils.ts
			// runWinLineReplay), which rebroadcasts this every few seconds: reacting to those had him nodding /
			// chuckling over and over, a repeating shake (user report 2026-11-15).
			if (!live) return;
			if (context.stateGame.gameType !== 'basegame') return;
			if (animationName !== idleName) return;
			// bigger wins: a dance move, never the same one twice running; small wins alternate two nods
			if (winMultiple(wins) >= 5) {
				const pool = ['groove', 'disco_point', 'headbang', 'jump_fist', 'dj_drop'].filter((n) => n !== lastReaction);
				lastReaction = pool[Math.floor(Math.random() * pool.length)];
				play(lastReaction, false);
			} else {
				smallNod = !smallNod;
				play(smallNod ? 'nod' : 'proud_nod', false);
			}
		},

		// Every detonation. The animation's own 380ms lead-in is ReelBlast's
		// CHARGE beat, so the startled hop lands on the bang. Not during the chest beat,
		// the cheer or the throw.
		// He CASTS the blast instead of flinching at it (game/castFx.ts): the blast's own energy gathers round him and
		// streams off his hand into the bomb (ReelBlast draws the stream across the board).
		reelBlast: ({ level, full }) => {
			startCast(blastLook(level, full));
			if (INTERRUPTIBLE.includes(animationName)) play('cast', false);
		},

		// The fuses catching reel by reel: he takes notice and leans in.
		fullBoardTease: () => react('alert'),
	});
</script>

{#if placement}
	<!-- the cast aura: orbiters behind him, then (after the rig) in front of him -->
	{#if castLook}
		{#each aura.filter((a) => a.z <= 0) as a, i (i)}
			<BaseSprite texture={castSmoke()} anchor={0.5} x={placement.x + a.x * placement.scale} y={placement.y - a.y * placement.scale} width={a.size * placement.scale} height={a.size * placement.scale} rotation={a.rot} tint={castLook.sheath} alpha={a.alpha * 0.6} zIndex={-1.01} />
			<Sprite key="fxGlow" anchor={0.5} x={placement.x + a.x * placement.scale} y={placement.y - a.y * placement.scale} width={a.size * 0.8 * placement.scale} height={a.size * 0.8 * placement.scale} tint={castLook.outer} alpha={a.alpha * 0.45} blendMode="add" zIndex={-1.01} />
		{/each}
	{/if}
	<SpineProvider
		key="gbMonkey"
		x={placement.x}
		y={placement.y}
		scale={placement.scale}
		zIndex={-1}
	>
		<SpineTrack
			trackIndex={0}
			{animationName}
			{loop}
			timeScale={idleRate}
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
				mixDuration: animationName === 'dj_scratch' || (animationName === idleName && previousAnimation !== 'anticipate') ? 0.2 : mixDurationNow,
			}}
			listener={{
				complete: (entry) => {
					const finished = entry.animation?.name;
					// idle loops, so complete fires on every pass — only the
					// one-shots have anywhere to go from here.
					// A fading-out action can complete after a throw has interrupted it.
					// Only the active action may hand control back to idle.
					if (finished === animationName && finished && ONE_SHOTS.includes(finished)) play(idleName, true);
				},
			}}
		/>
		<!-- Accessories share the room's beat; action strokes keep their own timing. -->
		<SpineTrack trackIndex={1} animationName="club_flutter" loop timeScale={animationName === 'dj_scratch' ? 1 : clubRate} />
		<!-- seats the groove on the BGM's beat and holds it there (game/beatClock) -->
		<MascotBeatLock scene={clubRate === 105 / 125 ? 'base' : 'freespin'} />
	</SpineProvider>
	{#if castLook}
		{#each aura.filter((a) => a.z > 0) as a, i (i)}
			<BaseSprite texture={castSmoke()} anchor={0.5} x={placement.x + a.x * placement.scale} y={placement.y - a.y * placement.scale} width={a.size * placement.scale} height={a.size * placement.scale} rotation={a.rot} tint={castLook.sheath} alpha={a.alpha * 0.6} zIndex={-0.99} />
			<Sprite key="fxGlow" anchor={0.5} x={placement.x + a.x * placement.scale} y={placement.y - a.y * placement.scale} width={a.size * 0.8 * placement.scale} height={a.size * 0.8 * placement.scale} tint={castLook.outer} alpha={a.alpha * 0.45} blendMode="add" zIndex={-0.99} />
		{/each}
	{/if}

	<!--
		After the spine, so the hits land in front of him rather than inside him.
		Same origin and scale as the skeleton, so the impacts are placed in
		skeleton units and follow him at whatever size the layout gives him.
	-->
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawImpacts} />
	</Container>

	<!--
		Its own container so the tease is not caught by the impact graphics' clear.
		Same origin and scale as the skeleton, like the impacts.
	-->
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawTease} blendMode="add" />
	</Container>
{/if}
