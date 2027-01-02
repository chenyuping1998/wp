<script lang="ts">
	// The split a heavy blow leaves in the wall, behind the symbols (game/impact.svelte.ts). It runs out in two frames,
	// stands long enough to be seen and closes again.
	import { onDestroy } from 'svelte';
	import { Sprite } from 'pixi-svelte';
	import { splits } from '../game/impact.svelte';
	import BoardContainer from './BoardContainer.svelte';

	let now = $state(performance.now());
	let raf = 0;
	const tick = (t: number) => { now = t; raf = splits.list.some((s) => t < s.at + s.ms) ? requestAnimationFrame(tick) : 0; };
	$effect(() => { if (splits.list.length && !raf) raf = requestAnimationFrame(tick); });
	onDestroy(() => cancelAnimationFrame(raf));
	const shown = $derived(splits.list.filter((s) => now >= s.at && now < s.at + s.ms).map((s) => {
		const age = now - s.at;
		return { ...s, grow: 1 - 0.55 * Math.exp(-age / 38), alpha: Math.min(1, (s.ms - age) / 450), heat: Math.exp(-age / 240) };
	}));
</script>

<BoardContainer>
	{#each shown as s (s.id)}
		<Sprite key="bloomGlow" anchor={0.5} x={s.x} y={s.y} width={s.size * 1.1} height={s.size * 1.1} tint={0xff8a3c} alpha={0.55 * s.heat} blendMode="add" />
		<Sprite key="sdSplit" anchor={0.5} x={s.x} y={s.y} width={s.size * s.grow} height={s.size * s.grow} rotation={s.turn} alpha={s.alpha} />
	{/each}
</BoardContainer>
