<script lang="ts">
	// The two black bars of an old western: they close in over the bell of the free spins and are gone with her first
	// bullet (game/stage.svelte.ts standoffRise). Over everything, under nobody's finger.
	import { Graphics } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { stage } from '../game/stage.svelte';

	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const bar = $derived(Math.min(size.height * 0.1, size.width * 0.085) * stage.bars);
</script>

{#if stage.bars > 0.002}
	<Graphics zIndex={1100} eventMode="none" draw={(g) => {
		g.clear();
		g.rect(0, -2, size.width, bar + 2).rect(0, size.height - bar, size.width, bar + 2).fill({ color: 0x080302 });
		g.rect(0, bar, size.width, 2).rect(0, size.height - bar - 2, size.width, 2).fill({ color: 0xb06a2c, alpha: 0.55 });
	}} />
{/if}
