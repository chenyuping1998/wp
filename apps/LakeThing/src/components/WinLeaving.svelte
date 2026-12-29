<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, getContextApp, Sprite } from 'pixi-svelte';

	import { SYMBOL_SIZE } from '../game/constants';
	import { SLIP_SIZE, SLIP_WIDEST } from '../game/groupSlips';
	import { ACCENT } from '../game/palette';
	import { progress, showTime, useShowTime } from '../game/showTime.svelte';
	import { afterglow } from '../game/symbolWinMotion';
	import { getSymbolInfo, getSymbolX, getSymbolY } from '../game/utils';
	import { forgetLeaving, winLeaving } from '../game/winLeaving.svelte';
	import InkText from './InkText.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolWarp, { lastWin, warpOf, warpReady } from './SymbolWarp.svelte';

	/**
	 * What has just paid does not go out like a lamp: from the pose its win ended in every picture shrinks into the middle of its cell with a
	 * quarter of a turn, its frame with it, and the slips fold up. It lies over the board while the next cells begin to fall
	 * (game/winLeaving.svelte.ts).
	 */
	type Props = { leaving: NonNullable<typeof winLeaving.now> };
	const { leaving }: Props = $props();
	const app = getContextApp();
	onMount(useShowTime);

	const u = $derived(progress(leaving.at, leaving.long));
	$effect(() => {
		if (u >= 1) untrack(() => forgetLeaving(leaving.id));
	});
	/** a breath larger, then away, faster and faster */
	const size = $derived(u < 0.2 ? 1 + 0.06 * (u / 0.2) : 1.06 * (1 - ((u - 0.2) / 0.8) ** 2));
	const cells = untrack(() =>
		leaving.cells.map((cell, n) => {
			const symbolInfo = getSymbolInfo({ rawSymbol: cell.rawSymbol, state: 'static' });
			const name = warpOf(symbolInfo.assetKey);
			const win = name && warpReady(name, app.stateApp.loadedAssets) ? lastWin(name) : undefined;
			return {
				...cell,
				symbolInfo,
				way: (cell.reel + cell.row + n) % 2 ? 1 : -1,
				warp: name && win ? { name, ...win } : null,
				glow: name && win ? afterglow(cell.rawSymbol.name, (performance.now() - win.start) / 1000 - win.track.peak / 60) : { rotation: 0, x: 0, y: 0, scale: { x: 1, y: 1 } },
			};
		}),
	);
</script>

<Container visible={u < 1}>
	<Container>
		{#each cells as { reel, row } (`${reel},${row}`)}
			<Sprite key="lkWinFrame" anchor={0.5} x={getSymbolX(reel)} y={getSymbolY(row)} width={SYMBOL_SIZE * 1.03 * size} height={SYMBOL_SIZE * 1.03 * size} tint={ACCENT} />
		{/each}
	</Container>
	<Container>
		{#each cells as { reel, row, symbolInfo, warp, glow, way } (`${reel},${row}`)}
			<Container x={getSymbolX(reel) + glow.x * SYMBOL_SIZE} y={getSymbolY(row) + glow.y * SYMBOL_SIZE} rotation={glow.rotation + way * u * u * 1.4} scale={{ x: glow.scale.x * size, y: glow.scale.y * size }}>
				{#if warp}
					<SymbolWarp {...warp} size={SYMBOL_SIZE * symbolInfo.sizeRatios.width} />
				{:else}
					<SymbolArt {symbolInfo} />
				{/if}
			</Container>
		{/each}
	</Container>
	<Container>
		{#each leaving.slips as { text, x, y }, n (n)}
			<Container {x} {y} scale={{ x: 1, y: Math.max(0.001, 1 - (u / 0.7) ** 2) }} visible={u < 0.7}>
				<InkText {text} fontSize={SLIP_SIZE} maxWidth={SLIP_WIDEST - SLIP_SIZE * 0.5} slip />
			</Container>
		{/each}
	</Container>
</Container>
