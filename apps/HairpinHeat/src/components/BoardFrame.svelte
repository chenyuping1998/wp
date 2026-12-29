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
	import { Graphics, Rectangle, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { BOARD_SIZES, SYMBOL_WIDTH, BOARD_DIMENSIONS } from '../game/constants';
	import { createFlameFrame } from '../game/flameFrame';
	import { boardLook, WIN_SCRIM, winScrimOn, DARK_PANEL_TINT, DARK_BACKING } from '../game/boardLook';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const context = getContext();

	// The housing is the delivered frame (hud/board_frame_1120x735.png, baked for
	// the 1120x735 board at 1.5x: drawn at 1/1.5 its opening is exactly the board).
	// FRAME.* are board units; HOUSING_INK in stateGame / cornerLogo is its height
	// ratio (833.3 / 735).
	const FRAME = { x: -77 / 1.5, y: -73 / 1.5, width: 1835 / 1.5, height: 1250 / 1.5 };
	/** board backing under the cream board panel (hud/board_panel.jpg): cream, with faint sand reel seams */
	const BACKING = boardLook === 'b' ? DARK_BACKING : UI_COLORS.paper;
	const SEPARATOR = UI_COLORS.sand;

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

	// 12-02 board-look trial a/b: follows the same thing that dims the cells (Board.svelte winningCells)
	const winScrim = new Tween(0, { duration: WIN_SCRIM.fade * 1000 });
	$effect(() => {
		if (!winScrimOn) return;
		winScrim.target = context.stateGame.winningCells.length > 0 ? 1 : 0;
	});

	const drawBacking = (g: PixiGraphics) => {
		g.clear();
		const w = housing.win;
		g.rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill(BACKING);
		for (let i = 1; i < BOARD_DIMENSIONS.x; i++) {
			const x = w.x + i * SYMBOL_WIDTH * housing.k;
			// the cards carry their own frames now: the separators stay as a faint seam
			g.rect(x - 1, w.y + 6, 2, w.height - 12).fill({ color: SEPARATOR, alpha: 0.35 });
		}
	};

	// mode ambience: in the free games the housing breathes in old gold; the
	// base game stays clean.
	const ambienceColor = $derived(context.stateGame.gameType === 'freegame' ? UI_COLORS.gold : null);

	let pulse = $state(0);
	onMount(() => {
		// frame clock (was a 33 ms interval — the glow breathed at 30 steps a second)
		let pulseRaf = 0;
		const pulseTick = (now: number) => {
			pulse = 0.5 + 0.5 * Math.sin(now / 620);
			pulseRaf = requestAnimationFrame(pulseTick);
		};
		pulseRaf = requestAnimationFrame(pulseTick);
		return () => {
			cancelAnimationFrame(pulseRaf);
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

	const drawAmbience = (g: PixiGraphics) => {
		g.clear();
		// The feature glow can be lit while gameType is still 'basegame' — the
		// trigger fires boardFrameGlowShow before the free game starts — so fall
		// back to the feature magenta rather than bailing out on a null colour.
		const colour = ambienceColor ?? UI_COLORS.gold;
		if (ambienceColor === null && featureGlow <= 0) return;
		const { x, y, width: w, height: h } = housing;
		// `featureGlow` adds a second, much brighter set of the same three strokes
		// on top of the idle ambience, and widens them, so the housing visibly
		// lights up on the trigger instead of only changing hue.
		const lift = featureGlow;
		const layers: [number, number][] = [
			[34 + 22 * lift, (0.05 + 0.06 * pulse) * (1 + 2.2 * lift)],
			[20 + 14 * lift, (0.09 + 0.09 * pulse) * (1 + 2.4 * lift)],
			[10 + 8 * lift, (0.14 + 0.12 * pulse) * (1 + 2.6 * lift)],
		];
		// Pixi 8: the path has to be stroked explicitly. Under v7's `lineStyle`
		// these three layers drew nothing, which is why the reel housing read as a
		// flat panel with a hairline edge — its ambient glow was never rendered.
		for (const [width, alpha] of layers) {
			g.roundRect(x, y, w, h, 40);
			g.stroke({ width, color: colour, alpha });
		}
	};

	// Feature glow — drawn, not a Spine.
	//
	// This used to play `reelhouse_glow_start/idle/exit` out of
	// assets/spines/reelhouse, whose skeleton shipped with
	// `"images": "D:/Cristina/TWIST GAMES/reel_frame"` baked into it. Twist Gaming
	// is a real studio publishing on Stake; carrying their working path inside our
	// submission is an originality problem before it is an aesthetic one, and
	// Stake's guidelines make asset IP grounds for rejection outright.
	//
	// The replacement is the ambience pass that was already here, driven harder:
	// same three concentric strokes, same palette, ramped up on show and down on
	// hide. It is one number rather than three animation states, so there is no
	// completion callback to miss and no way for the glow to get stuck on — which
	// the Spine version could, since `reelhouse_glow_exit` only cleared the track
	// if its `complete` listener ever fired.
	const GLOW_IN_MS = 520;
	const GLOW_OUT_MS = 420;
	let featureGlow = $state(0);
	let glowRaf = 0;

	const rampGlow = (to: number, ms: number) => {
		cancelAnimationFrame(glowRaf);
		const from = featureGlow;
		const start = performance.now();
		const step = (now: number) => {
			const p = Math.min(1, (now - start) / ms);
			// easeOutCubic on the way in, linear out — arriving should feel like a
			// light coming on, leaving should just get out of the way
			const e = to > from ? 1 - (1 - p) ** 3 : p;
			featureGlow = from + (to - from) * e;
			if (p < 1) glowRaf = requestAnimationFrame(step);
		};
		glowRaf = requestAnimationFrame(step);
	};

	context.eventEmitter.subscribeOnMount({
		boardFrameGlowShow: () => rampGlow(1, GLOW_IN_MS),
		boardFrameGlowHide: () => rampGlow(0, GLOW_OUT_MS),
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
	// the score preview burns the frame with rows of the fx/flame loop
	const app = getContextApp();
	const flames = createFlameFrame((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>);
	flames.view.zIndex = 40;
	getContextParent().addToParent(flames.view);
	$effect(() => {
		flames.draw(housing, burnT, burn, burnGrade === 2 ? 2.2 : 1.5);
	});
	const drawBurn = (g: PixiGraphics) => {
		if (burn <= 0) {
			g.clear();
			return;
		}
		g.clear();
		if (burnGrade === 2) {
			// the second grade burns white-gold on top
			g.roundRect(housing.x - 4, housing.y - 4, housing.width + 8, housing.height + 8, 14);
			g.stroke({ width: 10, color: 0xfff0b0, alpha: 0.7 * burn * (0.8 + 0.2 * Math.sin(burnT * 31)) });
		}
	};
</script>

<Graphics zIndex={-2} draw={drawAmbience} />


<Graphics draw={drawBacking} />
<!-- review 2026-11-18: the painted indigo seigaiha cloth (art r7) instead of the flat fill -->
<Sprite key="bbBoardPanel" x={housing.win.x} y={housing.win.y} width={housing.win.width} height={housing.win.height} tint={boardLook === 'b' ? DARK_PANEL_TINT : 0xffffff} />
{#if winScrimOn && winScrim.current > 0.005}
	<!-- 12-02 board-look trial a/b: the seams go dark with the dimmed cells while a win is shown -->
	<Graphics
		alpha={winScrim.current}
		draw={(g) => {
			// paint-ok: a translucent dim over the panel's seams while a win shows; every edge sits under the painted
			// frame (bbBoardFrame, zIndex 30), so no drawn shape is ever seen — only the seams going darker
			const w = housing.win;
			g.clear().rect(w.x - 4, w.y - 4, w.width + 8, w.height + 8).fill({ color: WIN_SCRIM.color, alpha: WIN_SCRIM.alpha });
		}}
	/>
{/if}
<Sprite key="bbBoardFrame" x={housing.x} y={housing.y} width={housing.width} height={housing.height} zIndex={30} />
{#if impact.flash > 0}
	<Rectangle
		x={housing.x}
		y={housing.y}
		width={housing.width}
		height={housing.height}
		borderRadius={14}
		backgroundAlpha={0}
		borderColor={0xfff0c0}
		borderWidth={8}
		alpha={impact.flash}
	/>
{/if}
<Graphics zIndex={40} draw={drawBurn} />
