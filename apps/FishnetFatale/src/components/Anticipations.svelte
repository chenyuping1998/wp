<script lang="ts">
	import { OnMount } from 'components-shared';
	import { SECOND } from 'constants-shared/time';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import Anticipation from './Anticipation.svelte';

	const context = getContext();
	const hasAnticipation = $derived(
		context.stateGame.board.some((reel) => reel.reelState.anticipating),
	);

	// the focus dim ramps in and back out — snapping it on made the tease read
	// as a glitch rather than the lights going down
	const dim = new Tween(0, { duration: 260, easing: cubicOut });
	$effect(() => {
		dim.set(hasAnticipation ? 1 : 0);
	});

	// spotlight focus: while a reel is teasing, the house lights go down on the reels that have already stopped
	// so all eyes land on the glowing column. A shade over each whole column (pixi v8 API), edge to edge so the
	// stopped columns darken as one stretch of board rather than as rounded plates (house-rules A21, 12-13).
	const SHADE = 0x0b1020; // the show's darkest navy, not black
	const drawDim = (g: PixiGraphics) => {
		g.clear();
		if (dim.current <= 0.01) return;
		context.stateGame.board.forEach((reel, i) => {
			if (reel.reelState.anticipating || reel.reelState.motion !== 'stopped') return;
			g.rect(getSymbolX(i) - SYMBOL_SIZE / 2, 0, SYMBOL_SIZE, BOARD_SIZES.height).fill({
				color: SHADE,
				alpha: 0.32 * dim.current,
			});
		});
	};
</script>

{#if hasAnticipation}
	<OnMount
		onmount={() => {
			context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_anticipation' });
			context.eventEmitter.broadcast({
				type: 'soundFade',
				name: 'sfx_anticipation',
				from: 0,
				to: 1,
				duration: SECOND,
			});
			// Mechanical reel-ticking loop — keeps the player locked on the glowing reel
			context.eventEmitter.broadcast({ type: 'soundReelTensionStart' });

			return () => {
				context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
				context.eventEmitter.broadcast({ type: 'soundReelTensionStop' });
			};
		}}
	/>
{/if}

{#if dim.current > 0.01}
	<BoardContainer>
		<Graphics draw={drawDim} />
	</BoardContainer>
{/if}

{#each context.stateGame.board as reel}
	{#if reel.reelState.anticipating}
		<Anticipation {reel} oncomplete={() => (reel.reelState.anticipating = false)} />
	{/if}
{/each}
