<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import GildShow from './GildShow.svelte';
	import GiltLadder from './GiltLadder.svelte';
	import GiltPops from './GiltPops.svelte';
	import MultiplierPlate from './MultiplierPlate.svelte';
	import PopIn from './PopIn.svelte';
	import SpinsPlate from './SpinsPlate.svelte';

	/** Everything a feature adds to the page. Where it all stands is game/marginLayout.ts, what it says featureShow. */
	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
	const gilt = $derived(context.stateGame.scene === 'gilt');
	const on = $derived(context.stateGame.scene !== 'mg' && !context.stateGame.featureSplashShow);
</script>

<Container>
	{#if gilt && on}
		<GiltPops {page} />
	{/if}
</Container>
<Container>
	{#if on && page.multiplier}
		<PopIn box={page.multiplier}><MultiplierPlate box={page.multiplier} {gilt} /></PopIn>
	{/if}
</Container>
<Container>
	{#if on && page.spins}
		<PopIn box={page.spins} delay={0.12}><SpinsPlate box={page.spins} {gilt} tag={page.kind === 'spread' ? 'under' : 'over'} /></PopIn>
	{/if}
</Container>
<Container>
	{#if on && gilt}
		<PopIn box={page.ladder ?? page.strip ?? page.margin} delay={0.2}><GiltLadder ladder={page.ladder} strip={page.strip} /></PopIn>
	{/if}
</Container>
<Container>
	{#if on && gilt && page.multiplier}
		<GildShow box={page.sum} from={page.multiplier} />
	{/if}
</Container>
