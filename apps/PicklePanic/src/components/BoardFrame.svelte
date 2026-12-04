<script lang="ts" module>
	export type EmitterEventBoardFrame =
		| { type: 'boardFrameGlowShow' }
		| { type: 'boardFrameGlowHide' }
		// something slammed into the frame — kick it and flash the brass
		| { type: 'boardFrameImpact'; strength?: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS } from '../game/constants';

	const context = getContext();
	// frame art is 1280×1280 with the board occupying the centered 1000×1000
	const FRAME_SCALE = 1.33751306; // measured alpha opening 168..1125

	const inFeature = $derived(context.stateGame.gameType === 'freegame');
	const ambienceColor = $derived(inFeature ? 0xf5e6be : null);

	onMount(() => {
		return () => cancelAnimationFrame(impactRaf);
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
		const start = performance.now();
		const step = (now: number) => {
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
		if (ambienceColor === null) return;
		const layout = context.stateGameDerived.boardLayout();
		const w = layout.width * layout.scale * 1.06;
		const h = layout.height * layout.scale * 1.06;
		const x = layout.x - w / 2;
		const y = layout.y - h / 2;
		const layers: [number, number][] = [[4, 0.75]];
		for (const [width, alpha] of layers) {
			g.lineStyle(width, ambienceColor, alpha);
			g.drawRoundedRect(x, y, w, h, 40);
		}
	};

	const drawTrays = (g: PixiGraphics) => {
		g.clear();
		const layout = context.stateGameDerived.boardLayout();
		const w = layout.width * layout.scale;
		const h = layout.height * layout.scale;
		const x = layout.x + impact.x - w / 2;
		const y = layout.y + impact.y - h / 2;
		const width = w / BOARD_DIMENSIONS.x;
		const height = h / BOARD_DIMENSIONS.y;
		g.rect(x, y, w, h).fill(0x171c1a);
		for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
			for (let row = 0; row < BOARD_DIMENSIONS.y; row++) {
				const gap = width * 0.018;
				g.roundRect(x + reel * width + gap, y + row * height + gap,
					width - 2 * gap, height - 2 * gap, gap * 3)
					.fill(inFeature ? 0x614a3a : 0x414735)
					.stroke({ width: gap, color: inFeature ? 0x86634b : 0x67704f, alpha: 0.9 });
			}
		}
	};

	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => runImpact(strength ?? 1),
	});
</script>

<Graphics zIndex={-2} draw={drawAmbience} />

<Graphics draw={drawTrays} />

<Sprite
	key="gbFrameEdge"
	anchor={0.5}
	x={context.stateGameDerived.boardLayout().x + impact.x}
	y={context.stateGameDerived.boardLayout().y + impact.y}
	width={context.stateGameDerived.boardLayout().width * context.stateGameDerived.boardLayout().scale * FRAME_SCALE}
	height={context.stateGameDerived.boardLayout().height * context.stateGameDerived.boardLayout().scale * FRAME_SCALE}
/>
