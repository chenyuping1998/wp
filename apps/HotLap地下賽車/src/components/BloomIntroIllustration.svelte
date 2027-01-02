<script lang="ts">
	// The three loading-screen cards (HL-G-card-1..3, design/build_hotlap_ui.py): the start lights, the burning tracks,
	// the nitro bottles. Each picture is alive in one place only and then rests: the two lamps come on, the fire along
	// the tracks licks up once, the bottles vent once.
	import { Container, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width, props.height * 1.12));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const lamp = (i: number) => clamp((t - 0.9 - i * 0.45) / 0.1);
	const flare = (at: number, len: number) => Math.sin(Math.PI * clamp((t - at) / len));
	// where the lamps, flames and valves sit on the 512 px pictures, from the middle, in picture widths
	const LAMPS = [-.2, .205];
	const FIRE = [{ x: -.36, y: .1, s: .26 }, { x: -.2, y: -.06, s: .22 }, { x: -.06, y: .12, s: .24 }, { x: .06, y: -.18, s: .16 }, { x: .15, y: -.3, s: .12 }];
	const VENTS = [{ x: -.33, y: -.2, r: Math.PI, at: 1.5 }, { x: -.07, y: -.42, r: Math.PI, at: 1.9 }, { x: .4, y: -.02, r: 0, at: 2.3 }];
</script>

<Container x={props.width / 2} y={props.height / 2}>
	<Sprite key={['hlIntro1', 'hlIntro2', 'hlIntro3'][props.index]} anchor={0.5} width={u} height={u} />
	{#if props.index === 0}
		{#each LAMPS as x, i (x)}
			<Sprite key="bloomGlow" anchor={.5} x={x * u} y={-.24 * u} width={u * .42} height={u * .42} tint={0xff2a1f} alpha={.3 * lamp(i) + .5 * flare(.9 + i * .45, .5)} blendMode="add" />
		{/each}
	{:else if props.index === 1 && !props.reducedMotion}
		{#each FIRE as f, i (i)}
			{@const a = flare(1.2 + i * .16, 1.5)}
			{#if a > .01}
				<Cel key2="hlFlame" frame={(Math.floor(t * 14) + i * 5) % 16} x={f.x * u} y={f.y * u} width={f.s * u} height={f.s * u * (.8 + .4 * a)} anchor={{ x: .5, y: .955 }} alpha={a * .9} flip={i % 2 === 1} />
			{/if}
		{/each}
	{:else if props.index === 2 && !props.reducedMotion}
		{#each VENTS as v (v.at)}
			<Cel key2="hlSmoke" frame={Math.floor((t - v.at) * 15)} x={v.x * u} y={v.y * u} width={u * .36} anchor={{ x: .85, y: .6 }} flip={v.r === 0} tint={0xdff2ff} alpha={.75} />
		{/each}
	{/if}
</Container>
