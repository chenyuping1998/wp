<script lang="ts">
	import { Container, Sprite, Graphics } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { backOut, cubicOut } from 'svelte/easing';
	import { featureTimeScale } from '../game/timeScale';

	import { SYMBOL_SIZE, BIG_WIN_UNITS } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import SymbolArt from './SymbolArt.svelte';
	import symbolManifest from '../game/artBriefSymbols.json';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/**
		 * Which symbol this is. The cell furniture below (wash, brackets, sparks)
		 * is deliberately identical for every symbol — it marks a POSITION, and
		 * Neon Frames pay by position. What must not be identical is how the
		 * symbol itself reacts, and that is looked up from this name.
		 */
		symbolName: string;
		/** cell position — forwarded to SymbolArt, which uses it for the blink */
		cell?: { reel: number; row: number };
		dim?: boolean;
		oncomplete?: () => void;
	};

	const props: Props = $props();
	// New framed illustrations act inside the card; the painted border stays still.
	const framedArt=$derived(/^(?:hm[HL][1-4]|hm[WS]|waWH[1-4])$/.test(props.symbolInfo.assetKey));

	// pulse 0→1→0, driving the cell furniture only
	let pulse = $state(0);
	// milliseconds since this win started, driving the per-symbol motion
	let elapsed = $state(0);

	const motion = $derived(getSymbolWinMotion(props.symbolName));

	/**
	 * Is this a big win? The rarer faces (he pushes his sunglasses down, she winks)
	 * are held back for these, so they stay worth seeing — a wink on every third
	 * spin is wallpaper.
	 *
	 * Read from the round's own total rather than from this cell, because the tier
	 * is a property of the round: every winning cell in a big round shows the big
	 * face, which is what makes the board feel like it is reacting together.
	 */
	const isBigWin = $derived(stateGame.currentWinTotal >= BIG_WIN_UNITS);
	const frame = $derived.by(()=>{const f=motion.frame(elapsed);return framedArt?{...f,dx:0,dy:0,rotation:0,scaleX:1,scaleY:1,overlays:[],bloomAlpha:0}:f;});
	// 11-23: the framed cards had NO whole-card beat (scale pinned to 1 so the
	// painted border never wobbled), so a win read only through the small part
	// motion inside a 96 px cell. Skill slot-motion-recipes §1.2 layer 1: the
	// whole symbol rides the main beat — a dip, a pop, a smaller second pop,
	// back to exactly 1 at HOLD_MS so the hand-back to the static card is seamless.
	// Scale and a small lift only: no rotation, the border stays square.
	// 2026-11-27 (user: refine the scoring motion; no two games the same effect): the whole-card beat,
	// the cell's marker and the particles were one shared design in all three games, tinted. Each game
	// now has its own character (§1.2 layer 1 still: the card rides the main beat and is back at exactly
	// rest by HOLD_MS, so the hand-back to the static card is seamless):
	//   spray    rubber — a deep crouch, a tall stretch, then two smaller bounces, wobbling, squashing
	//            on its bottom edge; a hand-sprayed outline drawn round the cell in two mis-registered
	//            colours; paint drops flicked off the top on the pop, falling
	//   gallery  a portrait lifted off the wall — a slow rise with a quarter turn toward the light, held,
	//            set back down, no squash; a gilt double frame closing in from outside with small corner
	//            lozenges; gold dust drifting down
	//   fjord    a shield struck — braced low, punched up and shuddering, heavy, no squash; carved rune
	//            notches cut into the corners and the sides; embers rising off it
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const BEATS: Record<string, number[][]> = {
		spray: [[0, 0], [0.08, -0.5], [0.24, 1], [0.37, -0.25], [0.5, 0.55], [0.61, -0.12], [0.72, 0.22], [0.84, 0], [1, 0]],
		gallery: [[0, 0], [0.12, -0.12], [0.38, 1], [0.66, 0.85], [0.9, 0.05], [1, 0]],
		fjord: [[0, 0], [0.1, -0.65], [0.2, 1], [0.27, 0.55], [0.33, 0.8], [0.46, 0.4], [0.75, 0.08], [1, 0]],
	};
	const CARD_BEAT = BEATS[THEME] ?? BEATS.spray;
	const BACKLIGHT = ({ spray: 0xffc27a, gallery: 0xffe3a8, fjord: 0xa8ecff } as Record<string, number>)[THEME] ?? 0xffc27a;
	const cardBeat = (u: number) => {
		if (u <= 0 || u >= 1) return 0;
		for (let i = 1; i < CARD_BEAT.length; i++) {
			const [a, x] = CARD_BEAT[i - 1], [b, y] = CARD_BEAT[i];
			if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
		}
		return 0;
	};
	// 2026-11-26 (user: 獎圖動態要大): 0.22 (low 0.14), x1.25 on a BIG+ win
	const cardAmp = $derived((/^L/.test(props.symbolName) ? 0.14 : 0.22) * (isBigWin ? 1.25 : 1));
	const card = $derived.by(() => {
		const u = elapsed / HOLD_MS;
		const k = cardBeat(u);
		const A = cardAmp;
		if (THEME === 'gallery') {
			// no squash: a framed portrait is rigid. It turns a quarter toward the light while it is up.
			const s = 1 + 0.55 * A * k;
			const turn = 1 - (isBigWin ? 0.26 : 0.16) * Math.sin(Math.PI * Math.min(1, Math.max(0, (u - 0.12) / 0.62)));
			return { scale: s, sx: s * turn, sy: s, tilt: 0, k: Math.max(0, k), lift: -0.1 * SYMBOL_SIZE * k, x: 0 };
		}
		if (THEME === 'fjord') {
			// rigid and heavy: braced low, punched up, shuddering while it is up
			const s = 1 + 0.75 * A * k;
			const shudder = u > 0.18 && u < 0.5 ? SYMBOL_SIZE * 0.02 * Math.sin(u * 140) * (1 - (u - 0.18) / 0.32) : 0;
			const lift = k < 0 ? 0.05 * SYMBOL_SIZE * -k : -0.06 * SYMBOL_SIZE * k;
			return { scale: s, sx: s, sy: s, tilt: 0, k: Math.max(0, k), lift, x: shudder };
		}
		// spray: rubber, squashing on its bottom edge
		const sx = k < 0 ? 1 - 0.9 * A * k : 1 + 0.3 * A * k;
		const sy = 1 + 1.2 * A * k;
		const tilt = 0.08 * Math.sin(u * Math.PI * 4) * (1 - u) * (isBigWin ? 1.3 : 1);
		const lift = -0.1 * SYMBOL_SIZE * Math.max(0, k) + (k < 0 ? (1 - sy) * SYMBOL_SIZE * 0.5 : 0);
		return { scale: 1 + A * k, sx, sy, tilt, k: Math.max(0, k), lift, x: 0 };
	});
	/** the cell marker's arrival, 0 → 1 over its first 0.26 s */
	const markIn = $derived(Math.min(1, elapsed / 260));
	// 12-25 (gallery): the gilt frame is the card's own edge, so it goes up, turns and comes down with it. It used to
	// stay on the cell while the card rose, and its top line ran across the figure's forehead. A figure comes out of its
	// painting at the top (ArtBriefSymbol, the frame behind the head): there the line stays open between the corners.
	const marksCard = THEME === 'gallery';
	const comesOut = $derived(/^[HW]/.test(props.symbolName));
	const markOut = $derived(Math.min(1, Math.max(0, (HOLD_MS - elapsed) / 140)));
	const PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f];
	/** spray: drops flicked off the card's top on the first pop (u≈0.24) */
	const drops = Array.from({ length: 5 }, (_, i) => ({ vx: (i - 2) * 0.55 + (Math.random() - 0.5) * 0.4, vy: -1.6 - Math.random() * 0.8, r: 0.022 + Math.random() * 0.022, c: PAINT[i % 3] }));
	/** gallery dust (falling) / fjord embers (rising): soft lights, each its own lane and pace */
	const motes2 = Array.from({ length: 7 }, (_, i) => ({ x: ((i + 0.5) / 7 - 0.5) * 0.9, d: Math.random() * 0.35, sp: 0.7 + Math.random() * 0.5, size: 0.06 + Math.random() * 0.05, ph: Math.random() * 6.28 }));

	// --- motion ---------------------------------------------------------------
	//
	// The old animation was a sine breathe: one scale wave at ~1.4Hz, forever.
	// It read as "this symbol is slowly inflating", not as "this symbol just
	// won", and review flagged animation quality directly. A win needs an
	// IMPACT and then life, so it is built as three separate things:
	//
	//   hit    a hard scale overshoot on arrival, easing back — the moment
	//   flash  a white copy of the symbol over itself, fading out of that moment
	//   life   what the symbol does for as long as it is lit
	//
	// `life` used to be one shared sine wobble, and THAT is what three reviewers
	// rejected the game for. It is not that nothing moved — it is that all twelve
	// symbols moved identically, so a winning flamingo and a winning letter J
	// were the same animation with different art inside. `life` now comes from
	// game/symbolWinMotion.ts, one function per symbol, and
	// design/check_symbol_motion.mjs fails the build if any two are too alike.
	//
	// `hit` and `flash` stay shared on purpose: every win should punch, and the
	// punch is what says "this paid". Only its amplitude varies, by
	// `motion.hitScale`, so Wild and Scatter land harder than a card royal.
	//
	// Durations run through featureTimeScale(), so turbo shortens the beat
	// without flattening it. See game/timeScale.ts.
	const fs = (ms: number) => ms / featureTimeScale();

	const hit = new Tween(0.86, { duration: fs(220), easing: backOut });
	const flash = new Tween(0.5, { duration: fs(300), easing: cubicOut });

	// A short outward burst of sparks on the hit. Six is enough to read as a
	// burst at 132px without turning the cell into confetti; they are laid out on
	// a fixed ring so two adjacent winning cells do not produce the same pattern
	// twice by chance.
	const SPARKS = 6;
	// Motes: soft lights that rise out of the cell and fade. They replaced a
	// burst of four-point stars flung outward — Hot Miami's neon sparkle.
	const motes = Array.from({ length: SPARKS }, (_, i) => ({
		x: ((i + 0.5) / SPARKS - 0.5) * 0.8 + (Math.random() - 0.5) * 0.08,
		y: 0.25 + Math.random() * 0.2,
		rise: 0.45 + Math.random() * 0.25,
		size: 0.1 + Math.random() * 0.07,
	}));
	const spark = new Tween(0, { duration: fs(820), easing: cubicOut });

	// How long a winning cell stays lit before it reports done.
	//
	// This used to call oncomplete straight out of onMount, with a comment saying
	// it was to keep the state machine unblocked. The effect was that the marker
	// was destroyed about one frame after it appeared: Board.svelte sets the cell
	// to 'win', awaits oncomplete, and sets 'postWinStatic' — so resolving during
	// mount meant the next microtask tore the animation down. Nobody had ever
	// seen this animation, and thirty screenshots across a winning round caught
	// zero frames of it, which is what finally gave it away.
	//
	// Nothing hangs by holding. WinLines.svelte fires the event with `broadcast`,
	// which does not await, and the only awaiting caller is the scatter-trigger
	// celebration in bookEventHandlerMap — where the three passes were likewise
	// three instant no-ops and now actually read as three shakes. Both callers
	// already filter out padding rows, which is the case the original comment was
	// really guarding against.
	//
	// 480ms is picked against those two: it is long enough to read on a line win
	// as the runner crosses the cell, and short enough that three scatter passes
	// come to 1.4s rather than a stall.
	// Imported rather than restated: the motion table sizes its beats against
	// HOLD_MS (a beat that does not fit inside it is a beat no player ever sees),
	// and two copies of the number are two chances for the table to be tuned
	// against a window the component no longer uses.
	//
	// 2026-08-23: 480 -> 620 with the amplitude gain. A motion three times the
	// size needs longer to read as a gesture rather than as a jolt, and the beats
	// that fit in 480 still fit here.
	const WIN_HOLD_MS = HOLD_MS;


	onMount(() => {
		// own phase for the cell wash — pulsing every winning cell in sync reads
		// as one object breathing, not five
		const phase = Math.random() * Math.PI * 2;
		const rate = 225 * (0.9 + Math.random() * 0.2);

		// requestAnimationFrame, not the 32ms interval this used to run on. The
		// whole animation is 480ms, so 32ms steps gave it fifteen frames — enough
		// for a slow breathe, not enough for a struck beat like the boombox's or
		// the car's idle vibration, which alias into a stutter at 31fps.
		//
		// `elapsed` is measured from a mount timestamp rather than accumulated per
		// frame, so a dropped frame shifts nothing: every symbol's beat stays
		// aligned to when its win actually started.
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = (now - started) * featureTimeScale();
			pulse = 0.5 + 0.5 * Math.sin(now / rate + phase);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);

		// the hit itself: overshoot, then settle a little above rest so the cell
		// stays visibly raised for as long as it is part of the win. Amplitude is
		// scaled per symbol so the specials land heavier.
		// 2026-08-23: 1.22/1.07 -> 1.45/1.18. The pop was the other half of the
		// "動圖不明顯" report: at 1.22 peaking for 200ms and settling to 1.07, a
		// winning symbol grew by 8px and then sat 4px proud of its neighbours,
		// which on a board where the royals already draw at 0.92 and the specials
		// at 1.08 of the cell is inside the size differences the art already has.
		// At 1.45/1.18 it is unmistakably the symbol that just paid. Nothing masks
		// the board, so overflowing the cell is safe — and overflowing is the
		// point: it lifts the winning cell out of the grid.
		// 1.45 / 1.18 were Hot Miami's cartoon pop, and a winning symbol grew over
		// its neighbours. Same values as Deadwood Express since 2026-09-27.
		const overshoot = 1 + (1.16 - 1) * motion.hitScale;
		const settled = 1 + (1.07 - 1) * motion.hitScale;
		hit.set(overshoot, { duration: fs(200), easing: backOut });
		flash.set(0, { duration: fs(320), easing: cubicOut });
		spark.set(1, { duration: fs(820), easing: cubicOut });
		const settle = setTimeout(
			() => hit.set(settled, { duration: fs(240), easing: cubicOut }),
			fs(200),
		);

		const done = setTimeout(() => props.oncomplete?.(), WIN_HOLD_MS / featureTimeScale());

		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(settle);
			clearTimeout(done);
			// Resolve on the way out as well. If anything else changes the cell's
			// state first this component goes away, and Board.svelte would still be
			// awaiting a callback that can no longer fire. Resolving a promise twice
			// is a no-op, so the timer path above stays correct.
			props.oncomplete?.();
		};
	});

	// The winning cell is marked with a RECTANGLE on the cell's own footprint, not
	// the round glow this inherited from the sibling game. Two reasons, and the
	// second is the whole point of this game:
	//
	//  - a circle on a square grid says "this symbol", never "this position";
	//  - Neon Frames pay by POSITION. Which cells a line runs through is the thing
	//    the player is reading, because a Frame only multiplies when the line goes
	//    through its cell. A marker shaped like the cell answers that at a glance.
	//
	// It also rhymes with the Neon Frame, which is the same rectangle — so a
	// winning cell that carries a Frame shows the two nested, which is exactly the
	// moment worth noticing. They are kept apart by colour rather than by shape:
	// the Frame is a heavy gold plate, so this is a pale gold keyline — brighter
	// and thinner than the Frame, which is what keeps the two apart now that the
	// game has one hue family. It was cyan-white against the old magenta glow.
	const MARK = ({ spray: 0xff4f8b, gallery: 0xe8c46a, fjord: 0x9fe8ff } as Record<string, number>)[THEME] ?? 0xf2e0a8;
	const WASH = ({ spray: 0xff9cc8, gallery: 0xffe3a8, fjord: 0xa8ecff } as Record<string, number>)[THEME] ?? 0xf2e0a8;
	const WHITE = 0xffffff;

	// Inset from the 118 cell pitch so two adjacent winning cells read as two
	// marks rather than one welded block.
	const HALF = SYMBOL_SIZE * 0.455;
	// Corner brackets rather than a closed box: a full outline at this weight
	// starts to look like a second Neon Frame, and the brackets keep the symbol's
	// own silhouette readable at 132px.
	const ARM = SYMBOL_SIZE * 0.2;
	const RADIUS = SYMBOL_SIZE * 0.08;

	const corners = [
		[-1, -1],
		[1, -1],
		[1, 1],
		[-1, 1],
	] as const;
</script>

<!--
  Programmatic win animation. Two layers with different jobs:

    the CELL   wash, corner brackets, spark burst — identical for every symbol,
               because it marks a position and Neon Frames pay by position
    the SYMBOL its own motion from game/symbolWinMotion.ts — different for all
               twelve, because that is what got the game rejected

  Uses the existing symbol PNGs and the existing fx sprites. No new art, no
  Spine skeletons.
-->
<Container x={props.x} y={props.y} alpha={props.dim ? 0.5 : 1}>
	<!-- Cell wash, BEHIND the symbol: the cell lighting up, not a light on it -->
	<Graphics
		draw={(g) => {
			g.clear();
			g.roundRect(-HALF, -HALF, HALF * 2, HALF * 2, RADIUS);
			g.fill({ color: WASH, alpha: 0.06 + 0.1 * pulse });
		}}
	/>
	<!--
		The symbol itself moves; the bracket and the wash do not. Keeping the
		marker still is what lets the motion read as the symbol reacting rather
		than the whole cell sliding around, and it keeps the bracket aligned to the
		grid while the symbol leans inside it.
	-->
	<!-- 11-26: the card's shadow on the board as it leaves it (depth: the jump reads higher), and a soft
	     backlight in the theme's warm (rune-cold) colour that swells on the two beats. Soft fx_glow only. -->
	<!-- 12-25: always mounted. As a bare {#if} the two were added when the card left the board, which put them on top of
	     everything here: the backlight shone over the painting and washed its colours out instead of glowing round it. -->
	<Container>
		{#if framedArt && card.k > 0.02}
			<Sprite key="fxGlow" anchor={0.5} x={0} y={SYMBOL_SIZE * 0.46} width={SYMBOL_SIZE * (1.05 - 0.25 * card.k)} height={SYMBOL_SIZE * 0.3 * (1 - 0.3 * card.k)} tint={0x000000} alpha={0.42 * card.k} />
			<Sprite key="fxGlow" anchor={0.5} x={0} y={card.lift} width={SYMBOL_SIZE * (1.9 + 0.5 * card.k)} height={SYMBOL_SIZE * (1.9 + 0.5 * card.k)} tint={BACKLIGHT} blendMode="add" alpha={0.5 * card.k} />
		{/if}
	</Container>
	{#each frame.overlays.filter((o) => o.behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	<Container
		scale={{ x: framedArt ? card.sx : hit.current * frame.scaleX, y: framedArt ? card.sy : hit.current * frame.scaleY }}
		rotation={framedArt ? card.tilt : frame.rotation}
		x={framedArt ? card.x : frame.dx * SYMBOL_SIZE}
		y={framedArt ? card.lift : frame.dy * SYMBOL_SIZE}
	>
		<!--
			The art itself. SymbolArt draws the flat sprite for most symbols and the
			rigged part stack for the ones whose art has been cut into layers, so a
			boombox's speakers can pump on the beat the body is already thumping to.
			`t` is the same clock the per-symbol motion runs on, so the parts and the
			body stay locked together.
		-->
		<SymbolArt
			symbolInfo={props.symbolInfo}
			symbolName={props.symbolName}
			mode="win"
			t={elapsed}
			cell={props.cell}
			big={isBigWin}
		/>
		<!--
			Specular bloom: an additive copy of the symbol's own art in a colour the
			motion table picks. It is the light ON the object, not light coming out
			of it — the four card-suit chips are struck metal, so they brighten as a
			glint crosses them, the signet ring flares as its face squares up, and
			the skyline's warm light comes up in steps. Zero for the symbols whose
			motion does not use it, so it costs nothing where it is not wanted.

			(It said "neon-tube bloom" until 2026-09-07, from the game this was
			reskinned from, where the four lows really were neon letters.)
		-->
		{#if frame.bloomAlpha > 0.01}
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				overlayTint={frame.bloomTint}
				overlayAlpha={frame.bloomAlpha}
			/>
		{/if}
		<!--
			White copy of the same sprite over itself, fading out of the hit. This is
			the impact: without it the overshoot alone reads as a zoom rather than as
			something landing.
		-->
		{#if flash.current > 0.01}
			<!-- the impact flash follows the PARTS, not a ghost of the flat pose -->
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				overlayTint={0xffffff}
				overlayAlpha={flash.current}
			/>
		{/if}
	</Container>

	{#each frame.overlays.filter((o) => !o.behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	<!-- the game's own particles (11-27): spray paint drops / gallery gold dust / fjord embers -->
	{#if THEME === 'spray'}
		<Graphics
			draw={(g) => {
				g.clear();
				const t = (elapsed / HOLD_MS - 0.24) * (HOLD_MS / 1000);
				if (t <= 0 || t > 0.6) return;
				for (const d of drops) {
					const x = d.vx * t * SYMBOL_SIZE;
					const y = (-0.42 + d.vy * t + 2.6 * t * t) * SYMBOL_SIZE;
					const a = 1 - t / 0.6;
					g.circle(x, y, d.r * SYMBOL_SIZE * (0.6 + 0.4 * a)).fill({ color: d.c, alpha: a });
				}
			}}
		/>
	{:else if spark.current < 1}
		{#each motes2 as m, i (i)}
			{@const u = Math.min(1, Math.max(0, (spark.current - m.d) / (1 - m.d)))}
			{#if u > 0 && u < 1}
				<Sprite
					anchor={0.5}
					key="fxGlow"
					x={(m.x + 0.05 * Math.sin(m.ph + u * 7)) * SYMBOL_SIZE}
					y={(THEME === 'gallery' ? -0.6 + 1.1 * u * m.sp : 0.4 - 0.95 * u * m.sp) * SYMBOL_SIZE}
					width={SYMBOL_SIZE * m.size * (THEME === 'gallery' ? 1 : 1 - 0.5 * u)}
					height={SYMBOL_SIZE * m.size * (THEME === 'gallery' ? 1 : 1 - 0.5 * u)}
					tint={THEME === 'gallery' ? 0xffd77a : 0xffa040}
					alpha={(THEME === 'gallery' ? 0.75 : 0.9 * (0.7 + 0.3 * Math.sin(m.ph + u * 30))) * Math.sin(Math.PI * u)}
					blendMode="add"
				/>
			{/if}
		{/each}
	{/if}
	<!--
		Corner brackets, IN FRONT of the symbol.

		This is not a style choice. The bracket box is 107px across and the symbol
		sprite is drawn at up to the full 118px cell, so a marker behind the sprite
		is completely covered by it — mounted, drawn, and invisible. The round glow
		this replaced got away with sitting behind because its 127px diameter
		reached past the symbol's edge; a marker inset inside the cell cannot.
		Verified by drawing it in a sentinel colour that appears nowhere else in the
		game and counting pixels: zero behind the sprite, visible in front.
	-->
	<Graphics
		x={marksCard ? card.x : 0}
		y={marksCard ? card.lift : 0}
		scale={marksCard ? { x: card.sx, y: card.sy } : { x: 1, y: 1 }}
		draw={(g) => {
			g.clear();
			// Pixi 8 API. `lineStyle` is the v7 call and only sets state — in v8 a
			// path is not rendered until `stroke()` is called, so the v7 form draws
			// nothing at all. That is not a style detail: it is why this marker was
			// invisible even once it was mounted, in front, and held on screen.
			if (THEME === 'spray') {
				// a hand-sprayed outline drawn round the cell (clockwise from the top-left), two colours
				// slightly out of register like a stencil print
				const P = [[-HALF, -HALF], [HALF, -HALF], [HALF, HALF], [-HALF, HALF], [-HALF, -HALF]];
				const draw = (off: number, width: number, color: number, alpha: number) => {
					let left = markIn * 4;
					g.moveTo(P[0][0] + off, P[0][1] + off);
					for (let i = 1; i < P.length && left > 0; i++) {
						const f = Math.min(1, left);
						const [ax, ay] = P[i - 1];
						const [bx, by] = P[i];
						g.lineTo(ax + (bx - ax) * f + off, ay + (by - ay) * f + off);
						left -= 1;
					}
					g.stroke({ width, color, alpha, cap: 'round', join: 'round' });
				};
				draw(2, 3, 0x2ec4e6, 0.6 + 0.3 * pulse);
				draw(0, 4.5, MARK, 0.75 + 0.25 * pulse);
				return;
			}
			if (THEME === 'gallery') {
				// a gilt double frame closing in from outside, small lozenges on the corners
				const e = (1 - (1 - markIn) ** 3) * markOut;
				const H1 = HALF * (1.16 - 0.16 * (1 - (1 - markIn) ** 3));
				const edge = (h: number) => {
					if (!comesOut) return g.rect(-h, -h, h * 2, h * 2);
					const a = h * 0.36;
					return g.moveTo(-h + a, -h).lineTo(-h, -h).lineTo(-h, h).lineTo(h, h).lineTo(h, -h).lineTo(h - a, -h);
				};
				edge(H1).stroke({ width: 2.5, color: MARK, alpha: (0.6 + 0.35 * pulse) * e });
				edge(H1 - 4).stroke({ width: 1, color: 0xfff1c4, alpha: (0.45 + 0.4 * pulse) * e });
				const L = 4.5;
				for (const [sx, sy] of corners) {
					const cx = sx * H1;
					const cy = sy * H1;
					g.poly([cx, cy - L, cx + L, cy, cx, cy + L, cx - L, cy]).fill({ color: 0xfff1c4, alpha: e });
				}
				return;
			}
			// fjord: carved rune notches — angular corners sliding in, a notch at each side's middle
			const off = 8 * (1 - (1 - markIn) ** 2);
			const path = () => {
				for (const [sx, sy] of corners) {
					const cx = sx * (HALF + off);
					const cy = sy * (HALF + off);
					g.moveTo(cx - sx * ARM, cy).lineTo(cx, cy).lineTo(cx, cy - sy * ARM);
					g.moveTo(cx - sx * ARM * 0.5, cy - sy * 5).lineTo(cx - sx * 5, cy - sy * ARM * 0.5);
				}
				for (const [dx, dy] of [[0, -1], [1, 0], [0, 1], [-1, 0]]) {
					const mx = dx * (HALF + off);
					const my = dy * (HALF + off);
					g.moveTo(mx + dy * 6, my + dx * 6).lineTo(mx - dx * 7, my - dy * 7).lineTo(mx - dy * 6, my - dx * 6);
				}
			};
			path();
			g.stroke({ width: 4, color: MARK, alpha: (0.55 + 0.45 * pulse) * markIn, join: 'miter' });
			path();
			g.stroke({ width: 1.5, color: 0xffffff, alpha: (0.3 + 0.5 * pulse) * markIn });
		}}
	/>
</Container>
