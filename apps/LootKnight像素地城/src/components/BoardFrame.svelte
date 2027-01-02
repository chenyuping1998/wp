<script lang="ts" module>
	export type EmitterEventBoardFrame =
		| { type: 'boardFrameGlowShow' }
		| { type: 'boardFrameGlowHide' }
		// something slammed into the frame: kick it and flash the rim
		| { type: 'boardFrameImpact'; strength?: number }
		// score preview (SPEC §0 ④): the whole frame burns; grade 2 bigger, with a shake
		| { type: 'scorePreview'; grade: 1 | 2; seconds: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { INK_DEEP } from '../game/palette';
	import { BOARD_ART_DOT, BOARD_FRAME_ART, BOARD_SIZES } from '../game/constants';
	import { drawRunningLight } from '../game/runningLight';
	import { WIN_SCRIM } from '../game/boardLook';

	const context = getContext();

	const FRAME = {
		x: -BOARD_FRAME_ART.insetX * BOARD_ART_DOT,
		y: -BOARD_FRAME_ART.insetY * BOARD_ART_DOT,
		width: BOARD_FRAME_ART.width * BOARD_ART_DOT,
		height: BOARD_FRAME_ART.height * BOARD_ART_DOT,
	};

	const housing = $derived.by(() => {
		const layout = context.stateGameDerived.boardLayout();
		const k = layout.scale;
		const bx = layout.x - (BOARD_SIZES.width * k) / 2 + impact.x;
		const by = layout.y - (BOARD_SIZES.height * k) / 2 + impact.y;
		return {
			x: bx + FRAME.x * k,
			y: by + FRAME.y * k,
			width: FRAME.width * k,
			height: FRAME.height * k,
			k,
			// the board's own rectangle (the frame's opening)
			win: { x: bx, y: by, width: BOARD_SIZES.width * k, height: BOARD_SIZES.height * k },
		};
	});

	// follows the same thing that dims the cells (Board.svelte winningCells)
	const winScrim = new Tween(0, { duration: WIN_SCRIM.fade * 1000 });
	$effect(() => {
		winScrim.target = context.stateGame.winningCells.length > 0 ? 1 : 0;
	});

	const drawBacking = (g: PixiGraphics) => {
		const w = housing.win;
		g.clear().rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill(INK_DEEP);
	};

	// ── the frame of the room the game is in ──────────────────────────────────
	const FRAMES = {
		base: { frame: 'bbBoardFrame', seams: undefined, light: [] },
		// molten rock behind the stones, the witch-light of the lair behind its own: they breathe in the palette's steps
		FG: { frame: 'lkFrameFg', seams: 'lkSeamsFg', light: [0x9c263d, 0xd34242, 0xed713e, 0xe6a64b, 0xffce73, 0xe6a64b, 0xed713e, 0xd34242] },
		SFG: { frame: 'lkFrameSfg', seams: 'lkSeamsSfg', light: [0x562b60, 0x7e4488, 0xa469a4, 0xe7d8bc, 0xa469a4, 0x7e4488] },
	} as const;
	const room = $derived(FRAMES[context.stateGame.gameType === 'freegame' ? (context.stateGame.bonusType ?? 'FG') : 'base']);
	/** the drawing: it reaches past the housing */
	const art = $derived.by(() => {
		const past = BOARD_FRAME_ART.margin * BOARD_ART_DOT * housing.k;
		return { x: housing.x - past, y: housing.y - past, width: housing.width + 2 * past, height: housing.height + 2 * past };
	});

	/** eighths of a second: the light in the joints */
	let step = $state(0);
	onMount(() => {
		const beat = setInterval(() => (step += 1), 125);
		return () => {
			clearInterval(beat);
			cancelAnimationFrame(impactRaf);
			cancelAnimationFrame(glowRaf);
		};
	});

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
				x: Math.sin(p * 46) * amp * 0.45,
				y: Math.sin(p * 38 + 1.1) * amp,
				flash: 0.55 * strength * (1 - p) ** 3,
			};
			impactRaf = requestAnimationFrame(step);
		};
		impactRaf = requestAnimationFrame(step);
	};

	// ── the free games won: for two seconds the gold of the frame flares and lights run round it ──
	const TRIGGER_S = 2;
	let trigger = $state(-1);
	let glowRaf = 0;
	const runTrigger = () => {
		cancelAnimationFrame(glowRaf);
		const start = performance.now();
		const tick = (now: number) => {
			const t = (now - start) / 1000;
			trigger = t < TRIGGER_S ? Math.max(0, t) : -1;
			if (t < TRIGGER_S) glowRaf = requestAnimationFrame(tick);
		};
		glowRaf = requestAnimationFrame(tick);
	};
	const flare = $derived(trigger < 0 ? 0 : Math.min(1, trigger / 0.12, (TRIGGER_S - trigger) / 0.4) * (Math.floor(trigger * 8) % 2 ? 0.4 : 1));

	context.eventEmitter.subscribeOnMount({
		boardFrameGlowShow: runTrigger,
		boardFrameGlowHide: () => (trigger = -1),
		boardFrameImpact: ({ strength }) => runImpact(strength ?? 1),
		scorePreview: ({ grade, seconds }) =>
			new Promise<void>((resolve) => {
				burnGrade = grade;
				if (grade >= 2) runImpact(1.6);
				const start = performance.now();
				const step = (now: number) => {
					const t = (now - start) / 1000;
					burnT = t;
					// ignite 0.25 s, burn, die down over the last 0.3 s
					burn = Math.min(1, t / 0.25) * Math.min(1, Math.max(0, (seconds - t) / 0.3));
					if (t < seconds) requestAnimationFrame(step);
					else {
						burn = 0;
						resolve();
					}
				};
				requestAnimationFrame(step);
			}),
	});

	let burn = $state(0);
	let burnT = $state(0);
	let burnGrade = $state<1 | 2>(1);
	// the score preview: lights run round the frame, thicker and twice as fast for the second grade
	const drawBurn = (g: PixiGraphics) => {
		const dot = BOARD_ART_DOT * housing.k;
		if (burn <= 0.01 && trigger >= 0) drawRunningLight(g, housing, trigger, Math.min(1, trigger / 0.12, (TRIGGER_S - trigger) / 0.4), { dot, thick: 4, lap: 0.91 });
		else drawRunningLight(g, housing, burnT, burn, { dot, ...(burnGrade === 2 ? { thick: 4, lap: 0.91 } : {}) });
	};
</script>

<Graphics draw={drawBacking} />
<!-- the seams go dark with the dimmed cells while a win is shown -->
<Graphics
	alpha={winScrim.current}
	visible={winScrim.current > 0.005}
	draw={(g) => {
		const w = housing.win;
		g.clear().rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill({ color: WIN_SCRIM.color, alpha: WIN_SCRIM.alpha });
	}}
/>
<Sprite key={room.frame} {...art} zIndex={30} />
<Sprite key={room.seams ?? 'lkSeamsFg'} {...art} zIndex={30} visible={!!room.seams} tint={room.light[step % Math.max(1, room.light.length)] ?? 0xffffff} />
<!-- a blow, or the free games won -->
<Sprite key="lkFrameGilt" {...art} zIndex={31} alpha={Math.max(Math.min(1, impact.flash * 2), flare)} />
<Graphics zIndex={40} draw={drawBurn} />
