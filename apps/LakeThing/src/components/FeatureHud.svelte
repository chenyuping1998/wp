<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import PopIn from './PopIn.svelte';
	import SpinsPlate from './SpinsPlate.svelte';

	/** What a feature adds to the page beside the wall: the spin count. */
	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
	const on = $derived(context.stateGame.scene !== 'mg' && !context.stateGame.featureSplashShow);
</script>

<Container>
	{#if on && page.spins}
		<PopIn box={page.spins}><SpinsPlate box={page.spins} /></PopIn>
	{/if}
</Container>
