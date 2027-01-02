<script lang="ts">
	// The flame on the frame's crest (design/build_valkiss_frame.py). While a Gate Respin holds two reels it is alight;
	// when the respin is over it sinks back into the painted one.
	import { onDestroy } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { getContext } from '../game/context';

	const context = getContext();
	const board = $derived(context.stateGameDerived.boardLayout());
	const u = $derived((board.width * board.scale) / 1000);
	let now = $state(0), raf = 0;
	const tick = (t: number) => { now = t; raf = bloomBoard.locked.length ? requestAnimationFrame(tick) : 0; };
	$effect(() => { if (bloomBoard.locked.length && !raf) raf = requestAnimationFrame(tick); });
	onDestroy(() => cancelAnimationFrame(raf));
	const lit = $derived(!bloomBoard.locked.length ? 0
		: Math.max(0, Math.min(1, (now - bloomBoard.lockedAt - 120) / 260)) * (bloomBoard.lockFadeAt ? Math.max(0, 1 - (now - bloomBoard.lockFadeAt) / 320) : 1));
</script>

<Container x={board.x} y={board.y - 640 * u} scale={u} eventMode="none">
	{#if lit > 0}
		<Sprite key="bloomGlow" anchor={.5} y={34} width={330} height={210} tint={0xff8a2c} alpha={.6 * lit} blendMode="add" />
		<Cel key2="vkFlame" frame={Math.floor(now / 80) % 16} x={0} y={62} width={104 * (.7 + .3 * lit)} height={128 * lit} anchor={{ x: .5, y: .938 }} alpha={lit} />
	{/if}
</Container>
