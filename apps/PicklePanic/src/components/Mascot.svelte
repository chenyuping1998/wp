<script lang="ts" module>
	// Raised by the book handler, not derived here: whether a trigger counted as
	// four scatters is something only the book knows, and a component that had to
	// go and find that out would be reaching across the game to do it.
	export type EmitterEventMascot =
		| { type: 'mascotChestBeat' }
		| { type: 'mascotSpinStart' }
		| { type: 'mascotCollectStart' }
		| { type: 'mascotCollectHit'; tier: number }
		| {type:'mascotFsTrigger'}
		| {type:'mascotUpgradeSlam'}
		| {type:'scatterDing'}
		// Raised by the transition as it begins, so the wind-up happens before the
		// dynamite exists. See THROW_RELEASE_MS there.
		| { type: 'mascotThrow' }
		// The goggle tease. Fired at the top of a round that is GOING to trigger
		// the feature — see playBet in src/game/utils.ts, which owns the coin flip.
		| { type: 'mascotGoggleTease' };
</script>

<script lang="ts">
	import { Container, Graphics, SpineProvider, SpineTrack, Text, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { DropShadowFilter } from 'pixi-filters';

	import { onDestroy, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicInOut, cubicOut } from 'svelte/easing';

	import { getContext } from '../game/context';
	import { CAST_ART, CAST_THROW_REACH } from '../game/castRig';
	import { drawnTrack, drawnReach, exitPath, frameIndexAt, type CastKind, type DrawnFrame, type DrawnTrack } from '../game/castDrawn';
	import CastDrawing, { type DrawnPose } from './CastDrawing.svelte';
	import type { CastWarps } from '../game/castWarp';
	import SpineHandle from './SpineHandle.svelte';
	import { FRAME_SCALE } from '../game/stageLayout';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import laughTiming from '../game/laughTiming.json';

	const context = getContext();

	// TWO CASTS, ONE SKELETON (Pickle Panic): the Cook stands beside the board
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
	//   tease    the plate that lights for the trigger tell: the Cook's mask,
	//            the Lookout's flying goggles
	// Re-print release/impact whenever the rig or the beat angles change.
	const CASTS = {
		basegame: {
			key: 'gbBandit',
			art: CAST_ART.basegame,
			release: { x: -297, y: 492 },
			impact: { right: { x: 44, y: 322 }, left: { x: -81, y: 306 } },
			// his 'chestbeat' is a laugh (design/cast_motions.mjs): the beats pop
			// HA! off his head instead of stars off his fists
			beatFx: 'stars',
			tease: { x: 0, y: 801, halfWidth: 70, halfHeight: 23 },
			// How far each motion carries him TOWARD THE BOARD, in skeleton units:
			// the most negative x of skeleton.getBounds() over the whole clip,
			// held jar included. Measured in the browser 2026-10-13 by stepping
			// each animation at 60fps. Re-measure whenever a motion changes.
			reach: { bigwin_cheer:271,bigwin_hold:254,fs_trigger:255,upgrade_slam:263,throwit: CAST_THROW_REACH.basegame, cheer: 303, chestbeat: 258, flinch: 235, alert: 226, glance: 210, nod: 210, idle: 210 },
		},
		freegame: {
			key: 'gbLookout',
			art: CAST_ART.freegame,
			release: { x: -305, y: 495 },
			impact: { right: { x: -11, y: 329 }, left: { x: -53, y: 313 } },
			// Apprentice laughs on the same six voice beats, with her own body motion.
			beatFx: 'stars',
			tease: { x: -6, y: 794, halfWidth: 65, halfHeight: 22 },
			reach: { bigwin_cheer:243,bigwin_hold:173,fs_trigger:225,upgrade_slam:235,throwit: CAST_THROW_REACH.freegame, cheer: 282, chestbeat: 224, flinch: 203, alert: 192, glance: 176, nod: 175, idle: 173 },
		},
	} as const;

	// Printed off the backdrop rather than outlined: the figure's own silhouette
	// in ink, set a few pixels low and right like the misregistered plate under
	// every card. The Cook's red sweater and green trousers are the backdrop's
	// own two inks, and without this he melted into the sun and the warehouse
	// (2026-10-04). Hard (no blur) — a soft shadow is a different medium.
	const castShadow = [
		new DropShadowFilter({ offset: { x: 4, y: 3 }, color: 0x171c1a, alpha: 0.48, blur: 0, quality: 1 }),
	];

	const cast = $derived(context.stateGame.gameType === 'freegame' ? CASTS.freegame : CASTS.basegame);
	const ART = $derived(cast.art);
	const RELEASE = $derived(cast.release);
	const REACH = $derived(cast.reach);

	// Portrait is intentionally waist-up above the housing. Blurred reels have
	// transparent pixels, so drawing the housing later does not occlude the legs.
	// Clip at the housing's top edge, while desktop keeps the complete figure.
	const portraitClipBottom = $derived.by(() => {
		if (context.stateLayoutDerived.layoutType() !== 'portrait') return null;
		const board = context.stateGameDerived.boardLayout();
		const frameHeight = board.height * board.scale * FRAME_SCALE;
		// frame.webp has transparent top padding: the opaque housing band at
		// y=110/1280 covers this cut, including the small frame-impact recoil.
		return board.y - frameHeight / 2 + frameHeight * (110 / 1280);
	});

	// WHERE HE STANDS comes from game/stageLayout.ts (castSpot), which places the
	// board and both casts together under the bet bar (bar v3, 2026-11-10): the
	// rules are the ones this component used to apply itself — sized to the room
	// right of the housing so his widest motion (the throw) fits there when he
	// steps back, feet on the housing's ground line, waist-up behind the top beam
	// in portrait, absent where there is no room (tablets) — plus his feet stay
	// clear of the bar's controls under them, and the board only grows as far as
	// he can still stand beside it at K_MIN of his old size.
	//   x, y      his origin (ground between the boots), layout units
	//   scale     skeleton → layout
	//   inner     the housing's edge plus a margin: nothing he does crosses it
	//   minX/maxX the strip he may perform in, skeleton units about his origin:
	//             anything he draws (the laugh's HA!s) stays inside it, so no
	//             part of a performance lands on the board (user rule, 2026-10-04)
	const placement = $derived(context.stateGameDerived.stage().cast[context.stateGame.gameType === 'freegame' ? 'freegame' : 'basegame']);

	// How far he steps back for a motion, in layout units (see placement). A clip shown as drawings (castDrawn.ts)
	// reaches as far as the drawings do, when that is further than the rig's own clip.
	const reachOf = (name: string) => {
		const rig = REACH[name as keyof typeof REACH] ?? REACH.idle;
		const drawn = active?.clip === name ? drawnReach(active.cast, name) : null;
		return drawn === null ? rig : Math.max(rig, drawn);
	};
	const shiftFor = (name: string) =>
		placement ? Math.max(0, placement.inner + reachOf(name) * placement.scale - placement.x) : 0;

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
					// he has stepped back by the time the jar leaves his hand
					x: placement.x + shiftFor('throwit') + RELEASE.x * placement.scale,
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

	let singleAge=$state(-1),singleKind=$state<'fs'|'upgrade'>('fs');
	// 2026-12-21: the clip is drawn (castDrawn.ts) - the Cook's trigger is a laugh (HA!s, no counter slam) and the
	// Pepper's level-up throws a fist up (the flash on the raised fist, no counter); measured on the drawings
	let singleDrawn=$state(false);
	// the drawn move cut off (a big win, the chest beat): nothing it had still to show (a HA!, the fist's flash) shows
	let singleCut=$state(Infinity);
	let singleRaf=0;
	// called right after play(): the move may still be waiting for a cut-off drawn move to walk down (startsIn)
	const startSingleImpact=(kind:'fs'|'upgrade')=>{singleKind=kind;singleDrawn=!!drawnTrack(castKind(),kind==='fs'?'fs_trigger':'upgrade_slam',celebrating);singleCut=Infinity;singleSpan=1400;if(kind==='fs'&&singleDrawn)triggerHaAt=laughHaAt(drawnTrack(castKind(),'fs_trigger',celebrating)!);cancelAnimationFrame(singleRaf);const start=performance.now()+startsIn()*1000;const step=(now:number)=>{singleAge=now-start;if(singleAge<singleSpan)singleRaf=requestAnimationFrame(step);else singleAge=-1;};singleRaf=requestAnimationFrame(step);};
	onDestroy(()=>cancelAnimationFrame(singleRaf));
	// the Pepper's raised fist in her level-up drawing f4 (on show from 0.40 s = SETTLE + 0.28, the meter's cut), rig units
	// (re-measured 12-21 on the hands-and-face redraw frames_hf/pepper-levelup/f4.png: centre of the fist's top 75 px)
	const DRAWN_FIST={x:-62,y:866};
	const singlePoint=$derived(singleDrawn&&singleKind==='upgrade'?DRAWN_FIST:context.stateGame.gameType==='freegame'?(singleKind==='upgrade'?{x:-105.14,y:299.54}:{x:-123.34,y:302.40}):(singleKind==='upgrade'?{x:-125.42,y:285.95}:{x:-143.90,y:290.06}));
	const singleHitAt=$derived(singleKind==='upgrade'?400:470);
	// the Cook's drawn trigger laugh: a HA! on each head-back laughing drawing (f4, f6), ms on singleAge's clock (SETTLE +
	// the drawing's start: 540 / 920 on the plain track); 12-22: read off the track, which the chest beat stretches
	// over the bell hold (stretchLaugh), and singleAge's clock runs as long as the last HA! (singleSpan)
	let triggerHaAt=$state.raw<number[]>([540,920]);
	let singleSpan=1400;
	const laughHaAt=(t:{frames:DrawnFrame[];holds:number[]})=>{const at:number[]=[];let s=0;t.frames.forEach((f,i)=>{if(f.name==='f4'||f.name==='f6')at.push(Math.round((SETTLE+s)*1000));s+=t.holds[i];});return at;};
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

	// The Cook's laugh: one HA! per beat, alternating either side of his head
	// and climbing, printed red on an ink rim like every other caption.
	const HA_LIFE_MS = 420;
	const haPop = (i: number, t: number) => {
		const side = i % 2 === 0 ? 1 : -1;
		const scale = (t < 0.15 ? 0.6 + 0.6 * (t / 0.15) : 1.2 - 0.2 * Math.min(1, (t - 0.15) / 0.3)) * (1 + 0.04 * Math.min(i, 5));
		// Bungee "HA!" at 92px is ~250 wide; keep the whole word, at its
		// largest, inside the strip beside the board — never over it
		const halfW = 125 * 1.4 * (1 + 0.06 * i);
		const lo = (placement?.minX ?? -Infinity) + halfW;
		const hi = (placement?.maxX ?? Infinity) - halfW;
		const want = side * (150 + 14 * i) - 20;
		const look = { i, scale, rotation: side * (0.18 + 0.03 * Math.min(i, 5)), alpha: t < 0.6 ? 1 : 1 - (t - 0.6) / 0.4 };
		// Keep the caption above the head; extra beats must stay on screen.
		const above = -(ART.height * 1.04 + 8 * Math.min(i, 5)) - 45 * t;
		// the word's half height at this size (76 px Bungee caps + the 12 px rim, rotated)
		const halfH = 52 * scale;
		const top = placement?.top ?? -Infinity;
		if (above - halfH >= top) return { ...look, x: lo > hi ? (lo + hi) / 2 : Math.min(hi, Math.max(lo, want)), y: above };
		// 12-22: no room over his head - the logo sits right on his hat (portrait, and a landscape column under the
		// logo). Beside his head instead, on the side with more room, rising the same 45 up to just under the logo.
		const head = ART.width * 0.42;
		const toLeft = -head - (placement?.minX ?? -Infinity) >= (placement?.maxX ?? Infinity) - head;
		const off = head + halfW + 34 * (i % 2);
		return { ...look, x: toLeft ? Math.max(lo, -off) : Math.min(hi, off), y: top + halfH + 45 * (1 - t) };
	};
	const haPops = $derived.by(() => {
		const pops = [];
		if (impactClock >= 0 && (cast.beatFx as string) === 'laugh')
			for (let i = 0; i < BEATS; i++) {
				const t = (impactClock - (BEAT_START_MS + i * BEAT_GAP_MS)) / HA_LIFE_MS;
				if (t >= 0 && t <= 1) pops.push(haPop(i, t));
			}
		// the drawn trigger laugh (triggerHaAt); never at the same time as the chest beat's
		if (!pops.length && singleDrawn && singleKind === 'fs' && singleAge >= 0)
			triggerHaAt.forEach((at, i) => {
				const t = (singleAge - at) / HA_LIFE_MS;
				if (t >= 0 && t <= 1 && at <= singleCut) pops.push(haPop(i, t));
			});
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
	const GOGGLE_GREEN = 0xc45240;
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
		teaseClock = 0;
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
	let animationName = $state('idle');
	let loop = $state(true);
	const ONE_SHOTS = ['fs_trigger','upgrade_slam','cheer', 'chestbeat', 'nod', 'throwit', 'flinch', 'alert', 'glance'];
	const INTERRUPTIBLE = ['idle', 'nod', 'glance', 'alert', 'flinch'];
	const isFreeGame = () => context.stateGame.gameType === 'freegame';
	const canReact = () => !celebrating && INTERRUPTIBLE.includes(animationName);

	// GLANCE: idle variety. The idle loop plays for as long as the player sits
	// there; every so often he looks over at the board and back. Sooner in the
	// free game, and sooner still as the Cook meter climbs, so the tension shows
	// on him too.
	let glanceTimer = 0;
	const scheduleGlance = () => {
		clearTimeout(glanceTimer);
		const fg = context.stateGame.gameType === 'freegame';
		const level = 1 + context.stateGame.banditMeter.level;
		const base = fg ? Math.max(3500, 7000 - level * 700) : 8000;
		glanceTimer = setTimeout(() => {
			// 12-06: 'glance' moves less than the idle itself (rotation range 6.5 against the idle's 15.6), so the
			// variety never read on screen (diag vs Sumo: idle swing 43% of Sumo's). He now alternates the bigger
			// look-round ('alert', 27) with the nod (40).
			if (placement && animationName === 'idle') play(idleVariety++ % 2 === 0 ? 'alert' : 'nod', false);
			scheduleGlance();
		}, base + Math.random() * base * 0.6) as unknown as number;
	};
	let idleVariety = 0;
	scheduleGlance();
	onDestroy(() => clearTimeout(glanceTimer));

	// held true while a big-win plaque is up: he keeps celebrating (cheer and
	// the big cheer alternate) instead of freezing into one held pose
	let celebrating = false;
	let lastFgReact = 0;
	let reactedThisRound = false;
	let timeScale = 1;

	// ── the rig's base track and the hand-drawn rare beats (2026-12-21) ───────
	// Track 0 is driven here (it was <SpineTrack trackIndex={0}>, which can only restart a clip by name): a drawn
	// move needs the rig put back on its rest pose and held there. The drawn moves (castDrawn.ts: the big-win cheer
	// and its celebration, the Cook's trigger laugh, the Pepper's level-up fist) hand over the way Sumo Monkey's do
	// (CastFrames.svelte / sumoMotionScene toRest, live since 11-23): the rig mixes to idle t=0 and freezes there
	// (SETTLE), the drawings take over from that same picture (their first and last drawing IS the rig's idle t=0
	// render) on their own clock and are swapped frame for frame (12-22: no dissolve - the drawings keep the rig's own
	// body pixels, only arms and head are redrawn). The rig takes back over from the rest drawing. A drawn move is never
	// cut mid-drawing (A17): anything asked meanwhile waits for the drawings to walk back down (castDrawn exitPath).
	type Entry = { animation: { name: string } | null; trackTime: number; timeScale: number; mixDuration: number; listener: unknown };
	type Rig = { state: { tracks: (Entry | null)[]; setAnimation: (track: number, name: string, loop: boolean) => Entry }; afterUpdateWorldTransforms: (spine: never) => void };
	const MIX = 0.16; // cross-fade between rig clips: just long enough to cover the pop, short enough to land on the beat
	const SETTLE = 0.12; // the rig back to rest before a drawn move
	let rig: Rig | null = null;
	type Active = { clip: string; cast: CastKind; track: DrawnTrack; t: number; last: number; chained: boolean };
	// raw: reassigned whole (the step back's effect follows it), its clock mutated in place every frame (not tracked)
	let active = $state.raw<Active | null>(null);
	let exiting: { frames: DrawnFrame[]; holds: number[]; left: DrawnFrame; t: number; last: number; then: () => void } | null = null;
	// raw: the pose the drawing was put up with; from then on tick() poses it directly (pose). null = the rig is on show
	let view = $state.raw<DrawnPose | null>(null);
	let pose: ((p: DrawnPose) => void) | null = null;
	// the drawings' in-between warps (game/castWarp.ts); until they are in, or if they fail, a drawing cuts to the next
	let warps = $state.raw<CastWarps | null>(null);
	fetch(new URL('../../assets/pickle/castDrawn/warp.json', import.meta.url).href)
		.then((response) => (response.ok ? response.json() : null))
		.then((table: CastWarps | null) => (warps = table))
		.catch(() => {});
	const castKind = (): CastKind => (context.stateGame.gameType === 'freegame' ? 'freegame' : 'basegame');
	const total = (holds: number[]) => holds.reduce((x, y) => x + y, 0);
	/** seconds until the clip asked for last actually starts (a drawn move cut off is still walking down) */
	const startsIn = () => (exiting ? Math.max(0, total(exiting.holds) - exiting.t) : 0);

	const rigSet = (name: string, loops: boolean, speed: number, mix: number) => {
		if (!rig) return;
		const e = rig.state.setAnimation(0, name, loops);
		e.mixDuration = mix;
		e.timeScale = speed;
		e.listener = { complete: (entry: Entry) => finished(entry.animation?.name) };
	};
	// idle loops, so complete fires on every pass: only the one-shots have anywhere to go from here
	const finished = (name: string | undefined) => {
		if (!name || name !== animationName) return;
		if (name === 'bigwin_cheer') play(celebrating ? 'cheer' : 'bigwin_hold', !celebrating);
		else if (name === 'cheer' && celebrating) play('bigwin_cheer', false);
		else if (ONE_SHOTS.includes(name)) play('idle', true);
	};
	// the celebration's two drawn moves follow each other: they meet on their near-rest in-betweens (m_f7_r ->
	// m_r_f2) instead of passing through the rig's rest render, which would flash the other style for 0.2 s
	const chainsOn = (name: string) => celebrating && (name === 'bigwin_cheer' || name === 'cheer');

	/** the drawing for a track at time t, and how far into its hold. 12-22: no dissolve any more - the drawings are the
	 *  rig's own body, boots and apron with only the arms and the head redrawn (design/人物逐格_20261209/hf), and a dissolve
	 *  was two pairs of arms for 3-5 frames. 12-29: nor a dead cut - each leans into the next one (game/castWarp.ts).
	 *  `left`: the drawing a cut-off move was on, which its way down starts from. */
	const frameView = (frames: DrawnFrame[], holds: number[], t: number, left: DrawnFrame | null = null): DrawnPose => {
		let i = 0;
		let start = 0;
		while (i < holds.length - 1 && t >= start + holds[i]) start += holds[i++];
		const near = (n: number): DrawnPose['before'] => (frames[n] ? [frames[n], holds[n]] : null);
		return { frame: frames[i], at: Math.min(holds[i], Math.max(0, t - start)), hold: holds[i], before: i === 0 && left ? [left, 0] : near(i - 1), after: near(i + 1) };
	};
	/** a chained celebration goes from its last in-between to the next one's first past the rest drawing, never shown:
	 *  a neighbour of 0 s, so both stand right on it when the swap lands */
	const chainView = (a: Active, chainsOut: boolean): DrawnPose => {
		const { frames, holds } = a.track;
		const v = frameView(frames, holds, a.t);
		if (a.chained && v.before?.[0] === frames[0]) v.before = [frames[0], 0];
		if (chainsOut && v.after?.[0] === frames[frames.length - 1]) v.after = [frames[frames.length - 1], 0];
		return v;
	};
	const setView = (v: DrawnPose | null) => {
		if (v && view && pose) return pose(v);
		view = v;
		if (!v) pose = null;
	};
	// after every rig update (the ticker), so the drawings and the rig never disagree about what is on screen
	const tick = () => {
		const now = performance.now();
		if (exiting) {
			exiting.t += Math.min(0.1, (now - exiting.last) / 1000);
			exiting.last = now;
			if (exiting.t < total(exiting.holds)) return setView(frameView(exiting.frames, exiting.holds, exiting.t, exiting.left));
			const then = exiting.then;
			exiting = null;
			setView(null);
			then();
			return;
		}
		if (!active) return setView(null);
		active.t += Math.min(0.1, (now - active.last) / 1000);
		active.last = now;
		if (active.t < 0) return setView(null); // settling: the rig is still on its way to rest
		const { holds } = active.track;
		// a chained celebration ends on its last in-between, not on the rest render
		const end = chainsOn(active.clip) ? total(holds) - holds[holds.length - 1] : total(holds);
		if (active.t < end) return setView(chainView(active, chainsOn(active.clip)));
		const name = active.clip;
		const chain = chainsOn(name);
		active = null;
		if (!chain) setView(null); // chained: the last in-between stays up until the next move's first one replaces it
		chainNext = chain;
		finished(name);
		chainNext = false;
	};
	const onRig = (spine: unknown) => {
		rig = spine as Rig;
		rig.afterUpdateWorldTransforms = tick;
		// a new cast's rig (the transition swaps them under its cover): no drawing carries over; the clip starts over
		active = null;
		exiting = null;
		view = null;
		const track = drawnTrack(castKind(), animationName, celebrating);
		if (track) begin(animationName, loop, timeScale, track, false);
		else rigSet(animationName, loop, timeScale, 0);
		prewarm();
	};
	// Each drawing goes to the GPU the first time it is drawn; mid-move that is a hitch (Hairpin's first-round stall,
	// 12-18). Draw the cast's drawings once, a few a frame, too small and faint to see, when its rig appears.
	let warm = $state.raw<string[]>([]);
	let warmRaf = 0;
	const prewarm = () => {
		cancelAnimationFrame(warmRaf);
		const who = castKind();
		const keys = [...new Set(['bigwin_cheer', 'cheer', 'fs_trigger', 'upgrade_slam'].flatMap((c) => drawnTrack(who, c, true)?.frames.map((f) => f.key) ?? []))];
		const step = () => {
			warm = keys.splice(0, 4);
			if (warm.length) warmRaf = requestAnimationFrame(step);
		};
		warmRaf = requestAnimationFrame(step);
	};
	onDestroy(() => cancelAnimationFrame(warmRaf));

	/** start a clip: a drawn one settles the rig to rest and freezes it there first (unless chained) */
	const begin = (name: string, loops: boolean, speed: number, track: DrawnTrack | null, chained: boolean) => {
		if (track) {
			if (!chained) rigSet('idle', true, 0, SETTLE);
			active = { clip: name, cast: castKind(), track, t: chained ? track.holds[0] : -SETTLE, last: performance.now(), chained };
		} else {
			active = null;
			rigSet(name, loops, speed, MIX);
		}
	};

	let chainNext = false; // set by tick() while it hands a chained celebration to the next move
	const play = (name: string, loops: boolean, speed = 1) => {
		if (name !== 'idle' && teaseClock >= 0) {
			cancelAnimationFrame(teaseRaf);
			teaseClock = -1;
		}
		const same = name === animationName;
		timeScale = speed;
		animationName = name;
		loop = loops;
		if (same && !exiting && !chainNext) {
			// asked again while it plays: it carries on at the new speed (as the rig track did: SpineTrack synced timeScale)
			const e = active ? null : rig?.state.tracks[0];
			if (e?.animation?.name === name) e.timeScale = speed;
			return;
		}
		const track = drawnTrack(castKind(), name, celebrating);
		const chained = chainNext && !!track;
		const go = () => begin(name, loops, speed, track, chained);
		if (exiting) {
			exiting.then = go; // the drawings are already on their way down: start this when they arrive
			return;
		}
		if (active && active.t >= 0) {
			// a drawn move on show: walk it back down to the rest drawing first, then start this from rest
			if (active.clip === 'fs_trigger' || active.clip === 'upgrade_slam') singleCut = singleAge;
			const from = frameIndexAt(active.track, active.t);
			const left = active.track.frames[from];
			const path = exitPath(active.track, from);
			active = null;
			if (path.frames.length) {
				exiting = { ...path, left, t: 0, last: performance.now(), then: go };
				return;
			}
		}
		go();
	};

	// The step back (shiftFor). In fast, ahead of the reach — the jar leaves his
	// hand ~0.57s into 'throwit', a cheer's arms are up by ~0.3s — and back out
	// slowly once the motion hands over, so it reads as weight settling rather
	// than a snap.
	const lean = new Tween(0);
	$effect(() => {
		const to = shiftFor(animationName);
		// untracked: reading target would re-run this on our own set()
		const from = untrack(() => lean.target);
		if (to === from) return;
		if (to > from) lean.set(to, { duration: 240, easing: cubicOut });
		else lean.set(to, { duration: 460, easing: cubicInOut });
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
	const say = (name: 'roar' | 'effort') => {
		context.eventEmitter.broadcast({ type: 'soundMascotVoice', name });
	};

	// The chest beat, with its roar and its six impacts. A function rather than
	// inline in the handler because two things raise it: the free-game trigger,
	// and the top three big-win tiers.
	let beatTimer = 0;
	// 12-22 (play_matrix 1440x900 fg_trigger): the trigger's chest beat (freeSpinTrigger, ~0.2 s after the third Scatter
	// lands) cut the Cook's drawn laugh on its first drawing - the laugh and its HA!s were never seen. The bell hold is
	// the laugh's ("the long laugh belongs to the bell hold", and the chest beat's voice IS voice_laugh): a chest beat
	// asked while the drawn laugh is on its way up stretches the laugh instead - head-back / head-forward bobs
	// (f6 f5 f4 f5 f6 ..., all drawings the move already has) until about where the chest beat would have ended, a HA!
	// on every head-back drawing - and the laugh voice lands on the first laughing drawing. Returns that delay (s), or
	// null when there is no laugh to stretch (the Pepper, the rig, a laugh already on its way down).
	const CHEST_SPAN = 2.4; // s from the chest beat being asked to the throw's wind-up (~2.7 s on the 12-22 recording), less a margin
	const LAUGH_LONG = ['m_f5_f6', 'f5', 'm_f4_f5', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6'];
	const LAUGH_SHORT = ['m_f5_f6', 'f5', 'm_f5_f6', 'f6'];
	const stretchLaugh = (): number | null => {
		if (!active || exiting || active.clip !== 'fs_trigger') return null;
		const { frames, holds } = active.track;
		const names = frames.map((f) => f.name);
		const peak = names.indexOf('f6');
		const up = names.indexOf('m_f3_f4');
		if (peak < 0 || up < 0 || LAUGH_LONG.some((n) => !names.includes(n))) return null;
		if (frameIndexAt(active.track, Math.max(0, active.t)) > peak) return null;
		const hold = (n: string) => holds[names.indexOf(n)];
		const span = (u: string[]) => u.reduce((x, n) => x + hold(n), 0);
		const add: string[] = [];
		let spare = active.t + CHEST_SPAN - total(holds);
		while (spare >= span(LAUGH_LONG) - 0.1) {
			add.push(...LAUGH_LONG);
			spare -= span(LAUGH_LONG);
		}
		if (spare >= span(LAUGH_SHORT) - 0.1) add.push(...LAUGH_SHORT);
		const track = active.track;
		active.track = {
			...track,
			frames: [...frames.slice(0, peak + 1), ...add.map((n) => frames[names.indexOf(n)]), ...frames.slice(peak + 1)],
			holds: [...holds.slice(0, peak + 1), ...add.map(hold), ...holds.slice(peak + 1)],
			settleFrom: track.settleFrom > peak ? track.settleFrom + add.length : track.settleFrom,
		};
		triggerHaAt = laughHaAt(active.track);
		singleSpan = Math.max(1400, ...triggerHaAt.map((a) => a + HA_LIFE_MS));
		return Math.max(0, total(holds.slice(0, up)) - active.t);
	};
	const beatChest = () => {
		const laughIn = stretchLaugh();
		if (laughIn !== null) {
			clearTimeout(beatTimer);
			beatTimer = setTimeout(() => say('roar'), laughIn * 1000) as unknown as number;
			return;
		}
		play('chestbeat', false);
		// one clip covering all six strikes, so the grunts cannot drift out of
		// sync with them; a drawn move on show walks down first (startsIn), and they wait for it
		clearTimeout(beatTimer);
		beatTimer = setTimeout(() => {
			say('roar');
			// no point running a clock for something with nowhere to be drawn
			if (placement) startImpacts();
		}, startsIn() * 1000) as unknown as number;
	};
	onDestroy(() => clearTimeout(beatTimer));

	context.eventEmitter.subscribeOnMount({
		winUpdate: ({ winLevelData }) => {
			// Only for a win the game is itself making a fuss about. Reacting to
			// every paying spin would have him bouncing through most of an 18-spin
			// feature, and a mascot who celebrates everything is celebrating
			// nothing.
			if (winLevelData.type !== 'big') return;
			celebrating = true;
			play('bigwin_cheer',false);
		},
		mascotSpinStart: () => {
			reactedThisRound = false;
			// the base game's 'glance' measured below his own idle on screen (12-06 diag: 2.6 against an idle 4.9;
			// Sumo squats on every spin), so every spin now gets the look-round
			if (teaseClock < 0 && canReact()) play('alert', false);
		},
		mascotCollectStart: () => {
			if (celebrating || (!canReact() && animationName !== 'cheer')) return;
			// The boss leans towards the jars. The chef glances down the counter.
			play(isFreeGame() ? 'glance' : 'alert', false, 1.15);
		},
		mascotCollectHit: ({ tier }) => {
			if (!canReact()) return;
			const cheer = tier >= 2 || (tier === 1 && !isFreeGame());
			const react = cheer ? 'cheer' : tier === 1 ? 'alert' : 'nod';
			play(react, false, cheer ? 1.08 : 1.28);
		},
		// The long laugh belongs to the bell hold on entry to the feature.
		mascotChestBeat: () => beatChest(),
		mascotFsTrigger:()=>{play('fs_trigger',false);startSingleImpact('fs');},
		// a second level inside the same slam: the fist is already on its way (no second flash where the fist is not)
		mascotUpgradeSlam:()=>{if(context.stateGame.gameType==='freegame'){if(animationName==='upgrade_slam'&&(active||exiting))return;play('upgrade_slam',false);startSingleImpact('upgrade');}},
		// winHide also ends every SMALL win ~1.5 s in; a cheer started by an
		// ordinary win must play out, so only a big-win celebration is cut here
		winHide:()=>{const wasCelebrating=celebrating;celebrating=false;if(['bigwin_cheer','bigwin_hold'].includes(animationName)||(wasCelebrating&&animationName==='cheer'))play('idle',true);},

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
			if (animationName !== 'idle') return;
			startTease();
		},

		mascotThrow: () => {
			play('throwit', false);
			// on the release, not on the wind-up
			clearTimeout(voiceTimer);
			voiceTimer = setTimeout(() => say('effort'), 520 + startsIn() * 1000) as unknown as number;
		},

		// An ordinary base-game win. This is the common case by a wide margin, so
		// it is the smallest thing he does — see the 'nod' animation, which is
		// deliberately almost nothing.
		//
		// Only from idle. A win line resolving during a big-win presentation would
		// otherwise cut the celebration short with a shrug, and the free game is
		// excluded entirely: at up to 18 spins, most of them paying, a reaction per
		// win would be near-continuous and would stop meaning anything.
		// REVIEW 2026-11-18 ("character animations could be improved"): the nod
		// on every base win was so small it read as standing still, and the free
		// game had no reaction at all. A win worth 2x the bet or more now gets the
		// full cheer, a smaller one the nod; in the free game he reacts too, but
		// only to wins that matter (≥2x) and never more than once every 2 spins'
		// worth of time, so the feature does not turn into constant bouncing.
		// Win lines replay after the round. Consume the live pass even when an
		// entry beat is still playing, so the idle replay cannot trigger a cheer.
		winLinesShow: ({ wins }) => {
			if (reactedThisRound) return;
			reactedThisRound = true;
			if (!canReact()) return;
			const total = (wins ?? []).reduce((sum, w) => sum + (w.win ?? 0), 0);
			const now = performance.now();
			// 12-06 (diag vs Sumo, which punches on every win): the cheer from 1x the bet, not 2x; the free game
			// reacts from 1x as well, at most once every 3.5 s (was 2x / 4.5 s: 28% of feature spins against Sumo's 42%)
			if (context.stateGame.gameType !== 'basegame') {
				if (total < 100 || now - lastFgReact < 3500) return;
				lastFgReact = now;
				play('cheer', false);
				return;
			}
			play(total >= 100 ? 'cheer' : 'nod', false, total >= 100 ? 1 : 1.1);
		},
	});
</script>

{#if placement}
	{#key cast.key}
	<Container>
	<!-- Keep the mask alive across orientation changes. Removing a mask Graphics
	     leaves Pixi's parent pointing at its destroyed context (null uid and
	     containsPoint crashes on the first landscape render/pointer event). -->
		<Graphics isMask={portraitClipBottom !== null} visible={portraitClipBottom !== null} draw={(g) => {
			g.clear();
			g.rect(0, 0, context.stateLayoutDerived.mainLayout().width, portraitClipBottom ?? context.stateLayoutDerived.mainLayout().height);
			g.fill(0xffffff);
		}} />
	<!-- No paper spotlight behind either figure: it read as a pale slab stuck on
	     the backdrop (user, 2026-10-04). The backdrops are knocked back toward
	     the paper instead (design/print_finish.py) and the ink shadow below
	     separates the figure. -->
	<!-- Pixi drop-shadow filter suppresses the graphic-masked portrait content.
	     The portrait keeps its original ink outline; desktop retains the cast shadow. -->
	<Container zIndex={-1} filters={portraitClipBottom === null ? castShadow : []}>
	<SpineProvider
		key={cast.key}
		x={placement.x + lean.current}
		y={placement.y}
		scale={placement.scale}
		visible={!view}
	>
		<!-- TRACK 0: driven by play()/begin() above through the rig itself (SpineHandle) -->
		<SpineHandle onspine={onRig} />
		<!-- TRACK 1, ALWAYS: the banana chewing and the pocket tube rocking
		     (`flutter`, design/generate_monkey_spine.mjs). It keys only those two
		     bones, so it layers over whatever track 0 plays; the physics on the
		     banana, the helmet and the tube adds the follow-through. -->
		<SpineTrack trackIndex={1} animationName="flutter" loop />
	</SpineProvider>
	<!-- the drawing on show for a hand-drawn move (castDrawn.ts): same origin and scale as the rig, anchored on the
	     rig origin, inside the same shadow and portrait clip -->
	{#if view}
		<Container x={placement.x + lean.current} y={placement.y} scale={placement.scale}>
			<CastDrawing first={view} {warps} onready={(ready) => (pose = ready)} />
		</Container>
	{/if}
	<!-- prewarm: each drawing drawn once when the cast appears (see prewarm) -->
	{#each warm as key (key)}
		<Sprite {key} x={placement.x} y={placement.y - 40} scale={0.004} alpha={0.004} />
	{/each}
	</Container>
	</Container>
	{/key}

	<!--
		After the spine, so the hits land in front of him rather than inside him.
		Same origin and scale as the skeleton, so the impacts are placed in
		skeleton units and follow him at whatever size the layout gives him.
	-->
	<Container x={placement.x + lean.current} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawImpacts} />
		{#if singleAge>=0 && singleAge<1050 && !(singleDrawn && singleKind==='fs')}
			<Container><Graphics isMask draw={g=>{g.clear();g.rect(placement.minX,-1000,placement.maxX-placement.minX,1020);g.fill(0xffffff);}}/>
			{#if !singleDrawn}<Sprite key="gbUiBarStrip" anchor={{x:.5,y:0}} x={singlePoint.x} y={-singlePoint.y+15} width={170} height={18}/>{/if}
			{#if singleAge>=singleHitAt&&singleAge<singleHitAt+300&&singleHitAt<=singleCut}<Sprite key="gbFxV2_0" anchor={.5} x={singlePoint.x} y={-singlePoint.y} width={100} height={100} alpha={1-(singleAge-singleHitAt)/300}/>{/if}
			</Container>
		{/if}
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
					fill: 0xc45240,
					stroke: { color: 0x171c1a, width: 12, join: 'round' },
				}}
			/>
		{/each}
	</Container>

	<!--
		Its own container so the tease is not caught by the impact graphics' clear.
		Same origin and scale as the skeleton, like the impacts.
	-->
	<Container x={placement.x + lean.current} y={placement.y} scale={placement.scale}>
		<Graphics draw={drawTease} blendMode="add" />
	</Container>
{/if}
