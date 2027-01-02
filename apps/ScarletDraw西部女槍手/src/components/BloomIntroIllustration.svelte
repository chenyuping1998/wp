<script lang="ts">
	// The three loading-screen panels' art: the High Noon Respin (two Scatters held, the third arrives), Scarlett's
	// Quick Draw (a Wild collects a poster) and Delilah's Second Shot (the Wild stays, new posters land round her).
	// Built from the game's own symbols; one small move each, then still.
	import { Container, Sprite } from 'pixi-svelte';
	import PosterValue from './PosterValue.svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width / 1.18, props.height));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const ease = (v: number) => 1 - (1 - clamp(v)) ** 3;
	const third = $derived(ease((t - 1) / 0.5));
	const fly = $derived(ease((t - 1.6) / 0.6));
	const drop = (i: number) => ease((t - 1.5 - i * 0.2) / 0.4);
	const SECOND = [{ x: -0.37, y: -0.2, value: 100 }, { x: 0.37, y: -0.2, value: 200 }, { x: 0.37, y: 0.22, value: 1000 }];
	const ART = ['gbB2', 'gbB2', 'gbB3'];
</script>

<Container x={props.width / 2} y={props.height / 2}>
	{#if props.index === 0}
		{#each [-1, 1] as side (side)}
			<Sprite key="gbS" anchor={0.5} x={side * u * 0.36} width={u * 0.33} height={u * 0.33} />
		{/each}
		<Sprite key="gbS" anchor={0.5} y={-(1 - third) * u * 0.7} width={u * 0.33} height={u * 0.33} alpha={clamp(third * 3)} />
	{:else if props.index === 1}
		<Sprite key="gbW" anchor={0.5} x={-u * 0.27} width={u * (0.46 + 0.05 * Math.sin(Math.PI * fly))} height={u * (0.46 + 0.05 * Math.sin(Math.PI * fly))} />
		<Container x={u * (0.3 - 0.3 * fly)} y={-u * 0.12 * Math.sin(Math.PI * fly)} rotation={-0.3 * fly} scale={1 - 0.25 * fly}>
			<Sprite key="gbB3" anchor={0.5} width={u * 0.46} height={u * 0.46} />
			<PosterValue value={2500} size={u * 0.46} />
		</Container>
	{:else}
		<Sprite key="gbWDelilah" anchor={0.5} width={u * 0.4} height={u * 0.4} />
		{#each SECOND as p, i (i)}
			<Container x={p.x * u} y={p.y * u - (1 - drop(i)) * u * 0.6} alpha={clamp(drop(i) * 3)}>
				<Sprite key={ART[i]} anchor={0.5} width={u * 0.34} height={u * 0.34} />
				<PosterValue value={p.value} size={u * 0.34} />
			</Container>
		{/each}
	{/if}
</Container>
