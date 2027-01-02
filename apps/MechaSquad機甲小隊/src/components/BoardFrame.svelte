<script lang="ts" module>
	export type EmitterEventBoardFrame =
		// something slammed into the frame: kick it and flash the rim
		| { type: 'boardFrameImpact'; strength?: number }
		// score preview (SPEC §0 ④): the frame's metal flashes red; grade 2 gold, with a shake
		// the lamps step in sixteenths up to `hit` (s), the preview cue's bang, and stay on from there
		| { type: 'scorePreview'; grade: 1 | 2; hit: number; seconds: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT, BOARD_FRAME_ART, BOARD_SIZES, SYMBOL_WIDTH, BOARD_DIMENSIONS } from '../game/constants';
	import { frameFlashAlpha } from '../game/reelFxV1';
	import { musicClock } from '../game/musicClock';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import { WIN_SCRIM, winScrimOn } from '../game/boardLook';

	/**
	 * The reels' housing: the drawn frame of planks, pipe and tape (ui/frame.png) round a dark well. It is knocked in whole art px, and a hit lights the metal itself.
	 */
	const context = getContext();
	const WELL = 0x240a0c;
	const SEAM = 0x26383a;

	const housing = $derived.by(() => {
		const layout = context.stateGameDerived.boardLayout();
		const k = layout.scale;
		const bx = layout.x - (BOARD_SIZES.width * k) / 2 + impact.x * k;
		const by = layout.y - (BOARD_SIZES.height * k) / 2 + impact.y * k;
		return {
			x: bx - BOARD_FRAME_ART.insetX * BOARD_ART_DOT * k,
			y: by - BOARD_FRAME_ART.insetY * BOARD_ART_DOT * k,
			width: BOARD_FRAME_ART.width * BOARD_ART_DOT * k,
			height: BOARD_FRAME_ART.height * BOARD_ART_DOT * k,
			k,
			// the board's own rectangle (the frame's opening)
			win: { x: bx, y: by, width: BOARD_SIZES.width * k, height: BOARD_SIZES.height * k },
		};
	});
	/** the press lights the frame for a moment (reel FX v1) */
	const pressed = $derived(frameFlashAlpha(spinBreathElapsed()));

	const winScrim = new Tween(0, { duration: WIN_SCRIM.fade * 1000 });
	$effect(() => {
		if (!winScrimOn) return;
		winScrim.target = context.stateGame.winningCells.length > 0 ? 1 : 0;
	});

	const drawWell = (g: PixiGraphics) => {
		g.clear();
		const w = housing.win;
		g.rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill(WELL);
		for (let i = 1; i < BOARD_DIMENSIONS.x; i++) {
			g.rect(w.x + i * SYMBOL_WIDTH * housing.k - 1, w.y, 2, w.height).fill(SEAM);
		}
	};

	const snap = (v: number) => Math.round(v / BOARD_ART_DOT) * BOARD_ART_DOT;
	// ── frame impact: a short recoil plus a hot flash along the brass, so a
	// wild slamming into the housing is felt and not just seen ────────────────
	let impact = $state({ x: 0, y: 0, flash: 0 });
	let impactRaf = 0;
	const IMPACT_MS = 420;

	// Energy still left in the impact currently playing, so a weaker one cannot
	// cut it short. Reel stops now request a light 0.12 rattle on every reel; a
	// wild explode (1) or a transition slam (1.4) can overlap one, and without
	// this the small request would cancel the big recoil mid-swing.
	let impactEnergy = 0;

	const runImpact = (strength: number) => {
		if (strength < impactEnergy) return;
		cancelAnimationFrame(impactRaf);
		impactEnergy = strength;
		// QA: a capture that steps the stage clock (featureStage __HM_STAGE_CLOCK__) steps this recoil too
		const qa = window as unknown as { __HM_STAGE_CLOCK__?: () => number };
		const clock = (rafNow: number) => (qa.__HM_STAGE_CLOCK__ ? qa.__HM_STAGE_CLOCK__() * 1000 : rafNow);
		const start = clock(performance.now());
		const step = (rafNow: number) => {
			const now = clock(rafNow);
			const p = (now - start) / IMPACT_MS;
			if (p >= 1) {
				impact = { x: 0, y: 0, flash: 0 };
				impactEnergy = 0;
				return;
			}
			// decay the gate alongside the motion, so a later hit of similar size
			// can still take over once this one has mostly spent itself
			impactEnergy = strength * (1 - p);
			// decaying rattle: fast wobble under an exponential envelope
			const decay = (1 - p) ** 2.2;
			const amp = 9 * strength * decay;
			impact = {
				x: snap(Math.sin(p * 46) * amp * 0.45),
				y: snap(Math.sin(p * 38 + 1.1) * amp),
				flash: 0.55 * strength * (1 - p) ** 3,
			};
			impactRaf = requestAnimationFrame(step);
		};
		impactRaf = requestAnimationFrame(step);
	};

	onMount(() => () => {
		cancelAnimationFrame(impactRaf);
		cancelAnimationFrame(previewRaf);
	});

	// score preview: the alarm lamps of a big board. The frame lights in hard beats, red, and gold on the second grade
	let preview = $state({ on: false, grade: 1 as 1 | 2 });
	let previewRaf = 0;

	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => runImpact(strength ?? 1),
		scorePreview: ({ grade, hit, seconds }) =>
			new Promise<void>((resolve) => {
				const start = performance.now();
				const step16 = musicClock.beat() / 4;
				let banged = false;
				const step = (now: number) => {
					const t = (now - start) / 1000;
					if (t >= hit && !banged) {
						banged = true;
						runImpact(grade >= 2 ? 1.6 : 0.8);
					}
					preview = { on: t < seconds && (t >= hit || Math.floor((t - hit) / step16) % 2 === 0), grade };
					if (t < seconds) previewRaf = requestAnimationFrame(step);
					else resolve();
				};
				previewRaf = requestAnimationFrame(step);
			}),
	});
</script>

<Graphics draw={drawWell} />
{#if winScrimOn && winScrim.current > 0.005}
	<Graphics
		alpha={winScrim.current}
		draw={(g) => {
			const w = housing.win;
			g.clear().rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill({ color: WIN_SCRIM.color, alpha: WIN_SCRIM.alpha });
		}}
	/>
{/if}
<Sprite key="msFrame" x={housing.x} y={housing.y} width={housing.width} height={housing.height} zIndex={30} />
<Sprite
	key="msFrame"
	x={housing.x}
	y={housing.y}
	width={housing.width}
	height={housing.height}
	zIndex={31}
	blendMode="add"
	tint={preview.on ? (preview.grade === 2 ? 0xfcad13 : 0xc73324) : 0xffffff}
	alpha={preview.on ? 0.85 : Math.max(impact.flash, pressed)}
/>
