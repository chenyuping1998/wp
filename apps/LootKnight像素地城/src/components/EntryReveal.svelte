<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { castCue } from '../game/stateGame.svelte';
	import { SYMBOL_WIDTH, BOARD_DIMENSIONS } from '../game/constants';
	import FxBurst from './FxBurst.svelte';

	// Entry reveal, played once when the loading screen hands over: a quick
	// white pop and a gold burst over the board, then the five reels uncover
	// left→right in a wave.
	// 12-05 (「讀取頁點進去到看到盤面的時間太久」): the wave was 0.12 + 4 × 0.08 + 0.24 = 0.68 s under a 0.9 cover
	// (plus the card's 320 ms fade); now the board reads from the first frame and is clear by 0.33 s
	const COLUMN_DELAY = 0.04;
	const COLUMN_FADE = 0.14;
	const FIRST_COLUMN_AT = 0.03;
	const T_TOTAL = 0.6;

	const context = getContext();

	let t = $state(0);

	onMount(() => {
		// the board appears: the side character steps in (Cast.svelte)
		castCue('enter');
		// (after the board's own burst)
		context.eventEmitter.broadcast({ type: 'soundVoice', cue: 'enter', delay: 900 });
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

	const drawCovers = (g: PixiGraphics) => {
		const board = context.stateGameDerived.boardLayout();
		const left = board.x - board.width * board.scale * 0.5;
		const top = board.y - board.height * board.scale * 0.5;
		const column = SYMBOL_WIDTH * board.scale;
		g.clear();
		for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
			const begin = FIRST_COLUMN_AT + reel * COLUMN_DELAY;
			const alpha = 0.6 * (1 - Math.min(1, Math.max(0, (t - begin) / COLUMN_FADE)));
			if (alpha <= 0.01) continue;
			g.rect(left + reel * column, top, column, board.height * board.scale);
			g.fill({ color: 0x0a1508, alpha: alpha });
		}
	};
</script>

{#if t < T_TOTAL}
	<MainContainer>
		<Graphics draw={drawCovers} />
		{#if t > 0.03}
			<FxBurst
				x={context.stateGameDerived.boardLayout().x}
				y={context.stateGameDerived.boardLayout().y}
				scale={1.4}
			/>
		{/if}
	</MainContainer>
	{#if flashAlpha > 0}
		<CanvasSizeRectangle backgroundColor={0xffffff} backgroundAlpha={flashAlpha} />
	{/if}
{/if}
