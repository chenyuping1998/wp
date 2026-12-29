<script lang="ts" module>
	export type EmitterEventBlockSpotlight =
		/**
		 * A player card 4x4 or bigger has landed with three or more of its rows on the board (SPEC 期待點 #2 「大格
		 * 寫真」): the whole scene goes dark round it, a floodlight beam falls on it and holds 0.6 s, the stand goes
		 * "ooooh" into a cheer. Resolves once the light is back up.
		 */
		| { type: 'blockSpotlight'; reel: number; row: number; size: number }
		/** that card has just turned WILD under the spike: one more beat, in gold (WildTransfer) */
		| { type: 'blockSpotlightGold'; reel: number; row: number; size: number };

	/** the card worth the spotlight: 4x4 or bigger, 3+ rows on the board (BOARD rows 0..5) */
	export const SPOTLIGHT_MIN_SIZE = 4;
	export const SPOTLIGHT_MIN_ROWS = 3;
	export const spotlightRows = (row: number, size: number, rows: number) => {
		const top = Math.max(0, row);
		const bottom = Math.min(rows, row + size);
		return { top, height: Math.max(0, bottom - top) };
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Container, Graphics, Sprite } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { featureScaled } from '../game/timeScale';

	const context = getContext();

	/** seconds: the light comes down, holds (SPEC 0.6 s), comes back up */
	const IN = 0.14;
	const HOLD = 0.6;
	const OUT = 0.28;
	const GOLD = 0.55;
	const DIM = 0.58;

	type Beat = { reel: number; row: number; size: number; kind: 'spot' | 'gold'; at: number };
	let beat = $state<Beat | null>(null);
	let now = $state(performance.now());
	let raf = 0;
	const tick = (t: number) => {
		now = t;
		if (beat) raf = requestAnimationFrame(tick);
	};
	onDestroy(() => cancelAnimationFrame(raf));

	const run = (b: Omit<Beat, 'at'>, seconds: number) =>
		new Promise<void>((resolve) => {
			cancelAnimationFrame(raf);
			beat = { ...b, at: performance.now() };
			raf = requestAnimationFrame(tick);
			const mine = beat;
			setTimeout(() => {
				if (beat === mine) beat = null;
				resolve();
			}, featureScaled(seconds * 1000));
		});

	context.eventEmitter.subscribeOnMount({
		blockSpotlight: async ({ reel, row, size }) => {
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_light_land' });
			await run({ reel, row, size, kind: 'spot' }, IN + HOLD + OUT);
		},
		blockSpotlightGold: async ({ reel, row, size }) => {
			await run({ reel, row, size, kind: 'gold' }, GOLD);
		},
	});

	/** 0..1 seconds since the beat started (feature time) */
	const age = $derived(beat ? (now - beat.at) / featureScaled(1000) : 0);
	const level = $derived.by(() => {
		if (!beat || beat.kind !== 'spot') return 0;
		if (age < IN) return age / IN;
		if (age < IN + HOLD) return 1;
		return Math.max(0, 1 - (age - IN - HOLD) / OUT);
	});
	const rect = $derived.by(() => {
		if (!beat) return null;
		const v = spotlightRows(beat.row, beat.size, BOARD_DIMENSIONS.y);
		return { x: beat.reel * SYMBOL_SIZE, y: v.top * SYMBOL_SIZE, w: beat.size * SYMBOL_SIZE, h: v.height * SYMBOL_SIZE };
	});

	// far enough round the board to reach every screen edge at any layout (portrait shows the board small)
	const FAR = SYMBOL_SIZE * 40;
	const drawDim = (g: PixiGraphics) => {
		g.clear();
		if (!rect || level <= 0) return;
		// the room, the housing, the other cells and the figure go dark; the card stays lit
		g.rect(-FAR, -FAR, FAR * 2 + BOARD_DIMENSIONS.x * SYMBOL_SIZE, FAR * 2 + BOARD_DIMENSIONS.y * SYMBOL_SIZE);
		g.fill({ color: 0x0a0f22, alpha: DIM * level });
		g.rect(rect.x, rect.y, rect.w, rect.h);
		g.cut();
	};
	const drawBeam = (g: PixiGraphics) => {
		g.clear();
		if (!rect || level <= 0) return;
		// a floodlight from above the board: narrow at the top, the card's width where it reaches the card's top edge.
		// It stops there: 12-20 film, a beam (and a glow) laid over the card washed the portrait out to a milky grey;
		// the dark round it is what makes the card read lit. A flicker as the lights bang on.
		const flicker = age < IN + 0.08 ? 0.75 + 0.25 * Math.sin(age * 90) : 1;
		const top = -SYMBOL_SIZE * 7;
		const cx = rect.x + rect.w / 2;
		const half = rect.w * 0.14;
		g.poly([cx - half, top, cx + half, top, rect.x + rect.w, rect.y, rect.x, rect.y]);
		g.fill({ color: 0xfff1c9, alpha: 0.16 * level * flicker });
		// the card's edge catches the light: a warm rim and a soft outer glow
		const pad = SYMBOL_SIZE * 0.04;
		g.roundRect(rect.x - pad * 3, rect.y - pad * 3, rect.w + pad * 6, rect.h + pad * 6, pad * 4);
		g.stroke({ width: pad * 4, color: 0xffd98a, alpha: 0.22 * level * flicker });
		g.roundRect(rect.x - pad, rect.y - pad, rect.w + pad * 2, rect.h + pad * 2, pad * 2);
		g.stroke({ width: pad * 1.4, color: 0xfff0c4, alpha: 0.9 * level * flicker });
	};
	const goldLevel = $derived(beat && beat.kind === 'gold' ? Math.max(0, 1 - age / GOLD) : 0);
</script>

<BoardContainer>
	{#if beat && rect}
		{#if beat.kind === 'spot'}
			<Graphics draw={drawDim} />
			<Graphics draw={drawBeam} blendMode="add" />
		{:else}
			<!-- converted to WILD: one gold beat over the card -->
			<Container x={rect.x + rect.w / 2} y={rect.y + rect.h / 2}>
				<Sprite
					key="fxGlow"
					anchor={0.5}
					width={Math.max(rect.w, rect.h) * (1.6 + 1.2 * (1 - goldLevel))}
					height={Math.max(rect.w, rect.h) * (1.6 + 1.2 * (1 - goldLevel))}
					tint={0xffc54a}
					blendMode="add"
					alpha={0.95 * goldLevel}
				/>
				<Sprite
					key="fxStar"
					anchor={0.5}
					rotation={age * 2.2}
					width={Math.max(rect.w, rect.h) * (0.9 + 0.9 * (1 - goldLevel))}
					height={Math.max(rect.w, rect.h) * (0.9 + 0.9 * (1 - goldLevel))}
					tint={0xffe29a}
					blendMode="add"
					alpha={0.8 * goldLevel}
				/>
			</Container>
		{/if}
	{/if}
</BoardContainer>
