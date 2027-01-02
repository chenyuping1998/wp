<script lang="ts">
	// The three loading-screen cards (VK-G-card-1..3, design/build_valkiss_ui.py): the gate, the spear, the shields. Each
	// picture is alive in one place only and then rests: light rises in the gateways, fire runs off the spear, the shields lock.
	import { Container, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { index: number; width: number; height: number; elapsed: number; reducedMotion: boolean } = $props();
	const u = $derived(Math.min(props.width, props.height * 1.12));
	const t = $derived(props.reducedMotion ? 99 : props.elapsed / 1000);
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const flare = (at: number, len: number) => Math.sin(Math.PI * clamp((t - at) / len));
	// places on the 512 px pictures, from the middle, in picture widths
	const GATES = [-.27, .27];
	const FIRE = [-.24, 0, .24];
	const JOINTS = [-.155, .155];
	const CARDS = ['vkIntro1', 'vkIntro2', 'vkIntro3'] as const;
</script>

<Container x={props.width / 2} y={props.height / 2}>
	<Sprite key={CARDS[props.index]} anchor={0.5} width={u} height={u} />
	{#if props.index === 0}
		{#each GATES as x, i (x)}
			<Sprite key="bloomGlow" anchor={.5} x={x * u} y={.02 * u} width={u * .36} height={u * .7} tint={0xffa040} alpha={.12 * clamp((t - .9 - i * .45) / .3) + .5 * flare(.9 + i * .45, .8)} blendMode="add" />
		{/each}
	{:else if props.index === 1 && !props.reducedMotion}
		{#each FIRE as x, i (x)}
			<Cel key2="vkTrail" frame={Math.floor((t - 1.2 - i * .12) * 18)} x={x * u} y={0} width={u * .4} />
		{/each}
	{:else if props.index === 2 && !props.reducedMotion}
		{#each JOINTS as x, i (x)}
			<Cel key2="vkLock" frame={Math.floor((t - 1.4 - i * .2) * 16)} x={x * u} y={-.03 * u} width={u * .42} blendMode="add" />
		{/each}
	{/if}
</Container>
