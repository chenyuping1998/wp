<script lang="ts">
	import { everyFrame } from '../game/frameLoop';
	import { Container, Graphics } from 'pixi-svelte';
	import NineSliceArt from './NineSliceArt.svelte';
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

	// Drawn entirely here rather than through the old `anticipation` spine: that
	// asset is template art from a mining game (rocks, dust, sparks) whose
	// artwork sat off-centre — it was the bright block that showed up at the top
	// left — and it was only ~1.6 cells tall, so it never framed the reel.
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
	<!-- The same chipped enamel as a win, stretched with fixed-size ink corners. -->
	<Container alpha={0.82+0.18*pulse}>
		<NineSliceArt assetKey="gbWinRim1126" x={LEFT-2} y={-2} width={SYMBOL_SIZE+4} height={BOARD_SIZES.height+4} cornerScale={SYMBOL_SIZE/256} inset={48} top={48} bottom={48}/>
	</Container>
	<Graphics
		draw={(g) => {
			const h = BOARD_SIZES.height;
			g.clear();
			g.roundRect(LEFT+9,9,SYMBOL_SIZE-18,h-18,8).fill({color:0xe9b83e,alpha:0.04+0.04*pulse});

			// chevrons converging on the column from above and below
			const chev = 14 + 6 * pulse;
			g.moveTo(x - SYMBOL_SIZE * 0.12, -chev - 10);
			g.lineTo(x, -chev);
			g.lineTo(x + SYMBOL_SIZE * 0.12, -chev - 10);
			g.moveTo(x - SYMBOL_SIZE * 0.12, h + chev + 10);
			g.lineTo(x, h + chev);
			g.lineTo(x + SYMBOL_SIZE * 0.12, h + chev + 10);
			g.stroke({width:4,color:0xe9b83e,alpha:0.6+0.3*pulse});
		}}
	/>

</BoardContainer>
