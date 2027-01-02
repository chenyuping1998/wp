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
		g.rect(0, 0, size.width, size.height).fill({ color: 0x0b0807, alpha: Math.max(.001, pose.shade) });
	}
</script>

<Container zIndex={90}>
	<Graphics eventMode="static" draw={drawShade} />
	{#if props.showingGame && pose.moon > 0}
		<!-- first light: it comes up from under the board, then runs up each reel in turn -->
		<Sprite key="vkFan" anchor={{ x: .5, y: 1 }} x={size.width / 2} y={size.height * 1.06} width={size.width * 1.2} height={size.height * (.55 + .7 * pose.drift)}
			tint={0xffc070} blendMode="add" alpha={pose.moon * .62} eventMode="none" />
		<MainContainer eventMode="none">
			<BoardContainer>
				{#each reels as reel (reel)}
					{@const light = moonReelPose(props.elapsed, reel)}
					{#if light.intensity > 0}
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * .52}
							width={SYMBOL_SIZE * 1.25} height={boardHeight * 1.09}
							tint={0xf2a03c} blendMode="add" alpha={light.intensity * .47} />
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * (.93 - .86 * light.sweep)}
							width={SYMBOL_SIZE * 1.12} height={SYMBOL_SIZE * .85}
							tint={0xfff0d8} blendMode="add" alpha={light.intensity * .49} />
					{/if}
				{/each}
			</BoardContainer>
		</MainContainer>
	{/if}
</Container>
