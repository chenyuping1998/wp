<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { placeOf } from '../game/beastPlace';
	import { act, FEARS, isLying } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';

	/** While nobody plays, one of the six thinks of what it is afraid of every eight seconds, and shivers: who fears what can
	 *  be read without opening the rules. */
	const context = getContext();
	onMount(useMarginTime);
	const EVERY = 8;
	const SECONDS = 2;
	/** never two neighbours one after the other */
	const TURNS = [3, 0, 5, 1, 4, 2];
	const quiet = $derived(context.stateXstateDerived.isIdle() && context.stateGameDerived.page().beasts.length > 0);
	let thought = $state<{ slot: number; at: number } | null>(null);
	$effect(() => {
		if (!quiet) return void (thought = null);
		let turn = 0;
		const timer = setInterval(() => {
			const slot = TURNS[turn++ % TURNS.length];
			thought = { slot, at: marginTime.t };
			if (!isLying(slot)) act(slot, 'brace', 0.45);
		}, EVERY * 1000);
		return () => clearInterval(timer);
	});
	const u = $derived(thought ? progress(thought.at, SECONDS) : 1);
</script>

{#if thought && u < 1}
	{@const { token, head } = placeOf(thought.slot)}
	{@const width = token.size * 0.95}
	{@const height = width * 0.9}
	<!-- in a low row it hangs before the ears: it never covers the health over it -->
	{@const y = Math.max(head.y, context.stateGameDerived.page().beasts[thought.slot].y + height)}
	<!-- it grows out of the beast's head, the tail of the bubble stays there -->
	<Container x={head.x} {y} scale={overshoot(1.4)(Math.min(1, u / 0.12))} alpha={u < 0.88 ? 1 : (1 - u) / 0.12}>
		<Sprite key="maRewardBubble" anchor={{ x: 0.5, y: 1 }} {width} {height} />
		<Sprite key={`maFear_${FEARS[thought.slot].toLowerCase()}`} anchor={0.5} y={-height * 0.58} width={width * 0.62} height={width * 0.62} />
	</Container>
{/if}
