<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { featureShow } from '../game/featureShow.svelte';
	import { cellCentre, type PageLayout } from '../game/marginLayout';
	import { seconds } from '../game/showClock';
	import { GILT } from '../game/showTiming';
	import { sinceChange } from '../game/since.svelte';

	/** GILT TRIP has no beasts to throw anything at: the cells that have won crumple into leaf and burst, four drawings each. */
	const props: { page: PageLayout } = $props();
	const FRAMES = 4;
	/** the picture reaches past its cell */
	const SIZE = 1.7;
	/** the burst may run on while the board falls */
	const time = $derived(seconds(GILT.pop) * 2);
	const since = sinceChange(
		() => featureShow.popped.seq,
		() => time,
	);
	const frame = $derived(1 + Math.min(FRAMES - 1, Math.floor((since() / time) * FRAMES)));
</script>

<Container>
	{#if since() < time}
		{#each featureShow.popped.cells as cell (`${cell.reel},${cell.row}`)}
			{@const at = cellCentre(props.page, cell.reel, cell.row)}
			<Sprite key={`maGiltPop_f${frame}`} anchor={0.5} x={at.x} y={at.y} width={props.page.cell * SIZE} height={props.page.cell * SIZE} rotation={((cell.reel * 5 + cell.row * 3) % 7) * 0.9} />
		{/each}
	{/if}
</Container>
