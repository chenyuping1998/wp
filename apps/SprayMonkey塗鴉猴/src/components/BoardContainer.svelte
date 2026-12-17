<script lang="ts">
	// the whole board shakes as one piece with its housing (game/boardShake, 11-27)
	import { boardShake } from '../game/boardShake.svelte';
	import type { Snippet } from 'svelte';

	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { breathScale } from '../game/reelFxV1';
	import { cameraPushScale, spinBreathElapsed } from '../game/spinBreath.svelte';

	type Props = {
		children: Snippet;
	};

	const props: Props = $props();

	const context = getContext();
</script>

<!--
	Every board layer goes through here — symbols, expanding wilds, sticky
	prizes, win lines — so the layout's scale is applied once, at the single
	point they all share, rather than each of them having to know about it.
-->
<Container
	x={context.stateGameDerived.boardLayout().x + boardShake.x}
	y={context.stateGameDerived.boardLayout().y + boardShake.y}
	scale={context.stateGameDerived.boardLayout().scale * breathScale(spinBreathElapsed()) * cameraPushScale() * boardShake.punch}
	pivot={context.stateGameDerived.boardLayout().pivot}
>
	{@render props.children()}
</Container>
