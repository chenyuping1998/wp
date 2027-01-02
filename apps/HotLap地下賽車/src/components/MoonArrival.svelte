<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { moonEntryPose, moonReelPose } from '../game/greenhouseEntry';
	import BoardContainer from './BoardContainer.svelte';

	const props: { elapsed: number; showingGame: boolean } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const pose = $derived(moonEntryPose(props.elapsed));
	const unit = $derived(Math.min(size.width, size.height));
	const reels = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) => reel);
	const boardHeight = SYMBOL_SIZE * BOARD_DIMENSIONS.y;

	function drawShade(g: PixiGraphics) {
		g.rect(0, 0, size.width, size.height).fill({ color: 0x0b0c0e, alpha: Math.max(.001, pose.shade) });
	}
</script>

<Container zIndex={90}>
	<Graphics eventMode="static" draw={drawShade} />
	{#if props.showingGame && pose.moon > 0}
		{#each [0, 1] as lampNo (lampNo)}
			<Sprite key="bloomGlow" anchor={.5} x={size.width * (-.15 + 1.3 * pose.drift) + lampNo * unit * .2} y={size.height * .74}
				width={unit * .5} height={unit * .3} tint={0xffe2b8} blendMode="add" alpha={pose.moon * .7} eventMode="none" />
		{/each}
		<Sprite key="bloomGlow" anchor={{ x: .1, y: .5 }} x={size.width * (-.15 + 1.3 * pose.drift)} y={size.height * .74}
			width={size.width * .75} height={unit * .62} tint={0xffb566} blendMode="add" alpha={pose.moon * .34} eventMode="none" />
		<MainContainer eventMode="none">
			<BoardContainer>
				{#each reels as reel (reel)}
					{@const light = moonReelPose(props.elapsed, reel)}
					{#if light.intensity > 0}
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * .52}
							width={SYMBOL_SIZE * 1.25} height={boardHeight * 1.09}
							tint={0xffb566} blendMode="add" alpha={light.intensity * .47} />
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * (.068 + .84 * light.sweep)}
							width={SYMBOL_SIZE * 1.12} height={SYMBOL_SIZE * .85}
							tint={0xfff0d8} blendMode="add" alpha={light.intensity * .49} />
					{/if}
				{/each}
			</BoardContainer>
		</MainContainer>
	{/if}
</Container>
