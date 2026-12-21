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
	const wide = $derived(size.width / size.height >= 1.25);
	const roofX = $derived(size.width * ((wide ? .75 : .65) - .27 * pose.drift));
	const dust = Array.from({ length: 12 }, (_, i) => i);
	const unit = $derived(Math.min(size.width, size.height));
	const reels = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) => reel);
	const boardHeight = SYMBOL_SIZE * BOARD_DIMENSIONS.y;

	function drawShade(g: PixiGraphics) {
		g.rect(0, 0, size.width, size.height).fill({ color: 0x171423, alpha: Math.max(.001, pose.shade) });
	}
</script>

<Container zIndex={90}>
	<Graphics eventMode="static" draw={drawShade} />
	{#if props.showingGame && pose.moon > 0}
		<Sprite key="bloomGlow" anchor={{ x: .5, y: .18 }} x={roofX} y={-size.height * .03}
			width={size.width * (wide ? .16 : .33)} height={size.height * 1.08} rotation={.21}
			tint={0xc8dafa} blendMode="add" alpha={pose.moon * .26} eventMode="none" />
		<Sprite key="bloomGlow" anchor={.5} x={roofX} y={size.height * .025}
			width={size.width * (wide ? .22 : .4)} height={size.height * .32}
			tint={0xeadfee} blendMode="add" alpha={pose.moon * .34} eventMode="none" />
		<Sprite key="bloomGlow" anchor={{ x: .5, y: .14 }} x={roofX + unit * .027} y={-size.height * .055}
			width={unit * .091} height={size.height * .93} rotation={.245}
			tint={0xe6ecff} blendMode="add" alpha={pose.moon * .23} eventMode="none" />
		{#each dust as i (i)}
			{@const t = props.elapsed / 1450}
			{@const y = size.height * (.12 + .054 * i - .054 * t)}
			{@const x = roofX - y * .21 + unit * (.025 + i % 3 * .019) * Math.sin(i * 2.4 + t * 1.7)}
			{@const d = Math.max(2, unit * (.0032 + i % 4 * .0011))}
			<Sprite key="bloomGlow" anchor={.5} {x} {y} width={d} height={d * 1.26}
				tint={i % 3 ? 0xdbdcff : 0xffeed8} blendMode="add"
				alpha={pose.moon * (.24 + .21 * Math.sin(i * 1.64 + t * 3.4) ** 2)} eventMode="none" />
		{/each}
		<MainContainer eventMode="none">
			<BoardContainer>
				{#each reels as reel (reel)}
					{@const light = moonReelPose(props.elapsed, reels.length - 1 - reel)}
					{#if light.intensity > 0}
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * .52}
							width={SYMBOL_SIZE * 1.25} height={boardHeight * 1.09}
							tint={0xc8dafa} blendMode="add" alpha={light.intensity * .47} />
						<Sprite key="bloomGlow" anchor={.5} x={getSymbolX(reel)} y={boardHeight * (.068 + .84 * light.sweep)}
							width={SYMBOL_SIZE * 1.12} height={SYMBOL_SIZE * .85}
							tint={0xf3ecff} blendMode="add" alpha={light.intensity * .49} />
					{/if}
				{/each}
			</BoardContainer>
		</MainContainer>
	{/if}
</Container>
