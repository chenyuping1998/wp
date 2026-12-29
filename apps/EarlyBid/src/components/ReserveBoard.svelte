<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { PADDLE_ART, RESERVE_ART } from '../game/artMetrics';
	import { BAR_KIT } from '../game/barKit';
	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { onMount } from 'svelte';
	import BarSlice from './ui/BarSlice.svelte';

	/**
	 * RISING RESERVE: the numbers a paddle can still show, 9 down to 1. Five raised paddles and the lowest one is crossed
	 * out for the rest of the feature. The small paddles count to five.
	 */
	const context = getContext();
	onMount(useIdleClock);
	const reserve = $derived(context.stateGame.reserve);
	const box = $derived(hudLayout(context).reserve);
	const NUMBERS = [9, 8, 7, 6, 5, 4, 3, 2, 1];
	const gone = (n: number) => n < reserve.lowest || n === reserve.crossing;
	/** the one that leaves next */
	const next = (n: number) => n === reserve.lowest && !reserve.crossing;

	const column = $derived.by(() => {
		const k = box.height / RESERVE_ART.h;
		const field = { x: RESERVE_ART.field.x * k, y: RESERVE_ART.field.y * k, w: RESERVE_ART.field.w * k, h: RESERVE_ART.field.h * k };
		const pips = field.h * 0.13;
		return { field, pips, pitch: (field.h - pips) / NUMBERS.length };
	});
</script>

{#snippet number(n: number, size: number, strike: number)}
	{@const pulse = next(n) ? 1 + 0.05 * Math.sin(idleClock.t / 260) : 1}
	<Text
		text={String(n)}
		anchor={0.5}
		scale={pulse}
		alpha={gone(n) ? 0.58 : 1}
		style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, fill: next(n) ? 0xffd978 : 0xfaf1de }}
	/>
	{#if gone(n)}
		<Sprite key="swReserveStrike" anchor={0.5} width={size * strike} height={size * 0.42} />
	{/if}
{/snippet}

{#snippet pips(width: number, size: number)}
	{#each Array.from({ length: reserve.target }) as _, i (i)}
		<Sprite
			key={i < reserve.count ? 'swPaddleLit' : 'swPaddleBack'}
			anchor={0.5}
			x={((i + 0.5) / reserve.target) * width}
			width={(size * PADDLE_ART.w) / PADDLE_ART.h}
			height={size}
			alpha={i < reserve.count ? 1 : 0.38}
		/>
	{/each}
{/snippet}

{#if reserve.show && !context.stateGame.featureSplashShow}
	<MainContainer>
		<Container x={box.x} y={box.y}>
			{#if box.row}
				<BarSlice part={BAR_KIT.plate} x={0} y={0} width={box.width} height={box.height} k={box.height / BAR_KIT.plate.size[1]} />
				{@const start = 0.105}
				{@const inner = box.width * (0.945 - start)}
				<!-- the row starts after the gleam painted in the plate's corner -->
				<Container>
					{#each NUMBERS as n, i (n)}
						<Container x={box.width * start + ((8 - i + 0.5) / 9) * inner} y={box.height * 0.35}>
							{@render number(n, Math.min(box.height * 0.47, (inner / 9) * 1.28), 0.95)}
						</Container>
					{/each}
				</Container>
				<Container x={box.width * 0.22} y={box.height * 0.715}>
					{@render pips(box.width * 0.56, box.height * 0.36)}
				</Container>
			{:else}
				<Sprite key="swReserveBoard" width={box.width} height={box.height} />
				<Container>
					{#each NUMBERS as n, i (n)}
						<Container x={box.width / 2} y={column.field.y + (i + 0.5) * column.pitch}>
							{@render number(n, column.pitch * 1.06, 1.5)}
						</Container>
					{/each}
				</Container>
				<Container x={column.field.x} y={column.field.y + column.field.h - column.pips * 0.42}>
					{@render pips(column.field.w, column.pips * 0.86)}
				</Container>
			{/if}
		</Container>
	</MainContainer>
{/if}
