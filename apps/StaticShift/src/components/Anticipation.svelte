<script lang="ts">
	import { everyFrame } from '../game/frameLoop';
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();

	let pulse = $state(0);
	let finished = $state(false);

	// Not the old `anticipation` spine (template art from a mining game, off-centre, ~1.6 cells tall), and since
	// 2026-12-06 not code-drawn strokes either (review tag "border effects", house-rules D8): the column wears
	// the symbol cards' own painted frame relit amber (staticShiftUi1206/tease_frame, one reel tall), over the
	// cell card's paper tinted amber as the wash, with the Bonus console's VU lamps climbing above and below.
	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);

	onMount(() => {
		// offset per reel: when several reels tease at once, a shared phase makes
		// them strobe as one block instead of shimmering along the board
		const phase = props.reel.reelIndex * 0.9;
		const rate = 145 + props.reel.reelIndex * 11;
		const id = everyFrame(() => {
			pulse = 0.5 + 0.5 * Math.sin(Date.now() / rate + phase);
		});

		return () => id();
	});

	$effect(() => {
		// Stop immediately when reel stops to avoid the heavy "falling/landing" outro feel.
		if (!finished && props.reel.reelState.motion === 'stopped') {
			finished = true;
			props.oncomplete();
		}
	});
</script>

<BoardContainer>
	<Container x={LEFT} y={0}>
		<!-- amber wash: the cell card's own paper, tinted, breathing with the pulse -->
		<Sprite key="ssTeaseWash" width={SYMBOL_SIZE} height={BOARD_SIZES.height} alpha={0.13 + 0.09 * pulse} />
		<!-- lamp spill behind the frame, then the painted frame itself -->
		<Sprite key="fxGlow" anchor={0.5} x={SYMBOL_SIZE / 2} y={BOARD_SIZES.height / 2} tint={0xe7aa53} blendMode="add"
			width={SYMBOL_SIZE * 1.5} height={BOARD_SIZES.height * 1.12} alpha={0.12 + 0.14 * pulse} />
		<Sprite key="ssTeaseFrame" width={SYMBOL_SIZE} height={BOARD_SIZES.height} alpha={0.72 + 0.28 * pulse} />
		<!-- VU meters over and under the column, climbing with the pulse (the lamps are cut from the Bonus console) -->
		{#each [-17, BOARD_SIZES.height + 17] as my (my)}
			{#each [0, 1, 2, 3] as i (i)}
				<Sprite key={i < 1 + Math.round(pulse * 3) ? 'ssVuOn' : 'ssVuOff'} anchor={0.5}
					x={SYMBOL_SIZE / 2 + (i - 1.5) * 27} y={my} width={24} height={21} />
			{/each}
		{/each}
	</Container>
</BoardContainer>
