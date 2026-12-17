<script lang="ts">
	/**
	 * The character on the loading screen (2026-11-15, after Volt Monster's LoadingPoster: the screen carries the
	 * game's own character instead of a grey veil). He rises into place beside the title, then only breathes — no
	 * constant bobbing — and steps out when the feature cards take the screen. Sprite key `loadingHero`.
	 */
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';

	const props: { show?: boolean; aspect: number } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const enter = $derived(Math.min(1, t / 0.7));
	const ease = $derived(1 - (1 - enter) ** 3);
	const breathe = $derived(Math.sin(t * 1.6) * 0.008);
	const heroH = $derived(portrait ? layout.height * 0.28 : layout.height * 0.74);
	const heroX = $derived(portrait ? layout.width * 0.5 : layout.width * 0.8);
	const heroY = $derived(portrait ? layout.height * 0.5 : layout.height);
	let alpha = $state(1);
	$effect(() => {
		const target = props.show === false ? 0 : 1;
		const id = setInterval(() => {
			alpha += Math.sign(target - alpha) * Math.min(0.08, Math.abs(target - alpha));
			if (alpha === target) clearInterval(id);
		}, 16);
		return () => clearInterval(id);
	});
</script>

<MainContainer>
	<Container x={heroX} y={heroY + (1 - ease) * heroH * 0.12} alpha={ease * alpha}>
		<Sprite
			key="loadingHero"
			anchor={{ x: 0.5, y: 1 }}
			width={heroH * props.aspect * (1 - breathe * 0.5)}
			height={heroH * (1 + breathe)}
		/>
	</Container>
</MainContainer>
