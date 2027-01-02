<script lang="ts">
	// The three loading-screen cards' art, drawn in the upper half of each card: the High Noon Respin (two Scatters held,
	// the third arrives), Scarlett's Quick Draw (she shoots a poster down and it flies to her) and Delilah's Second Shot
	// (she stays in her rope frame while new posters are nailed up round her). One move each, then still.
	import { Container, Sprite } from 'pixi-svelte';
	import PosterValue from './PosterValue.svelte';
	import Cel from './Cel.svelte';
	import GoldText from './GoldText.svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width / 1.02, props.height / 0.94));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const ease = (v: number) => 1 - (1 - clamp(v)) ** 3;
	const third = $derived(clamp((t - 1.1) / 0.32));
	const shot = $derived(t - 1.55);
	const fly = $derived(ease((t - 1.75) / 0.5));
	const tally = $derived(clamp((t - 2.3) / 0.3));
	const drop = (i: number) => clamp((t - 1.9 - i * 0.22) / 0.26);
	const SECOND = [{ x: -0.36, y: -0.22, value: 100 }, { x: 0.36, y: -0.22, value: 200 }, { x: 0.36, y: 0.24, value: 1000 }, { x: -0.36, y: 0.24, value: 50 }];
	const ART = ['gbB2', 'gbB2', 'gbB3', 'gbB1'];
</script>

<Container x={props.width / 2} y={props.height / 2}>
	{#if props.index === 0}
		{#each [-1, 1] as side (side)}
			<Sprite key="gbS" anchor={0.5} x={side * u * 0.33} y={u * 0.14} width={u * 0.36} height={u * 0.36} />
		{/each}
		<Sprite key="gbS" anchor={0.5} y={-u * 0.16 - (1 - third ** 2) * u * 0.5} width={u * 0.44} height={u * 0.44} alpha={clamp(third * 3)} />
		<Cel key="sdDustLand" t={(t - 1.4) / 0.6} anchor={{ x: 0.5, y: 0.86 }} y={u * 0.06} width={u * 0.7} height={u * 0.42} />
	{:else if props.index === 1}
		<Sprite key="gbW" anchor={0.5} x={-u * 0.24} y={u * 0.04} width={u * (0.56 + 0.05 * Math.sin(Math.PI * fly))} height={u * (0.56 + 0.05 * Math.sin(Math.PI * fly))} />
		{#if shot > 0.05}
			<Sprite key="sdTorn" anchor={{ x: 0.5, y: 0.2 }} x={u * 0.28} y={-u * 0.27} width={u * 0.37} height={u * 0.075} tint={0xc9b49c} />
		{/if}
		{#if tally > 0}
			<Container x={u * 0.27} y={u * 0.05} scale={(0.6 + 0.4 * ease(tally)) * (1 + 0.1 * Math.sin(Math.PI * tally))} alpha={clamp(tally * 4)}>
				<Sprite key="sdTally" anchor={0.5} width={u * 0.56} height={u * 0.56 * 500 / 981} />
				<GoldText text="5X" fontSize={u * 0.17} />
			</Container>
		{/if}
		<Container x={u * (0.28 - 0.42 * fly)} y={-u * 0.06 - u * 0.16 * Math.sin(Math.PI * fly)} rotation={-0.5 * fly} scale={1 - 0.45 * fly} alpha={1 - clamp((fly - 0.85) / 0.15)}>
			<Sprite key="gbB3" anchor={0.5} width={u * 0.48} height={u * 0.48} />
			<PosterValue value={2500} size={u * 0.48} />
		</Container>
		<Cel key="sdMuzzle" t={shot / 0.43} anchor={{ x: 0.88, y: 0.5 }} x={-u * 0.02} y={-u * 0.1} width={u * 0.36} rotation={Math.PI} />
		<Cel key="sdHitPaper" t={(shot - 0.05) / 0.5} x={u * 0.28} y={-u * 0.06} width={u * 0.5} />
	{:else}
		<Sprite key="gbWDelilah" anchor={0.5} width={u * 0.42} height={u * 0.42} />
		<Sprite key="sdHoldRing" anchor={0.5} width={u * (0.74 - 0.2 * ease((t - 1.3) / 0.35))} height={u * (0.74 - 0.2 * ease((t - 1.3) / 0.35))} alpha={clamp((t - 1.3) / 0.2)} />
		{#each SECOND as p, i (i)}
			{@const d = drop(i)}
			<Container x={p.x * u} y={p.y * u - (1 - d * d) * u * 0.3} scale={1.5 - 0.5 * d * d} alpha={clamp(d * 3)}>
				<Sprite key={ART[i]} anchor={0.5} width={u * 0.33} height={u * 0.33} />
				<PosterValue value={p.value} size={u * 0.33} />
			</Container>
		{/each}
	{/if}
</Container>
