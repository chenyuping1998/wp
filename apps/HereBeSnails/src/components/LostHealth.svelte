<script lang="ts">
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';

	import { placeOf } from '../game/beastPlace';
	import { beastShow, stepsBack } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import InkText from './InkText.svelte';

	/** The health a hit has taken, over the one that lost it: a layer of its own, on top of what flies and of what bursts where
	 *  it lands. When the beast falls the number makes room for what it owes, which rises under it; where there is no room over
	 *  that, the number is gone before it is there. */
	const context = getContext();
	onMount(useMarginTime);
	const slots = $derived(context.stateGameDerived.page().beasts.map((_, slot) => slot));
</script>

<Container>
	{#each slots as slot (slot)}
		{@const { lost, down, token } = beastShow.seats[slot]}
		{@const u = progress(lost.at, lost.seconds)}
		{@const risen = down ? progress(token.at, token.seconds) : 0}
		{#if lost.damage > 0 && marginTime.t >= lost.at && u < 1 && (risen < 0.25 || placeOf(slot).lost.over > 0)}
			{@const place = placeOf(slot).lost}
			<InkText
				x={place.x}
				y={place.y - Math.max(place.rise * u, place.over * Math.min(1, risen * 2))}
				text={`-${lost.damage}`}
				fontSize={place.size}
				maxWidth={place.width}
				fill={0x8c2a17}
				edgeWidth={0.2}
				alpha={Math.min(1, (1 - u) * 4, place.over ? 1 : 1 - risen * 4) * (stepsBack(slot) ? 0.35 : 1)}
			/>
		{/if}
	{/each}
</Container>
