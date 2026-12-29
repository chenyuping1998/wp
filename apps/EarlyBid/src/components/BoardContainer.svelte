<script lang="ts">
	import type { Snippet } from 'svelte';
	import { Container } from 'pixi-svelte';

	import { boardKnock } from '../game/boardKnock.svelte';
	import { getContext } from '../game/context';

	const props: { children: Snippet } = $props();
	const context = getContext();
	const layout = $derived(context.stateGameDerived.boardLayout());
</script>

<!-- Every board layer goes through here. (0, 0) is the reels' top left corner; the seats are at y -115..0. -->
<Container x={layout.x + boardKnock.x} y={layout.y + boardKnock.y} scale={layout.scale} pivot={layout.pivot}>
	{@render props.children()}
</Container>
