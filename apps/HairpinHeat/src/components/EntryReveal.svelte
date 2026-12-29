<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS } from '../game/constants';
	import { reelRect } from '../game/featureStage';
	import BoardContainer from './BoardContainer.svelte';
	import FxBurst from './FxBurst.svelte';

	// Entry reveal, played once when the loading screen hands over: a quick
	// white pop and a gold burst over the board, then the five reels uncover
	// left→right in a wave.
	const COLUMN_DELAY = 0.08;
	const COLUMN_FADE = 0.24;
	const FIRST_COLUMN_AT = 0.12;
	const T_TOTAL = 1.1;

	const context = getContext();

	let t = $state(0);

	onMount(() => {
		// the board appears: the side character steps in (CastSpine.svelte)
		context.stateGame.castReaction = { kind: 'enter', seq: context.stateGame.castReaction.seq + 1 };
		let raf = 0;
		let start = 0;
		const tick = (now: number) => {
			if (!start) start = now;
			t = (now - start) / 1000;
			if (t >= T_TOTAL) return;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const flashAlpha = $derived(t < 0.16 ? 0.45 * (1 - t / 0.16) : 0);

	// 12-09: drawn in the board's own space (BoardContainer, reelRect: as the tease frames). The covers used the
	// layout's already-scaled size inside the unscaled main container, so in portrait (board scale ~0.63) they came
	// out ~1.6x too big, a reel to the left, and hung over the sky and the side figure for the first second.
	const drawCovers = (g: PixiGraphics) => {
		g.clear();
		for (let column = 0; column < BOARD_DIMENSIONS.x; column++) {
			const begin = FIRST_COLUMN_AT + column * COLUMN_DELAY;
			const alpha = 0.9 * (1 - Math.min(1, Math.max(0, (t - begin) / COLUMN_FADE)));
			if (alpha <= 0.01) continue;
			const r = reelRect(column);
			g.rect(r.x, r.y, r.width, r.height);
			g.fill({ color: 0x0a1508, alpha: alpha });
		}
	};
</script>

{#if t < T_TOTAL}
	<MainContainer>
		<!-- as Anticipations (Game.svelte: MainContainer > BoardContainer) -->
		<BoardContainer>
			<Graphics draw={drawCovers} />
		</BoardContainer>
		{#if t > 0.03}
			<FxBurst
				x={context.stateGameDerived.boardLayout().x}
				y={context.stateGameDerived.boardLayout().y}
				scale={1.4}
				flavour="neon"
			/>
		{/if}
	</MainContainer>
	{#if flashAlpha > 0}
		<CanvasSizeRectangle backgroundColor={0xffffff} backgroundAlpha={flashAlpha} />
	{/if}
{/if}
