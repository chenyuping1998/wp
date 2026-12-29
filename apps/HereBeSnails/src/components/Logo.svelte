<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';

	/** the game's name, painted: only where the page leaves it a place of its own (game/marginLayout.ts) */
	const context = getContext();
	const box = $derived(context.stateGameDerived.page().logo);
</script>

{#if box}
	<Sprite key="maLogo" {...box} />
{/if}
