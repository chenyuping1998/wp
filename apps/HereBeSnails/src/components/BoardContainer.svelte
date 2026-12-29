<script lang="ts">
	import type { Snippet } from 'svelte';
	import { Container } from 'pixi-svelte';

	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';

	const props: { children: Snippet } = $props();
	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
</script>

<!-- Every board layer goes through here. (0, 0) is the reels' top left corner, one cell is SYMBOL_SIZE. -->
<Container x={page.reels.x} y={page.reels.y} scale={page.cell / SYMBOL_SIZE}>
	{@render props.children()}
</Container>
