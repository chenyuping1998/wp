<script lang="ts">
	import type { Snippet } from 'svelte';

	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { kickOffset } from '../game/impact';

	type Props = {
		children: Snippet;
	};

	const props: Props = $props();

	const context = getContext();
	/** the housing's kick (impact.ts): every board layer moves with the frame, never against it */
	const kickY = $derived(kickOffset(clock.now));
</script>

<!--
	Every board layer goes through here — symbols, expanding wilds, sticky
	prizes, win lines — so the layout's scale is applied once, at the single
	point they all share, rather than each of them having to know about it. The
	housing's kick (impact.ts) is added here and in BoardFrame, so frame and reels
	move as one.
-->
<Container
	x={context.stateGameDerived.boardLayout().x}
	y={context.stateGameDerived.boardLayout().y + kickY}
	scale={context.stateGameDerived.boardLayout().scale}
	pivot={context.stateGameDerived.boardLayout().pivot}
>
	{@render props.children()}
</Container>
