<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import Figure from './Figure.svelte';

	/** The left margin's figure: the old knight in the main game, the scribe in both features. Off the page while a
	 *  full-screen card shows the bigger one, so one figure moves at a time. */
	const context = getContext();
	const box = $derived(context.stateGameDerived.page().lead);
	const who = $derived(context.stateGame.scene === 'mg' ? 'knight' : 'scribe');
</script>

{#if box && !context.stateGame.featureSplashShow}
	<Container x={box.foot} y={box.y + box.height}>
		<Figure {who} height={box.height} />
	</Container>
{/if}
